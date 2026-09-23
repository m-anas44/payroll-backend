from fastapi import APIRouter, Query, Request, status

from app.api.response import create_response
from app.core.security import CurrentOperatorUser
from app.schemas.response import BaseResponse
from app.schemas.v1.operation import (
    OperationListResponse,
    OperationResponse,
)
from app.services.v1.admin.operation_service import operation_service

router = APIRouter(prefix="/operations")


@router.get(
    "",
    response_model=BaseResponse[OperationListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get operations filtered by article or department (supports multiple parameter aliases)",
)
async def get_operations(
    request: Request,
    current_user: CurrentOperatorUser,
    article_public_id: str | None = Query(None, alias="articlePublicId"),
    article_id: str | None = Query(None, alias="articleId"),
    department_public_id: str | None = Query(None, alias="departmentPublicId"),
    department_id: str | None = Query(None, alias="departmentId"),
    search: str | None = Query(None, description="Search term for operation name or code"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(100, ge=1, le=200, description="Items per page"),
) -> BaseResponse[OperationListResponse]:
    # Resolves whether the frontend passed articleId or articlePublicId
    resolved_article = article_public_id or article_id
    resolved_department = department_public_id or department_id

    result = await operation_service.get_operations(
        article_identifier=resolved_article,
        department_identifier=resolved_department,
        search=search,
        page=page,
        limit=limit,
    )
    return create_response(data=result, message="Operations retrieved successfully", request=request)


@router.get(
    "/{operation_id}",
    response_model=BaseResponse[OperationResponse],
    status_code=status.HTTP_200_OK,
    summary="Get operation details by public ID",
)
async def get_operation_by_id(
    request: Request,
    operation_id: str,
    current_user: CurrentOperatorUser,
) -> BaseResponse[OperationResponse]:
    result = await operation_service.get_operation_by_id(operation_id)
    return create_response(data=result, message="Operation retrieved successfully", request=request)