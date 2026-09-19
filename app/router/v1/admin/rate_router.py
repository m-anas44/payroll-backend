# app/api/v1/endpoints/admin/rate_router.py

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, Request, status

from app.api.response import create_response
from app.core.security import CurrentAdminUser
from app.schemas.index import RateStatus
from app.schemas.response import BaseResponse
from app.schemas.v1.rate import (
    RateCreateRequest,
    RateListResponse,
    RateResponse,
    RateUpdateRequest,
)
from app.services.v1.admin.rate_service import rate_service

router = APIRouter(prefix="/rates") 


@router.post(
    "",
    response_model=BaseResponse[RateResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create or revise piece rate for an article operation",
)
async def create_or_revise_rate(
    request: Request,
    payload: RateCreateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[RateResponse]:
    result = await rate_service.create_or_revise_rate(payload)
    return create_response(
        data=result,
        message="Rate created or revised successfully",
        request=request,
    )


@router.get(
    "",
    response_model=BaseResponse[RateListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of rates with optional article and operation filters",
)
async def get_rates(
    request: Request,
    current_user: CurrentAdminUser,
    article_id: Annotated[
        str | None,
        Query(alias="articleId", description="Filter by article ID or public ID"),
    ] = None,
    operation_id: Annotated[
        str | None,
        Query(alias="operationId", description="Filter by operation ID or public ID"),
    ] = None,
    status_filter: Annotated[
        RateStatus | None,
        Query(alias="status", description="Filter by rate status"),
    ] = None,
    page: Annotated[
        int,
        Query(ge=1, description="Page number"),
    ] = 1,
    limit: Annotated[
        int,
        Query(ge=1, le=100, description="Items per page"),
    ] = 20,
) -> BaseResponse[RateListResponse]:
    result = await rate_service.get_rates(
        article_id=article_id,
        operation_id=operation_id,
        status_filter=status_filter,
        page=page,
        limit=limit,
    )
    return create_response(
        data=result,
        message="Rates retrieved successfully",
        request=request,
    )


@router.get(
    "/history",
    response_model=BaseResponse[RateListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get superseded rate revision history logs",
)
async def get_rate_history(
    request: Request,
    current_user: CurrentAdminUser,
    article_id: Annotated[
        str | None,
        Query(alias="articleId", description="Filter by article ID or public ID"),
    ] = None,
    operation_id: Annotated[
        str | None,
        Query(alias="operationId", description="Filter by operation ID or public ID"),
    ] = None,
    page: Annotated[
        int,
        Query(ge=1, description="Page number"),
    ] = 1,
    limit: Annotated[
        int,
        Query(ge=1, le=100, description="Items per page"),
    ] = 10,
) -> BaseResponse[RateListResponse]:
    result = await rate_service.get_rates(
        article_id=article_id,
        operation_id=operation_id,
        status_filter=RateStatus.SUPERSEDED,
        page=page,
        limit=limit,
    )
    return create_response(
        data=result,
        message="Rate history retrieved successfully",
        request=request,
    )


@router.get(
    "/effective",
    response_model=BaseResponse[RateResponse],
    status_code=status.HTTP_200_OK,
    summary="Lookup rate in effect for an article and operation on a target date",
)
async def get_effective_rate(
    request: Request,
    current_user: CurrentAdminUser,
    article_id: Annotated[
        str,
        Query(alias="articleId", description="Article ID or public ID"),
    ],
    operation_id: Annotated[
        str,
        Query(alias="operationId", description="Operation ID or public ID"),
    ],
    target_date: Annotated[
        date | None,
        Query(alias="date", description="Target date (defaults to current date)"),
    ] = None,
) -> BaseResponse[RateResponse]:
    result = await rate_service.get_effective_rate(
        article_id=article_id,
        operation_id=operation_id,
        target_date=target_date,
    )
    return create_response(
        data=result,
        message="Effective rate retrieved successfully",
        request=request,
    )


@router.get(
    "/{rate_id}",
    response_model=BaseResponse[RateResponse],
    status_code=status.HTTP_200_OK,
    summary="Get rate details by public ID",
)
async def get_rate_by_id(
    request: Request,
    rate_id: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[RateResponse]:
    result = await rate_service.get_rate_by_id(rate_id)
    return create_response(
        data=result,
        message="Rate retrieved successfully",
        request=request,
    )


@router.put(
    "/{rate_id}",
    response_model=BaseResponse[RateResponse],
    status_code=status.HTTP_200_OK,
    summary="Revise an active rate by public ID",
)
async def update_rate(
    request: Request,
    rate_id: str,
    payload: RateUpdateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[RateResponse]:
    result = await rate_service.update_rate(rate_id, payload)
    return create_response(
        data=result,
        message="Rate revised successfully",
        request=request,
    )


@router.delete(
    "/{rate_id}",
    response_model=BaseResponse[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="Delete a rate entry by public ID",
)
async def delete_rate(
    request: Request,
    rate_id: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[dict[str, str]]:
    result = await rate_service.delete_rate(rate_id)
    return create_response(
        data=result,
        message="Rate deleted successfully",
        request=request,
    )
