import asyncio
from datetime import datetime, timezone

from beanie import PydanticObjectId
from fastapi import HTTPException, status
from loguru import logger

from app.core.security import hash_password
from app.models.user import User
from app.repository.v1.department_repository import department_repository
from app.repository.v1.user_repository import user_repository
from app.schemas.index import Status, UserRole
from app.schemas.v1.operator import (
    OperatorCreateRequest,
    OperatorListResponse,
    OperatorResponse,
    OperatorUpdateRequest,
)


class OperatorService:

    async def create_operator(self, payload: OperatorCreateRequest) -> OperatorResponse:
        existing = await user_repository.get_user_by_email(payload.email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"User with email '{payload.email}' already exists.",
            )

        validated_dept_ids: list[PydanticObjectId] = []
        if payload.department_ids:
            for dept_id in payload.department_ids:
                dept = await department_repository.get_department_by_id(dept_id)
                if not dept:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Department with ID '{dept_id}' does not exist.",
                    )
                validated_dept_ids.append(dept_id)

        hashed_pw = hash_password(payload.password)
        user = User(
            name=payload.name,
            email=payload.email.lower(),
            password_hash=hashed_pw,
            role=UserRole.OPERATOR,
            status=payload.status or Status.ACTIVE,
            department_ids=validated_dept_ids,
        )

        saved = await user_repository.create_user(user)
        return await self._to_response(saved)

    async def get_operators(
        self,
        page: int = 1,
        limit: int = 20,
    ) -> OperatorListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        items = await user_repository.get_operators(skip=skip, limit=limit)
        total = await user_repository.count_operators()

        response_items = [await self._to_response(item) for item in items]

        return OperatorListResponse(
            total=total,
            page=page,
            limit=limit,
            items=response_items,
        )

    async def get_operator_by_id(self, operator_id: str) -> OperatorResponse:
        user = await self._get_operator_model(operator_id)
        return await self._to_response(user)

    async def update_operator(
        self,
        operator_id: str,
        payload: OperatorUpdateRequest,
    ) -> OperatorResponse:
        user = await self._get_operator_model(operator_id)

        if payload.name is not None:
            user.name = payload.name

        if payload.email is not None and payload.email.lower() != user.email:
            existing = await user_repository.get_user_by_email(payload.email)
            if existing and existing.id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Email '{payload.email}' is already in use.",
                )
            user.email = payload.email.lower()

        if payload.password is not None:
            user.password_hash = hash_password(payload.password)

        if payload.department_ids is not None:
            validated_dept_ids: list[PydanticObjectId] = []
            for dept_id in payload.department_ids:
                dept = await department_repository.get_department_by_id(dept_id)
                if not dept:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Department with ID '{dept_id}' does not exist.",
                    )
                validated_dept_ids.append(dept_id)
            user.department_ids = validated_dept_ids

        if payload.status is not None:
            user.status = payload.status

        user.updated_at = datetime.now(timezone.utc)
        updated = await user_repository.update_user(user)
        return await self._to_response(updated)

    async def delete_operator(self, operator_id: str) -> dict[str, str]:
        user = await self._get_operator_model(operator_id)
        await user_repository.delete_user(user)
        return {"message": f"Operator '{user.name}' deleted successfully."}

    async def _get_operator_model(self, operator_id: str) -> User:
        if not PydanticObjectId.is_valid(operator_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid operator ID format.",
            )

        user = await user_repository.get_user_by_id(PydanticObjectId(operator_id))
        if not user or user.role != UserRole.OPERATOR:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Operator account not found.",
            )
        return user

    async def _to_response(self, user: User) -> OperatorResponse:
        dept_ids = user.department_ids or []
        dept_names: list[str] = []

        if dept_ids:
            departments = await department_repository.get_departments_by_ids(dept_ids)
            dept_names = [d.name for d in departments if d]

        return OperatorResponse(
            _id=str(user.id),
            name=user.name,
            email=user.email,
            role=user.role,
            status=user.status,
            departmentIds=[str(d_id) for d_id in dept_ids],
            departmentNames=dept_names,
            createdAt=user.created_at,
            updatedAt=user.updated_at,
        )


operator_service = OperatorService()
