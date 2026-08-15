import pytest
from unittest.mock import patch, MagicMock
from fastapi import HTTPException

from app.schemas.v1.worker import WorkerCreateRequest
from app.services.v1.worker_service import worker_service


class TestWorkerServiceUnit:
    """Unit tests for WorkerService business logic."""

    @pytest.mark.asyncio
    @patch("app.services.v1.worker_service.worker_repository.get_worker_by_cnic")
    async def test_create_worker_duplicate_cnic_raises_400(self, mock_get_cnic, valid_worker_payload, sample_worker_document):
        mock_get_cnic.return_value = sample_worker_document
        req = WorkerCreateRequest(**valid_worker_payload)

        with pytest.raises(HTTPException) as exc:
            await worker_service.create_worker(req)

        assert exc.value.status_code == 400
        assert "already exists" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.worker_service.worker_repository.get_worker_by_cnic")
    @patch("app.services.v1.worker_service.department_repository.get_department_by_id")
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
    @patch("app.services.v1.worker_service.worker_repository.get_worker_by_id")
    async def test_get_worker_by_id_not_found_raises_404(self, mock_get_by_id):
        mock_get_by_id.return_value = None

        with pytest.raises(HTTPException) as exc:
            await worker_service.get_worker_by_id("60c72b2f9b1d8b2a3c8e4f88")

        assert exc.value.status_code == 404
        assert "Worker not found" in exc.value.detail