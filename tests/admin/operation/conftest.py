from datetime import UTC, datetime

from app.models.operation import Operation
from app.schemas.index import Status
from app.schemas.v1.operation import OperationResponse
from beanie import PydanticObjectId
import pytest


@pytest.fixture
def valid_operation_payload():
    return {
        "name": "Sleeve Stitching",
        "code": "OP-STITCH-01",
        "articlePublicId": "art_test12345678901234567",
        "departmentPublicId": "dep_test12345678901234567",
        "requiredWorkers": 1,
        "status": Status.ACTIVE.value,
    }


@pytest.fixture
def sample_operation_document():
    return Operation(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f66"),
        operation_public_id="op_stitch_001",
        article_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f77"),
        name="Sleeve Stitching",
        code="OP-STITCH-01",
        department_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99"),
        required_workers=1,
        status=Status.ACTIVE,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.fixture
def sample_operation_response(sample_operation_document):
    return OperationResponse(
        operation_public_id=sample_operation_document.operation_public_id,
        name=sample_operation_document.name,
        code=sample_operation_document.code,
        article_public_id="art_test12345678901234567",
        article_number="ART-001",
        department_public_id="dep_test12345678901234567",
        department_name="Assembly",
        required_workers=sample_operation_document.required_workers,
        status=sample_operation_document.status,
        created_at=sample_operation_document.created_at,
        updated_at=sample_operation_document.updated_at,
    )