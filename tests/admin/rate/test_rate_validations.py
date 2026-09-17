import pytest
from pydantic import ValidationError

from app.schemas.v1.rate import RateCreateRequest


class TestRateValidationHelpersUnit:
    """Unit tests for rate constraint validation rules."""

    def test_rate_zero_amount_raises_validation_error(self, valid_rate_payload):
        payload = valid_rate_payload.copy()
        payload["amount"] = 0  # gt=0 constraint
        with pytest.raises(ValidationError) as exc:
            RateCreateRequest(**payload)
        assert "amount" in str(exc.value)

    def test_rate_negative_amount_raises_validation_error(self, valid_rate_payload):
        payload = valid_rate_payload.copy()
        payload["amount"] = -10.50
        with pytest.raises(ValidationError) as exc:
            RateCreateRequest(**payload)
        assert "amount" in str(exc.value)