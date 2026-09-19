from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException

from app.schemas.v1.operation import OperationCreateRequest
from app.services.v1.admin.operation_service import operation_service


class TestOperationServiceUnit:
    """Unit tests for OperationService business logic."""

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_name_and_department")
    async def test_create_operation_duplicate_name_in_department_raises_400(
        self, mock_get_name_dept, mock_get_dept, valid_operation_payload, sample_operation_document
    ):
        mock_get_dept.return_value = AsyncMock(id=sample_operation_document.department_id, name="Assembly")
        mock_get_name_dept.return_value = sample_operation_document
        req = OperationCreateRequest(**valid_operation_payload)

        with pytest.raises(HTTPException) as exc:
            await operation_service.create_operation(req)

        assert exc.value.status_code == 400
        assert "already exists in this department" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.department_repository.get_department_by_id")
    async def test_create_operation_nonexistent_department_raises_400(
        self, mock_get_dept, valid_operation_payload
    ):
        mock_get_dept.return_value = None
        req = OperationCreateRequest(**valid_operation_payload)

        with pytest.raises(HTTPException) as exc:
            await operation_service.create_operation(req)

        assert exc.value.status_code == 400
        assert "does not exist" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_identifier")
    async def test_get_operation_by_id_not_found_raises_404(self, mock_get_by_identifier):
        mock_get_by_identifier.return_value = None

        with pytest.raises(HTTPException) as exc:
            await operation_service.get_operation_by_id("op_nonexistent")

        assert exc.value.status_code == 404
        assert "Operation 'op_nonexistent' not found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_identifier")
    async def test_get_operation_by_id_success(
        self, mock_get_by_identifier, mock_get_dept, sample_operation_document
    ):
        mock_get_by_identifier.return_value = sample_operation_document
        mock_get_dept.return_value = AsyncMock(name="Assembly")

        res = await operation_service.get_operation_by_id("op_stitch_001")

        assert res.operation_public_id == "op_stitch_001"
        assert res.name == "Sleeve Stitching"
        assert res.department_name == "Assembly"
        assert not hasattr(res, "_id")