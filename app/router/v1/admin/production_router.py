from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query, status

from app.core.security import get_current_admin_user
from app.models.user import User
from app.schemas.v1.production import (
    ProductionUpdateRequest,
    ProductionStatusUpdateRequest,
    ProductionResponse,
    ProductionListResponse,
    ProductionQueryParams,
    ProductionBatchResponse,
    ProductionBatchCreateRequest
)
from app.schemas.index import ProductionStatus
from app.services.v1.production_service import production_service

router = APIRouter(prefix="/production")

@router.post(
    "/batch",
    response_model=ProductionBatchResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit daily production entries in batch for multiple workers",
)
async def submit_production_batch(
    payload: ProductionBatchCreateRequest,
    current_user: User = Depends(get_current_admin_user),
):
    return await production_service.create_batch_entries(payload, current_user)

@router.get(
    "",
    response_model=ProductionListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of production entries with search and filters",
)
async def get_all_production_entries(
    filters: ProductionQueryParams = Depends(),
    current_user: User = Depends(get_current_admin_user),
):
    return await production_service.get_entries(
        start_date=filters.start_date,
        end_date=filters.end_date,
        worker_id=filters.worker_id,
        department_id=filters.department_id,
        article_id=filters.article_id,
        operation_id=filters.operation_id,
        status_filter=filters.status,
        entered_by=filters.entered_by,
        page=filters.page,
        limit=filters.limit,
    )

@router.get(
    "/{entry_id}",
    response_model=ProductionResponse,
    status_code=status.HTTP_200_OK,
    summary="Get production entry details by ID",
)
async def get_production_entry_by_id(
    entry_id: str,
    current_user: User = Depends(get_current_admin_user),
):
    return await production_service.get_entry_by_id(entry_id)


@router.put(
    "/{entry_id}",
    response_model=ProductionResponse,
    status_code=status.HTTP_200_OK,
    summary="Update production entry details (recalculates rate/total if quantity or date changes)",
)
async def update_production_entry(
    entry_id: str,
    payload: ProductionUpdateRequest,
    current_user: User = Depends(get_current_admin_user),
):
    return await production_service.update_entry(entry_id, payload)


@router.patch(
    "/status",
    status_code=status.HTTP_200_OK,
    summary="Bulk update status for production entries (e.g. Approve or Reject)",
)
async def update_production_status(
    payload: ProductionStatusUpdateRequest,
    current_user: User = Depends(get_current_admin_user),
):
    return await production_service.update_bulk_status(payload)


@router.delete(
    "/{entry_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a production entry by ID",
)
async def delete_production_entry(
    entry_id: str,
    current_user: User = Depends(get_current_admin_user),
):
    return await production_service.delete_entry(entry_id)