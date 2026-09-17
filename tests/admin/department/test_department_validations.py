import pytest
from pydantic import ValidationError

from app.schemas.v1.department import DepartmentCreateRequest


class TestDepartmentValidationsUnit:

    def test_department_create_missing_required_name_raises_error(self):
        payload = {"code": "ENG-01"}
        with pytest.raises(ValidationError):
            DepartmentCreateRequest(**payload)

    def test_department_create_invalid_status_enum_raises_error(self):
        payload = {"name": "Engineering", "status": "UNKNOWN_STATUS"}
        with pytest.raises(ValidationError):
            DepartmentCreateRequest(**payload)