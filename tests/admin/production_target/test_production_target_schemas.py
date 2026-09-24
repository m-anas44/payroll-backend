from decimal import Decimal
import pytest
from pydantic import ValidationError

from app.schemas.v1.production_target import (
    MonthlyTargetCreateRequest,
    MonthlyTargetListResponse,
    MonthlyTargetResponse,
    MonthlyTargetUpdateRequest,
)


class TestProductionTargetSchemasUnit:
    """Unit tests for MonthlyTarget schemas, validation rules, and boundaries."""

    def test_create_request_valid(self, valid_target_create_payload):
        req = MonthlyTargetCreateRequest(**valid_target_create_payload)
        assert req.article_public_id == "art_prodtarget01"
        assert req.year == 2026
        assert req.month == 9
        assert req.target_quantity == Decimal("1500.00")
        assert req.is_strict is True
        assert req.notes == "Target for September 2026 rush."

    def test_create_request_zero_or_negative_quantity_raises(self, valid_target_create_payload):
        payload = {**valid_target_create_payload, "targetQuantity": "0"}
        with pytest.raises(ValidationError):
            MonthlyTargetCreateRequest(**payload)

        payload["targetQuantity"] = "-100"
        with pytest.raises(ValidationError):
            MonthlyTargetCreateRequest(**payload)

    def test_create_request_invalid_month_boundaries(self, valid_target_create_payload):
        with pytest.raises(ValidationError):
            MonthlyTargetCreateRequest(**{**valid_target_create_payload, "month": 0})

        with pytest.raises(ValidationError):
            MonthlyTargetCreateRequest(**{**valid_target_create_payload, "month": 13})

    def test_create_request_invalid_year_boundaries(self, valid_target_create_payload):
        with pytest.raises(ValidationError):
            MonthlyTargetCreateRequest(**{**valid_target_create_payload, "year": 1999})

        with pytest.raises(ValidationError):
            MonthlyTargetCreateRequest(**{**valid_target_create_payload, "year": 2101})

    def test_update_request_optional_fields(self):
        req = MonthlyTargetUpdateRequest()
        assert req.target_quantity is None
        assert req.is_strict is None
        assert req.notes is None

        req2 = MonthlyTargetUpdateRequest(targetQuantity=Decimal("2000.00"), isStrict=False)
        assert req2.target_quantity == Decimal("2000.00")
        assert req2.is_strict is False

    def test_update_request_invalid_quantity_raises(self):
        with pytest.raises(ValidationError):
            MonthlyTargetUpdateRequest(targetQuantity=Decimal("-10.00"))

    def test_response_serialization_aliases(self, sample_target_response):
        dump = sample_target_response.model_dump(by_alias=True)
        assert dump["targetPublicId"] == "tar_target12345"
        assert dump["articlePublicId"] == "art_prodtarget01"
        assert dump["articleNumber"] == "ART-999"
        assert dump["targetQuantity"] == Decimal("1500.00")
        assert dump["isStrict"] is True
        assert "createdAt" in dump
        assert "updatedAt" in dump

    def test_list_response_serialization(self, sample_target_response):
        list_res = MonthlyTargetListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_target_response],
        )
        dump = list_res.model_dump(by_alias=True)
        assert dump["total"] == 1
        assert len(dump["items"]) == 1
        assert dump["items"][0]["targetPublicId"] == "tar_target12345"
