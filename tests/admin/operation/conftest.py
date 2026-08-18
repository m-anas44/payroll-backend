import pytest
from datetime import datetime, timezone
from beanie import PydanticObjectId

from app.models.operation import Operation
from app.schemas.v1.operation import OperationResponse
from app.schemas.index import Status


@pytest.fixture
def valid_operation_payload():
    return {
        "name": "Sleeve Stitching",
        "code": "OP-STITCH-01",
        "articleId": "60c72b2f9b1d8b2a3c8e4f77",
        "departmentId": "60c72b2f9b1d8b2a3c8e4f99",
        "status": Status.ACTIVE.value,
    }


@pytest.fixture
def sample_operation_document():
    return Operation(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f66"),
        name="Sleeve Stitching",
        code="OP-STITCH-01",
        article_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f77"),
        department_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99"),
        status=Status.ACTIVE,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def sample_operation_response(sample_operation_document):
    return OperationResponse(
        _id=str(sample_operation_document.id),
        name=sample_operation_document.name,
        code=sample_operation_document.code,
        articleId=str(sample_operation_document.article_id),
        articleNumber="ART-1001",
        departmentId=str(sample_operation_document.department_id),
        departmentName="Assembly",
        status=sample_operation_document.status,
        createdAt=sample_operation_document.created_at,
        updatedAt=sample_operation_document.updated_at,
    )