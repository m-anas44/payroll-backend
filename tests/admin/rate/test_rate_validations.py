import pytest
from pydantic import ValidationError

from app.schemas.v1.rate import RateCreateRequest, RateUpdateRequest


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

    def test_rate_missing_article_id_raises_validation_error(self, valid_rate_payload):
        payload = valid_rate_payload.copy()
        del payload["articleId"]
        with pytest.raises(ValidationError) as exc:
            RateCreateRequest(**payload)
        assert "article_id" in str(exc.value) or "articleId" in str(exc.value)

    def test_rate_missing_operation_id_raises_validation_error(self, valid_rate_payload):
        payload = valid_rate_payload.copy()
        del payload["operationId"]
        with pytest.raises(ValidationError) as exc:
            RateCreateRequest(**payload)
        assert "operation_id" in str(exc.value) or "operationId" in str(exc.value)

    def test_rate_update_zero_amount_raises_validation_error(self):
        with pytest.raises(ValidationError) as exc:
            RateUpdateRequest(amount=0)
        assert "amount" in str(exc.value)