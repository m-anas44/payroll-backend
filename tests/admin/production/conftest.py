from datetime import datetime, timezone
from decimal import Decimal

import pytest
from beanie import PydanticObjectId

from app.models.production_entry import ProductionEntry
from app.schemas.index import ProductionStatus
from app.schemas.v1.production import ProductionResponse, ProductionWorkerResponse


@pytest.fixture
def valid_production_payload():
    return {
        "workerPublicId": "wrk_12345678",
        "departmentPublicId": "dept_12345678",
        "articlePublicId": "art_12345678",
        "operationPublicId": "op_12345678",
        "productionDate": "2026-01-15T00:00:00Z",
        "quantity": 50,
        "notes": "Stitched 50 sleeves",
    }


@pytest.fixture
def sample_production_document():
    return ProductionEntry(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f44"),
        production_public_id="prod_test12345",
        worker_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f88"),
        department_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99"),
        article_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f77"),
        operation_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f66"),
        production_date=datetime(2026, 1, 15, 0, 0, 0, tzinfo=timezone.utc),
        quantity=Decimal("50.00"),
        rate_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f55"),
        applied_rate=Decimal("25.50"),
        total_amount=Decimal("1275.00"),
        status=ProductionStatus.SUBMITTED,
        entered_by=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f01"),
        notes="Stitched 50 sleeves",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def sample_production_response(sample_production_document):
    return ProductionResponse(
        productionPublicId=sample_production_document.production_public_id,
        workerPublicId="wrk_12345678",
        workerName="Test Worker",
        departmentPublicId="dept_12345678",
        departmentName="Stitching Dept",
        articlePublicId="art_12345678",
        articleNumber="ART-001",
        operationPublicId="op_12345678",
        operationName="Sleeve Stitching",
        productionDate=sample_production_document.production_date,
        quantity=sample_production_document.quantity,
        ratePublicId="rate_12345678",
        appliedRate=sample_production_document.applied_rate,
        totalAmount=sample_production_document.total_amount,
        status=sample_production_document.status,
        enteredByName="Admin User",
        enteredByRole="ADMIN",
        enteredByEmail="admin@example.com",
        notes=sample_production_document.notes,
        createdAt=sample_production_document.created_at,
        updatedAt=sample_production_document.updated_at,
    )
