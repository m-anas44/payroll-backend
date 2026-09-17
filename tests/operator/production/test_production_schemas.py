from decimal import Decimal
from app.schemas.v1.production import ProductionCreateRequest, ProductionUpdateRequest
from app.schemas.index import ProductionStatus


class TestProductionRequestSchemaUnit:
    """Unit tests for Production request schema models."""

    def test_production_create_schema_instantiation(self, valid_production_payload):
        req = ProductionCreateRequest(**valid_production_payload)
        assert req.quantity == Decimal("50")
        assert req.notes == "Stitched 50 sleeves"

    def test_production_update_schema_partial_instantiation(self):
        req = ProductionUpdateRequest(quantity=Decimal("60"))
        assert req.quantity == Decimal("60")
        assert req.status is None