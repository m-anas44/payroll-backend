from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status

from app.api.response import create_response
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.response import BaseResponse
from app.schemas.v1.production import (
    ProductionBatchCreateRequest,
    ProductionBatchResponse,
    ProductionCreateRequest,
    ProductionListResponse,
    ProductionResponse,
)
from app.services.v1.production_service import production_service

router = APIRouter(prefix="/production")
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post(
    "",
    response_model=BaseResponse[ProductionResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Submit single daily production entry",
)
async def submit_production(
    request: Request,
    payload: ProductionCreateRequest,
    current_user: CurrentUser,
) -> BaseResponse[ProductionResponse]:
    result = await production_service.create_entry(payload, current_user)
    return create_response(data=result, message="Production entry submitted successfully", request=request)


@router.post(
    "/batch",
    response_model=BaseResponse[ProductionBatchResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Submit daily production entries in batch for multiple workers",
)
async def submit_production_batch(
    request: Request,
    payload: ProductionBatchCreateRequest,
    current_user: CurrentUser,
) -> BaseResponse[ProductionBatchResponse]:
    result = await production_service.create_batch_entries(payload, current_user)
    return create_response(data=result, message="Batch production entries submitted successfully", request=request)


@router.get(
    "",
    response_model=BaseResponse[ProductionListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get operator's production submissions for a date",
)
async def get_operator_production_entries(
    request: Request,
    current_user: CurrentUser,
    production_date: date | None = Query(None, alias="date", description="Filter by production date"),
    department_id: str | None = Query(None, alias="departmentId", description="Filter by department"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
) -> BaseResponse[ProductionListResponse]:
    result = await production_service.get_entries(
        start_date=production_date,
        end_date=production_date,
        department_id=department_id,
        entered_by=str(current_user.id),
        page=page,
        limit=limit,
    )
    return create_response(data=result, message="Production entries retrieved successfully", request=request)