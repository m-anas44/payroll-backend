from unittest.mock import patch

import pytest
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
    @patch("app.services.v1.admin.operator_service.department_repository.get_department_by_id")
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
    async def test_get_operator_by_id_invalid_objectid_raises_400(self):
        with pytest.raises(HTTPException) as exc:
            await operator_service.get_operator_by_id("invalid-hex-id")

        assert exc.value.status_code == 400
        assert "Invalid operator ID format" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operator_service.user_repository.get_user_by_id")
    async def test_get_operator_by_id_not_found_raises_404(self, mock_get_by_id):
        mock_get_by_id.return_value = None

        with pytest.raises(HTTPException) as exc:
            await operator_service.get_operator_by_id("60c72b2f9b1d8b2a3c8e4f11")

        assert exc.value.status_code == 404
        assert "Operator account not found" in exc.value.detail
