from datetime import datetime, timezone
from typing import Optional
from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.models.department import Department
from app.repository.v1.department_repository import department_repository
from app.schemas.v1.department import (
    DepartmentCreateRequest,
    DepartmentUpdateRequest,
    DepartmentResponse,
    DepartmentListResponse,
)
from app.schemas.index import Status


class DepartmentService:

    async def create_department(self, payload: DepartmentCreateRequest) -> DepartmentResponse:
        # Check duplicate name
        existing_name = await department_repository.get_department_by_name(payload.name)
        if existing_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Department with name '{payload.name}' already exists.",
            )

        # Check duplicate code if code is provided
        if payload.code:
            existing_code = await department_repository.get_department_by_code(payload.code)
            if existing_code:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Department with code '{payload.code}' already exists.",
                )

        department = Department(
            name=payload.name,
            code=payload.code,
            description=payload.description,
            status=payload.status or Status.ACTIVE,
        )

        saved = await department_repository.create_department(department)
        return self._to_response(saved)

    async def get_departments(
        self,
        status_filter: Optional[Status] = None,
        search: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
    ) -> DepartmentListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        items = await department_repository.get_departments(
            status=status_filter,
            search=search,
            skip=skip,
            limit=limit,
        )
        total = await department_repository.count_departments(
            status=status_filter,
            search=search,
        )

        return DepartmentListResponse(
            total=total,
            page=page,
            limit=limit,
            items=[self._to_response(item) for item in items],
        )

    async def get_department_by_id(self, department_id: str) -> DepartmentResponse:
        dept = await self._get_department_model(department_id)
        return self._to_response(dept)

    async def update_department(
        self,
        department_id: str,
        payload: DepartmentUpdateRequest,
    ) -> DepartmentResponse:
        dept = await self._get_department_model(department_id)

        # Validate duplicate name
        if payload.name and payload.name != dept.name:
            existing_name = await department_repository.get_department_by_name(payload.name)
            if existing_name:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Department with name '{payload.name}' already exists.",
                )
            dept.name = payload.name

        # Validate duplicate code
        if payload.code is not None and payload.code != dept.code:
            if payload.code.strip():
                existing_code = await department_repository.get_department_by_code(payload.code)
                if existing_code and str(existing_code.id) != str(dept.id):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Department with code '{payload.code}' already exists.",
                    )
                dept.code = payload.code
            else:
                dept.code = None

        if payload.description is not None:
            dept.description = payload.description

        if payload.status is not None:
            dept.status = payload.status

        dept.updated_at = datetime.now(timezone.utc)
        updated_dept = await department_repository.update_department(dept)

        return self._to_response(updated_dept)

    async def delete_department(self, department_id: str) -> dict:
        dept = await self._get_department_model(department_id)
        await department_repository.delete_department(dept)
        return {"message": f"Department '{dept.name}' deleted successfully."}

    async def _get_department_model(self, department_id: str) -> Department:
        if not PydanticObjectId.is_valid(department_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid department ID format.",
            )

        dept = await department_repository.get_department_by_id(PydanticObjectId(department_id))
        if not dept:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Department not found.",
            )
        return dept

    def _to_response(self, dept: Department) -> DepartmentResponse:
        return DepartmentResponse(
            _id=str(dept.id),
            name=dept.name,
            code=dept.code,
            description=dept.description,
            status=dept.status,
            createdAt=dept.created_at,
            updatedAt=dept.updated_at,
        )


department_service = DepartmentService()