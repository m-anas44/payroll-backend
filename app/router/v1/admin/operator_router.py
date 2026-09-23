from fastapi import APIRouter, Query, Request, status

from app.api.response import create_response
from app.core.security import CurrentAdminUser
from app.schemas.response import BaseResponse
from app.schemas.v1.operator import (
    OperatorCreateRequest,
    OperatorCreateResponse,
    OperatorListResponse,
    OperatorPasswordRotateResponse,
    OperatorResponse,
    OperatorUpdateRequest,
)
from app.services.v1.admin.operator_service import operator_service

router = APIRouter(prefix="/operators")


@router.post(
    "",
    response_model=BaseResponse[OperatorCreateResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new Operator user with auto-generated password",
)
async def create_operator(
    request: Request,
    payload: OperatorCreateRequest,
    current_admin: CurrentAdminUser,
) -> BaseResponse[OperatorCreateResponse]:
    result = await operator_service.create_operator(payload)
    return create_response(
        data=result,
        message="Operator account created successfully. Please copy the generated password for handover.",
        request=request,
    )


@router.post(
    "/{operator_id}/rotate-password",
    response_model=BaseResponse[OperatorPasswordRotateResponse],
    status_code=status.HTTP_200_OK,
    summary="Rotate operator password and invalidate existing sessions",
)
async def rotate_operator_password(
    request: Request,
    operator_id: str,
    current_admin: CurrentAdminUser,
) -> BaseResponse[OperatorPasswordRotateResponse]:
    result = await operator_service.rotate_operator_password(operator_id)
    return create_response(
        data=result,
        message="Operator password rotated successfully.",
        request=request,
    )


@router.get(
    "",
    response_model=BaseResponse[OperatorListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of Operator accounts",
)
async def get_operators(
    request: Request,
    current_admin: CurrentAdminUser,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
) -> BaseResponse[OperatorListResponse]:
    print("current user: ", current_admin)
    result = await operator_service.get_operators(page=page, limit=limit)
    return create_response(
        data=result,
        message="Operator accounts retrieved successfully.",
        request=request,
    )


@router.get(
    "/{operator_id}",
    response_model=BaseResponse[OperatorResponse],
    status_code=status.HTTP_200_OK,
    summary="Get single Operator account by public identifier",
)
async def get_operator_by_id(
    request: Request,
    operator_id: str,
    current_admin: CurrentAdminUser,
) -> BaseResponse[OperatorResponse]:
    result = await operator_service.get_operator_by_id(operator_id)
    return create_response(
        data=result,
        message="Operator account retrieved successfully.",
        request=request,
    )


@router.put(
    "/{operator_id}",
    response_model=BaseResponse[OperatorResponse],
    status_code=status.HTTP_200_OK,
    summary="Update Operator profile or assigned department public IDs",
)
async def update_operator(
    request: Request,
    operator_id: str,
    payload: OperatorUpdateRequest,
    current_admin: CurrentAdminUser,
) -> BaseResponse[OperatorResponse]:
    result = await operator_service.update_operator(operator_id, payload)
    return create_response(
        data=result,
        message="Operator account updated successfully.",
        request=request,
    )


@router.delete(
    "/{operator_id}",
    response_model=BaseResponse[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="Delete Operator account",
)
async def delete_operator(
    request: Request,
    operator_id: str,
    current_admin: CurrentAdminUser,
) -> BaseResponse[dict[str, str]]:
    result = await operator_service.delete_operator(operator_id)
    return create_response(
        data=result,
        message="Operator account deleted successfully.",
        request=request,
    )