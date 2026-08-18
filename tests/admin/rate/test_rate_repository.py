import pytest
from unittest.mock import patch
from beanie import PydanticObjectId

from app.repository.v1.rate_repository import rate_repository


class TestRateRepositoryUnit:
    """Unit tests for RateRepository MongoDB operations."""

    @pytest.mark.asyncio
    @patch("app.models.rate.Rate.get")
    async def test_get_rate_by_id_queries_beanie(self, mock_get, sample_rate_document):
        mock_get.return_value = sample_rate_document

        rate_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f55")
        result = await rate_repository.get_rate_by_id(rate_id)

        assert result.amount == sample_rate_document.amount
        mock_get.assert_called_once_with(rate_id)

    @pytest.mark.asyncio
    @patch("app.models.rate.Rate.find_one")
    async def test_get_active_rate_for_operation_queries_beanie(self, mock_find_one, sample_rate_document):
        mock_find_one.return_value = sample_rate_document

        dept_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99")
        art_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f77")
        op_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f66")

        result = await rate_repository.get_active_rate_for_operation(dept_id, art_id, op_id)

        assert result.amount == sample_rate_document.amount