import pytest
from pydantic import ValidationError

from app.schemas.v1.production import ProductionCreateRequest


class TestProductionValidationHelpersUnit:
    """Unit tests for production constraint validation rules."""

    def test_production_zero_quantity_raises_validation_error(self, valid_production_payload):
        payload = valid_production_payload.copy()
        payload["quantity"] = 0  # gt=0 constraint
        with pytest.raises(ValidationError) as exc:
            ProductionCreateRequest(**payload)
        assert "quantity" in str(exc.value)

    def test_production_negative_quantity_raises_validation_error(self, valid_production_payload):
        payload = valid_production_payload.copy()
        payload["quantity"] = -5
        with pytest.raises(ValidationError) as exc:
            ProductionCreateRequest(**payload)
        assert "quantity" in str(exc.value)