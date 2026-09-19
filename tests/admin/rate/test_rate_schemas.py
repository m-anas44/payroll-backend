from decimal import Decimal

from app.schemas.index import RateStatus
from app.schemas.v1.rate import RateCreateRequest, RateUpdateRequest


class TestRateRequestSchemaUnit:
    """Unit tests for Rate request schema models."""

    def test_rate_create_schema_instantiation(self, valid_rate_payload):
        req = RateCreateRequest(**valid_rate_payload)
        assert req.article_id == "art_derby_101"
        assert req.operation_id == "op_stitch_001"
        assert req.amount == Decimal("25.50")
        assert req.status == RateStatus.ACTIVE

    def test_rate_update_schema_partial_instantiation(self):
        req = RateUpdateRequest(amount=Decimal("30.00"))
        assert req.amount == Decimal("30.00")
        assert req.effective_from is None
        assert req.effective_to is None