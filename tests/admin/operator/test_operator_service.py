from unittest.mock import patch

import pytest
from app.schemas.index import UserRole
from app.schemas.v1.operator import OperatorCreateRequest
from app.services.v1.admin.operator_service import operator_service
from fastapi import HTTPException


class TestOperatorServiceUnit:
    """Unit tests for OperatorService business logic."""

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operator_service.user_repository.get_user_by_email")
    async def test_create_operator_duplicate_email_raises_400(
        self, mock_get_email, valid_operator_payload, sample_operator_document
    ):
        mock_get_email.return_value = sample_operator_document
        req = OperatorCreateRequest(**valid_operator_payload)

        with pytest.raises(HTTPException) as exc:
            await operator_service.create_operator(req)

        assert exc.value.status_code == 400
        assert "already exists" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operator_service.user_repository.get_user_by_email")
    @patch("app.services.v1.admin.operator_service.department_repository.get_department_by_identifier")
    async def test_create_operator_invalid_department_raises_400(
        self, mock_get_dept, mock_get_email, valid_operator_payload
    ):
        mock_get_email.return_value = None
        mock_get_dept.return_value = None
        req = OperatorCreateRequest(**valid_operator_payload)

        with pytest.raises(HTTPException) as exc:
            await operator_service.create_operator(req)

        assert exc.value.status_code == 400
        assert "does not exist" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operator_service.user_repository.get_user_by_identifier")
    async def test_get_operator_by_id_not_found_raises_404(self, mock_get_by_identifier):
        mock_get_by_identifier.return_value = None

        with pytest.raises(HTTPException) as exc:
            await operator_service.get_operator_by_id("usr_nonexistent")

        assert exc.value.status_code == 404
        assert "Operator account not found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operator_service.user_repository.get_user_by_identifier")
    async def test_get_operator_by_id_non_operator_role_raises_404(
        self, mock_get_by_identifier, sample_operator_document
    ):
        sample_operator_document.role = UserRole.ADMIN
        mock_get_by_identifier.return_value = sample_operator_document

        with pytest.raises(HTTPException) as exc:
            await operator_service.get_operator_by_id("usr_admin123")

        assert exc.value.status_code == 404
        assert "Operator account not found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operator_service.user_repository.update_user")
    @patch("app.services.v1.admin.operator_service.user_repository.get_user_by_identifier")
    async def test_rotate_operator_password_success(
        self, mock_get_by_identifier, mock_update_user, sample_operator_document
    ):
        sample_operator_document.current_refresh_jti = "old-session-token"
        mock_get_by_identifier.return_value = sample_operator_document
        mock_update_user.return_value = sample_operator_document

        res = await operator_service.rotate_operator_password(sample_operator_document.user_public_id)

        assert res.user_public_id == sample_operator_document.user_public_id
        assert len(res.generated_password) == 12
        assert sample_operator_document.current_refresh_jti is None
        mock_update_user.assert_called_once()


