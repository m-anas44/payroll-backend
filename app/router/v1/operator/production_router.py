from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query, status

from app.core.security import get_current_user
from app.models.user import User
from app.schemas.v1.production import (
    ProductionCreateRequest,
    ProductionBatchCreateRequest,
    ProductionResponse,
    ProductionListResponse,
    ProductionBatchResponse,
)
from app.services.v1.production_service import production_service

router = APIRouter(prefix="/production")


@router.post(
    "",
    response_model=ProductionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit single daily production entry",
)
async def submit_production(
    payload: ProductionCreateRequest,
    current_user: User = Depends(get_current_user),
):
    return await production_service.create_entry(payload, current_user)


@router.post(
    "/batch",
    response_model=ProductionBatchResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit daily production entries in batch for multiple workers",
)
async def submit_production_batch(
    payload: ProductionBatchCreateRequest,
    current_user: User = Depends(get_current_user),
):
    return await production_service.create_batch_entries(payload, current_user)


@router.get(
    "",
    response_model=ProductionListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get operator's production submissions for a date",
)
async def get_operator_production_entries(
    production_date: Optional[date] = Query(None, alias="date", description="Filter by production date"),
    department_id: Optional[str] = Query(None, alias="departmentId", description="Filter by department"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
):
    return await production_service.get_entries(
        start_date=production_date,
        end_date=production_date,
        department_id=department_id,
        entered_by=str(current_user.id),
        page=page,
        limit=limit,
    )