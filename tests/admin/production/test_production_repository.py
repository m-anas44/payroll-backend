from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from beanie import PydanticObjectId

from app.models.production_entry import ProductionEntry
from app.repository.v1.production_repository import production_repository
from app.schemas.index import ProductionStatus


class TestProductionRepositoryUnit:
    """Unit tests for ProductionRepository database operations."""

    @pytest.mark.asyncio
    @patch.object(ProductionEntry, "insert", new_callable=AsyncMock)
    async def test_create_entry(self, mock_insert, sample_production_document):
        mock_insert.return_value = sample_production_document
        res = await production_repository.create_entry(sample_production_document)
        assert res.production_public_id == sample_production_document.production_public_id
        mock_insert.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_entries_batch_empty(self):
        res = await production_repository.create_entries_batch([])
        assert res == []

    @pytest.mark.asyncio
    @patch.object(ProductionEntry, "insert_many", new_callable=AsyncMock)
    async def test_create_entries_batch(self, mock_insert_many, sample_production_document):
        mock_insert_many.return_value = None
        res = await production_repository.create_entries_batch([sample_production_document])
        assert len(res) == 1
        mock_insert_many.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.production_entry.ProductionEntry.find_one", new_callable=AsyncMock)
    async def test_get_entry_by_identifier_with_public_id(
        self, mock_find_one, sample_production_document
    ):
        mock_find_one.return_value = sample_production_document
        res = await production_repository.get_entry_by_identifier("prod_test12345")
        assert res is not None
        assert res.production_public_id == "prod_test12345"
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.production_entry.ProductionEntry.get", new_callable=AsyncMock)
    @patch("app.models.production_entry.ProductionEntry.find_one", new_callable=AsyncMock)
    async def test_get_entry_by_identifier_fallback_to_object_id(
        self, mock_find_one, mock_get, sample_production_document
    ):
        mock_find_one.return_value = None
        mock_get.return_value = sample_production_document

        oid = "60c72b2f9b1d8b2a3c8e4f44"
        res = await production_repository.get_entry_by_identifier(oid)
        assert res is not None
        mock_get.assert_called_once_with(PydanticObjectId(oid))

    @pytest.mark.asyncio
    @patch("app.models.production_entry.ProductionEntry.get", new_callable=AsyncMock)
    async def test_get_entry_by_id(self, mock_get, sample_production_document):
        mock_get.return_value = sample_production_document
        oid = PydanticObjectId()
        res = await production_repository.get_entry_by_id(oid)
        assert res is not None
        mock_get.assert_called_once_with(oid)

    @pytest.mark.asyncio
    @patch.object(ProductionEntry, "save", new_callable=AsyncMock)
    async def test_update_entry(self, mock_save, sample_production_document):
        mock_save.return_value = sample_production_document
        res = await production_repository.update_entry(sample_production_document)
        assert res.production_public_id == sample_production_document.production_public_id
        mock_save.assert_called_once()

    @pytest.mark.asyncio
    @patch.object(ProductionEntry, "delete", new_callable=AsyncMock)
    async def test_delete_entry(self, mock_delete, sample_production_document):
        await production_repository.delete_entry(sample_production_document)
        mock_delete.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.production_entry.ProductionEntry.find_one", new_callable=AsyncMock)
    async def test_find_existing_entry(self, mock_find_one, sample_production_document):
        mock_find_one.return_value = sample_production_document
        res = await production_repository.find_existing_entry(
            worker_id=sample_production_document.worker_id,
            article_id=sample_production_document.article_id,
            operation_id=sample_production_document.operation_id,
            production_date=sample_production_document.production_date,
        )
        assert res is not None
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_existing_entries_for_workers_empty(self):
        res = await production_repository.get_existing_entries_for_workers_on_date(
            [], datetime.now(timezone.utc)
        )
        assert res == []

    @pytest.mark.asyncio
    @patch("app.models.production_entry.ProductionEntry.find")
    async def test_update_bulk_status(self, mock_find):
        mock_find.return_value.update = AsyncMock(return_value=MagicMock(modified_count=3))

        ids = [PydanticObjectId(), PydanticObjectId(), PydanticObjectId()]
        count = await production_repository.update_bulk_status(ids, ProductionStatus.APPROVED)
        assert count == 3
