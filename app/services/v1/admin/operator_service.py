import asyncio
import secrets
import string
from datetime import datetime, timezone

from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.core.security import hash_password
from app.core.utils import generate_secure_password
from app.models.user import User
from app.repository.v1.department_repository import department_repository
from app.repository.v1.user_repository import user_repository
from app.schemas.index import Status, UserRole
from app.schemas.v1.operator import (
    OperatorCreateRequest,
    OperatorCreateResponse,
    OperatorListResponse,
    OperatorPasswordRotateResponse,
    OperatorResponse,
    OperatorUpdateRequest,
)


class OperatorService:

    async def _resolve_department_public_ids(
        self, department_public_ids: list[str]
    ) -> list[PydanticObjectId]:
        """Maps incoming public department identifiers to MongoDB ObjectIds."""
        if not department_public_ids:
            return []

        tasks = [
            department_repository.get_department_by_identifier(pub_id)
            for pub_id in department_public_ids
        ]
        resolved_departments = await asyncio.gather(*tasks)

        validated_dept_ids: list[PydanticObjectId] = []
        for pub_id, dept in zip(department_public_ids, resolved_departments, strict=False):
            if not dept or dept.id is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Department with identifier '{pub_id}' does not exist.",
                )
            validated_dept_ids.append(dept.id)

        return validated_dept_ids

    async def create_operator(
        self, payload: OperatorCreateRequest
    ) -> OperatorCreateResponse:
        existing = await user_repository.get_user_by_email(payload.email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"User with email '{payload.email}' already exists.",
            )

        # Internal allocation uses MongoDB ObjectIds
        validated_dept_ids = await self._resolve_department_public_ids(
            payload.department_public_ids
        )

        # Generate strong 12-character password
        plain_password = generate_secure_password(length=12)
        hashed_pw = hash_password(plain_password)

        user = User(
            name=payload.name.strip(),
            email=payload.email.lower().strip(),
            password_hash=hashed_pw,
            role=UserRole.OPERATOR,
            status=payload.status or Status.ACTIVE,
            department_ids=validated_dept_ids,
        )

        saved = await user_repository.create_user(user)
        base_response = await self._to_response(saved)

        return OperatorCreateResponse(
            **base_response.model_dump(by_alias=True),
            generatedPassword=plain_password,
        )

    async def rotate_operator_password(
        self, operator_identifier: str
    ) -> OperatorPasswordRotateResponse:
        """
        Generates a new strong password, revokes active refresh sessions,
        and returns the credentials for handover.
        """
        user = await self._get_operator_model(operator_identifier)

        new_password = generate_secure_password(length=12)
        user.password_hash = hash_password(new_password)
        # Invalidate active refresh tokens to force re-login on next cycle
        user.current_refresh_jti = None
        user.updated_at = datetime.now(timezone.utc)

        await user_repository.update_user(user)

        return OperatorPasswordRotateResponse(
            userPublicId=user.user_public_id,
            name=user.name,
            email=user.email,
            generatedPassword=new_password,
            message="Operator password rotated successfully. Active refresh sessions invalidated.",
        )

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

    async def get_operator_by_id(self, operator_identifier: str) -> OperatorResponse:
        user = await self._get_operator_model(operator_identifier)
        return await self._to_response(user)

    async def update_operator(
        self,
        operator_identifier: str,
        payload: OperatorUpdateRequest,
    ) -> OperatorResponse:
        user = await self._get_operator_model(operator_identifier)

        if payload.name is not None:
            user.name = payload.name.strip()

        if payload.email is not None and payload.email.lower() != user.email:
            existing = await user_repository.get_user_by_email(payload.email)
            if existing and existing.id != user.id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Email '{payload.email}' is already in use.",
                )
            user.email = payload.email.lower().strip()

        if payload.department_public_ids is not None:
            user.department_ids = await self._resolve_department_public_ids(
                payload.department_public_ids
            )

        if payload.status is not None:
            user.status = payload.status

        user.updated_at = datetime.now(timezone.utc)
        updated = await user_repository.update_user(user)
        return await self._to_response(updated)

    async def delete_operator(self, operator_identifier: str) -> dict[str, str]:
        user = await self._get_operator_model(operator_identifier)
        await user_repository.delete_user(user)
        return {"message": f"Operator '{user.name}' deleted successfully."}

    async def _get_operator_model(self, identifier: str) -> User:
        user = await user_repository.get_user_by_identifier(identifier)
        if not user or user.role != UserRole.OPERATOR:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Operator account not found.",
            )
        return user

    async def _to_response(self, user: User) -> OperatorResponse:
        dept_ids = user.department_ids or []
        dept_public_ids: list[str] = []
        dept_names: list[str] = []

        if dept_ids:
            departments = await department_repository.get_departments_by_ids(dept_ids)
            for d in departments:
                if d:
                    dept_public_ids.append(d.department_public_id)
                    dept_names.append(d.name)

        return OperatorResponse(
            userPublicId=user.user_public_id,
            name=user.name,
            email=user.email,
            role=user.role,
            status=user.status,
            departmentPublicIds=dept_public_ids,
            departmentNames=dept_names,
            createdAt=user.created_at,
            updatedAt=user.updated_at,
        )


operator_service = OperatorService()