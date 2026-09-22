from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from beanie import PydanticObjectId

from app.models.rate import Rate
from app.repository.v1.rate_repository import rate_repository


class TestRateRepositoryUnit:
    """Unit tests for RateRepository MongoDB operations."""

    @pytest.mark.asyncio
    @patch("app.models.rate.Rate.find_one", new_callable=AsyncMock)
    async def test_get_rate_by_public_id_queries_beanie(
        self, mock_find_one, sample_rate_document
    ):
        mock_find_one.return_value = sample_rate_document

        result = await rate_repository.get_rate_by_public_id("rat_001_stitch")

        assert result is not None
        assert result.rate_public_id == "rat_001_stitch"
        assert result.amount == sample_rate_document.amount
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.rate.Rate.find_one", new_callable=AsyncMock)
    async def test_get_rate_by_identifier_with_public_id(
        self, mock_find_one, sample_rate_document
    ):
        mock_find_one.return_value = sample_rate_document

        result = await rate_repository.get_rate_by_identifier("rat_001_stitch")

        assert result is not None
        assert result.rate_public_id == "rat_001_stitch"
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.rate.Rate.find_one", new_callable=AsyncMock)
    @patch("app.models.rate.Rate.get", new_callable=AsyncMock)
    async def test_get_rate_by_identifier_fallback_to_object_id(
        self, mock_get, mock_find_one, sample_rate_document
    ):
        mock_find_one.return_value = None
        mock_get.return_value = sample_rate_document

        rate_oid = "60c72b2f9b1d8b2a3c8e4f55"
        result = await rate_repository.get_rate_by_identifier(rate_oid)

        assert result is not None
        assert result.amount == sample_rate_document.amount
        mock_get.assert_called_once_with(PydanticObjectId(rate_oid))

    @pytest.mark.asyncio
    @patch("app.models.rate.Rate.get", new_callable=AsyncMock)
    async def test_get_rate_by_id(self, mock_get, sample_rate_document):
        mock_get.return_value = sample_rate_document
        oid = PydanticObjectId()
        result = await rate_repository.get_rate_by_id(oid)
        assert result is not None
        mock_get.assert_called_once_with(oid)

    @pytest.mark.asyncio
    @patch("app.models.rate.Rate.find")
    async def test_get_rates_by_ids(self, mock_find, sample_rate_document):
        empty_res = await rate_repository.get_rates_by_ids([])
        assert empty_res == []

        mock_find.return_value.to_list = AsyncMock(return_value=[sample_rate_document])
        res = await rate_repository.get_rates_by_ids([sample_rate_document.id])
        assert len(res) == 1

    @pytest.mark.asyncio
    @patch("app.models.rate.Rate.find_one", new_callable=AsyncMock)
    async def test_get_active_rate_for_article_operation_queries_beanie(
        self, mock_find_one, sample_rate_document
    ):
        mock_find_one.return_value = sample_rate_document

        art_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f77")
        op_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f66")

        result = await rate_repository.get_active_rate_for_article_operation(
            article_id=art_id, operation_id=op_id
        )

        assert result is not None
        assert result.amount == sample_rate_document.amount
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.rate.Rate.find_one", new_callable=AsyncMock)
    async def test_get_effective_rate_on_date_queries_beanie(
        self, mock_find_one, sample_rate_document
    ):
        mock_find_one.return_value = sample_rate_document

        art_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f77")
        op_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f66")
        target_date = datetime(2026, 1, 15, tzinfo=UTC)

        result = await rate_repository.get_effective_rate_on_date(
            article_id=art_id, operation_id=op_id, target_date=target_date
        )

        assert result is not None
        assert result.amount == sample_rate_document.amount
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch.object(Rate, "insert", new_callable=AsyncMock)
    async def test_create_rate(self, mock_insert, sample_rate_document):
        mock_insert.return_value = sample_rate_document
        res = await rate_repository.create_rate(sample_rate_document)
        assert res.rate_public_id == sample_rate_document.rate_public_id

    @pytest.mark.asyncio
    @patch.object(Rate, "save", new_callable=AsyncMock)
    async def test_update_rate(self, mock_save, sample_rate_document):
        mock_save.return_value = sample_rate_document
        res = await rate_repository.update_rate(sample_rate_document)
        assert res.rate_public_id == sample_rate_document.rate_public_id

    @pytest.mark.asyncio
    @patch.object(Rate, "delete", new_callable=AsyncMock)
    async def test_delete_rate(self, mock_delete, sample_rate_document):
        await rate_repository.delete_rate(sample_rate_document)
        mock_delete.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.rate.Rate.find")
    async def test_delete_rates_by_operation(self, mock_find):
        mock_find.return_value.delete = AsyncMock(return_value=MagicMock(deleted_count=2))
        deleted = await rate_repository.delete_rates_by_operation(PydanticObjectId())
        assert deleted == 2