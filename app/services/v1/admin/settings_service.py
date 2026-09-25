from app.core.security import hash_password, verify_password
from app.models.system_setting import SystemSetting
from app.models.user import User
from app.repository.v1.settings_repository import settings_repository
from app.repository.v1.user_repository import user_repository
from app.schemas.v1.settings import (
    ChangePasswordRequest,
    ChangePasswordResponse,
    SystemSettingsResponse,
    SystemSettingsUpdateRequest,
    UserUpdateRequest
)
from fastapi import HTTPException, status


class SettingsService:

    async def change_password(
        self, current_user: User, payload: ChangePasswordRequest
    ) -> ChangePasswordResponse:
        if not verify_password(payload.current_password, current_user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect.",
            )

        if payload.new_password == payload.current_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must be different from current password.",
            )

        current_user.password_hash = hash_password(payload.new_password)
        # Invalidate active refresh tokens to force re-authentication across all devices
        current_user.current_refresh_jti = None
        await user_repository.update_user(current_user)

        return ChangePasswordResponse(
            success=True,
            message="Password changed successfully. Please log in again with your new password.",
            requires_relogin=True,
        )

    async def update_profile(
        self, current_user: User, payload: UserUpdateRequest
    ) -> bool:
        if current_user.name == payload.name:
            return False

        current_user.name = payload.name
        await user_repository.update_user(current_user)

        return True

    async def get_system_settings(self) -> SystemSettingsResponse:
        setting = await settings_repository.get_settings()
        if not setting:
            setting = SystemSetting()
            await settings_repository.create_settings(setting)

        return SystemSettingsResponse(
            company_name=setting.company_name,
            currency_symbol=setting.currency_symbol,
            currency_code=setting.currency_code,
        )

    async def update_system_settings(
        self, payload: SystemSettingsUpdateRequest
    ) -> SystemSettingsResponse:
        setting = await settings_repository.get_settings()
        if not setting:
            setting = SystemSetting()

        setting.company_name = payload.company_name
        setting.currency_symbol = payload.currency_symbol
        setting.currency_code = payload.currency_code
        await settings_repository.update_settings(setting)

        return SystemSettingsResponse(
            company_name=setting.company_name,
            currency_symbol=setting.currency_symbol,
            currency_code=setting.currency_code,
        )


settings_service = SettingsService()
