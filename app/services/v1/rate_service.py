from datetime import datetime, timedelta, timezone, date
from typing import Optional
from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.models.rate import Rate
from app.repository.v1.rate_repository import rate_repository
from app.repository.v1.operation_repository import operation_repository
from app.schemas.v1.rate import (
    RateCreateRequest,
    RateUpdateRequest,
    RateResponse,
    RateListResponse,
)
from app.schemas.index import RateStatus


class RateService:

    async def create_or_revise_rate(self, payload: RateCreateRequest) -> RateResponse:
        """
        Creates a new rate or revises an existing rate.
        Automatically defaults effective_from to today if not provided and supersedes prior active rates.
        """
        # 1. Fetch Operation
        operation = await operation_repository.get_operation_by_id(payload.operation_id)
        
        if not operation:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Operation with ID '{payload.operation_id}' does not exist.",
            )

        # 2. Validate relationships dynamically
        if str(operation.department_id) != str(payload.department_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Operation does not belong to the specified department.",
            )

        if str(operation.article_id) != str(payload.article_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Operation does not belong to the specified article.",
            )

        # Default effective date to today if not supplied by client
        effective_start_date = payload.effective_from or datetime.now(timezone.utc)
        print(effective_start_date)

        # 3. Handle Rate Revision (Archive existing active rate)
        previous_active_rate = await rate_repository.get_active_rate_for_operation(
            department_id=payload.department_id,
            article_id=payload.article_id,
            operation_id=payload.operation_id,
        )

        if previous_active_rate:
            # Calculate closing date for prior active rate
            close_date = effective_start_date - timedelta(days=1)
            
            # Prevent closing date from preceding original start date during same-day revisions
            if close_date < previous_active_rate.effective_from:
                close_date = previous_active_rate.effective_from

            previous_active_rate.effective_to = close_date
            previous_active_rate.status = RateStatus.SUPERSEDED
            previous_active_rate.updated_at = datetime.now(timezone.utc)
            
            await rate_repository.update_rate(previous_active_rate)

        # 4. Insert New Active Rate
        rate = Rate(
            department_id=PydanticObjectId(payload.department_id),
            article_id=PydanticObjectId(payload.article_id),
            operation_id=PydanticObjectId(payload.operation_id),
            amount=float(payload.amount),
            effective_from=effective_start_date,
            effective_to=payload.effective_to,
            status=payload.status or RateStatus.ACTIVE,
        )

        saved = await rate_repository.create_rate(rate)
        return self._to_response(saved)

    async def update_rate(
        self,
        rate_id: str,
        payload: RateUpdateRequest,
    ) -> RateResponse:
        """
        Updates an existing rate.
        If updating an ACTIVE rate's amount, delegates to revision workflow to maintain historical records.
        """
        rate = await self._get_rate_model(rate_id)

        # If revising an active rate amount, create a new rate version and supersede the current one
        if rate.status == RateStatus.ACTIVE and payload.amount is not None:
            new_payload = RateCreateRequest(
                department_id=str(rate.department_id),
                article_id=str(rate.article_id),
                operation_id=str(rate.operation_id),
                amount=payload.amount,
                effective_from=payload.effective_from or datetime.now(timezone.utc),
            )
            return await self.create_or_revise_rate(new_payload)

        # Direct in-place updates (for inactive rates or administrative field overrides)
        if payload.amount is not None:
            rate.amount = float(payload.amount)

        if payload.effective_from is not None:
            rate.effective_from = payload.effective_from

        if payload.effective_to is not None:
            rate.effective_to = payload.effective_to

        if payload.status is not None:
            rate.status = payload.status

        rate.updated_at = datetime.now(timezone.utc)
        updated_rate = await rate_repository.update_rate(rate)

        return self._to_response(updated_rate)

    async def get_rates(
        self,
        department_id: Optional[str] = None,
        article_id: Optional[str] = None,
        operation_id: Optional[str] = None,
        status_filter: Optional[RateStatus] = None,
        page: int = 1,
        limit: int = 20,
    ) -> RateListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        dept_obj_id = self._parse_object_id(department_id, "departmentId")
        art_obj_id = self._parse_object_id(article_id, "articleId")
        op_obj_id = self._parse_object_id(operation_id, "operationId")

        items = await rate_repository.get_rates(
            department_id=dept_obj_id,
            article_id=art_obj_id,
            operation_id=op_obj_id,
            status=status_filter,
            skip=skip,
            limit=limit,
        )
        total = await rate_repository.count_rates(
            department_id=dept_obj_id,
            article_id=art_obj_id,
            operation_id=op_obj_id,
            status=status_filter,
        )

        return RateListResponse(
            total=total,
            page=page,
            limit=limit,
            items=[self._to_response(item) for item in items],
        )

    async def get_rate_history(
        self,
        department_id: Optional[str] = None,
        article_id: Optional[str] = None,
        operation_id: Optional[str] = None,
        status_filter: Optional[RateStatus] = None,
        page: int = 1,
        limit: int = 20,
    ) -> RateListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        dept_obj_id = self._parse_object_id(department_id, "departmentId")
        art_obj_id = self._parse_object_id(article_id, "articleId")
        op_obj_id = self._parse_object_id(operation_id, "operationId")

        items = await rate_repository.get_rate_history(
            department_id=dept_obj_id,
            article_id=art_obj_id,
            operation_id=op_obj_id,
            status=status_filter,
            skip=skip,
            limit=limit,
        )
        total = await rate_repository.count_rate_history(
            department_id=dept_obj_id,
            article_id=art_obj_id,
            operation_id=op_obj_id,
            status=status_filter,
        )

        return RateListResponse(
            total=total,
            page=page,
            limit=limit,
            items=[self._to_response(item) for item in items],
        )

    async def get_effective_rate(
        self,
        department_id: str,
        article_id: str,
        operation_id: str,
        target_date: Optional[date] = None,
    ) -> RateResponse:
        dept_obj_id = self._parse_required_object_id(department_id, "departmentId")
        art_obj_id = self._parse_required_object_id(article_id, "articleId")
        op_obj_id = self._parse_required_object_id(operation_id, "operationId")

        lookup_date = target_date or date.today()

        rate = await rate_repository.get_effective_rate_on_date(
            department_id=dept_obj_id,
            article_id=art_obj_id,
            operation_id=op_obj_id,
            target_date=lookup_date,
        )

        if not rate:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No active rate found for the specified operation on date {lookup_date}.",
            )

        return self._to_response(rate)

    async def get_rate_by_id(self, rate_id: str) -> RateResponse:
        rate = await self._get_rate_model(rate_id)
        return self._to_response(rate)

    async def delete_rate(self, rate_id: str) -> dict:
        rate = await self._get_rate_model(rate_id)
        await rate_repository.delete_rate(rate)
        return {"message": "Rate record deleted successfully."}

    async def _get_rate_model(self, rate_id: str) -> Rate:
        obj_id = self._parse_required_object_id(rate_id, "rateId")
        rate = await rate_repository.get_rate_by_id(obj_id)
        if not rate:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Rate record not found.",
            )
        return rate

    def _parse_object_id(self, val: Optional[str], field_name: str) -> Optional[PydanticObjectId]:
        if not val:
            return None
        return self._parse_required_object_id(val, field_name)

    def _parse_required_object_id(self, val: str, field_name: str) -> PydanticObjectId:
        if not PydanticObjectId.is_valid(val):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid {field_name} format.",
            )
        return PydanticObjectId(val)

    def _to_response(self, rate: Rate) -> RateResponse:
        return RateResponse(
            _id=str(rate.id),
            departmentId=str(rate.department_id),
            articleId=str(rate.article_id),
            operationId=str(rate.operation_id),
            amount=rate.amount,
            effectiveFrom=rate.effective_from,
            effectiveTo=rate.effective_to,
            status=rate.status,
            createdAt=rate.created_at,
            updatedAt=rate.updated_at,
        )


rate_service = RateService()