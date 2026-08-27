from typing import Optional
from fastapi import APIRouter, Depends, Query, status

from app.core.security import get_current_admin_user
from app.models.user import User
from app.schemas.v1.worker import (
    WorkerCreateRequest,
    WorkerUpdateRequest,
    WorkerResponse,
    WorkerListResponse,
)
from app.schemas.index import WorkerStatus, PoliceVerificationStatus
from app.services.v1.worker_service import worker_service

router = APIRouter(prefix="/workers")


@router.post(
    "",
    response_model=WorkerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new worker",
)
async def create_worker(
    payload: WorkerCreateRequest,
    current_user: User = Depends(get_current_admin_user),
):
    print("payload i am getting: ", payload)
    return await worker_service.create_worker(payload)


@router.get(
    "",
    response_model=WorkerListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of workers with optional filters",
)
async def get_workers(
    status_filter: Optional[WorkerStatus] = Query(None, alias="status", description="Filter by status"),
    department_id: Optional[str] = Query(None, alias="departmentId", description="Filter by department ID"),
    police_verification: Optional[PoliceVerificationStatus] = Query(
        None, alias="policeVerification", description="Filter by police verification status"
    ),
    search: Optional[str] = Query(None, description="Search term for name, CNIC, contact, or skill"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_admin_user),
):
    return await worker_service.get_workers(
        status_filter=status_filter,
        department_id=department_id,
        police_verification=police_verification,
        search=search,
        page=page,
        limit=limit,
    )


@router.get(
    "/{worker_id}",
    response_model=WorkerResponse,
    status_code=status.HTTP_200_OK,
    summary="Get worker details by ID",
)
async def get_worker_by_id(
    worker_id: str,
    current_user: User = Depends(get_current_admin_user),
):
    return await worker_service.get_worker_by_id(worker_id)


@router.put(
    "/{worker_id}",
    response_model=WorkerResponse,
    status_code=status.HTTP_200_OK,
    summary="Update worker details",
)
async def update_worker(
    worker_id: str,
    payload: WorkerUpdateRequest,
    current_user: User = Depends(get_current_admin_user),
):
    return await worker_service.update_worker(worker_id, payload)


@router.delete(
    "/{worker_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a worker by ID",
)
async def delete_worker(
    worker_id: str,
    current_user: User = Depends(get_current_admin_user),
):
    return await worker_service.delete_worker(worker_id)