from decimal import Decimal
import pytest
from pydantic import ValidationError

from app.models.rate import Rate
from app.schemas.v1.rate import RateCreateRequest, RateUpdateRequest
from beanie import PydanticObjectId
from datetime import UTC, datetime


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

    def test_rate_missing_article_public_id_raises_validation_error(self, valid_rate_payload):
        payload = valid_rate_payload.copy()
        del payload["articlePublicId"]
        with pytest.raises(ValidationError) as exc:
            RateCreateRequest(**payload)
        assert "articlePublicId" in str(exc.value) or "article_public_id" in str(exc.value)

    def test_rate_missing_operation_public_id_raises_validation_error(self, valid_rate_payload):
        payload = valid_rate_payload.copy()
        del payload["operationPublicId"]
        with pytest.raises(ValidationError) as exc:
            RateCreateRequest(**payload)
        assert "operationPublicId" in str(exc.value) or "operation_public_id" in str(exc.value)

    def test_rate_update_zero_amount_raises_validation_error(self):
        with pytest.raises(ValidationError) as exc:
            RateUpdateRequest(amount=Decimal("0"))
        assert "amount" in str(exc.value)

    def test_rate_model_zero_amount_raises_validation_error(self):
        with pytest.raises(ValidationError) as exc:
            Rate(
                article_id=PydanticObjectId(),
                operation_id=PydanticObjectId(),
                amount=Decimal("0"),
                effective_from=datetime.now(UTC),
            )
        assert "amount" in str(exc.value)