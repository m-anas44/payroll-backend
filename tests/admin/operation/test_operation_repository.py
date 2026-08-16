import pytest
from unittest.mock import patch, AsyncMock
from beanie import PydanticObjectId

from app.repository.v1.operation_repository import operation_repository


class TestOperationRepositoryUnit:
    """Unit tests for OperationRepository MongoDB operations."""

    @pytest.mark.asyncio
    @patch("app.models.operation.Operation.get")
    async def test_get_operation_by_id_queries_beanie(self, mock_get, sample_operation_document):
        mock_get.return_value = sample_operation_document

        op_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f66")
        result = await operation_repository.get_operation_by_id(op_id)

        assert result.name == "Sleeve Stitching"
        mock_get.assert_called_once_with(op_id)

    @pytest.mark.asyncio
    @patch("app.models.operation.Operation.find_one", new_callable=AsyncMock)
    async def test_get_operation_by_name_queries_beanie(self, mock_find_one, sample_operation_document):
        mock_find_one.return_value = sample_operation_document

        result = await operation_repository.get_operation_by_name("Sleeve Stitching")

        assert result.code == "OP-STITCH-01"
        mock_find_one.assert_called_once()