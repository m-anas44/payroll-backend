from datetime import UTC, datetime
from decimal import Decimal

from app.schemas.index import RateStatus
from app.schemas.v1.rate import (
    RateCreateRequest,
    RateListResponse,
    RateResponse,
    RateUpdateRequest,
)


class TestRateRequestSchemaUnit:
    """Unit tests for Rate request and response schema models."""

    def test_rate_create_schema_instantiation(self, valid_rate_payload):
        req = RateCreateRequest(**valid_rate_payload)
        assert req.article_public_id == "art_derby_101"
        assert req.operation_public_id == "op_stitch_001"
        assert req.amount == Decimal("25.50")
        assert req.status == RateStatus.ACTIVE

    def test_rate_update_schema_partial_instantiation(self):
        req = RateUpdateRequest(amount=Decimal("30.00"))
        assert req.amount == Decimal("30.00")
        assert req.effective_from is None
        assert req.effective_to is None

    def test_rate_response_serialization_camel_case(self, sample_rate_document):
        res = RateResponse(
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
        dumped = res.model_dump(by_alias=True)
        assert dumped["ratePublicId"] == "rat_001_stitch"
        assert dumped["articlePublicId"] == "art_derby_101"
        assert dumped["operationPublicId"] == "op_stitch_001"
        assert dumped["operationName"] == "Sleeve Stitching"
        assert "_id" not in dumped
        assert "id" not in dumped

    def test_rate_list_response_instantiation(self, sample_rate_response):
        list_res = RateListResponse(total=1, page=1, limit=20, items=[sample_rate_response])
        assert list_res.total == 1
        assert len(list_res.items) == 1
        assert list_res.items[0].rate_public_id == "rat_001_stitch"