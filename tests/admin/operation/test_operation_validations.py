import pytest
from bson import ObjectId
from pydantic import ValidationError

from app.core.utils import generate_code
from app.models.operation import Operation
from app.schemas.v1.operation import OperationCreateRequest


class TestOperationValidationHelpersUnit:
    """Unit tests for operation validation rules and helper functions."""

    def test_operation_name_too_short_raises_validation_error(self):
        payload = {
            "name": "A",  # Min length is 2
            "departmentId": str(ObjectId()),
        }

        with pytest.raises(ValidationError) as exc:
            OperationCreateRequest(**payload)

        assert "name" in str(exc.value)

    def test_operation_code_too_long_raises_validation_error(self):
        """Validates model-level max_length=50 on the code field."""
        with pytest.raises(ValidationError) as exc:
            Operation(
                name="Standard Cutting",
                code="C" * 51,
                department_id=ObjectId(),
            )

        assert "code" in str(exc.value)

    def test_operation_public_id_and_crew_defaults(self):
        """Validates automatic public ID generation and default required crew size."""
        op = Operation(
            name="Sole Pressing",
            department_id=ObjectId(),
        )

        assert op.operation_public_id.startswith("op_")
        assert op.required_workers == 1

    def test_operation_zero_crew_size_raises_validation_error(self):
        """Validates that required_workers must be greater than or equal to 1."""
        with pytest.raises(ValidationError) as exc:
            Operation(
                name="Sole Pressing",
                department_id=ObjectId(),
                required_workers=0,
            )

        assert "requiredWorkers" in str(exc.value)

    def test_generate_code_format_and_length(self):
        code = generate_code(prefix="OP")

        assert code.startswith("OP-")
        assert len(code) == 7
        assert len(code) <= 50