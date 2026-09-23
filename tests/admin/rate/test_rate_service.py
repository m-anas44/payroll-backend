from datetime import UTC, date, datetime
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from beanie import PydanticObjectId
from fastapi import HTTPException

from app.schemas.index import RateStatus
from app.schemas.v1.rate import RateCreateRequest, RateUpdateRequest
from app.services.v1.admin.rate_service import rate_service


class TestRateServiceUnit:
    """Unit tests for RateService business logic, revisions, and exception handling."""

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.rate_service.article_repository.get_article_by_identifier")
    async def test_create_rate_nonexistent_article_raises_404(
        self, mock_get_article, valid_rate_payload
    ):
        mock_get_article.return_value = None
        req = RateCreateRequest(**valid_rate_payload)

        with pytest.raises(HTTPException) as exc:
            await rate_service.create_or_revise_rate(req)

        assert exc.value.status_code == 404
        assert "Article" in exc.value.detail
        assert "does not exist" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.rate_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.rate_service.operation_repository.get_operation_by_identifier")
    async def test_create_rate_nonexistent_operation_raises_404(
        self, mock_get_op, mock_get_article, valid_rate_payload
    ):
        mock_art = MagicMock()
        mock_art.id = PydanticObjectId()
        mock_get_article.return_value = mock_art
        mock_get_op.return_value = None
        req = RateCreateRequest(**valid_rate_payload)

        with pytest.raises(HTTPException) as exc:
            await rate_service.create_or_revise_rate(req)

        assert exc.value.status_code == 404
        assert "Operation" in exc.value.detail
        assert "does not exist" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.rate_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.rate_service.operation_repository.get_operation_by_identifier")
    async def test_create_rate_operation_mismatch_raises_400(
        self, mock_get_op, mock_get_article, valid_rate_payload
    ):
        mock_art = MagicMock()
        mock_art.id = PydanticObjectId()
        mock_art.article_number = "ART-101"
        mock_get_article.return_value = mock_art

        mock_op = MagicMock()
        mock_op.id = PydanticObjectId()
        mock_op.article_id = PydanticObjectId()
        mock_op.name = "Hemming"
        mock_get_op.return_value = mock_op

        req = RateCreateRequest(**valid_rate_payload)

        with pytest.raises(HTTPException) as exc:
            await rate_service.create_or_revise_rate(req)

        assert exc.value.status_code == 400
        assert "does not belong to article" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.rate_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.rate_service.operation_repository.get_operation_by_identifier")
    @patch("app.services.v1.admin.rate_service.rate_repository.get_active_rate_for_article_operation")
    async def test_create_rate_revision_supersedes_active_rate(
        self,
        mock_get_active_rate,
        mock_get_op,
        mock_get_article,
        valid_rate_payload,
        sample_rate_document,
    ):
        mock_article = MagicMock()
        mock_article.id = sample_rate_document.article_id
        mock_article.article_public_id = "art_derby_101"
        mock_article.article_number = "ART-1011"

        mock_operation = MagicMock()
        mock_operation.id = sample_rate_document.operation_id
        mock_operation.article_id = sample_rate_document.article_id
        mock_operation.operation_public_id = "op_stitch_001"
        mock_operation.name = "Sleeve Stitching"
        mock_operation.code = "OP-STITCH-01"

        mock_get_article.return_value = mock_article
        mock_get_op.return_value = mock_operation

        sample_rate_document.effective_from = datetime(2026, 1, 1, tzinfo=UTC)
        mock_get_active_rate.return_value = sample_rate_document

        payload = valid_rate_payload.copy()
        payload["effectiveFrom"] = "2026-02-01T00:00:00Z"
        req = RateCreateRequest(**payload)

        with patch("app.services.v1.admin.rate_service.rate_repository.update_rate", new_callable=AsyncMock) as mock_update, \
             patch("app.services.v1.admin.rate_service.rate_repository.create_rate", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = sample_rate_document
            resp = await rate_service.create_or_revise_rate(req)

            assert resp.amount == Decimal("25.50")
            assert resp.rate_public_id == sample_rate_document.rate_public_id
            assert mock_update.called

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.rate_service.rate_repository.get_rate_by_identifier")
    async def test_update_rate_inactive_or_expired_raises_400(self, mock_get_by_id, sample_rate_document):
        sample_rate_document.status = RateStatus.SUPERSEDED
        mock_get_by_id.return_value = sample_rate_document

        payload = RateUpdateRequest(amount=Decimal("30.00"), effective_from=datetime(2026, 2, 1, tzinfo=UTC))
        with pytest.raises(HTTPException) as exc:
            await rate_service.update_rate("rat_001_stitch", payload)

        assert exc.value.status_code == 400
        assert "Only active rates" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.rate_service.rate_repository.get_rate_by_identifier")
    async def test_update_rate_earlier_effective_date_raises_400(self, mock_get_by_id, sample_rate_document):
        sample_rate_document.status = RateStatus.ACTIVE
        sample_rate_document.effective_to = None
        sample_rate_document.effective_from = datetime(2026, 2, 1, tzinfo=UTC)
        mock_get_by_id.return_value = sample_rate_document

        payload = RateUpdateRequest(amount=Decimal("30.00"), effective_from=datetime(2026, 1, 1, tzinfo=UTC))
        with pytest.raises(HTTPException) as exc:
            await rate_service.update_rate("rat_001_stitch", payload)

        assert exc.value.status_code == 400
        assert "earlier than the current rate" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.rate_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.rate_service.operation_repository.get_operation_by_identifier")
    @patch("app.services.v1.admin.rate_service.rate_repository.create_rate")
    @patch("app.services.v1.admin.rate_service.rate_repository.update_rate")
    @patch("app.services.v1.admin.rate_service.rate_repository.get_rate_by_identifier")
    async def test_update_rate_success(
        self, mock_get_by_id, mock_update, mock_create, mock_get_op, mock_get_art, sample_rate_document
    ):
        sample_rate_document.status = RateStatus.ACTIVE
        sample_rate_document.effective_to = None
        sample_rate_document.effective_from = datetime(2026, 1, 1, tzinfo=UTC)
        mock_get_by_id.return_value = sample_rate_document
        mock_update.return_value = sample_rate_document
        mock_create.return_value = sample_rate_document

        mock_art = MagicMock()
        mock_art.article_public_id = "art_001"
        mock_art.article_number = "ART-001"

        mock_op = MagicMock()
        mock_op.operation_public_id = "op_001"
        mock_op.name = "Stitching"
        mock_op.code = "OP-001"

        mock_get_art.return_value = mock_art
        mock_get_op.return_value = mock_op

        payload = RateUpdateRequest(amount=Decimal("30.00"), effective_from=datetime(2026, 2, 1, tzinfo=UTC))
        res = await rate_service.update_rate("rat_001_stitch", payload)

        assert res.rate_public_id == sample_rate_document.rate_public_id
        mock_update.assert_called_once()
        mock_create.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.rate_service.article_repository.get_article_by_identifier")
    async def test_get_rates_article_not_found_raises_404(self, mock_get_art):
        mock_get_art.return_value = None
        with pytest.raises(HTTPException) as exc:
            await rate_service.get_rates(article_identifier="art_nonexistent")
        assert exc.value.status_code == 404

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.rate_service.operation_repository.get_operation_by_identifier")
    @patch("app.services.v1.admin.rate_service.article_repository.get_article_by_identifier")
    async def test_get_rates_operation_mismatch_raises_400(self, mock_get_art, mock_get_op):
        mock_art = MagicMock()
        mock_art.id = PydanticObjectId()
        mock_art.article_number = "ART-001"
        mock_get_art.return_value = mock_art

        mock_op = MagicMock()
        mock_op.id = PydanticObjectId()
        mock_op.article_id = PydanticObjectId()
        mock_op.name = "Stitching"
        mock_get_op.return_value = mock_op

        with pytest.raises(HTTPException) as exc:
            await rate_service.get_rates(article_identifier="art_001", operation_identifier="op_001")

        assert exc.value.status_code == 400
        assert "does not belong to article" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.rate_service.rate_repository.get_effective_rate_on_date")
    @patch("app.services.v1.admin.rate_service.operation_repository.get_operation_by_identifier")
    @patch("app.services.v1.admin.rate_service.article_repository.get_article_by_identifier")
    async def test_get_effective_rate_not_found_raises_404(self, mock_get_art, mock_get_op, mock_get_eff):
        art_id = PydanticObjectId()
        mock_art = MagicMock()
        mock_art.id = art_id
        mock_art.article_number = "ART-001"
        mock_get_art.return_value = mock_art

        mock_op = MagicMock()
        mock_op.id = PydanticObjectId()
        mock_op.article_id = art_id
        mock_op.name = "Stitching"
        mock_get_op.return_value = mock_op

        mock_get_eff.return_value = None

        with pytest.raises(HTTPException) as exc:
            await rate_service.get_effective_rate("art_001", "op_001")

        assert exc.value.status_code == 404
        assert "No active rate found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.rate_service.rate_repository.get_rate_by_identifier")
    async def test_get_rate_by_id_not_found_raises_404(self, mock_get_by_id):
        mock_get_by_id.return_value = None

        with pytest.raises(HTTPException) as exc:
            await rate_service.get_rate_by_id("rat_nonexistent")

        assert exc.value.status_code == 404
        assert "Rate record 'rat_nonexistent' not found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.rate_service.rate_repository.delete_rate")
    @patch("app.services.v1.admin.rate_service.rate_repository.get_rate_by_identifier")
    async def test_delete_rate_success(self, mock_get_by_id, mock_delete, sample_rate_document):
        mock_get_by_id.return_value = sample_rate_document
        mock_delete.return_value = None

        res = await rate_service.delete_rate("rat_001_stitch")
        assert "deleted successfully" in res["message"]
        mock_delete.assert_called_once_with(sample_rate_document)