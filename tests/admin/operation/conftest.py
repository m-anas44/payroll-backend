from datetime import UTC, datetime

import pytest
from beanie import PydanticObjectId

from app.models.operation import Operation
from app.schemas.index import Status
from app.schemas.v1.operation import OperationResponse


@pytest.fixture
def valid_operation_payload():
    return {
        "name": "Sleeve Stitching",
        "code": "OP-STITCH-01",
        "departmentId": "60c72b2f9b1d8b2a3c8e4f99",
        "requiredWorkers": 1,
        "status": Status.ACTIVE.value,
    }


@pytest.fixture
def sample_operation_document():
    return Operation(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f66"),
        operation_public_id="op_stitch_001",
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
        department_id=str(sample_operation_document.department_id),
        department_name="Assembly",
        required_workers=sample_operation_document.required_workers,
        status=sample_operation_document.status,
        created_at=sample_operation_document.created_at,
        updated_at=sample_operation_document.updated_at,
    )