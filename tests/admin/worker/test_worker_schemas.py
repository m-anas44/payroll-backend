from app.schemas.v1.worker import WorkerCreateRequest, WorkerUpdateRequest
from app.schemas.index import WorkerStatus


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