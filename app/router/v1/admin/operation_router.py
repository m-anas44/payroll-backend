from typing import Optional
from fastapi import APIRouter, Depends, Query, status

from app.core.security import get_current_admin_user
from app.models.user import User
from app.schemas.v1.operation import (
    OperationCreateRequest,
    OperationUpdateRequest,
    OperationResponse,
    OperationListResponse,
)
from app.services.v1.operation_service import operation_service

router = APIRouter(prefix="/operations")


@router.post(
    "",
    response_model=OperationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new operation",
)
async def create_operation(
    payload: OperationCreateRequest,
    current_user: User = Depends(get_current_admin_user),
):
    return await operation_service.create_operation(payload)


@router.get(
    "",
    response_model=OperationListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of operations with search",
)
async def get_operations(
    search: Optional[str] = Query(None, description="Search term for operation name or code"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_admin_user),
):
    print(await operation_service.get_operations(
        search=search,
        page=page,
        limit=limit,
    ))
    return await operation_service.get_operations(
        search=search,
        page=page,
        limit=limit,
    )


@router.get(
    "/{operation_id}",
    response_model=OperationResponse,
    status_code=status.HTTP_200_OK,
    summary="Get operation details by ID",
)
async def get_operation_by_id(
    operation_id: str,
    current_user: User = Depends(get_current_admin_user),
):
    return await operation_service.get_operation_by_id(operation_id)


@router.put(
    "/{operation_id}",
    response_model=OperationResponse,
    status_code=status.HTTP_200_OK,
    summary="Update operation details",
)
async def update_operation(
    operation_id: str,
    payload: OperationUpdateRequest,
    current_user: User = Depends(get_current_admin_user),
):
    return await operation_service.update_operation(operation_id, payload)


@router.delete(
    "/{operation_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete an operation by ID",
)
async def delete_operation(
    operation_id: str,
    current_user: User = Depends(get_current_admin_user),
):
    return await operation_service.delete_operation(operation_id)