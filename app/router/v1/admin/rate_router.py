from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status

from app.api.response import create_response
from app.core.security import get_current_admin_user
from app.models.user import User
from app.schemas.index import RateStatus
from app.schemas.response import BaseResponse
from app.schemas.v1.rate import (
    RateCreateRequest,
    RateListResponse,
    RateResponse,
    RateUpdateRequest,
)
from app.services.v1.rate_service import rate_service

router = APIRouter(prefix="/rates")
CurrentAdminUser = Annotated[User, Depends(get_current_admin_user)]


@router.post(
    "",
    response_model=BaseResponse[RateResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create or revise rate for an operation",
)
async def create_or_revise_rate(
    request: Request,
    payload: RateCreateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[RateResponse]:
    result = await rate_service.create_or_revise_rate(payload)
    return create_response(data=result, message="Rate created or revised successfully", request=request)


@router.get(
    "",
    response_model=BaseResponse[RateListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of rates",
)
async def get_rates(
    request: Request,
    current_user: CurrentAdminUser,
    department_id: str | None = Query(None, alias="departmentId", description="Filter by department ID"),
    article_id: str | None = Query(None, alias="articleId", description="Filter by article ID"),
    operation_id: str | None = Query(None, alias="operationId", description="Filter by operation ID"),
    status_filter: RateStatus | None = Query(None, alias="status", description="Filter by rate status"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
) -> BaseResponse[RateListResponse]:
    result = await rate_service.get_rates(
        operation_id=operation_id,
        status_filter=status_filter,
        page=page,
        limit=limit,
    )
    return create_response(data=result, message="Rates retrieved successfully", request=request)


@router.get(
    "/history",
    response_model=BaseResponse[RateListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get rate revision history logs",
)
async def get_rate_history(
    request: Request,
    current_user: CurrentAdminUser,
    department_id: str | None = Query(None, alias="departmentId", description="Filter history by department ID"),
    article_id: str | None = Query(None, alias="articleId", description="Filter history by article ID"),
    operation_id: str | None = Query(None, alias="operationId", description="Filter history by operation ID"),
    status_filter: RateStatus | None = Query(RateStatus.SUPERSEDED, alias="status", description="Filter history by rate status"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
) -> BaseResponse[RateListResponse]:
    result = await rate_service.get_rate_history(
        operation_id=operation_id,
        status_filter=status_filter,
        page=page,
        limit=limit,
    )
    return create_response(data=result, message="Rate history retrieved successfully", request=request)


@router.get(
    "/effective",
    response_model=BaseResponse[RateResponse],
    status_code=status.HTTP_200_OK,
    summary="Lookup effective rate for an operation on a target date",
)
async def get_effective_rate(
    request: Request,
    current_user: CurrentAdminUser,
    department_id: str = Query(..., alias="departmentId", description="Department ID"),
    article_id: str = Query(..., alias="articleId", description="Article ID"),
    operation_id: str = Query(..., alias="operationId", description="Operation ID"),
    target_date: date | None = Query(None, alias="date", description="Target date (defaults to today)"),
) -> BaseResponse[RateResponse]:
    result = await rate_service.get_effective_rate(
        operation_id=operation_id,
        target_date=target_date,
    )
    return create_response(data=result, message="Effective rate retrieved successfully", request=request)


@router.get(
    "/{rate_id}",
    response_model=BaseResponse[RateResponse],
    status_code=status.HTTP_200_OK,
    summary="Get rate details by ID",
)
async def get_rate_by_id(
    request: Request,
    rate_id: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[RateResponse]:
    result = await rate_service.get_rate_by_id(rate_id)
    return create_response(data=result, message="Rate retrieved successfully", request=request)


@router.put(
    "/{rate_id}",
    response_model=BaseResponse[RateResponse],
    status_code=status.HTTP_200_OK,
    summary="Update rate details",
)
async def update_rate(
    request: Request,
    rate_id: str,
    payload: RateUpdateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[RateResponse]:
    result = await rate_service.update_rate(rate_id, payload)
    return create_response(data=result, message="Rate updated successfully", request=request)


@router.delete(
    "/{rate_id}",
    response_model=BaseResponse[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="Delete a rate entry",
)
async def delete_rate(
    request: Request,
    rate_id: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[dict[str, str]]:
    result = await rate_service.delete_rate(rate_id)
    return create_response(data=result, message="Rate deleted successfully", request=request)