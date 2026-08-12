import pytest
from pydantic import ValidationError

from app.schemas.v1.auth import RegisterRequest, LoginRequest
from app.schemas.index import UserRole


class TestRegisterRequestSchemaUnit:
    """Unit tests for RegisterRequest Pydantic schema validation."""

    def test_valid_payload_instantiation(self, valid_register_payload):
        req = RegisterRequest(**valid_register_payload)
        assert req.name == "Jane Operator"
        assert req.email == "jane.doe@example.com"
        assert req.password == "SecurePassword123!"
        assert req.role == UserRole.OPERATOR

    def test_missing_required_fields(self):
        incomplete_payload = {"email": "test@example.com"}
        with pytest.raises(ValidationError):
            RegisterRequest(**incomplete_payload)


class TestLoginRequestSchemaUnit:
    """Unit tests for LoginRequest Pydantic schema validation."""

    def test_valid_login_payload_instantiation(self, valid_login_payload):
        req = LoginRequest(**valid_login_payload)
        assert req.email == "jane.doe@example.com"
        assert req.password == "SecurePassword123!"