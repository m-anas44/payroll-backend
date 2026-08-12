import pytest
from pydantic import ValidationError

from app.schemas.v1.auth import RegisterRequest


class TestAuthValidationsUnit:
    """Unit tests for authentication input validation rules."""

    def test_invalid_email_format_raises_validation_error(self):
        with pytest.raises(ValidationError) as exc:
            RegisterRequest(
                name="Jane Doe",
                email="not-an-email-address",
                password="SecurePassword123!",
            )
        assert "email" in str(exc.value)

    def test_password_min_length_constraint(self):
        with pytest.raises(ValidationError) as exc:
            RegisterRequest(
                name="Jane Doe",
                email="jane@example.com",
                password="short",  # Min length is 8
            )
        assert "password" in str(exc.value)

    def test_name_min_length_constraint(self):
        with pytest.raises(ValidationError) as exc:
            RegisterRequest(
                name="J",  # Min length is 2
                email="jane@example.com",
                password="SecurePassword123!",
            )
        assert "name" in str(exc.value)