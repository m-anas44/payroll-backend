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
)
from app.schemas.index import ProductionStatus
from app.services.v1.production_service import production_service

router = APIRouter(prefix="/production")


@router.get(
    "",
    response_model=ProductionListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of production entries with search & filters",
)
async def get_all_production_entries(
    start_date: Optional[date] = Query(None, alias="startDate", description="Start date filter"),
    end_date: Optional[date] = Query(None, alias="endDate", description="End date filter"),
    worker_id: Optional[str] = Query(None, alias="workerId", description="Filter by worker ID"),
    department_id: Optional[str] = Query(None, alias="departmentId", description="Filter by department ID"),
    article_id: Optional[str] = Query(None, alias="articleId", description="Filter by article ID"),
    operation_id: Optional[str] = Query(None, alias="operationId", description="Filter by operation ID"),
    status_filter: Optional[ProductionStatus] = Query(None, alias="status", description="Filter by status"),
    entered_by: Optional[str] = Query(None, alias="enteredBy", description="Filter by submitter ID"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_admin_user),
):
    return await production_service.get_entries(
        start_date=start_date,
        end_date=end_date,
        worker_id=worker_id,
        department_id=department_id,
        article_id=article_id,
        operation_id=operation_id,
        status_filter=status_filter,
        entered_by=entered_by,
        page=page,
        limit=limit,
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