# tests/admin/worker/test_worker_repository.py
import pytest
from unittest.mock import patch, AsyncMock
from beanie import PydanticObjectId

from app.repository.v1.worker_repository import worker_repository


class TestWorkerRepositoryUnit:
    """Unit tests for WorkerRepository MongoDB operations."""

    @pytest.mark.asyncio
    @patch("app.models.worker.Worker.get", new_callable=AsyncMock)
    async def test_get_worker_by_id_queries_beanie(self, mock_get, sample_worker_document):
        mock_get.return_value = sample_worker_document

        worker_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f88")
        result = await worker_repository.get_worker_by_id(worker_id)

        assert result.name == "Muhammad Ali"
        mock_get.assert_called_once_with(worker_id)

    @pytest.mark.asyncio
    @patch("app.models.worker.Worker.find_one", new_callable=AsyncMock)
    async def test_get_worker_by_cnic_queries_beanie(self, mock_find_one, sample_worker_document):
        mock_find_one.return_value = sample_worker_document

        result = await worker_repository.get_worker_by_cnic("35202-1234567-1")

        assert result.name == "Muhammad Ali"

    @pytest.mark.asyncio
    @patch("app.models.worker.Worker.find_one", new_callable=AsyncMock)
    async def test_get_worker_by_public_id_queries_beanie(self, mock_find_one, sample_worker_document):
        mock_find_one.return_value = sample_worker_document

        result = await worker_repository.get_worker_by_public_id("wor_test123")

        assert result == sample_worker_document
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.worker.Worker.find_one", new_callable=AsyncMock)
    async def test_get_worker_by_identifier_queries_beanie(self, mock_find_one, sample_worker_document):
        mock_find_one.return_value = sample_worker_document

        result = await worker_repository.get_worker_by_identifier("wor_test123")

        assert result == sample_worker_document
        mock_find_one.assert_called_once()