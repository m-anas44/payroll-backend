from unittest.mock import AsyncMock, patch

from app.models.operation import Operation
from app.repository.v1.operation_repository import operation_repository
from beanie import PydanticObjectId
import pytest


class TestOperationRepositoryUnit:
    """Unit tests for OperationRepository MongoDB operations."""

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
    async def test_get_operation_by_public_id(
        self, mock_find_one, sample_operation_document
    ):
        mock_find_one.return_value = sample_operation_document
        result = await operation_repository.get_operation_by_public_id("op_stitch_001")

        assert result is not None
        assert result.operation_public_id == "op_stitch_001"

    @pytest.mark.asyncio
    @patch("app.models.operation.Operation.get", new_callable=AsyncMock)
    async def test_get_operation_by_id(
        self, mock_get, sample_operation_document
    ):
        mock_get.return_value = sample_operation_document
        oid = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f66")
        result = await operation_repository.get_operation_by_id(oid)

        assert result is not None
        mock_get.assert_called_once_with(oid)

    @pytest.mark.asyncio
    @patch("app.models.operation.Operation.find_one", new_callable=AsyncMock)
    async def test_get_operation_by_name_and_article(
        self, mock_find_one, sample_operation_document
    ):
        mock_find_one.return_value = sample_operation_document

        article_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f77")
        result = await operation_repository.get_operation_by_name_and_article(
            "Sleeve Stitching", article_id
        )

        assert result is not None
        assert result.code == "OP-STITCH-01"
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.operation.Operation.find_one", new_callable=AsyncMock)
    async def test_get_operation_by_code_and_article(
        self, mock_find_one, sample_operation_document
    ):
        mock_find_one.return_value = sample_operation_document

        article_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f77")
        result = await operation_repository.get_operation_by_code_and_article(
            "OP-STITCH-01", article_id
        )

        assert result is not None
        assert result.code == "OP-STITCH-01"

    @pytest.mark.asyncio
    async def test_get_operations_by_identifiers_empty(self):
        result = await operation_repository.get_operations_by_identifiers([])
        assert result == []

    @pytest.mark.asyncio
    async def test_get_operations_by_ids_empty(self):
        result = await operation_repository.get_operations_by_ids([])
        assert result == []

    @pytest.mark.asyncio
    async def test_get_operations_by_articles_empty(self):
        result = await operation_repository.get_operations_by_articles([])
        assert result == []

    @pytest.mark.asyncio
    @patch.object(Operation, "insert", new_callable=AsyncMock)
    async def test_create_operation(self, mock_insert, sample_operation_document):
        mock_insert.return_value = sample_operation_document
        result = await operation_repository.create_operation(sample_operation_document)
        assert result.name == "Sleeve Stitching"

    @pytest.mark.asyncio
    @patch.object(Operation, "save", new_callable=AsyncMock)
    async def test_update_operation(self, mock_save, sample_operation_document):
        mock_save.return_value = sample_operation_document
        result = await operation_repository.update_operation(sample_operation_document)
        assert result.name == "Sleeve Stitching"

    @pytest.mark.asyncio
    @patch.object(Operation, "delete", new_callable=AsyncMock)
    async def test_delete_operation(self, mock_delete, sample_operation_document):
        await operation_repository.delete_operation(sample_operation_document)
        mock_delete.assert_called_once()