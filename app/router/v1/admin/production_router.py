from app.api.response import create_response
from app.core.security import CurrentAdminUser
from app.schemas.response import BaseResponse
from app.schemas.v1.production import (
    ProductionBatchCreateRequest,
    ProductionBatchResponse,
    ProductionCreateRequest,
    ProductionListResponse,
    ProductionQueryParams,
    ProductionResponse,
    ProductionStatusUpdateRequest,
    ProductionUpdateRequest,
)
from app.services.v1.admin.production_service import production_service
from fastapi import APIRouter, Depends, Request, status

router = APIRouter(prefix="/production")


@router.post(
    "",
    response_model=BaseResponse[ProductionResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Submit single production entry",
)
async def submit_production_entry(
    request: Request,
    payload: ProductionCreateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[ProductionResponse]:
    result = await production_service.create_entry(payload, current_user)
    return create_response(data=result, message="Production entry recorded successfully", request=request)


@router.post(
    "/batch",
    response_model=BaseResponse[ProductionBatchResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Submit daily production entries in batch for multiple workers",
)
async def submit_production_batch(
    request: Request,
    payload: ProductionBatchCreateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[ProductionBatchResponse]:
    result, dynamic_message = await production_service.create_batch_entries(
        payload, current_user
    )
    print(f"dynamic_message: {dynamic_message}: {result}")
    return create_response(data=result, message=dynamic_message, request=request)


@router.get(
    "",
    response_model=BaseResponse[ProductionListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of production entries with search and filters",
)
async def get_all_production_entries(
    request: Request,
    current_user: CurrentAdminUser,
    filters: ProductionQueryParams = Depends(),
) -> BaseResponse[ProductionListResponse]:
    result = await production_service.get_entries(
        start_date=filters.start_date,
        end_date=filters.end_date,
        worker_public_id=filters.worker_public_id,
        department_public_id=filters.department_public_id,
        article_public_id=filters.article_public_id,
        operation_public_id=filters.operation_public_id,
        status_filter=filters.status,
        entered_by=filters.entered_by,
        page=filters.page,
        limit=filters.limit,
    )
    return create_response(
        data=result,
        message="Production entries retrieved successfully",
        request=request,
    )


@router.get(
    "/{entry_id}",
    response_model=BaseResponse[ProductionResponse],
    status_code=status.HTTP_200_OK,
    summary="Get production entry details by ID",
)
async def get_production_entry_by_id(
    request: Request,
    entry_id: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[ProductionResponse]:
    result = await production_service.get_entry_by_id(entry_id)
    return create_response(
        data=result, message="Production entry retrieved successfully", request=request
    )


@router.put(
    "/{entry_id}",
    response_model=BaseResponse[ProductionResponse],
    status_code=status.HTTP_200_OK,
    summary="Update production entry details (recalculates rate/total if quantity or date changes)",
)
async def update_production_entry(
    request: Request,
    entry_id: str,
    payload: ProductionUpdateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[ProductionResponse]:
    result = await production_service.update_entry(entry_id, payload)
    return create_response(
        data=result, message="Production entry updated successfully", request=request
    )


@router.patch(
    "/status",
    response_model=BaseResponse[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="Bulk update status for production entries (e.g. Approve or Reject)",
)
async def update_production_status(
    request: Request,
    payload: ProductionStatusUpdateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[dict[str, str]]:
    result = await production_service.update_bulk_status(payload)
    return create_response(
        data=result, message="Production status updated successfully", request=request
    )


@router.delete(
    "/{entry_id}",
    response_model=BaseResponse[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="Delete a production entry by ID",
)
async def delete_production_entry(
    request: Request,
    entry_id: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[dict[str, str]]:
    result = await production_service.delete_entry(entry_id)
    return create_response(
        data=result, message="Production entry deleted successfully", request=request
    )
