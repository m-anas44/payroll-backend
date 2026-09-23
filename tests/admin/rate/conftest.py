from datetime import UTC, datetime
from decimal import Decimal

import pytest
from beanie import PydanticObjectId

from app.models.rate import Rate
from app.schemas.index import RateStatus
from app.schemas.v1.rate import RateResponse


@pytest.fixture
def valid_rate_payload():
    return {
        "articlePublicId": "art_derby_101",
        "operationPublicId": "op_stitch_001",
        "amount": 25.50,
        "effectiveFrom": "2026-01-01T00:00:00Z",
        "status": RateStatus.ACTIVE.value,
    }


@pytest.fixture
def sample_rate_document():
    return Rate(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f55"),
        rate_public_id="rat_001_stitch",
        article_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f77"),
        operation_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f66"),
        amount=Decimal("25.50"),
        effective_from=datetime(2026, 1, 1, tzinfo=UTC),
        effective_to=None,
        status=RateStatus.ACTIVE,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.fixture
def sample_rate_response(sample_rate_document):
    return RateResponse(
        rate_public_id=sample_rate_document.rate_public_id,
        article_public_id="art_derby_101",
        article_number="ART-1011",
        operation_public_id="op_stitch_001",
        operation_name="Sleeve Stitching",
        operation_code="OP-STITCH-01",
        amount=sample_rate_document.amount,
        effective_from=sample_rate_document.effective_from,
        effective_to=sample_rate_document.effective_to,
        status=sample_rate_document.status,
        created_at=sample_rate_document.created_at,
        updated_at=sample_rate_document.updated_at,
    )