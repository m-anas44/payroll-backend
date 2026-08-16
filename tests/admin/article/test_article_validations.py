import pytest
from pydantic import ValidationError

from app.models.operation import Operation
from app.schemas.v1.operation import OperationCreateRequest
from app.core.utils import generate_code


class TestOperationValidationHelpersUnit:
    """Unit tests for operation validation rules and helper functions."""

    def test_operation_name_too_short_raises_validation_error(self, valid_operation_payload):
        payload = valid_operation_payload.copy()
        payload.pop("code", None)
        payload["name"] = "A"  # Min length is 2

        with pytest.raises(ValidationError) as exc:
            OperationCreateRequest(**payload)

        assert "name" in str(exc.value)

    def test_operation_code_too_long_raises_validation_error(self, valid_operation_payload):
        payload = valid_operation_payload.copy()
        payload["code"] = "C" * 51  # Max length is 50 on Operation model

        # Instantiate Operation (Beanie DB Model) directly to trigger model-level validation
        with pytest.raises(ValidationError) as exc:
            Operation(**payload)

        assert "code" in str(exc.value)

    def test_generate_code_format_and_length(self):
        code = generate_code(prefix="OP")

        assert code.startswith("OP-")
        # "OP-" (3 chars) + token_hex(2) (4 chars) = 7 chars
        assert len(code) == 7
        assert len(code) <= 50  # Fits within Operation model's max_length=50