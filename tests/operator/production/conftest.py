import pytest
from datetime import date, datetime, timezone
from decimal import Decimal
from beanie import PydanticObjectId

from app.models.production_entry import ProductionEntry
from app.schemas.v1.production import ProductionResponse
from app.schemas.index import ProductionStatus


@pytest.fixture
def valid_production_payload():
    return {
        "workerId": "60c72b2f9b1d8b2a3c8e4f88",
        "departmentId": "60c72b2f9b1d8b2a3c8e4f99",
        "articleId": "60c72b2f9b1d8b2a3c8e4f77",
        "operationId": "60c72b2f9b1d8b2a3c8e4f66",
        "productionDate": "2024-01-15",
        "quantity": 50,
        "notes": "Stitched 50 sleeves",
    }


@pytest.fixture
def sample_production_document():
    return ProductionEntry(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f44"),
        worker_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f88"),
        department_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99"),
        article_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f77"),
        operation_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f66"),
        production_date=date(2024, 1, 15),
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
        _id=str(sample_production_document.id),
        workerId=str(sample_production_document.worker_id),
        departmentId=str(sample_production_document.department_id),
        articleId=str(sample_production_document.article_id),
        operationId=str(sample_production_document.operation_id),
        productionDate=sample_production_document.production_date,
        quantity=sample_production_document.quantity,
        rateId=str(sample_production_document.rate_id),
        appliedRate=sample_production_document.applied_rate,
        totalAmount=sample_production_document.total_amount,
        status=sample_production_document.status,
        enteredBy=str(sample_production_document.entered_by),
        notes=sample_production_document.notes,
        createdAt=sample_production_document.created_at,
        updatedAt=sample_production_document.updated_at,
    )