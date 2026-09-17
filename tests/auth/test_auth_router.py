from unittest.mock import patch

import pytest
from app.core.security import get_current_user
from app.schemas.v1.auth import LoginResponse, UserSummary
from fastapi import status


class TestAuthRouterIntegration:

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.auth_service.auth_service.login")
    async def test_login_route_success(
        self, mock_service_login, client, valid_login_payload, sample_user
    ):
        mock_service_login.return_value = LoginResponse(
            accessToken="mock_token",
            refreshToken="mock_refresh_token",
            user=UserSummary(
                id=str(sample_user.id),
                name=sample_user.name,
                email=sample_user.email,
                role=sample_user.role,
                status=sample_user.status,
            ),
        )

        response = await client.post("/api/auth/login", json=valid_login_payload)

        assert response.status_code == status.HTTP_200_OK
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["accessToken"] == "mock_token"
        assert data["user"]["email"] == "jane.doe@example.com"

    @pytest.mark.asyncio
    async def test_get_my_profile_authenticated(self, client, sample_user):
        from app.main import app

        app.dependency_overrides[get_current_user] = lambda: sample_user

        response = await client.get("/api/auth/me")

        assert response.status_code == status.HTTP_200_OK
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["email"] == sample_user.email
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.auth_service.auth_service.refresh")
    async def test_refresh_route_success(self, mock_service_refresh, client):
        from app.schemas.v1.auth import RefreshResponse

        mock_service_refresh.return_value = RefreshResponse(
            accessToken="new_mock_access_token",
            refreshToken="new_mock_refresh_token",
        )

        response = await client.post(
            "/api/auth/refresh",
            json={"refreshToken": "valid_refresh_token"},
        )

        assert response.status_code == status.HTTP_200_OK
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["accessToken"] == "new_mock_access_token"
        assert res_json["data"]["refreshToken"] == "new_mock_refresh_token"

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.auth_service.auth_service.refresh")
    async def test_refresh_route_invalid_token(self, mock_service_refresh, client):
        from fastapi import HTTPException

        mock_service_refresh.side_effect = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

        response = await client.post(
            "/api/auth/refresh",
            json={"refreshToken": "bad_token"},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED