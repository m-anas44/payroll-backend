from app.api.response import create_response
from app.core.security import CurrentAdminUser
from app.schemas.index import Status
from app.schemas.response import BaseResponse
from app.schemas.v1.department import (
    DepartmentCreateRequest,
    DepartmentListResponse,
    DepartmentResponse,
    DepartmentUpdateRequest,
)
from app.services.v1.admin.department_service import department_service
from fastapi import APIRouter, Query, Request, status

router = APIRouter(prefix="/departments")


@router.post(
    "",
    response_model=BaseResponse[DepartmentResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new department",
)
async def create_department(
    request: Request,
    payload: DepartmentCreateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[DepartmentResponse]:
    result = await department_service.create_department(payload)
    return create_response(data=result, message="Department created successfully", request=request)


@router.get(
    "",
    response_model=BaseResponse[DepartmentListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get departments list with optional filters and pagination",
)
async def get_departments(
    request: Request,
    current_user: CurrentAdminUser,
    status_filter: Status | None = Query(None, alias="status", description="Filter by ACTIVE or INACTIVE status"),
    search: str | None = Query(None, description="Search term for name or code"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
) -> BaseResponse[DepartmentListResponse]:
    result = await department_service.get_departments(
        status_filter=status_filter,
        search=search,
        page=page,
        limit=limit,
    )
    return create_response(data=result, message="Departments retrieved successfully", request=request)


@router.get(
    "/{department_id}",
    response_model=BaseResponse[DepartmentResponse],
    status_code=status.HTTP_200_OK,
    summary="Get department details by ID",
)
async def get_department_by_id(
    request: Request,
    department_id: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[DepartmentResponse]:
    result = await department_service.get_department_by_id(department_id)
    return create_response(data=result, message="Department retrieved successfully", request=request)


@router.put(
    "/{department_id}",
    response_model=BaseResponse[DepartmentResponse],
    status_code=status.HTTP_200_OK,
    summary="Update department details",
)
async def update_department(
    request: Request,
    department_id: str,
    payload: DepartmentUpdateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[DepartmentResponse]:
    result = await department_service.update_department(department_id, payload)
    return create_response(data=result, message="Department updated successfully", request=request)


@router.delete(
    "/{department_id}",
    response_model=BaseResponse[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="Delete a department by ID",
)
async def delete_department(
    request: Request,
    department_id: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[dict[str, str]]:
    result = await department_service.delete_department(department_id)
    return create_response(data=result, message="Department deleted successfully", request=request)