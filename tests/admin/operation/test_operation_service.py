from unittest.mock import patch

import pytest
from app.schemas.v1.operation import OperationCreateRequest
from app.services.v1.admin.operation_service import operation_service
from fastapi import HTTPException


class TestOperationServiceUnit:
    """Unit tests for OperationService business logic."""

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_name")
    async def test_create_operation_duplicate_name_raises_400(self, mock_get_name, valid_operation_payload, sample_operation_document):
        mock_get_name.return_value = sample_operation_document
        req = OperationCreateRequest(**valid_operation_payload)

        with pytest.raises(HTTPException) as exc:
            await operation_service.create_operation(req)

        assert exc.value.status_code == 400
        assert "already exists" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_name")
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_code")
    @patch("app.services.v1.admin.operation_service.department_repository.get_department_by_id")
    async def test_create_operation_nonexistent_department_raises_400(
        self, mock_get_dept, mock_get_code, mock_get_name, valid_operation_payload
    ):
        mock_get_name.return_value = None
        mock_get_code.return_value = None
        mock_get_dept.return_value = None  # Department does not exist
        req = OperationCreateRequest(**valid_operation_payload)

        with pytest.raises(HTTPException) as exc:
            await operation_service.create_operation(req)

        assert exc.value.status_code == 400
        assert "does not exist" in exc.value.detail

    @pytest.mark.asyncio
    async def test_get_operation_by_id_invalid_objectid_raises_400(self):
        with pytest.raises(HTTPException) as exc:
            await operation_service.get_operation_by_id("invalid-hex-id")

        assert exc.value.status_code == 400
        assert "Invalid operation ID format" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_id")
    async def test_get_operation_by_id_not_found_raises_404(self, mock_get_by_id):
        mock_get_by_id.return_value = None

        with pytest.raises(HTTPException) as exc:
            await operation_service.get_operation_by_id("60c72b2f9b1d8b2a3c8e4f66")

        assert exc.value.status_code == 404
        assert "Operation not found" in exc.value.detail