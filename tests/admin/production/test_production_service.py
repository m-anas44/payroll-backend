from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from beanie import PydanticObjectId
from fastapi import HTTPException

from app.models.production_entry import ProductionEntry
from app.schemas.index import ProductionStatus, UserRole, WorkerStatus
from app.schemas.v1.production import (
    ProductionCreateRequest,
    ProductionStatusUpdateRequest,
    ProductionUpdateRequest,
)
from app.services.v1.admin.production_service import production_service


class TestProductionServiceUnit:
    """Unit tests for ProductionService business logic and exception handling."""

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.worker_repository.get_worker_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_identifier", new_callable=AsyncMock)
    async def test_create_entry_department_not_found_raises_400(
        self, mock_get_dept, mock_get_worker, valid_production_payload, sample_admin_user
    ):
        mock_get_dept.return_value = None
        req = ProductionCreateRequest(**valid_production_payload)

        with pytest.raises(HTTPException) as exc:
            await production_service.create_entry(req, sample_admin_user)

        assert exc.value.status_code == 400
        assert "Department" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.worker_repository.get_worker_by_identifier", new_callable=AsyncMock)
    async def test_create_entry_article_not_found_raises_400(
        self, mock_get_worker, mock_get_dept, mock_get_art, valid_production_payload, sample_admin_user
    ):
        mock_get_dept.return_value = MagicMock(id=PydanticObjectId())
        mock_get_art.return_value = None
        req = ProductionCreateRequest(**valid_production_payload)

        with pytest.raises(HTTPException) as exc:
            await production_service.create_entry(req, sample_admin_user)

        assert exc.value.status_code == 400
        assert "Article" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.worker_repository.get_worker_by_identifier", new_callable=AsyncMock)
    async def test_create_entry_operation_not_found_raises_400(
        self, mock_get_worker, mock_get_dept, mock_get_art, mock_get_op, valid_production_payload, sample_admin_user
    ):
        mock_get_dept.return_value = MagicMock(id=PydanticObjectId())
        mock_get_art.return_value = MagicMock(id=PydanticObjectId())
        mock_get_op.return_value = None
        req = ProductionCreateRequest(**valid_production_payload)

        with pytest.raises(HTTPException) as exc:
            await production_service.create_entry(req, sample_admin_user)

        assert exc.value.status_code == 400
        assert "Operation" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.worker_repository.get_worker_by_identifier", new_callable=AsyncMock)
    async def test_create_entry_no_rate_found_raises_400(
        self, mock_get_worker, mock_get_dept, mock_get_art, mock_get_op, mock_get_rate, valid_production_payload, sample_admin_user
    ):
        mock_get_dept.return_value = MagicMock(id=PydanticObjectId())
        art_id = PydanticObjectId()
        mock_get_art.return_value = MagicMock(id=art_id, article_number="ART-001")
        mock_op = MagicMock(id=PydanticObjectId(), article_id=art_id)
        mock_op.name = "Stitching"
        mock_get_op.return_value = mock_op
        mock_get_rate.return_value = None
        req = ProductionCreateRequest(**valid_production_payload)

        with pytest.raises(HTTPException) as exc:
            await production_service.create_entry(req, sample_admin_user)

        assert exc.value.status_code == 400
        assert "No active rate found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.production_repository.get_entry_by_identifier", new_callable=AsyncMock)
    async def test_get_entry_by_id_not_found_raises_404(self, mock_get):
        mock_get.return_value = None

        with pytest.raises(HTTPException) as exc:
            await production_service.get_entry_by_id("prod_nonexistent")

        assert exc.value.status_code == 404
        assert "not found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.production_repository.get_entry_by_identifier", new_callable=AsyncMock)
    async def test_update_entry_not_found_raises_404(self, mock_get):
        mock_get.return_value = None

        payload = ProductionUpdateRequest(quantity=Decimal(100))
        with pytest.raises(HTTPException) as exc:
            await production_service.update_entry("prod_nonexistent", payload)

        assert exc.value.status_code == 404

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_service.auto_reconcile_for_production", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.production_repository.delete_entry", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.production_repository.get_entry_by_identifier", new_callable=AsyncMock)
    async def test_delete_entry_success(
        self, mock_get, mock_delete, mock_reconcile, sample_production_document
    ):
        mock_get.return_value = sample_production_document
        res = await production_service.delete_entry("prod_test12345")
        assert "deleted successfully" in res["message"]
        mock_delete.assert_awaited_once_with(sample_production_document)

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.production_repository.update_bulk_status", new_callable=AsyncMock)
    async def test_update_bulk_status_success(
        self, mock_bulk_update
    ):
        mock_bulk_update.return_value = 1

        payload = ProductionStatusUpdateRequest(status=ProductionStatus.APPROVED, entryIds=["prod_test12345"])
        res = await production_service.update_bulk_status(payload)

        assert "Successfully updated status" in res["message"]
        mock_bulk_update.assert_awaited_once()
