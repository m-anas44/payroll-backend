from unittest.mock import AsyncMock, patch

from app.schemas.v1.department import (
    DepartmentCreateRequest,
    DepartmentListResponse,
    DepartmentUpdateRequest,
)
from app.services.v1.admin.department_service import department_service
from fastapi import HTTPException, status
import pytest


class TestDepartmentServiceUnit:

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_repository.get_department_by_name")
    @patch("app.services.v1.admin.department_service.department_repository.get_department_by_code")
    @patch("app.services.v1.admin.department_service.department_repository.create_department")
    async def test_create_department_success(
        self, mock_create, mock_get_code, mock_get_name, valid_department_payload, sample_department_model
    ):
        mock_get_name.return_value = None
        mock_get_code.return_value = None
        mock_create.return_value = sample_department_model

        req = DepartmentCreateRequest(**valid_department_payload)
        result = await department_service.create_department(req)

        assert result.name == "Engineering"
        assert result.department_public_id == "dep_test12345678901234567"
        mock_create.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_repository.get_department_by_name")
    async def test_create_department_duplicate_name_raises_400(
        self, mock_get_by_name, valid_department_payload, sample_department_model
    ):
        mock_get_by_name.return_value = sample_department_model
        req = DepartmentCreateRequest(**valid_department_payload)

        with pytest.raises(HTTPException) as exc:
            await department_service.create_department(req)

        assert exc.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "already exists" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_repository.get_department_by_name")
    @patch("app.services.v1.admin.department_service.department_repository.get_department_by_code")
    async def test_create_department_duplicate_code_raises_400(
        self, mock_get_by_code, mock_get_by_name, valid_department_payload, sample_department_model
    ):
        mock_get_by_name.return_value = None
        mock_get_by_code.return_value = sample_department_model
        req = DepartmentCreateRequest(**valid_department_payload)

        with pytest.raises(HTTPException) as exc:
            await department_service.create_department(req)

        assert exc.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "code" in exc.value.detail.lower()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_repository.get_department_by_identifier")
    async def test_get_department_by_id_success(
        self, mock_get_by_identifier, sample_department_model
    ):
        mock_get_by_identifier.return_value = sample_department_model
        result = await department_service.get_department_by_id("dep_test12345678901234567")

        assert result.department_public_id == "dep_test12345678901234567"
        assert result.name == "Engineering"

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_repository.get_department_by_identifier")
    async def test_get_department_by_id_not_found_raises_404(
        self, mock_get_by_identifier, mock_object_id
    ):
        mock_get_by_identifier.return_value = None

        with pytest.raises(HTTPException) as exc:
            await department_service.get_department_by_id(mock_object_id)

        assert exc.value.status_code == status.HTTP_404_NOT_FOUND
        assert "not found" in exc.value.detail.lower()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_repository.count_departments")
    @patch("app.services.v1.admin.department_service.department_repository.get_departments")
    async def test_get_departments_paginated_success(
        self, mock_get_depts, mock_count, sample_department_model
    ):
        mock_get_depts.return_value = [sample_department_model]
        mock_count.return_value = 1

        result = await department_service.get_departments(page=1, limit=10)

        assert isinstance(result, DepartmentListResponse)
        assert result.total == 1
        assert len(result.items) == 1
        assert result.items[0].name == "Engineering"
        assert result.items[0].department_public_id == "dep_test12345678901234567"

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_repository.get_department_by_identifier")
    @patch("app.services.v1.admin.department_service.department_repository.get_department_by_name")
    @patch("app.services.v1.admin.department_service.department_repository.get_department_by_code")
    async def test_update_department_success(
        self, mock_get_code, mock_get_name, mock_get_ident, sample_department_model
    ):
        mock_get_ident.return_value = sample_department_model
        mock_get_name.return_value = None
        mock_get_code.return_value = None
        sample_department_model.save = AsyncMock(return_value=sample_department_model)

        req = DepartmentUpdateRequest(name="New Name", description="New Desc")
        result = await department_service.update_department("dep_test12345678901234567", req)

        assert result.department_public_id == "dep_test12345678901234567"

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_repository.get_department_by_identifier")
    async def test_update_department_not_found_raises_404(self, mock_get_ident):
        mock_get_ident.return_value = None

        req = DepartmentUpdateRequest(name="New Name")
        with pytest.raises(HTTPException) as exc:
            await department_service.update_department("dep_nonexistent", req)

        assert exc.value.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_repository.delete_department")
    @patch("app.services.v1.admin.department_service.department_repository.get_department_by_identifier")
    async def test_delete_department_success(
        self, mock_get_by_identifier, mock_delete, sample_department_model, mock_object_id
    ):
        mock_get_by_identifier.return_value = sample_department_model

        result = await department_service.delete_department(mock_object_id)

        assert "deleted successfully" in result["message"]
        mock_delete.assert_called_once_with(sample_department_model)

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_repository.get_department_by_identifier")
    async def test_delete_department_not_found_raises_404(self, mock_get_by_identifier):
        mock_get_by_identifier.return_value = None

        with pytest.raises(HTTPException) as exc:
            await department_service.delete_department("dep_nonexistent")

        assert exc.value.status_code == status.HTTP_404_NOT_FOUND