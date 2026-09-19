from app.schemas.index import WorkerStatus
from app.schemas.v1.worker import (
    WorkerCreateRequest,
    WorkerUpdateRequest,
)


class TestWorkerRequestSchemaUnit:
    """Unit tests for Worker Pydantic schemas."""

    def test_worker_create_schema_instantiation(self, valid_worker_payload):
        req = WorkerCreateRequest(**valid_worker_payload)
        assert req.name == "Muhammad Ali"
        assert req.cnic == "35202-1234567-1"
        assert req.status == WorkerStatus.ACTIVE

    def test_worker_update_schema_partial_instantiation(self):
        req = WorkerUpdateRequest(name="Ali Ahmad")
        assert req.name == "Ali Ahmad"
        assert req.cnic is None
        assert req.status is None

    def test_worker_response_serialization(self, sample_worker_response):
        data = sample_worker_response.model_dump(by_alias=True)
        assert data["workerPublicId"] == "wor_test12345678901234567"
        assert "_id" not in data
        assert "id" not in data
        assert "createdAt" in data
        assert "updatedAt" in data
        assert "departmentId" in data