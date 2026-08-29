from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query, status

from app.core.security import get_current_admin_user
from app.models.user import User
from app.schemas.v1.rate import (
    RateCreateRequest,
    RateUpdateRequest,
    RateResponse,
    RateListResponse,
)
from app.schemas.index import RateStatus
from app.services.v1.rate_service import rate_service

router = APIRouter(prefix="/rates")


@router.post(
    "",
    response_model=RateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create or revise rate for an operation",
)
async def create_or_revise_rate(
    payload: RateCreateRequest,
    current_user: User = Depends(get_current_admin_user),
):
    return await rate_service.create_or_revise_rate(payload)


@router.get(
    "",
    response_model=RateListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of rates",
)
async def get_rates(
    department_id: Optional[str] = Query(None, alias="departmentId", description="Filter by department ID"),
    article_id: Optional[str] = Query(None, alias="articleId", description="Filter by article ID"),
    operation_id: Optional[str] = Query(None, alias="operationId", description="Filter by operation ID"),
    status_filter: Optional[RateStatus] = Query(None, alias="status", description="Filter by rate status"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_admin_user),
):
    return await rate_service.get_rates(
        # department_id=department_id,
        # article_id=article_id,
        operation_id=operation_id,
        status_filter=status_filter,
        page=page,
        limit=limit,
    )


@router.get(
    "/history",
    response_model=RateListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get rate revision history logs",
)
async def get_rate_history(
    department_id: Optional[str] = Query(None, alias="departmentId", description="Filter history by department ID"),
    article_id: Optional[str] = Query(None, alias="articleId", description="Filter history by article ID"),
    operation_id: Optional[str] = Query(None, alias="operationId", description="Filter history by operation ID"),
    status_filter: Optional[RateStatus] = Query(RateStatus.SUPERSEDED, alias="status", description="Filter history by rate status"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_admin_user),
):
    return await rate_service.get_rate_history(
        # department_id=department_id,
        # article_id=article_id,
        operation_id=operation_id,
        status_filter=status_filter,
        page=page,
        limit=limit,
    )


@router.get(
    "/effective",
    response_model=RateResponse,
    status_code=status.HTTP_200_OK,
    summary="Lookup effective rate for an operation on a target date",
)
async def get_effective_rate(
    department_id: str = Query(..., alias="departmentId", description="Department ID"),
    article_id: str = Query(..., alias="articleId", description="Article ID"),
    operation_id: str = Query(..., alias="operationId", description="Operation ID"),
    target_date: Optional[date] = Query(None, alias="date", description="Target date (defaults to today)"),
    current_user: User = Depends(get_current_admin_user),
):
    return await rate_service.get_effective_rate(
        # department_id=department_id,
        # article_id=article_id,
        operation_id=operation_id,
        target_date=target_date,
    )


@router.get(
    "/{rate_id}",
    response_model=RateResponse,
    status_code=status.HTTP_200_OK,
    summary="Get rate details by ID",
)
async def get_rate_by_id(
    rate_id: str,
    current_user: User = Depends(get_current_admin_user),
):
    return await rate_service.get_rate_by_id(rate_id)


@router.put(
    "/{rate_id}",
    response_model=RateResponse,
    status_code=status.HTTP_200_OK,
    summary="Update rate details",
)
async def update_rate(
    rate_id: str,
    payload: RateUpdateRequest,
    current_user: User = Depends(get_current_admin_user),
):
    return await rate_service.update_rate(rate_id, payload)


@router.delete(
    "/{rate_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a rate entry",
)
async def delete_rate(
    rate_id: str,
    current_user: User = Depends(get_current_admin_user),
):
    return await rate_service.delete_rate(rate_id)