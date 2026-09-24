from fastapi import APIRouter, Depends, Request, status

from app.api.response import create_response
from app.core.rate_limiter import auth_rate_limiter, default_api_rate_limiter
from app.core.security import CurrentUser
from app.schemas.response import BaseResponse
from app.schemas.v1.auth import (
    LoginRequest,
    LoginResponse,
    RefreshRequest,
    RefreshResponse,
    UserSummary,
)
from app.services.v1.admin.auth_service import auth_service

router = APIRouter()


@router.post(
    "/login",
    response_model=BaseResponse[LoginResponse],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(auth_rate_limiter)],
    summary="User login — returns access token and refresh token",
)
async def login(request: Request, payload: LoginRequest) -> BaseResponse[LoginResponse]:
    result = await auth_service.login(payload)
    return create_response(data=result, message="Login successful", request=request)


@router.post(
    "/refresh",
    response_model=BaseResponse[RefreshResponse],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(auth_rate_limiter)],
    summary="Exchange a valid refresh token for a new access token",
)
async def refresh_token(request: Request, payload: RefreshRequest) -> BaseResponse[RefreshResponse]:
    result = await auth_service.refresh(payload.refresh_token)
    return create_response(data=result, message="Token refreshed successfully", request=request)


@router.post(
    "/logout",
    response_model=BaseResponse[dict[str, bool]],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(default_api_rate_limiter)],
    summary="Logout — invalidates active server-side refresh session",
)
async def logout(request: Request, current_user: CurrentUser) -> BaseResponse[dict[str, bool]]:
    await auth_service.logout(current_user)
    return create_response(data={"success": True}, message="Logout successful", request=request)


@router.get(
    "/me",
    response_model=BaseResponse[UserSummary],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(default_api_rate_limiter)],
    summary="Get current authenticated user profile",
)
async def get_my_profile(request: Request, current_user: CurrentUser) -> BaseResponse[UserSummary]:
    user_summary = UserSummary(
        userPublicId=current_user.user_public_id,
        id=current_user.user_public_id,
        name=current_user.name,
        email=current_user.email,
        role=current_user.role,
        status=current_user.status,
    )
    return create_response(data=user_summary, message="Profile retrieved successfully", request=request)