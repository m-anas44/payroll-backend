from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status

from app.api.response import create_response
from app.core.security import get_current_admin_user
from app.models.user import User
from app.schemas.response import BaseResponse
from app.schemas.v1.operator import (
    OperatorCreateRequest,
    OperatorListResponse,
    OperatorResponse,
    OperatorUpdateRequest,
)
from app.services.v1.operator_service import operator_service

router = APIRouter(prefix="/operators", tags=["Admin - Operators"])


@router.post(
    "",
    response_model=BaseResponse[OperatorResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new Operator user with assigned departments",
)
async def create_operator(
    request: Request,
    payload: OperatorCreateRequest,
    current_admin: Annotated[User, Depends(get_current_admin_user)],
) -> BaseResponse[OperatorResponse]:
    result = await operator_service.create_operator(payload)
    return create_response(
        data=result,
        message="Operator account created successfully.",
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
    current_admin: Annotated[User, Depends(get_current_admin_user)],
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
) -> BaseResponse[OperatorListResponse]:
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
    summary="Get single Operator account by ID",
)
async def get_operator_by_id(
    request: Request,
    operator_id: str,
    current_admin: Annotated[User, Depends(get_current_admin_user)],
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
    summary="Update Operator account credentials or department assignments",
)
async def update_operator(
    request: Request,
    operator_id: str,
    payload: OperatorUpdateRequest,
    current_admin: Annotated[User, Depends(get_current_admin_user)],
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
    current_admin: Annotated[User, Depends(get_current_admin_user)],
) -> BaseResponse[dict[str, str]]:
    result = await operator_service.delete_operator(operator_id)
    return create_response(
        data=result,
        message="Operator account deleted successfully.",
        request=request,
    )
