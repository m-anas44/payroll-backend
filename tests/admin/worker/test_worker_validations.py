import pytest
from pydantic import ValidationError

from app.schemas.v1.worker import WorkerCreateRequest


class TestWorkerValidationHelpersUnit:
    """Unit tests for worker constraint validation rules."""

    def test_worker_name_too_short_raises_validation_error(self, valid_worker_payload):
        payload = valid_worker_payload.copy()
        payload["name"] = "A"  # Min length is 2
        with pytest.raises(ValidationError) as exc:
            WorkerCreateRequest(**payload)
        assert "name" in str(exc.value)

    def test_worker_cnic_too_short_raises_validation_error(self, valid_worker_payload):
        payload = valid_worker_payload.copy()
        payload["cnic"] = "123"  # Min length is 5
        with pytest.raises(ValidationError) as exc:
            WorkerCreateRequest(**payload)
        assert "cnic" in str(exc.value)