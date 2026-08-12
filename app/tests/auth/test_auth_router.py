import pytest
from unittest.mock import patch
from fastapi import HTTPException, status


class TestRegisterEndpointIntegration:
    """Integration tests calling the FastAPI route /api/v1/auth/register."""

    @pytest.mark.asyncio
    @patch("app.router.v1.auth.auth_router.auth_service.register")
    async def test_register_route_success(
        self, mock_service_register, client, valid_register_payload, sample_register_response
    ):
        mock_service_register.return_value = sample_register_response

        response = await client.post("/api/v1/auth/register", json=valid_register_payload)

        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "jane.doe@example.com"
        assert data["role"] == "OPERATOR"
        assert data["status"] == "ACTIVE"

    @pytest.mark.asyncio
    async def test_register_route_validation_error_missing_required_fields(self, client):
        incomplete_payload = {"email": "invalid-email-format"}

        response = await client.post("/api/v1/auth/register", json=incomplete_payload)

        assert response.status_code == 422
        errors = response.json()["detail"]
        assert len(errors) >= 2


class TestLoginEndpointIntegration:
    """Integration tests calling the FastAPI route /api/v1/auth/login."""

    @pytest.mark.asyncio
    @patch("app.router.v1.auth.auth_router.auth_service.login")
    async def test_login_route_success(
        self, mock_service_login, client, valid_login_payload, sample_login_response
    ):
        mock_service_login.return_value = sample_login_response

        response = await client.post("/api/v1/auth/login", json=valid_login_payload)

        assert response.status_code == 200
        data = response.json()
        assert "accessToken" in data
        assert data["tokenType"] == "bearer"
        assert data["user"]["email"] == "jane.doe@example.com"

    @pytest.mark.asyncio
    @patch("app.router.v1.auth.auth_router.auth_service.login")
    async def test_login_route_invalid_credentials_returns_401(
        self, mock_service_login, client, valid_login_payload
    ):
        mock_service_login.side_effect = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

        response = await client.post("/api/v1/auth/login", json=valid_login_payload)

        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid email or password"