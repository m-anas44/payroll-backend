from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from app.schemas.v1.rate import RateCreateRequest
from app.services.v1.admin.rate_service import rate_service
from fastapi import HTTPException


class TestRateServiceUnit:
    """Unit tests for RateService business logic & rate revisions."""

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.rate_service.operation_repository.get_operation_by_id")
    async def test_create_rate_nonexistent_operation_raises_400(self, mock_get_op, valid_rate_payload):
        mock_get_op.return_value = None
        req = RateCreateRequest(**valid_rate_payload)

        with pytest.raises(HTTPException) as exc:
            await rate_service.create_or_revise_rate(req)

        assert exc.value.status_code == 400
        assert "does not exist" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.rate_service.operation_repository.get_operation_by_id")
    @patch("app.services.v1.admin.rate_service.rate_repository.get_active_rate_for_operation")
    async def test_create_rate_revision_supersedes_active_rate(
        self, mock_get_active_rate, mock_get_op, valid_rate_payload, sample_rate_document
    ):
        mock_get_op.return_value = MagicMock()
        sample_rate_document.effective_from = datetime(2024, 1, 1, tzinfo=timezone.utc)
        mock_get_active_rate.return_value = sample_rate_document

        payload = valid_rate_payload.copy()
        payload["effectiveFrom"] = "2024-02-01T00:00:00Z"
        req = RateCreateRequest(**payload)

        with patch("app.services.v1.admin.rate_service.rate_repository.update_rate") as mock_update, \
             patch("app.services.v1.admin.rate_service.rate_repository.create_rate") as mock_create:
            mock_create.return_value = sample_rate_document
            resp = await rate_service.create_or_revise_rate(req)
            assert resp.amount == Decimal("25.50")
            assert mock_update.called

    @pytest.mark.asyncio
    async def test_get_rate_by_id_invalid_objectid_raises_400(self):
        with pytest.raises(HTTPException) as exc:
            await rate_service.get_rate_by_id("invalid-hex-id")

        assert exc.value.status_code == 400
        assert "Invalid rateId format" in exc.value.detail