from datetime import datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.index import ProductionStatus
from app.schemas.v1.production import (
    ProductionCreateRequest,
    ProductionItemCreate,
    ProductionStatusUpdateRequest,
)


class TestProductionValidationHelpersUnit:
    """Unit tests for production request validation rules."""

    def test_missing_article_public_id_raises_validation_error(self, valid_production_payload):
        payload = valid_production_payload.copy()
        del payload["articlePublicId"]
        with pytest.raises(ValidationError) as exc:
            ProductionCreateRequest(**payload)
        assert "articlePublicId" in str(exc.value)

    def test_missing_department_public_id_raises_validation_error(self, valid_production_payload):
        payload = valid_production_payload.copy()
        del payload["departmentPublicId"]
        with pytest.raises(ValidationError) as exc:
            ProductionCreateRequest(**payload)
        assert "departmentPublicId" in str(exc.value)

    def test_missing_operation_public_id_raises_validation_error(self, valid_production_payload):
        payload = valid_production_payload.copy()
        del payload["operationPublicId"]
        with pytest.raises(ValidationError) as exc:
            ProductionCreateRequest(**payload)
        assert "operationPublicId" in str(exc.value)

    def test_missing_production_date_raises_validation_error(self, valid_production_payload):
        payload = valid_production_payload.copy()
        del payload["productionDate"]
        with pytest.raises(ValidationError) as exc:
            ProductionCreateRequest(**payload)
        assert "productionDate" in str(exc.value)

    def test_zero_or_negative_quantity_raises_validation_error(self, valid_production_payload):
        payload = valid_production_payload.copy()
        payload["quantity"] = 0
        with pytest.raises(ValidationError) as exc:
            ProductionCreateRequest(**payload)
        assert "quantity" in str(exc.value)

        payload["quantity"] = -10
        with pytest.raises(ValidationError) as exc_neg:
            ProductionCreateRequest(**payload)
        assert "quantity" in str(exc_neg.value)

    def test_empty_workers_list_raises_validation_error(self):
        payload = {
            "departmentPublicId": "dept_001",
            "articlePublicId": "art_001",
            "operationPublicId": "op_001",
            "productionDate": "2026-01-15T00:00:00Z",
            "workers": [],
        }
        with pytest.raises(ValidationError) as exc:
            ProductionCreateRequest(**payload)
        assert "Either workerPublicId or a non-empty workers array must be provided" in str(exc.value)

    def test_status_update_empty_entry_ids_raises_validation_error(self):
        with pytest.raises(ValidationError) as exc:
            ProductionStatusUpdateRequest(status=ProductionStatus.APPROVED, entryIds=[])
        assert "entryIds" in str(exc.value)
