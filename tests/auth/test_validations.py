import pytest
from pydantic import ValidationError

from app.schemas.v1.auth import LoginRequest


class TestAuthValidationUnit:

    def test_login_missing_role_raises_validation_error(self):
        payload = {"email": "user@example.com", "password": "Password123!"}
        with pytest.raises(ValidationError):
            LoginRequest(**payload)

    def test_login_invalid_email_format_raises_validation_error(self):
        payload = {
            "email": "not-an-email",
            "password": "Password123!",
            "role": "operator",
        }
        with pytest.raises(ValidationError):
            LoginRequest(**payload)

    def test_login_invalid_role_enum_raises_validation_error(self):
        payload = {
            "email": "user@example.com",
            "password": "Password123!",
            "role": "superadmin",
        }
        with pytest.raises(ValidationError):
            LoginRequest(**payload)