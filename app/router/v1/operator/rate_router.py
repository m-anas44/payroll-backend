from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, Request, status

from app.api.response import create_response
from app.core.security import  CurrentOperatorUser
from app.schemas.index import RateStatus
from app.schemas.response import BaseResponse
from app.schemas.v1.rate import (
    RateListResponse,
    RateResponse,
)
from app.services.v1.admin.rate_service import rate_service

router = APIRouter(prefix="/rates")


@router.get(
    "",
    response_model=BaseResponse[RateListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of rates for an article",
)
async def get_rates(
    request: Request,
    current_user:  CurrentOperatorUser,
    article_id: Annotated[
        str,
        Query(alias="articleId", description="Article public ID"),
    ],
    operation_id: Annotated[
        str | None,
        Query(alias="operationId", description="Filter by operation public ID"),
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
        article_identifier=article_id,
        operation_identifier=operation_id,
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
    "/effective",
    response_model=BaseResponse[RateResponse],
    status_code=status.HTTP_200_OK,
    summary="Lookup rate in effect for an article and operation on a target date",
)
async def get_effective_rate(
    request: Request,
    current_user:  CurrentOperatorUser,
    article_id: Annotated[
        str,
        Query(alias="articleId", description="Article public ID"),
    ],
    operation_id: Annotated[
        str,
        Query(alias="operationId", description="Operation public ID"),
    ],
    target_date: Annotated[
        date | None,
        Query(alias="date", description="Target date (defaults to current date)"),
    ] = None,
) -> BaseResponse[RateResponse]:
    result = await rate_service.get_effective_rate(
        article_identifier=article_id,
        operation_identifier=operation_id,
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
    current_user:  CurrentOperatorUser,
) -> BaseResponse[RateResponse]:
    result = await rate_service.get_rate_by_id(rate_id)
    return create_response(
        data=result,
        message="Rate retrieved successfully",
        request=request,
    )