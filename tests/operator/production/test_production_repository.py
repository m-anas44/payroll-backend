import pytest
from unittest.mock import patch
from beanie import PydanticObjectId

from app.repository.v1.production_repository import production_repository


class TestProductionRepositoryUnit:
    """Unit tests for ProductionRepository MongoDB operations."""

    @pytest.mark.asyncio
    @patch("app.models.production_entry.ProductionEntry.get")
    async def test_get_entry_by_id_queries_beanie(self, mock_get, sample_production_document):
        mock_get.return_value = sample_production_document

        entry_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f44")
        result = await production_repository.get_entry_by_id(entry_id)

        assert result.quantity == sample_production_document.quantity
        mock_get.assert_called_once_with(entry_id)