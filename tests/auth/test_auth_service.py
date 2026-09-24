from unittest.mock import patch

import pytest
from app.schemas.index import Status, UserRole
from app.schemas.v1.auth import LoginRequest
from app.services.v1.admin.auth_service import auth_service
from fastapi import HTTPException, status


class TestAuthServiceUnit:

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.auth_service.auth_repository.get_user_by_email")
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
    @patch("app.services.v1.admin.auth_service.auth_repository.get_user_by_email")
    @patch("app.services.v1.admin.auth_service.verify_password")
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
    @patch("app.services.v1.admin.auth_service.auth_repository.get_user_by_email")
    @patch("app.services.v1.admin.auth_service.verify_password")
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
    @patch("app.services.v1.admin.auth_service.create_refresh_token")
    @patch("app.services.v1.admin.auth_service.create_access_token")
    @patch("app.services.v1.admin.auth_service.verify_password")
    @patch("app.services.v1.admin.auth_service.auth_repository.get_user_by_email")
    async def test_login_success_returns_token_and_summary(
        self, mock_get_user, mock_verify, mock_create_token, mock_create_refresh, valid_login_payload, sample_user
    ):
        mock_get_user.return_value = sample_user
        mock_verify.return_value = True
        mock_create_token.return_value = "mocked_jwt_token"
        mock_create_refresh.return_value = ("mocked_refresh_token", "mocked_jti")

        req = LoginRequest(**valid_login_payload)
        response = await auth_service.login(req)

        assert response.access_token == "mocked_jwt_token"
        assert response.refresh_token == "mocked_refresh_token"
        assert response.user.email == sample_user.email
        assert response.user.user_public_id == sample_user.user_public_id

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.auth_service.decode_refresh_token")
    async def test_refresh_invalid_token_raises_401(self, mock_decode):
        mock_decode.return_value = None

        with pytest.raises(HTTPException) as exc:
            await auth_service.refresh("invalid_refresh_token")

        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
        assert "invalid or expired" in exc.value.detail.lower()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.auth_service.User.get")
    @patch("app.services.v1.admin.auth_service.decode_refresh_token")
    async def test_refresh_inactive_user_raises_401(
        self, mock_decode, mock_user_get, sample_user
    ):
        mock_decode.return_value = {
            "user_id": str(sample_user.id),
            "role": sample_user.role.value,
            "type": "refresh",
            "jti": "mock-jti-inactive",
        }
        sample_user.status = Status.INACTIVE
        mock_user_get.return_value = sample_user

        with pytest.raises(HTTPException) as exc:
            await auth_service.refresh("valid_token_inactive_user")

        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
        assert "no longer active" in exc.value.detail.lower()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.auth_service.create_refresh_token")
    @patch("app.services.v1.admin.auth_service.create_access_token")
    @patch("app.services.v1.admin.auth_service.User.get")
    @patch("app.services.v1.admin.auth_service.decode_refresh_token")
    async def test_refresh_success_returns_new_access_and_rotated_refresh_token(
        self, mock_decode, mock_user_get, mock_create_access, mock_create_refresh, sample_user
    ):
        mock_decode.return_value = {
            "user_id": str(sample_user.id),
            "role": sample_user.role.value,
            "type": "refresh",
            "jti": "mock-jti-success",
        }
        sample_user.status = Status.ACTIVE
        mock_user_get.return_value = sample_user
        mock_create_access.return_value = "new_access_token_123"
        mock_create_refresh.return_value = ("new_rotated_refresh_token_456", "mock-jti-new")

        response = await auth_service.refresh("valid_refresh_token")

        assert response.access_token == "new_access_token_123"
        assert response.refresh_token == "new_rotated_refresh_token_456"