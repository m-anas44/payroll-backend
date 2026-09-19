from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from app.schemas.v1.rate import RateCreateRequest
from app.services.v1.admin.rate_service import rate_service


class TestRateServiceUnit:
    """Unit tests for RateService business logic & rate revisions."""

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
        mock_get_article.return_value = MagicMock()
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
    @patch("app.services.v1.admin.rate_service.rate_repository.get_active_rate_for_article_operation")
    async def test_create_rate_revision_supersedes_active_rate(
        self,
        mock_get_active_rate,
        mock_get_op,
        mock_get_article,
        valid_rate_payload,
        sample_rate_document,
    ):
        mock_article = MagicMock(id=sample_rate_document.article_id, article_public_id="art_derby_101", article_number="ART-1011")
        mock_operation = MagicMock(id=sample_rate_document.operation_id, operation_public_id="op_stitch_001", name="Sleeve Stitching", code="OP-STITCH-01")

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
    async def test_get_rate_by_id_not_found_raises_404(self, mock_get_by_id):
        mock_get_by_id.return_value = None

        with pytest.raises(HTTPException) as exc:
            await rate_service.get_rate_by_id("rat_nonexistent")

        assert exc.value.status_code == 404
        assert "Rate record 'rat_nonexistent' not found" in exc.value.detail