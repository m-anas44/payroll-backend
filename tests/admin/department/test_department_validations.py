import pytest
from pydantic import ValidationError

from app.schemas.v1.department import DepartmentCreateRequest


class TestDepartmentValidationHelpersUnit:
    """Unit tests for department constraint validation rules."""

    def test_name_min_length_restriction(self):
        with pytest.raises(ValidationError) as exc:
            DepartmentCreateRequest(name="A")  # Min length is 2
        assert "name" in str(exc.value)

    def test_code_max_length_restriction(self):
        with pytest.raises(ValidationError) as exc:
            DepartmentCreateRequest(name="Valid Name", code="C" * 31)  # Max length is 30
        assert "code" in str(exc.value)