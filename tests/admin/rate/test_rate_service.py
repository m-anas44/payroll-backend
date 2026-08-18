import pytest
from unittest.mock import patch, MagicMock
from datetime import date
from fastapi import HTTPException

from app.schemas.v1.rate import RateCreateRequest
from app.services.v1.rate_service import rate_service


class TestRateServiceUnit:
    """Unit tests for RateService business logic & rate revisions."""

    @pytest.mark.asyncio
    @patch("app.services.v1.rate_service.department_repository.get_department_by_id")
    async def test_create_rate_nonexistent_department_raises_400(self, mock_get_dept, valid_rate_payload):
        mock_get_dept.return_value = None
        req = RateCreateRequest(**valid_rate_payload)

        with pytest.raises(HTTPException) as exc:
            await rate_service.create_or_revise_rate(req)

        assert exc.value.status_code == 400
        assert "does not exist" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.rate_service.department_repository.get_department_by_id")
    @patch("app.services.v1.rate_service.article_repository.get_article_by_id")
    @patch("app.services.v1.rate_service.operation_repository.get_operation_by_id")
    @patch("app.services.v1.rate_service.rate_repository.get_active_rate_for_operation")
    async def test_create_rate_revision_earlier_than_active_rate_raises_400(
        self, mock_get_active_rate, mock_get_op, mock_get_art, mock_get_dept, valid_rate_payload, sample_rate_document
    ):
        mock_get_dept.return_value = MagicMock()
        mock_get_art.return_value = MagicMock()

        mock_op = MagicMock()
        mock_op.department_id = sample_rate_document.department_id
        mock_op.article_id = sample_rate_document.article_id
        mock_get_op.return_value = mock_op

        # Active rate effectiveFrom = 2024-01-01
        sample_rate_document.effective_from = date(2024, 1, 1)
        mock_get_active_rate.return_value = sample_rate_document

        # Attempt to insert new rate with effectiveFrom = 2023-12-01 (before active rate)
        payload = valid_rate_payload.copy()
        payload["effectiveFrom"] = "2023-12-01"
        req = RateCreateRequest(**payload)

        with pytest.raises(HTTPException) as exc:
            await rate_service.create_or_revise_rate(req)

        assert exc.value.status_code == 400
        assert "must be after current active rate" in exc.value.detail

    @pytest.mark.asyncio
    async def test_get_rate_by_id_invalid_objectid_raises_400(self):
        with pytest.raises(HTTPException) as exc:
            await rate_service.get_rate_by_id("invalid-hex-id")

        assert exc.value.status_code == 400
        assert "Invalid rateId format" in exc.value.detail