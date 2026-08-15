import pytest
from unittest.mock import patch
from fastapi import HTTPException, status

from app.schemas.v1.auth import LoginRequest
from app.schemas.index import UserRole, Status
from app.services.v1.auth_service import auth_service


class TestAuthServiceUnit:

    @pytest.mark.asyncio
    @patch("app.services.v1.auth_service.auth_repository.get_user_by_email")
    async def test_login_nonexistent_user_raises_401(
        self, mock_get_user, valid_login_payload
    ):
        mock_get_user.return_value = None
        req = LoginRequest(**valid_login_payload)

        with pytest.raises(HTTPException) as exc:
            await auth_service.login(req)

        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
        assert exc.value.detail == "Invalid email or password"
        mock_get_user.assert_called_once_with("jane.doe@example.com", UserRole.OPERATOR)

    @pytest.mark.asyncio
    @patch("app.services.v1.auth_service.auth_repository.get_user_by_email")
    @patch("app.services.v1.auth_service.verify_password")
    async def test_login_incorrect_password_raises_401(
        self, mock_verify, mock_get_user, valid_login_payload, sample_user
    ):
        mock_get_user.return_value = sample_user
        mock_verify.return_value = False
        req = LoginRequest(**valid_login_payload)

        with pytest.raises(HTTPException) as exc:
            await auth_service.login(req)

        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
        assert exc.value.detail == "Invalid email or password"

    @pytest.mark.asyncio
    @patch("app.services.v1.auth_service.auth_repository.get_user_by_email")
    @patch("app.services.v1.auth_service.verify_password")
    async def test_login_inactive_user_raises_403(
        self, mock_verify, mock_get_user, valid_login_payload, sample_user
    ):
        sample_user.status = Status.INACTIVE
        mock_get_user.return_value = sample_user
        mock_verify.return_value = True
        req = LoginRequest(**valid_login_payload)

        with pytest.raises(HTTPException) as exc:
            await auth_service.login(req)

        assert exc.value.status_code == status.HTTP_403_FORBIDDEN
        assert "inactive" in exc.value.detail.lower()

    @pytest.mark.asyncio
    @patch("app.services.v1.auth_service.create_access_token")
    @patch("app.services.v1.auth_service.verify_password")
    @patch("app.services.v1.auth_service.auth_repository.get_user_by_email")
    async def test_login_success_returns_token_and_summary(
        self, mock_get_user, mock_verify, mock_create_token, valid_login_payload, sample_user
    ):
        mock_get_user.return_value = sample_user
        mock_verify.return_value = True
        mock_create_token.return_value = "mocked_jwt_token"

        req = LoginRequest(**valid_login_payload)
        response = await auth_service.login(req)

        assert response.access_token == "mocked_jwt_token"
        assert response.user.email == sample_user.email
        assert response.user.id == str(sample_user.id)