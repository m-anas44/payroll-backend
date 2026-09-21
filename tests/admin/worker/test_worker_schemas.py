from app.schemas.index import WorkerStatus
from app.schemas.v1.worker import (
    WorkerCreateRequest,
    WorkerListResponse,
    WorkerUpdateRequest,
)


class TestWorkerRequestSchemaUnit:
    """Unit tests for Worker Pydantic schemas."""

    def test_worker_create_schema_instantiation(self, valid_worker_payload):
        req = WorkerCreateRequest(**valid_worker_payload)
        assert req.name == "Muhammad Ali"
        assert req.cnic == "3520212345671"
        assert req.department_public_id == "dep_test12345678901234567"
        assert req.is_foreign is False
        assert req.status == WorkerStatus.ACTIVE

    def test_worker_update_schema_partial_instantiation(self):
        req = WorkerUpdateRequest(name="Ali Ahmad")
        assert req.name == "Ali Ahmad"
        assert req.cnic is None
        assert req.status is None

    def test_worker_update_schema_with_cnic_sanitization(self):
        req = WorkerUpdateRequest(cnic=" 35202-1234567-1 ")
        assert req.cnic == "3520212345671"

    def test_worker_response_serialization(self, sample_worker_response):
        data = sample_worker_response.model_dump(by_alias=True)
        assert data["workerPublicId"] == "wor_test12345678901234567"
        assert data["formattedCnic"] == "35202-1234567-1"
        assert data["departmentPublicId"] == "dep_test12345678901234567"
        assert data["departmentName"] == "Assembly"
        assert data["isForeign"] is False
        assert "_id" not in data
        assert "id" not in data
        assert "departmentId" not in data
        assert "createdAt" in data
        assert "updatedAt" in data

    def test_worker_list_response_serialization(self, sample_worker_response):
        list_resp = WorkerListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_worker_response],
        )
        assert list_resp.total == 1
        assert len(list_resp.items) == 1
        assert list_resp.items[0].worker_public_id == "wor_test12345678901234567"