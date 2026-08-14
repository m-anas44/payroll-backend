import pytest
from datetime import datetime, timezone
from beanie import PydanticObjectId

from app.models.user import User
from app.schemas.v1.auth import RegisterResponse, LoginResponse, UserSummary
from app.schemas.index import UserRole, Status


@pytest.fixture
def valid_register_payload():
    """Default valid request payload for user registration tests."""
    return {
        "name": "Jane Operator",
        "email": "jane.doe@example.com",
        "password": "SecurePassword123!",
        "role": "OPERATOR",
    }


@pytest.fixture
def valid_login_payload():
    """Default valid request payload for user login tests."""
    return {
        "email": "jane.doe@example.com",
        "password": "SecurePassword123!",
    }


@pytest.fixture
def sample_user():
    """Beanie User Document instance with MongoDB PydanticObjectId."""
    return User(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f01"),
        name="Jane Operator",
        email="jane.doe@example.com",
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$mocked_hash",
        role=UserRole.OPERATOR,
        status=Status.ACTIVE,
        department_ids=[],
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def sample_register_response(sample_user):
    return RegisterResponse(
        _id=str(sample_user.id),
        name=sample_user.name,
        email=sample_user.email,
        role=sample_user.role,
        status=sample_user.status,
        departmentIds=[],
        createdAt=sample_user.created_at,
    )


@pytest.fixture
def sample_login_response(sample_user):
    return LoginResponse(
        accessToken="dev_jwt_access_token_12345",
        tokenType="bearer",
        user=UserSummary(
            id=str(sample_user.id),
            name=sample_user.name,
            email=sample_user.email,
            role=sample_user.role,
            status=sample_user.status,
        ),
    )