from datetime import datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.index import ProductionStatus
from app.schemas.v1.production import (
    ProductionBatchCreateRequest,
    ProductionBatchResponse,
    ProductionCreateRequest,
    ProductionItemCreate,
    ProductionListResponse,
    ProductionResponse,
    ProductionStatusUpdateRequest,
    ProductionUpdateRequest,
    ProductionWorkerInput,
    ProductionWorkerResponse,
)


class TestProductionSchemasUnit:
    """Unit tests for Production schemas and camelCase serialization."""

    def test_production_create_request_single_worker(self, valid_production_payload):
        req = ProductionCreateRequest(**valid_production_payload)
        assert req.worker_public_id == "wrk_12345678"
        assert req.department_public_id == "dept_12345678"
        assert req.article_public_id == "art_12345678"
        assert req.operation_public_id == "op_12345678"
        assert req.quantity == Decimal(50)
        assert req.is_group_task is False

    def test_production_create_request_group_task_valid(self):
        payload = {
            "departmentPublicId": "dept_12345678",
            "articlePublicId": "art_12345678",
            "operationPublicId": "op_12345678",
            "productionDate": "2026-01-15T00:00:00Z",
            "isGroupTask": True,
            "totalGroupQuantity": 100,
            "splitMode": "equal",
            "workers": [
                {"workerPublicId": "wrk_1"},
                {"workerPublicId": "wrk_2"},
            ],
        }
        req = ProductionCreateRequest(**payload)
        assert req.is_group_task is True
        assert req.total_group_quantity == Decimal(100)
        assert len(req.workers) == 2

    def test_production_create_request_missing_worker_and_workers_raises(self):
        payload = {
            "departmentPublicId": "dept_12345678",
            "articlePublicId": "art_12345678",
            "operationPublicId": "op_12345678",
            "productionDate": "2026-01-15T00:00:00Z",
            "quantity": 50,
        }
        with pytest.raises(ValidationError) as exc:
            ProductionCreateRequest(**payload)
        assert "Either workerPublicId or a non-empty workers array" in str(exc.value)

    def test_production_create_request_group_task_zero_quantity_raises(self):
        payload = {
            "departmentPublicId": "dept_12345678",
            "articlePublicId": "art_12345678",
            "operationPublicId": "op_12345678",
            "productionDate": "2026-01-15T00:00:00Z",
            "isGroupTask": True,
            "totalGroupQuantity": 0,
            "workers": [{"workerPublicId": "wrk_1"}],
        }
        with pytest.raises(ValidationError) as exc:
            ProductionCreateRequest(**payload)
        assert "totalGroupQuantity must be greater than 0" in str(exc.value)

    def test_production_status_update_request_empty_entries_raises(self):
        with pytest.raises(ValidationError):
            ProductionStatusUpdateRequest(status=ProductionStatus.APPROVED, entryIds=[])

    def test_production_response_serialization_camel_case(self, sample_production_response):
        dumped = sample_production_response.model_dump(by_alias=True)
        assert dumped["productionPublicId"] == "prod_test12345"
        assert dumped["workerPublicId"] == "wrk_12345678"
        assert dumped["departmentPublicId"] == "dept_12345678"
        assert dumped["articlePublicId"] == "art_12345678"
        assert dumped["operationPublicId"] == "op_12345678"
        assert dumped["appliedRate"] == Decimal("25.50")
        assert dumped["totalAmount"] == Decimal("1275.00")
        assert "_id" not in dumped
        assert "id" not in dumped

    def test_production_batch_response_instantiation(self, sample_production_response):
        res = ProductionBatchResponse(
            totalSubmitted=1,
            totalSuccessful=1,
            totalFailed=0,
            createdEntries=[sample_production_response],
            errors=[],
        )
        assert res.total_submitted == 1
        assert res.total_successful == 1
        assert res.total_failed == 0
        assert len(res.created_entries) == 1
