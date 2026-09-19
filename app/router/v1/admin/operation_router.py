from fastapi import APIRouter, Query, Request, status

from app.api.response import create_response
from app.core.security import CurrentAdminUser
from app.schemas.response import BaseResponse
from app.schemas.v1.operation import (
    OperationCreateRequest,
    OperationListResponse,
    OperationResponse,
    OperationUpdateRequest,
)
from app.services.v1.admin.operation_service import operation_service

router = APIRouter(prefix="/operations")


@router.post(
    "",
    response_model=BaseResponse[OperationResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a master operation for an article",
)
async def create_operation(
    request: Request,
    payload: OperationCreateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[OperationResponse]:
    result = await operation_service.create_operation(payload)
    return create_response(data=result, message="Operation created successfully", request=request)


@router.get(
    "",
    response_model=BaseResponse[OperationListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of operations filtered by article, department, or keyword",
)
async def get_operations(
    request: Request,
    current_user: CurrentAdminUser,
    article_id: str | None = Query(None, alias="articleId", description="Filter by Article ID or Public ID"),
    department_id: str | None = Query(None, alias="departmentId", description="Filter by Department ID"),
    search: str | None = Query(None, description="Search term for operation name, public ID, or code"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
) -> BaseResponse[OperationListResponse]:
    result = await operation_service.get_operations(
        article_identifier=article_id,
        department_identifier=department_id,
        search=search,
        page=page,
        limit=limit,
    )
    return create_response(data=result, message="Operations retrieved successfully", request=request)


@router.get(
    "/{operation_id}",
    response_model=BaseResponse[OperationResponse],
    status_code=status.HTTP_200_OK,
    summary="Get operation details by public ID or Object ID",
)
async def get_operation_by_id(
    request: Request,
    operation_id: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[OperationResponse]:
    result = await operation_service.get_operation_by_id(operation_id)
    return create_response(data=result, message="Operation retrieved successfully", request=request)


@router.put(
    "/{operation_id}",
    response_model=BaseResponse[OperationResponse],
    status_code=status.HTTP_200_OK,
    summary="Update operation details",
)
async def update_operation(
    request: Request,
    operation_id: str,
    payload: OperationUpdateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[OperationResponse]:
    result = await operation_service.update_operation(operation_id, payload)
    return create_response(data=result, message="Operation updated successfully", request=request)


@router.delete(
    "/{operation_id}",
    response_model=BaseResponse[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="Delete an operation",
)
async def delete_operation(
    request: Request,
    operation_id: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[dict[str, str]]:
    result = await operation_service.delete_operation(operation_id)
    return create_response(data=result, message="Operation deleted successfully", request=request)