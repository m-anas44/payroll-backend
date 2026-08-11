from typing import Optional
from fastapi import APIRouter, Depends, Query, status

from app.core.security import get_current_admin_user
from app.models.user import User
from app.schemas.v1.department import (
    DepartmentCreateRequest,
    DepartmentUpdateRequest,
    DepartmentResponse,
    DepartmentListResponse,
)
from app.schemas.index import Status
from app.services.v1.department_service import department_service

router = APIRouter(prefix="/admin/departments", tags=["Admin - Departments"])


@router.post(
    "",
    response_model=DepartmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new department",
)
async def create_department(
    payload: DepartmentCreateRequest,
    current_user: User = Depends(get_current_admin_user),
):
    return await department_service.create_department(payload)


@router.get(
    "",
    response_model=DepartmentListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get departments list with optional filters and pagination",
)
async def get_departments(
    status_filter: Optional[Status] = Query(None, alias="status", description="Filter by ACTIVE or INACTIVE status"),
    search: Optional[str] = Query(None, description="Search term for name or code"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_admin_user),
):
    return await department_service.get_departments(
        status_filter=status_filter,
        search=search,
        page=page,
        limit=limit,
    )


@router.get(
    "/{department_id}",
    response_model=DepartmentResponse,
    status_code=status.HTTP_200_OK,
    summary="Get department details by ID",
)
async def get_department_by_id(
    department_id: str,
    current_user: User = Depends(get_current_admin_user),
):
    return await department_service.get_department_by_id(department_id)


@router.put(
    "/{department_id}",
    response_model=DepartmentResponse,
    status_code=status.HTTP_200_OK,
    summary="Update department details",
)
async def update_department(
    department_id: str,
    payload: DepartmentUpdateRequest,
    current_user: User = Depends(get_current_admin_user),
):
    return await department_service.update_department(department_id, payload)


@router.delete(
    "/{department_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a department by ID",
)
async def delete_department(
    department_id: str,
    current_user: User = Depends(get_current_admin_user),
):
    return await department_service.delete_department(department_id)