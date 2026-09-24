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

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.production_repository.get_entry_by_identifier", new_callable=AsyncMock)
    async def test_update_entry_changing_article_raises_400(
        self, mock_get_entry, mock_get_article, sample_production_document
    ):
        mock_get_entry.return_value = sample_production_document
        different_article = MagicMock(id=PydanticObjectId())
        mock_get_article.return_value = different_article

        payload = ProductionUpdateRequest(articlePublicId="art_different")
        with pytest.raises(HTTPException) as exc:
            await production_service.update_entry("prod_test12345", payload)

        assert exc.value.status_code == 400
        assert "Article cannot be changed once production is recorded." in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.production_repository.get_entry_by_identifier", new_callable=AsyncMock)
    async def test_update_entry_changing_operation_raises_400(
        self, mock_get_entry, mock_get_op, sample_production_document
    ):
        mock_get_entry.return_value = sample_production_document
        different_op = MagicMock(id=PydanticObjectId())
        mock_get_op.return_value = different_op

        payload = ProductionUpdateRequest(operationPublicId="op_different")
        with pytest.raises(HTTPException) as exc:
            await production_service.update_entry("prod_test12345", payload)

        assert exc.value.status_code == 400
        assert "Operation cannot be changed once production is recorded." in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_service.auto_reconcile_for_production", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.production_repository.update_entry", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.production_repository.get_entry_by_identifier", new_callable=AsyncMock)
    async def test_update_entry_same_article_op_allows_pieces_and_notes_update(
        self,
        mock_get_entry,
        mock_get_article,
        mock_get_op,
        mock_get_rate,
        mock_update_entry,
        mock_reconcile,
        sample_production_document,
    ):
        mock_get_entry.return_value = sample_production_document
        mock_get_article.return_value = MagicMock(id=sample_production_document.article_id)
        mock_get_op.return_value = MagicMock(id=sample_production_document.operation_id, required_workers=1)
        mock_get_rate.return_value = MagicMock(id=PydanticObjectId(), amount=Decimal("30.00"))
        mock_update_entry.side_effect = lambda e: e

        with patch.object(production_service, "_to_enriched_response", new_callable=AsyncMock) as mock_enriched:
            mock_enriched.return_value = MagicMock(quantity=Decimal(80), notes="Adjusted pieces")

            payload = ProductionUpdateRequest(
                articlePublicId="art_same",
                operationPublicId="op_same",
                quantity=Decimal(80),
                notes="Adjusted pieces",
            )
            res = await production_service.update_entry("prod_test12345", payload)

            assert sample_production_document.quantity == Decimal(80)
            assert sample_production_document.notes == "Adjusted pieces"
            assert sample_production_document.total_amount == Decimal("2400.00")
            mock_update_entry.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_service.auto_reconcile_for_production", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.production_repository.update_entry", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.production_repository.get_entry_by_identifier", new_callable=AsyncMock)
    async def test_update_entry_group_task_pieces_splits_equally_across_workers(
        self,
        mock_get_entry,
        mock_get_rate,
        mock_update_entry,
        mock_reconcile,
        sample_production_document,
    ):
        from app.models.production_entry import ProductionWorkerEntry
        w1_id = PydanticObjectId()
        w2_id = PydanticObjectId()
        w3_id = PydanticObjectId()

        sample_production_document.is_group_task = True
        sample_production_document.total_group_quantity = Decimal(60)
        sample_production_document.quantity = Decimal(60)
        sample_production_document.workers = [
            ProductionWorkerEntry(workerId=w1_id, quantity=Decimal(20), effectiveRate=Decimal("10.00"), earnedAmount=Decimal("200.00")),
            ProductionWorkerEntry(workerId=w2_id, quantity=Decimal(20), effectiveRate=Decimal("10.00"), earnedAmount=Decimal("200.00")),
            ProductionWorkerEntry(workerId=w3_id, quantity=Decimal(20), effectiveRate=Decimal("10.00"), earnedAmount=Decimal("200.00")),
        ]
        sample_production_document.total_amount = Decimal("600.00")
        mock_get_entry.return_value = sample_production_document
        mock_get_rate.return_value = MagicMock(id=PydanticObjectId(), amount=Decimal("10.00"))
        mock_update_entry.side_effect = lambda e: e

        with patch.object(production_service, "_to_enriched_response", new_callable=AsyncMock) as mock_enriched:
            mock_enriched.return_value = MagicMock()

            # Update pieces from 60 to 90
            payload = ProductionUpdateRequest(quantity=Decimal(90))
            await production_service.update_entry("prod_test12345", payload)

            assert sample_production_document.quantity == Decimal(90)
            assert sample_production_document.total_group_quantity == Decimal(90)
            assert len(sample_production_document.workers) == 3
            assert sample_production_document.workers[0].quantity == Decimal(30)
            assert sample_production_document.workers[1].quantity == Decimal(30)
            assert sample_production_document.workers[2].quantity == Decimal(30)
            assert sample_production_document.total_amount == Decimal("900.00")

