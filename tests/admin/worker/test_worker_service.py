from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from app.schemas.v1.worker import WorkerCreateRequest
from app.services.v1.admin.worker_service import worker_service
from fastapi import HTTPException


class TestWorkerServiceUnit:
    """Unit tests for WorkerService business logic."""

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.worker_repository.get_worker_by_cnic")
    async def test_create_worker_duplicate_cnic_raises_400(self, mock_get_cnic, valid_worker_payload, sample_worker_document):
        mock_get_cnic.return_value = sample_worker_document
        req = WorkerCreateRequest(**valid_worker_payload)

        with pytest.raises(HTTPException) as exc:
            await worker_service.create_worker(req)

        assert exc.value.status_code == 400
        assert "already exists" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.worker_repository.get_worker_by_cnic")
    @patch("app.services.v1.admin.worker_service.department_repository.get_department_by_id")
    async def test_create_worker_nonexistent_department_raises_400(self, mock_get_dept, mock_get_cnic, valid_worker_payload):
        mock_get_cnic.return_value = None
        mock_get_dept.return_value = None  # Department does not exist
        req = WorkerCreateRequest(**valid_worker_payload)

        with pytest.raises(HTTPException) as exc:
            await worker_service.create_worker(req)

        assert exc.value.status_code == 400
        assert "does not exist" in exc.value.detail

    @pytest.mark.asyncio
    async def test_get_worker_by_id_invalid_objectid_raises_400(self):
        with pytest.raises(HTTPException) as exc:
            await worker_service.get_worker_by_id("invalid-hex-id")

        assert exc.value.status_code == 400
        assert "Invalid worker ID format" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.worker_repository.get_worker_by_id")
    async def test_get_worker_by_id_not_found_raises_404(self, mock_get_by_id):
        mock_get_by_id.return_value = None

        with pytest.raises(HTTPException) as exc:
            await worker_service.get_worker_by_id("60c72b2f9b1d8b2a3c8e4f88")

        assert exc.value.status_code == 404
        assert "Worker not found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.Worker.find")
    @patch("app.services.v1.admin.worker_service.Worker.insert_many")
    async def test_create_workers_batch_unit_success(
        self, mock_insert_many, mock_find, valid_worker_payload
    ):
        from app.schemas.v1.worker import WorkerBatchCreateRequest
        mock_find_query = MagicMock()
        mock_find_query.to_list = AsyncMock(return_value=[])
        mock_find.return_value = mock_find_query
        mock_insert_many.return_value = None

        payload = WorkerBatchCreateRequest(workers=[valid_worker_payload])
        res = await worker_service.create_workers_batch(payload)

        assert res.total_submitted == 1
        assert res.total_created == 1
        assert res.total_skipped == 0
        assert len(res.skipped_records) == 0
        mock_insert_many.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.Worker.find")
    @patch("app.services.v1.admin.worker_service.Worker.insert_many")
    async def test_create_workers_batch_skips_existing_db_and_intra_duplicate(
        self, mock_insert_many, mock_find, valid_worker_payload, sample_worker_document
    ):
        from app.schemas.v1.worker import WorkerBatchCreateRequest
        # First CNIC exists in DB
        sample_worker_document.cnic = valid_worker_payload["cnic"]
        mock_find_query = MagicMock()
        mock_find_query.to_list = AsyncMock(return_value=[sample_worker_document])
        mock_find.return_value = mock_find_query
        mock_insert_many.return_value = None

        item1 = dict(valid_worker_payload)  # exists in DB
        item2 = dict(valid_worker_payload, cnic="35202-9999999-9")  # fresh CNIC
        item3 = dict(valid_worker_payload, cnic="35202-9999999-9")  # duplicate of item2

        payload = WorkerBatchCreateRequest(workers=[item1, item2, item3])
        res = await worker_service.create_workers_batch(payload)

        assert res.total_submitted == 3
        assert res.total_created == 1
        assert res.total_skipped == 2
        assert any("already registered" in r.reason for r in res.skipped_records)
        assert any("Duplicate CNIC" in r.reason for r in res.skipped_records)