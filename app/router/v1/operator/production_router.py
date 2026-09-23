from datetime import date

from fastapi import APIRouter, Query, Request, status

from app.api.response import create_response
from app.core.security import CurrentOperatorUser
from app.schemas.index import ProductionStatus
from app.schemas.response import BaseResponse
from app.schemas.v1.production import (
    ProductionBatchCreateRequest,
    ProductionBatchResponse,
    ProductionCreateRequest,
    ProductionListResponse,
    ProductionResponse,
    ProductionUpdateRequest,
)
from app.services.v1.operator.operator_production_service import (
    operator_production_service,
)

router = APIRouter(prefix="/production")


@router.post(
    "",
    response_model=BaseResponse[ProductionResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Submit single daily production entry",
)
async def submit_production(
    request: Request,
    payload: ProductionCreateRequest,
    current_user: CurrentOperatorUser,
) -> BaseResponse[ProductionResponse]:
    result = await operator_production_service.create_entry(payload, current_user)
    return create_response(
        data=result,
        message="Production entry submitted successfully",
        request=request,
    )


@router.post(
    "/batch",
    response_model=BaseResponse[ProductionBatchResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Submit daily production entries in batch for multiple workers",
)
async def submit_production_batch(
    request: Request,
    payload: ProductionBatchCreateRequest,
    current_user: CurrentOperatorUser,
) -> BaseResponse[ProductionBatchResponse]:
    result, message = await operator_production_service.create_batch_entries(payload, current_user)
    return create_response(data=result, message=message, request=request)


@router.get(
    "",
    response_model=BaseResponse[ProductionListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get operator's production submissions with full filtering",
)
async def get_operator_production_entries(
    request: Request,
    current_user: CurrentOperatorUser,
    start_date: date | None = Query(None, alias="startDate", description="Filter by start date"),
    end_date: date | None = Query(None, alias="endDate", description="Filter by end date"),
    production_date: date | None = Query(None, alias="date", description="Filter by single date"),
    department_public_id: str | None = Query(None, alias="departmentPublicId"),
    worker_public_id: str | None = Query(None, alias="workerPublicId", description="Filter by worker"),
    article_public_id: str | None = Query(None, alias="articlePublicId", description="Filter by article"),
    operation_public_id: str | None = Query(None, alias="operationPublicId", description="Filter by operation"),
    status_filter: ProductionStatus | None = Query(None, alias="status", description="Filter by entry status"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
) -> BaseResponse[ProductionListResponse]:
    result = await operator_production_service.get_operator_entries(
        current_user=current_user,
        start_date=start_date,
        end_date=end_date,
        production_date=production_date,
        department_identifier=department_public_id,
        worker_public_id=worker_public_id,
        article_public_id=article_public_id,
        operation_public_id=operation_public_id,
        status_filter=status_filter,
        page=page,
        limit=limit,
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
    summary="Get details of an entry submitted by this operator",
)
async def get_operator_production_entry_by_id(
    request: Request,
    entry_id: str,
    current_user: CurrentOperatorUser,
) -> BaseResponse[ProductionResponse]:
    result = await operator_production_service.get_operator_entry_by_id(entry_id, current_user)
    return create_response(
        data=result,
        message="Production entry retrieved successfully",
        request=request,
    )


@router.put(
    "/{entry_id}",
    response_model=BaseResponse[ProductionResponse],
    status_code=status.HTTP_200_OK,
    summary="Update a submitted production entry before approval",
)
async def update_operator_production_entry(
    request: Request,
    entry_id: str,
    payload: ProductionUpdateRequest,
    current_user: CurrentOperatorUser,
) -> BaseResponse[ProductionResponse]:
    result = await operator_production_service.update_operator_entry(entry_id, payload, current_user)
    return create_response(
        data=result,
        message="Production entry updated successfully",
        request=request,
    )


@router.delete(
    "/{entry_id}",
    response_model=BaseResponse[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="Delete an unapproved production entry submitted by this operator",
)
async def delete_operator_production_entry(
    request: Request,
    entry_id: str,
    current_user: CurrentOperatorUser,
) -> BaseResponse[dict[str, str]]:
    result = await operator_production_service.delete_operator_entry(entry_id, current_user)
    return create_response(data=result, message=result["message"], request=request)