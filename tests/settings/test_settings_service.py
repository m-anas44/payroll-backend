from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from app.schemas.v1.settings import (
    ChangePasswordRequest,
    SystemSettingsUpdateRequest,
)
from app.services.v1.admin.settings_service import settings_service
from fastapi import HTTPException, status


class TestSettingsService:

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.settings_service.user_repository.update_user", new_callable=AsyncMock)
    async def test_change_password_success(
        self, mock_update, sample_user_with_password, valid_change_password_payload
    ):
        payload = ChangePasswordRequest(**valid_change_password_payload)
        sample_user_with_password.current_refresh_jti = "active_jti_to_revoke"
        response = await settings_service.change_password(sample_user_with_password, payload)

        assert response.success is True
        assert "Password changed successfully" in response.message
        assert "Please log in again with your new password" in response.message
        assert response.requires_relogin is True
        assert sample_user_with_password.current_refresh_jti is None
        mock_update.assert_awaited_once_with(sample_user_with_password)

    @pytest.mark.asyncio
    async def test_change_password_wrong_current_password(
        self, sample_user_with_password
    ):
        payload = ChangePasswordRequest(
            currentPassword="incorrectPassword!",
            newPassword="newSecretPassword456!",
        )

        with pytest.raises(HTTPException) as exc_info:
            await settings_service.change_password(sample_user_with_password, payload)

        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "Current password is incorrect" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_change_password_same_as_old(
        self, sample_user_with_password
    ):
        payload = ChangePasswordRequest(
            currentPassword="oldPassword123!",
            newPassword="oldPassword123!",
        )

        with pytest.raises(HTTPException) as exc_info:
            await settings_service.change_password(sample_user_with_password, payload)

        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "different" in exc_info.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.settings_service.settings_repository.get_settings", new_callable=AsyncMock)
    async def test_get_system_settings_existing(self, mock_get_settings):
        mock_setting = MagicMock()
        mock_setting.company_name = "Askari Footwear"
        mock_setting.currency_symbol = "Rs."
        mock_setting.currency_code = "PKR"
        mock_get_settings.return_value = mock_setting

        res = await settings_service.get_system_settings()

        assert res.company_name == "Askari Footwear"
        assert res.currency_symbol == "Rs."
        assert res.currency_code == "PKR"

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.settings_service.settings_repository.update_settings", new_callable=AsyncMock)
    @patch("app.services.v1.admin.settings_service.settings_repository.get_settings", new_callable=AsyncMock)
    async def test_update_system_settings(self, mock_get_settings, mock_update_settings, valid_settings_update_payload):
        mock_setting = MagicMock()
        mock_get_settings.return_value = mock_setting

        payload = SystemSettingsUpdateRequest(**valid_settings_update_payload)
        res = await settings_service.update_system_settings(payload)

        assert res.company_name == "Askari Footwear Manufacturing Co."
        assert res.currency_symbol == "Rs."
        assert res.currency_code == "PKR"
        mock_update_settings.assert_awaited_once()
