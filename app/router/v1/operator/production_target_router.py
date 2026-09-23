from app.api.response import create_response
from app.core.security import CurrentOperatorUser
from app.schemas.response import BaseResponse
from app.schemas.v1.production_target import (
    MonthlyTargetListResponse,
    MonthlyTargetResponse,
)
from app.services.v1.admin.production_target_service import (
    production_target_service,
)
from fastapi import APIRouter, Query, Request, status

router = APIRouter(prefix="/targets")


@router.get(
    "",
    response_model=BaseResponse[MonthlyTargetListResponse],
    status_code=status.HTTP_200_OK,
    summary="List monthly production targets with filters",
)
async def list_targets(
    request: Request,
    current_user: CurrentOperatorUser,
    article_public_id: str | None = Query(None, alias="articlePublicId", description="Filter by article public ID"),
    year: int | None = Query(None, ge=2000, le=2100, description="Filter by year"),
    month: int | None = Query(None, ge=1, le=12, description="Filter by month (1-12)"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Page limit"),
) -> BaseResponse[MonthlyTargetListResponse]:
    result = await production_target_service.get_targets(
        article_public_id=article_public_id,
        year=year,
        month=month,
        page=page,
        limit=limit,
    )
    return create_response(
        data=result,
        message="Monthly production targets retrieved successfully",
        request=request,
    )


@router.get(
    "/{target_id}",
    response_model=BaseResponse[MonthlyTargetResponse],
    status_code=status.HTTP_200_OK,
    summary="Get monthly production target by ID",
)
async def get_target_by_id(
    request: Request,
    target_id: str,
    current_user: CurrentOperatorUser,
) -> BaseResponse[MonthlyTargetResponse]:
    result = await production_target_service.get_target_by_id(target_id)
    return create_response(
        data=result,
        message="Monthly production target retrieved successfully",
        request=request,
    )