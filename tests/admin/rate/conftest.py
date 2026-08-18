import pytest
from datetime import date, datetime, timezone
from decimal import Decimal
from beanie import PydanticObjectId

from app.models.rate import Rate
from app.schemas.v1.rate import RateResponse
from app.schemas.index import RateStatus


@pytest.fixture
def valid_rate_payload():
    return {
        "departmentId": "60c72b2f9b1d8b2a3c8e4f99",
        "articleId": "60c72b2f9b1d8b2a3c8e4f77",
        "operationId": "60c72b2f9b1d8b2a3c8e4f66",
        "amount": 25.50,
        "effectiveFrom": "2024-01-01",
        "status": RateStatus.ACTIVE.value,
    }


@pytest.fixture
def sample_rate_document():
    return Rate(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f55"),
        department_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99"),
        article_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f77"),
        operation_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f66"),
        amount=Decimal("25.50"),
        effective_from=date(2024, 1, 1),
        effective_to=None,
        status=RateStatus.ACTIVE,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def sample_rate_response(sample_rate_document):
    return RateResponse(
        _id=str(sample_rate_document.id),
        departmentId=str(sample_rate_document.department_id),
        articleId=str(sample_rate_document.article_id),
        operationId=str(sample_rate_document.operation_id),
        amount=sample_rate_document.amount,
        effectiveFrom=sample_rate_document.effective_from,
        effectiveTo=sample_rate_document.effective_to,
        status=sample_rate_document.status,
        createdAt=sample_rate_document.created_at,
        updatedAt=sample_rate_document.updated_at,
    )