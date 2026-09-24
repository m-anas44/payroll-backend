import pytest
from unittest.mock import MagicMock
from beanie import PydanticObjectId

from app.models.user import User
from app.schemas.index import UserRole, Status


@pytest.fixture
def valid_login_payload() -> dict:
    return {
        "email": "jane.doe@example.com",
        "password": "SecurePassword123!",
        "role": UserRole.OPERATOR.value,
    }


@pytest.fixture
def sample_user(mock_object_id) -> MagicMock:
    user = MagicMock(spec=User)
    user.id = PydanticObjectId(mock_object_id)
    user.user_public_id = "usr_test12345678901234567"
    user.name = "Jane Doe"
    user.email = "jane.doe@example.com"
    user.password_hash = "hashed_argon2_password"
    user.role = UserRole.OPERATOR
    user.status = Status.ACTIVE
    user.current_refresh_jti = "mock-jti-success"
    return user


@pytest.fixture
def sample_admin_user(mock_object_id) -> MagicMock:
    user = MagicMock(spec=User)
    user.id = PydanticObjectId(mock_object_id)
    user.user_public_id = "usr_admin1234567890123456"
    user.name = "Admin User"
    user.email = "admin@example.com"
    user.password_hash = "hashed_argon2_password"
    user.role = UserRole.ADMIN
    user.status = Status.ACTIVE
    user.current_refresh_jti = "mock-jti-success"
    return user