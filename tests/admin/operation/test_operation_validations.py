import pytest
from bson import ObjectId
from pydantic import ValidationError

from app.models.operation import Operation
from app.schemas.v1.operation import OperationCreateRequest
from app.core.utils import generate_code


class TestOperationValidationHelpersUnit:
    """Unit tests for operation validation rules."""

    def test_operation_name_too_short_raises_validation_error(self, valid_operation_payload):
        payload = valid_operation_payload.copy()
        payload["name"] = "A"  # Min length is 2

        with pytest.raises(ValidationError) as exc:
            OperationCreateRequest(**payload)

        assert "name" in str(exc.value)

    def test_operation_code_too_long_raises_validation_error(self, valid_operation_payload):
        """Tests length validation on the Beanie Operation DB model."""
        payload = valid_operation_payload.copy()
        
        # Ensure required ObjectIds are valid for model instantiation
        payload.setdefault("article_id", ObjectId())
        payload.setdefault("department_id", ObjectId())
        payload["code"] = "C" * 51  # Max length is 50 on Operation model

        with pytest.raises(ValidationError) as exc:
            Operation(**payload)

        assert "code" in str(exc.value)

    def test_generate_code_format_and_length(self):
        code = generate_code(prefix="OP")

        assert code.startswith("OP-")
        assert len(code) == 7
        assert len(code) <= 50