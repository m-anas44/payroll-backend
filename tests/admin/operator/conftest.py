from datetime import datetime, timezone

import pytest
from beanie import PydanticObjectId

from app.models.user import User
from app.schemas.index import Status, UserRole
from app.schemas.v1.operator import OperatorResponse


@pytest.fixture
def valid_operator_payload():
    return {
        "name": "Operator Jane",
        "email": "operator.jane@example.com",
        "password": "Password123!",
        "departmentIds": ["60c72b2f9b1d8b2a3c8e4f99"],
        "status": Status.ACTIVE.value,
    }


@pytest.fixture
def sample_operator_document():
    return User(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f11"),
        name="Operator Jane",
        email="operator.jane@example.com",
        password_hash="mock_hashed_pw",
        role=UserRole.OPERATOR,
        status=Status.ACTIVE,
        department_ids=[PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99")],
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def sample_operator_response(sample_operator_document):
    return OperatorResponse(
        _id=str(sample_operator_document.id),
        name=sample_operator_document.name,
        email=sample_operator_document.email,
        role=sample_operator_document.role,
        status=sample_operator_document.status,
        departmentIds=[str(d) for d in sample_operator_document.department_ids],
        departmentNames=["Assembly"],
        createdAt=sample_operator_document.created_at,
        updatedAt=sample_operator_document.updated_at,
    )
