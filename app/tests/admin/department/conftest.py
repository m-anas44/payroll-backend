import pytest
from datetime import datetime, timezone
from beanie import PydanticObjectId

from app.models.user import User
from app.models.department import Department
from app.schemas.v1.department import DepartmentResponse
from app.schemas.index import UserRole, Status


@pytest.fixture
def mock_admin_user():
    """Mock authenticated ADMIN user."""
    return User(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f01"),
        name="System Admin",
        email="admin@example.com",
        password_hash="hash",
        role=UserRole.ADMIN,
        status=Status.ACTIVE,
    )


@pytest.fixture
def mock_operator_user():
    """Mock authenticated OPERATOR user (non-admin)."""
    return User(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f02"),
        name="John Operator",
        email="operator@example.com",
        password_hash="hash",
        role=UserRole.OPERATOR,
        status=Status.ACTIVE,
    )


@pytest.fixture
def valid_department_payload():
    """Default valid payload for creating/updating a department."""
    return {
        "name": "Cutting Department",
        "code": "CUT-01",
        "description": "Fabric cutting operations",
        "status": "ACTIVE",
    }


@pytest.fixture
def sample_department_document():
    """Sample Beanie Department Document."""
    return Department(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99"),
        name="Cutting Department",
        code="CUT-01",
        description="Fabric cutting operations",
        status=Status.ACTIVE,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def sample_department_response(sample_department_document):
    """Sample response schema model for department endpoints."""
    return DepartmentResponse(
        _id=str(sample_department_document.id),
        name=sample_department_document.name,
        code=sample_department_document.code,
        description=sample_department_document.description,
        status=sample_department_document.status,
        createdAt=sample_department_document.created_at,
        updatedAt=sample_department_document.updated_at,
    )