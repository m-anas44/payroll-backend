from bson import ObjectId
import pytest
from pydantic import ValidationError

from app.core.utils import generate_code
from app.models.operation import Operation
from app.schemas.v1.operation import OperationCreateRequest, OperationUpdateRequest


class TestOperationValidationHelpersUnit:
    """Unit tests for operation validation rules and helper functions."""

    def test_operation_name_too_short_raises_validation_error(self):
        payload = {
            "name": "A",  # Min length is 2
            "articlePublicId": "art_12345678901234567890",
            "departmentPublicId": "dep_12345678901234567890",
        }
        with pytest.raises(ValidationError) as exc:
            OperationCreateRequest(**payload)
        assert "name" in str(exc.value)

    def test_operation_name_too_long_raises_validation_error(self):
        payload = {
            "name": "O" * 151,  # Max length is 150
            "articlePublicId": "art_12345678901234567890",
            "departmentPublicId": "dep_12345678901234567890",
        }
        with pytest.raises(ValidationError) as exc:
            OperationCreateRequest(**payload)
        assert "name" in str(exc.value)

    def test_operation_code_too_long_raises_validation_error(self):
        """Validates model-level and schema-level max_length=50 on the code field."""
        payload = {
            "name": "Standard Cutting",
            "code": "C" * 51,
            "articlePublicId": "art_12345678901234567890",
            "departmentPublicId": "dep_12345678901234567890",
        }
        with pytest.raises(ValidationError) as exc:
            OperationCreateRequest(**payload)
        assert "code" in str(exc.value)

    def test_operation_zero_or_negative_crew_size_raises_validation_error(self):
        """Validates that required_workers must be greater than or equal to 1."""
        payload = {
            "name": "Sole Pressing",
            "articlePublicId": "art_12345678901234567890",
            "departmentPublicId": "dep_12345678901234567890",
            "requiredWorkers": 0,
        }
        with pytest.raises(ValidationError) as exc:
            OperationCreateRequest(**payload)
        assert "requiredWorkers" in str(exc.value)

    def test_operation_update_request_invalid_crew_size(self):
        with pytest.raises(ValidationError) as exc:
            OperationUpdateRequest(required_workers=0)
        assert "required_workers" in str(exc.value) or "requiredWorkers" in str(exc.value)

    def test_operation_public_id_and_crew_defaults_on_model(self):
        """Validates automatic public ID generation and default required crew size on Operation model."""
        op = Operation(
            name="Sole Pressing",
            department_id=ObjectId(),
            article_id=ObjectId(),
        )

        assert op.operation_public_id.startswith("op_")
        assert op.required_workers == 1

    def test_operation_model_zero_crew_size_raises_validation_error(self):
        """Validates that required_workers on Operation model must be ge=1."""
        with pytest.raises(ValidationError) as exc:
            Operation(
                name="Sole Pressing",
                department_id=ObjectId(),
                article_id=ObjectId(),
                required_workers=0,
            )
        assert "required_workers" in str(exc.value)

    def test_generate_code_format_and_length(self):
        code = generate_code(prefix="OP")
        assert code.startswith("OP-")
        assert len(code) == 7
        assert len(code) <= 50