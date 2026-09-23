from datetime import UTC, datetime
from bson import ObjectId
import pytest
from pydantic import ValidationError

from app.schemas.index import Status
from app.schemas.v1.operation import (
    OperationCreateRequest,
    OperationListResponse,
    OperationResponse,
    OperationUpdateRequest,
)


class TestOperationSchemasUnit:
    """Unit tests for Operation Pydantic schemas."""

    def test_operation_create_request_valid_camel_case(self):
        payload = {
            "name": "Hemming",
            "code": "OP-HEM-01",
            "articlePublicId": "art_12345678901234567890",
            "departmentPublicId": "dep_12345678901234567890",
            "requiredWorkers": 2,
            "status": "active",
        }
        req = OperationCreateRequest(**payload)
        assert req.name == "Hemming"
        assert req.code == "OP-HEM-01"
        assert req.article_public_id == "art_12345678901234567890"
        assert req.department_public_id == "dep_12345678901234567890"
        assert req.required_workers == 2
        assert req.status == Status.ACTIVE

    def test_operation_create_request_valid_snake_case(self):
        req = OperationCreateRequest(
            name="Hemming",
            article_public_id="art_12345678901234567890",
            department_public_id="dep_12345678901234567890",
        )
        assert req.name == "Hemming"
        assert req.code is None
        assert req.required_workers == 1
        assert req.status == Status.ACTIVE

    def test_operation_create_request_missing_required_fields(self):
        with pytest.raises(ValidationError) as exc:
            OperationCreateRequest(name="Hemming")
        errors = exc.value.errors()
        locs = [e["loc"][0] for e in errors]
        assert "articlePublicId" in locs or "article_public_id" in locs

    def test_operation_update_request_partial(self):
        req = OperationUpdateRequest(name="New Op Name", required_workers=3)
        assert req.name == "New Op Name"
        assert req.required_workers == 3
        assert req.department_public_id is None
        assert req.code is None

    def test_operation_response_serialization_camel_case(self):
        now = datetime.now(UTC)
        res = OperationResponse(
            operation_public_id="op_12345678901234567890",
            name="Hemming",
            code="OP-HEM-01",
            article_public_id="art_12345678901234567890",
            article_number="ART-999",
            department_public_id="dep_12345678901234567890",
            department_name="Assembly",
            required_workers=2,
            status=Status.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        dumped = res.model_dump(by_alias=True)
        assert dumped["operationPublicId"] == "op_12345678901234567890"
        assert dumped["articlePublicId"] == "art_12345678901234567890"
        assert dumped["articleNumber"] == "ART-999"
        assert dumped["departmentPublicId"] == "dep_12345678901234567890"
        assert dumped["departmentName"] == "Assembly"
        assert dumped["requiredWorkers"] == 2
        assert "_id" not in dumped
        assert "id" not in dumped

    def test_operation_list_response(self):
        now = datetime.now(UTC)
        item = OperationResponse(
            operation_public_id="op_12345678901234567890",
            name="Hemming",
            code="OP-HEM-01",
            article_public_id="art_12345678901234567890",
            article_number="ART-999",
            department_public_id="dep_12345678901234567890",
            department_name="Assembly",
            required_workers=2,
            status=Status.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        list_res = OperationListResponse(total=1, page=1, limit=20, items=[item])
        assert list_res.total == 1
        assert len(list_res.items) == 1
