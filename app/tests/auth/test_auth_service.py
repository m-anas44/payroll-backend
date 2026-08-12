import pytest
from unittest.mock import patch
from fastapi import HTTPException

from app.schemas.v1.auth import RegisterRequest, LoginRequest
from app.schemas.index import UserRole, Status
from app.services.v1.auth_service import auth_service


class TestRegisterUserServiceUnit:
    """Unit tests for registration business logic in AuthService."""

    @pytest.mark.asyncio
    @patch("app.services.v1.auth_service.auth_repository.get_user_by_email")
    async def test_existing_email_conflict_raises_400(self, mock_get_user, valid_register_payload, sample_user):
        mock_get_user.return_value = sample_user
        req = RegisterRequest(**valid_register_payload)

        with pytest.raises(HTTPException) as exc:
            await auth_service.register(req)

        assert exc.value.status_code == 400
        assert "already registered" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.auth_service.auth_repository.get_user_by_email")
    @patch("app.services.v1.auth_service.auth_repository.create_user")
    @patch("app.services.v1.auth_service.hash_password")
    async def test_register_public_admin_request_enforces_operator_role(
        self, mock_hash, mock_create, mock_get_user, valid_register_payload, sample_user
    ):
        mock_get_user.return_value = None
        mock_hash.return_value = "hashed_argon2_val"

        payload = valid_register_payload.copy()
        payload["role"] = "ADMIN"
        req = RegisterRequest(**payload)

        sample_user.role = UserRole.OPERATOR
        mock_create.return_value = sample_user

        response = await auth_service.register(req)
        assert response.role == UserRole.OPERATOR


class TestLoginUserServiceUnit:
    """Unit tests for login business logic in AuthService."""

    @pytest.mark.asyncio
    @patch("app.services.v1.auth_service.auth_repository.get_user_by_email")
    async def test_nonexistent_user_raises_401_generic_error(self, mock_get_user, valid_login_payload):
        mock_get_user.return_value = None
        req = LoginRequest(**valid_login_payload)

        with pytest.raises(HTTPException) as exc:
            await auth_service.login(req)

        assert exc.value.status_code == 401
        assert exc.value.detail == "Invalid email or password"

    @pytest.mark.asyncio
    @patch("app.services.v1.auth_service.auth_repository.get_user_by_email")
    @patch("app.services.v1.auth_service.verify_password")
    async def test_incorrect_password_raises_401_generic_error(self, mock_verify, mock_get_user, valid_login_payload, sample_user):
        mock_get_user.return_value = sample_user
        mock_verify.return_value = False
        req = LoginRequest(**valid_login_payload)

        with pytest.raises(HTTPException) as exc:
            await auth_service.login(req)

        assert exc.value.status_code == 401
        assert exc.value.detail == "Invalid email or password"

    @pytest.mark.asyncio
    @patch("app.services.v1.auth_service.auth_repository.get_user_by_email")
    @patch("app.services.v1.auth_service.verify_password")
    async def test_inactive_user_raises_403(self, mock_verify, mock_get_user, valid_login_payload, sample_user):
        sample_user.status = Status.INACTIVE
        mock_get_user.return_value = sample_user
        mock_verify.return_value = True
        req = LoginRequest(**valid_login_payload)

        with pytest.raises(HTTPException) as exc:
            await auth_service.login(req)

        assert exc.value.status_code == 403
        assert "inactive" in exc.value.detail.lower()