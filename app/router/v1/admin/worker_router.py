from fastapi import APIRouter, File, Query, Request, UploadFile, status

from app.api.response import create_response
from app.core.security import CurrentAdminUser
from app.schemas.index import PoliceVerificationStatus, WorkerStatus
from app.schemas.response import BaseResponse
from app.schemas.v1.worker import (
    WorkerBatchCreateRequest,
    WorkerBatchResponse,
    WorkerCreateRequest,
    WorkerExportPdfResponse,
    WorkerListResponse,
    WorkerResponse,
    WorkerUpdateRequest,
)
from app.services.v1.admin.worker_pdf_service import worker_pdf_service
from app.services.v1.admin.worker_service import worker_service

router = APIRouter(prefix="/workers")


@router.post(
    "",
    response_model=BaseResponse[WorkerResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new worker",
)
async def create_worker(
    request: Request,
    payload: WorkerCreateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[WorkerResponse]:
    result = await worker_service.create_worker(payload)
    return create_response(data=result, message="Worker created successfully", request=request)


@router.post(
    "/batch",
    response_model=BaseResponse[WorkerBatchResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Bulk import workers from JSON payload",
)
async def create_workers_batch(
    request: Request,
    payload: WorkerBatchCreateRequest,
    current_admin: CurrentAdminUser,
) -> BaseResponse[WorkerBatchResponse]:
    result = await worker_service.create_workers_batch(payload)
    message = f"Batch import completed: {result.total_created} created, {result.total_skipped} skipped."
    return create_response(data=result, message=message, request=request)


@router.get(
    "",
    response_model=BaseResponse[WorkerListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of workers with filters",
)
async def get_workers(
    request: Request,
    current_user: CurrentAdminUser,
    status_filter: WorkerStatus | None = Query(None, alias="status", description="Filter by status"),
    department_public_id: str | None = Query(
        None, alias="departmentPublicId", description="Filter by department public ID"
    ),
    police_verification: PoliceVerificationStatus | None = Query(
        None, alias="policeVerification", description="Filter by police verification status"
    ),
    search: str | None = Query(None, description="Search term for name, CNIC, public ID, contact, or skill"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
) -> BaseResponse[WorkerListResponse]:
    result = await worker_service.get_workers(
        status_filter=status_filter,
        department_public_id=department_public_id,
        police_verification=police_verification,
        search=search,
        page=page,
        limit=limit,
    )
    return create_response(data=result, message="Workers retrieved successfully", request=request)


@router.get(
    "/export/pdf",
    response_model=BaseResponse[WorkerExportPdfResponse],
    status_code=status.HTTP_200_OK,
    summary="Export workers directory as a Base64-encoded PDF",
)
async def export_workers_pdf(
    request: Request,
    current_user: CurrentAdminUser,
    status_filter: WorkerStatus | None = Query(None, alias="status", description="Filter by status"),
    department_public_id: str | None = Query(
        None, alias="departmentPublicId", description="Filter by department public ID"
    ),
    police_verification: PoliceVerificationStatus | None = Query(
        None, alias="policeVerification", description="Filter by police verification status"
    ),
    search: str | None = Query(None, description="Search term for name, CNIC, contact, or skill"),
) -> BaseResponse[WorkerExportPdfResponse]:
    result = await worker_pdf_service.export_workers_pdf(
        status_filter=status_filter,
        department_public_id=department_public_id,
        police_verification=police_verification,
        search=search,
    )
    return create_response(
        data=result,
        message="Workers PDF report generated successfully",
        request=request,
    )


@router.get(
    "/{worker_identifier}",
    response_model=BaseResponse[WorkerResponse],
    status_code=status.HTTP_200_OK,
    summary="Get worker details by public ID or Object ID",
)
async def get_worker_by_id(
    request: Request,
    worker_identifier: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[WorkerResponse]:
    result = await worker_service.get_worker_by_id(worker_identifier)
    return create_response(data=result, message="Worker retrieved successfully", request=request)


@router.put(
    "/{worker_identifier}",
    response_model=BaseResponse[WorkerResponse],
    status_code=status.HTTP_200_OK,
    summary="Update worker details by public ID",
)
async def update_worker(
    request: Request,
    worker_identifier: str,
    payload: WorkerUpdateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[WorkerResponse]:
    result = await worker_service.update_worker(worker_identifier, payload)
    return create_response(data=result, message="Worker updated successfully", request=request)


@router.delete(
    "/{worker_identifier}",
    response_model=BaseResponse[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="Delete a worker by public ID",
)
async def delete_worker(
    request: Request,
    worker_identifier: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[dict[str, str]]:
    result = await worker_service.delete_worker(worker_identifier)
    return create_response(data=result, message="Worker deleted successfully", request=request)