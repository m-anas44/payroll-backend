from unittest.mock import patch

import pytest
from app.core.security import get_current_admin_user, get_current_user
from app.schemas.v1.settings import (
    ChangePasswordResponse,
    SystemSettingsResponse,
)
from fastapi import status


class TestSettingsRouter:

    @pytest.mark.asyncio
    @patch("app.router.v1.settings.settings_router.settings_service.change_password")
    async def test_change_password_endpoint_success(
        self, mock_change_password, app, client, sample_user_with_password, valid_change_password_payload
    ):
        app.dependency_overrides[get_current_user] = lambda: sample_user_with_password
        mock_change_password.return_value = ChangePasswordResponse(
            success=True,
            message="Password changed successfully.",
        )

        response = await client.post("/api/settings/change-password", json=valid_change_password_payload)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        assert data["data"]["success"] is True
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.settings.settings_router.settings_service.get_system_settings")
    async def test_get_settings_endpoint_success(
        self, mock_get_settings, app, client, sample_user_with_password
    ):
        app.dependency_overrides[get_current_user] = lambda: sample_user_with_password
        mock_get_settings.return_value = SystemSettingsResponse(
            companyName="Askari Footwear",
            currencySymbol="Rs.",
            currencyCode="PKR",
        )

        response = await client.get("/api/settings")

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        assert data["data"]["companyName"] == "Askari Footwear"
        assert data["data"]["currencySymbol"] == "Rs."
        assert data["data"]["currencyCode"] == "PKR"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.settings.settings_router.settings_service.update_system_settings")
    async def test_update_settings_as_admin_success(
        self, mock_update, app, client, sample_admin_with_password, valid_settings_update_payload
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_with_password
        mock_update.return_value = SystemSettingsResponse(
            companyName="Askari Footwear Manufacturing Co.",
            currencySymbol="Rs.",
            currencyCode="PKR",
        )

        response = await client.put("/api/settings", json=valid_settings_update_payload)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        assert data["data"]["companyName"] == "Askari Footwear Manufacturing Co."
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_update_settings_as_operator_forbidden(
        self, app, client, sample_user_with_password, valid_settings_update_payload
    ):
        app.dependency_overrides[get_current_user] = lambda: sample_user_with_password
        # get_current_admin_user will check role and raise 403 because sample_user_with_password is OPERATOR

        response = await client.put("/api/settings", json=valid_settings_update_payload)

        assert response.status_code == status.HTTP_403_FORBIDDEN
        app.dependency_overrides.clear()
