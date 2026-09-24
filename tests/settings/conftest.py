from unittest.mock import MagicMock

import pytest
from app.core.security import hash_password
from app.models.user import User
from app.schemas.index import Status, UserRole
from beanie import PydanticObjectId


@pytest.fixture
def hashed_test_password() -> str:
    return hash_password("oldPassword123!")


@pytest.fixture
def sample_user_with_password(mock_object_id, hashed_test_password):
    user = MagicMock(spec=User)
    user.id = PydanticObjectId(mock_object_id)
    user.name = "Test Operator"
    user.email = "operator@askari.com"
    user.password_hash = hashed_test_password
    user.role = UserRole.OPERATOR
    user.status = Status.ACTIVE
    return user


@pytest.fixture
def sample_admin_with_password(mock_object_id, hashed_test_password):
    user = MagicMock(spec=User)
    user.id = PydanticObjectId(mock_object_id)
    user.name = "Test Admin"
    user.email = "admin@askari.com"
    user.password_hash = hashed_test_password
    user.role = UserRole.ADMIN
    user.status = Status.ACTIVE
    return user


@pytest.fixture
def valid_change_password_payload():
    return {
        "currentPassword": "oldPassword123!",
        "newPassword": "newSecretPassword456!",
    }


@pytest.fixture
def valid_settings_update_payload():
    return {
        "companyName": "Askari Footwear Manufacturing Co.",
        "currencySymbol": "Rs.",
        "currencyCode": "PKR",
    }
