from unittest.mock import AsyncMock, patch

import pytest
from beanie import PydanticObjectId

from app.repository.v1.operation_repository import operation_repository


class TestOperationRepositoryUnit:
    """Unit tests for OperationRepository MongoDB operations."""

    @pytest.mark.asyncio
    @patch("app.models.operation.Operation.find_one", new_callable=AsyncMock)
    async def test_get_operation_by_identifier_queries_beanie(
        self, mock_find_one, sample_operation_document
    ):
        mock_find_one.return_value = sample_operation_document

        result = await operation_repository.get_operation_by_identifier("op_stitch_001")

        assert result is not None
        assert result.name == "Sleeve Stitching"
        assert result.operation_public_id == "op_stitch_001"
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.operation.Operation.find_one", new_callable=AsyncMock)
    async def test_get_operation_by_identifier_with_public_id(
        self, mock_find_one, sample_operation_document
    ):
        mock_find_one.return_value = sample_operation_document

        result = await operation_repository.get_operation_by_identifier("op_stitch_001")

        assert result is not None
        assert result.operation_public_id == "op_stitch_001"
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.operation.Operation.find_one", new_callable=AsyncMock)
    @patch("app.models.operation.Operation.get", new_callable=AsyncMock)
    async def test_get_operation_by_identifier_fallback_to_object_id(
        self, mock_get, mock_find_one, sample_operation_document
    ):
        mock_find_one.return_value = None
        mock_get.return_value = sample_operation_document

        op_oid = "60c72b2f9b1d8b2a3c8e4f66"
        result = await operation_repository.get_operation_by_identifier(op_oid)

        assert result is not None
        assert result.name == "Sleeve Stitching"
        mock_get.assert_called_once_with(PydanticObjectId(op_oid))

    @pytest.mark.asyncio
    @patch("app.models.operation.Operation.find_one", new_callable=AsyncMock)
    async def test_get_operation_by_name_and_article(
        self, mock_find_one, sample_operation_document
    ):
        mock_find_one.return_value = sample_operation_document

        article_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99")
        result = await operation_repository.get_operation_by_name_and_article(
            "Sleeve Stitching", article_id
        )

        assert result is not None
        assert result.code == "OP-STITCH-01"
        mock_find_one.assert_called_once()