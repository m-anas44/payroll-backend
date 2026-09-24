from datetime import datetime, timezone
import pytest
from pydantic import ValidationError

from app.schemas.index import Status, UserRole
from app.schemas.v1.operator import (
    OperatorCreateRequest,
    OperatorCreateResponse,
    OperatorListResponse,
    OperatorPasswordRotateResponse,
    OperatorResponse,
    OperatorUpdateRequest,
)


class TestOperatorSchemasUnit:
    """Unit tests for operator request and response schemas, validations, and edge cases."""

    def test_create_request_valid(self):
        req = OperatorCreateRequest(
            name="John Doe",
            email="john@example.com",
            departmentPublicIds=["dep_1", "dep_2"],
            status=Status.ACTIVE,
        )
        assert req.name == "John Doe"
        assert req.email == "john@example.com"
        assert req.department_public_ids == ["dep_1", "dep_2"]
        assert req.status == Status.ACTIVE

    def test_create_request_invalid_email_raises(self):
        with pytest.raises(ValidationError):
            OperatorCreateRequest(
                name="John Doe",
                email="not-an-email",
                departmentPublicIds=[],
            )

    def test_create_request_name_length_boundaries(self):
        with pytest.raises(ValidationError):
            OperatorCreateRequest(name="J", email="j@example.com")

        with pytest.raises(ValidationError):
            OperatorCreateRequest(name="A" * 101, email="j@example.com")

    def test_update_request_optional_fields(self):
        req = OperatorUpdateRequest()
        assert req.name is None
        assert req.email is None
        assert req.department_public_ids is None
        assert req.status is None

    def test_update_request_valid_partial(self):
        req = OperatorUpdateRequest(
            name="Jane Updated",
            departmentPublicIds=["dep_3"],
            status=Status.INACTIVE,
        )
        assert req.name == "Jane Updated"
        assert req.department_public_ids == ["dep_3"]
        assert req.status == Status.INACTIVE

    def test_operator_response_serialization_aliases(self, sample_operator_response):
        dump = sample_operator_response.model_dump(by_alias=True)
        assert dump["userPublicId"] == "usr_op12345678901234567"
        assert dump["name"] == "Operator Jane"
        assert dump["departmentPublicIds"] == ["dep_test12345678901234567"]
        assert dump["departmentNames"] == ["Assembly"]
        assert "createdAt" in dump
        assert "updatedAt" in dump

    def test_operator_create_response_includes_password(self, sample_operator_create_response):
        dump = sample_operator_create_response.model_dump(by_alias=True)
        assert dump["generatedPassword"] == "GeneratedPass123!"
        assert dump["userPublicId"] == "usr_op12345678901234567"

    def test_operator_password_rotate_response(self):
        res = OperatorPasswordRotateResponse(
            userPublicId="usr_op123",
            name="Jane Operator",
            email="jane@example.com",
            generatedPassword="NewPassword123!",
            message="Password rotated successfully.",
        )
        dump = res.model_dump(by_alias=True)
        assert dump["userPublicId"] == "usr_op123"
        assert dump["generatedPassword"] == "NewPassword123!"
        assert "rotated successfully" in dump["message"]

    def test_operator_list_response(self, sample_operator_response):
        list_res = OperatorListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_operator_response],
        )
        dump = list_res.model_dump(by_alias=True)
        assert dump["total"] == 1
        assert len(dump["items"]) == 1
