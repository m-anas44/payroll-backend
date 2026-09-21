from datetime import date, datetime, time, timezone

from app.models.user import User
from app.repository.v1.department_repository import department_repository
from app.schemas.index import ProductionStatus
from app.schemas.v1.production import (
    ProductionBatchCreateRequest,
    ProductionBatchResponse,
    ProductionCreateRequest,
    ProductionListResponse,
    ProductionResponse,
    ProductionUpdateRequest,
)
from app.services.v1.admin.production_service import production_service
from fastapi import HTTPException, status


class OperatorProductionService:

    async def _validate_operator_department_access(
        self, department_identifier: str, current_user: User
    ) -> None:
        """Ensures operator can only interact with departments assigned to their user profile."""
        dept = await department_repository.get_department_by_identifier(department_identifier)
        if not dept:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Department '{department_identifier}' not found.",
            )
        user_dept_ids = {str(d) for d in (current_user.department_ids or [])}
        if str(dept.id) not in user_dept_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"You are not authorized to submit or view production for department '{dept.name}'.",
            )

    async def create_batch_entries(
        self,
        payload: ProductionBatchCreateRequest,
        current_user: User,
    ) -> tuple[ProductionBatchResponse, str]:
        for item in payload.items:
            await self._validate_operator_department_access(item.department_public_id, current_user)
        return await production_service.create_batch_entries(payload, current_user)

    async def create_entry(
        self,
        payload: ProductionCreateRequest,
        current_user: User,
    ) -> ProductionResponse:
        await self._validate_operator_department_access(payload.department_public_id, current_user)
        return await production_service.create_entry(payload, current_user)

    async def get_operator_entries(
        self,
        current_user: User,
        production_date: date | None = None,
        department_id: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> ProductionListResponse:
        dept_pub_id = None
        if department_id:
            await self._validate_operator_department_access(department_id, current_user)
            dept = await department_repository.get_department_by_identifier(department_id)
            dept_pub_id = dept.department_public_id if dept else department_id

        start_dt = None
        end_dt = None
        if production_date:
            start_dt = datetime.combine(production_date, time.min, tzinfo=timezone.utc)
            end_dt = datetime.combine(production_date, time.max, tzinfo=timezone.utc)

        return await production_service.get_entries(
            start_date=start_dt,
            end_date=end_dt,
            department_public_id=dept_pub_id,
            entered_by=str(current_user.id),
            page=page,
            limit=limit,
        )

    async def get_operator_entry_by_id(self, entry_id: str, current_user: User) -> ProductionResponse:
        entry = await production_service._get_entry_model(entry_id)
        if entry.entered_by != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only view entries submitted by your account.",
            )
        return await production_service._to_enriched_response(entry)

    async def update_operator_entry(
        self,
        entry_id: str,
        payload: ProductionUpdateRequest,
        current_user: User,
    ) -> ProductionResponse:
        entry = await production_service._get_entry_model(entry_id)

        if entry.entered_by != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are only authorized to edit entries submitted by yourself.",
            )
        if entry.status != ProductionStatus.SUBMITTED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot edit entry in '{entry.status.value}' state. Only submitted entries can be modified.",
            )

        # Operators cannot manipulate approval/review status
        payload.status = None

        return await production_service.update_entry(entry_id, payload)

    async def delete_operator_entry(self, entry_id: str, current_user: User) -> dict[str, str]:
        entry = await production_service._get_entry_model(entry_id)

        if entry.entered_by != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only delete entries submitted by yourself.",
            )
        if entry.status != ProductionStatus.SUBMITTED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete entry in '{entry.status.value}' state. Only submitted entries can be removed.",
            )

        return await production_service.delete_entry(entry_id)


operator_production_service = OperatorProductionService()