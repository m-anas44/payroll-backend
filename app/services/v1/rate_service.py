from datetime import datetime, timezone, date
from typing import Optional
from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.models.rate import Rate
from app.repository.v1.rate_repository import rate_repository
from app.repository.v1.operation_repository import operation_repository
from app.repository.v1.article_repository import article_repository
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
        Automatically defaults effective_from to current time if not provided and supersedes prior active rates.
        """
        operation = await operation_repository.get_operation_by_id(payload.operation_id)
        
        if not operation:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Operation with ID '{payload.operation_id}' does not exist.",
            )

        # if str(operation.department_id) != str(payload.department_id):
        #     raise HTTPException(
        #         status_code=status.HTTP_400_BAD_REQUEST,
        #         detail="Operation does not belong to the specified department.",
        #     )

        # if str(operation.article_id) != str(payload.article_id):
        #     raise HTTPException(
        #         status_code=status.HTTP_400_BAD_REQUEST,
        #         detail="Operation does not belong to the specified article.",
        #     )

        effective_start_date = payload.effective_from or datetime.now(timezone.utc)

        previous_active_rate = await rate_repository.get_active_rate_for_operation(
            # department_id=payload.department_id,
            # article_id=payload.article_id,
            operation_id=payload.operation_id,
        )

        if previous_active_rate:
            close_date = effective_start_date
            
            if close_date < previous_active_rate.effective_from:
                close_date = previous_active_rate.effective_from

            previous_active_rate.effective_to = close_date
            previous_active_rate.status = RateStatus.SUPERSEDED
            previous_active_rate.updated_at = datetime.now(timezone.utc)
            
            await rate_repository.update_rate(previous_active_rate)

        rate = Rate(
            # department_id=PydanticObjectId(payload.department_id),
            # article_id=PydanticObjectId(payload.article_id),
            operation_id=PydanticObjectId(payload.operation_id),
            amount=float(payload.amount),
            effective_from=effective_start_date,
            effective_to=payload.effective_to or None,
            status=payload.status or RateStatus.ACTIVE,
        )

        saved = await rate_repository.create_rate(rate)
        return await self._to_response(saved)

    async def update_rate(
        self,
        rate_id: str,
        payload: RateUpdateRequest,
    ) -> RateResponse:
        rate = await self._get_rate_model(rate_id)
        if rate.status != RateStatus.ACTIVE or rate.effective_to is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only active rates without an expiration date can be revised.",
            )

        now = datetime.now(timezone.utc)
        effective_start = payload.effective_from or now
        close_date = effective_start
        
        rate.effective_to = close_date
        rate.status = RateStatus.SUPERSEDED
        await rate_repository.update_rate(rate)

        new_rate = Rate(
            # department_id=PydanticObjectId(rate.department_id),
            # article_id=PydanticObjectId(rate.article_id),
            operation_id=PydanticObjectId(rate.operation_id),
            amount=float(payload.amount),
            effective_from=close_date,
            effective_to=None,
            status=RateStatus.ACTIVE
        )
        saved = await rate_repository.create_rate(new_rate)
        return await self._to_response(saved)

    async def get_rates(
        self,
        # department_id: Optional[str] = None,
        # article_id: Optional[str] = None,
        operation_id: Optional[str] = None,
        status_filter: Optional[RateStatus] = None,
        page: int = 1,
        limit: int = 20,
    ) -> RateListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        # dept_obj_id = self._parse_object_id(department_id, "departmentId")
        # art_obj_id = self._parse_object_id(article_id, "articleId")
        op_obj_id = self._parse_object_id(operation_id, "operationId")

        effective_status = status_filter or RateStatus.ACTIVE

        items = await rate_repository.get_rates(
            # department_id=dept_obj_id,
            # article_id=art_obj_id,
            operation_id=op_obj_id,
            status=effective_status,
            skip=skip,
            limit=limit,
        )
        total = await rate_repository.count_rates(
            # department_id=dept_obj_id,
            # article_id=art_obj_id,
            operation_id=op_obj_id,
            status=effective_status,
        )

        # article_map = await self._batch_load_article_numbers(items)

        # response_items = [
        #     await self._to_response(item, article_number=article_map.get(str(item.article_id)))
        #     for item in items
        # ]

        response_items = [
            await self._to_response(item)
            for item in items
        ]

        return RateListResponse(
            total=total,
            page=page,
            limit=limit,
            items=response_items,
        )

    async def get_rate_history(
        self,
        # department_id: Optional[str] = None,
        # article_id: Optional[str] = None,
        operation_id: Optional[str] = None,
        status_filter: Optional[RateStatus] = RateStatus.SUPERSEDED,
        page: int = 1,
        limit: int = 10,
    ) -> RateListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        # dept_obj_id = self._parse_object_id(department_id, "departmentId")
        # art_obj_id = self._parse_object_id(article_id, "articleId")
        op_obj_id = self._parse_object_id(operation_id, "operationId")

        items = await rate_repository.get_rate_history(
            # department_id=dept_obj_id,
            # article_id=art_obj_id,
            operation_id=op_obj_id,
            status=status_filter,
            skip=skip,
            limit=limit,
        )
        total = await rate_repository.count_rate_history(
            # department_id=dept_obj_id,
            # article_id=art_obj_id,
            operation_id=op_obj_id,
            status=status_filter,
        )

        # article_map = await self._batch_load_article_numbers(items)

        # response_items = [
        #     await self._to_response(item, article_number=article_map.get(str(item.article_id)))
        #     for item in items
        # ]

        response_items = [
            await self._to_response(item)
            for item in items
        ]

        return RateListResponse(
            total=total,
            page=page,
            limit=limit,
            items=response_items,
        )

    async def get_effective_rate(
        self,
        # department_id: str,
        # article_id: str,
        operation_id: str,
        target_date: Optional[date] = None,
    ) -> RateResponse:
        # dept_obj_id = self._parse_required_object_id(department_id, "departmentId")
        # art_obj_id = self._parse_required_object_id(article_id, "articleId")
        op_obj_id = self._parse_required_object_id(operation_id, "operationId")

        if target_date:
            lookup_datetime = datetime.combine(target_date, datetime.max.time(), tzinfo=timezone.utc)
        else:
            lookup_datetime = datetime.now(timezone.utc)

        rate = await rate_repository.get_effective_rate_on_date(
            # department_id=dept_obj_id,
            # article_id=art_obj_id,
            operation_id=op_obj_id,
            target_date=lookup_datetime,
        )

        if not rate:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active rate found for the specified operation.",
            )

        return await self._to_response(rate)

    async def get_rate_by_id(self, rate_id: str) -> RateResponse:
        rate = await self._get_rate_model(rate_id)
        return await self._to_response(rate)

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

    # async def _batch_load_article_numbers(self, rates: list[Rate]) -> dict[str, Optional[str]]:
    #     article_ids = list({rate.article_id for rate in rates if rate.article_id})
    #     if not article_ids:
    #         return {}
        
    #     articles = await article_repository.get_articles_by_ids(article_ids)
    #     return {
    #         str(art.id): getattr(art, "article_number", getattr(art, "number", None))
    #         for art in articles
    #     }

    async def _to_response(self, rate: Rate, article_number: Optional[str] = None) -> RateResponse:
        # FIX: Check if article_number 'is None' instead of implicitly checking if it's truthy.
        # if article_number is None and rate.article_id:
        #     article = await article_repository.get_article_by_id(rate.article_id)
        #     if article:
        #         article_number = getattr(article, "article_number", getattr(article, "number", None))

        return RateResponse(
            _id=str(rate.id),
            # departmentId=str(rate.department_id),
            # articleId=str(rate.article_id),
            # articleNumber=article_number,
            operationId=str(rate.operation_id),
            amount=rate.amount,
            effectiveFrom=rate.effective_from,
            effectiveTo=rate.effective_to,
            status=rate.status,
            createdAt=rate.created_at,
            updatedAt=rate.updated_at,
        )

rate_service = RateService()