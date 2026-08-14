import pytest
from unittest.mock import patch
from fastapi import HTTPException

from app.schemas.v1.department import DepartmentCreateRequest
from app.services.v1.department_service import department_service


class TestDepartmentServiceUnit:
    """Unit tests for DepartmentService business logic."""

    @pytest.mark.asyncio
    @patch("app.services.v1.department_service.department_repository.get_department_by_name")
    async def test_create_department_duplicate_name_raises_400(self, mock_get_name, valid_department_payload, sample_department_document):
        mock_get_name.return_value = sample_department_document
        req = DepartmentCreateRequest(**valid_department_payload)

        with pytest.raises(HTTPException) as exc:
            await department_service.create_department(req)

        assert exc.value.status_code == 400
        assert "already exists" in exc.value.detail

    @pytest.mark.asyncio
    async def test_get_department_by_id_invalid_objectid_raises_400(self):
        with pytest.raises(HTTPException) as exc:
            await department_service.get_department_by_id("invalid-hex-id")

        assert exc.value.status_code == 400
        assert "Invalid department ID format" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.department_service.department_repository.get_department_by_id")
    async def test_get_department_by_id_not_found_raises_404(self, mock_get_by_id):
        mock_get_by_id.return_value = None

        with pytest.raises(HTTPException) as exc:
            await department_service.get_department_by_id("60c72b2f9b1d8b2a3c8e4f99")

        assert exc.value.status_code == 404
        assert "Department not found" in exc.value.detail