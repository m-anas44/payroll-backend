from app.api.response import create_response
from app.core.security import CurrentAdminUser, CurrentUser
from app.schemas.response import BaseResponse
from app.schemas.v1.settings import (
    ChangePasswordRequest,
    ChangePasswordResponse,
    SystemSettingsResponse,
    SystemSettingsUpdateRequest,
    UserUpdateRequest,
)
from app.services.v1.admin.settings_service import settings_service
from fastapi import APIRouter, Request, status

router = APIRouter()


@router.post(
    "/change-password",
    response_model=BaseResponse[ChangePasswordResponse],
    status_code=status.HTTP_200_OK,
    summary="Change password for authenticated user (Admin or Operator)",
)
async def change_password(
    request: Request,
    payload: ChangePasswordRequest,
    current_user: CurrentUser,
) -> BaseResponse[ChangePasswordResponse]:
    result = await settings_service.change_password(current_user, payload)
    return create_response(
        data=result,
        message="Password updated successfully.",
        request=request,
    )


@router.put("/update-profile", response_model=BaseResponse, status_code=status.HTTP_200_OK, summary="Update profile for authenticated user (Admin or Operator)")
async def update_profile(
    request: Request,
    payload: UserUpdateRequest,
    current_user: CurrentUser,
) -> BaseResponse:
    updated = await settings_service.update_profile(current_user, payload)
    if not updated:
        return create_response(
            message="No changes to update.",
            success=False,
            request=request,
        )

    return create_response(
        message="Profile updated successfully.",
        success=True,
        request=request,
    )


@router.get(
    "",
    response_model=BaseResponse[SystemSettingsResponse],
    status_code=status.HTTP_200_OK,
    summary="Get system organization and currency settings",
)
async def get_system_settings(
    request: Request,
    current_user: CurrentUser,
) -> BaseResponse[SystemSettingsResponse]:
    result = await settings_service.get_system_settings()
    return create_response(
        data=result,
        message="Settings retrieved successfully.",
        request=request,
    )


@router.put(
    "",
    response_model=BaseResponse[SystemSettingsResponse],
    status_code=status.HTTP_200_OK,
    summary="Update system organization and currency settings (Admin only)",
)
async def update_system_settings(
    request: Request,
    payload: SystemSettingsUpdateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[SystemSettingsResponse]:
    result = await settings_service.update_system_settings(payload)
    return create_response(
        data=result,
        message="Settings updated successfully.",
        request=request,
    )
