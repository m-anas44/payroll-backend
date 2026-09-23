from pydantic import ValidationError

from app.schemas.v1.department import DepartmentCreateRequest, DepartmentUpdateRequest
import pytest


class TestDepartmentValidationsUnit:

    def test_department_create_missing_required_name_raises_error(self):
        payload = {"code": "ENG-01"}
        with pytest.raises(ValidationError):
            DepartmentCreateRequest(**payload)

    def test_department_create_empty_name_raises_error(self):
        payload = {"name": "", "code": "ENG-01"}
        with pytest.raises(ValidationError):
            DepartmentCreateRequest(**payload)

    def test_department_create_invalid_status_enum_raises_error(self):
        payload = {"name": "Engineering", "status": "UNKNOWN_STATUS"}
        with pytest.raises(ValidationError):
            DepartmentCreateRequest(**payload)

    def test_department_name_too_long_raises_error(self):
        payload = {"name": "N" * 101}  # Max 100
        with pytest.raises(ValidationError):
            DepartmentCreateRequest(**payload)

    def test_department_code_too_long_raises_error(self):
        payload = {"name": "Engineering", "code": "C" * 51}  # Max 50
        with pytest.raises(ValidationError):
            DepartmentCreateRequest(**payload)

    def test_department_description_too_long_raises_error(self):
        payload = {"name": "Engineering", "description": "D" * 501}  # Max 500
        with pytest.raises(ValidationError):
            DepartmentCreateRequest(**payload)

    def test_department_update_validations(self):
        with pytest.raises(ValidationError):
            DepartmentUpdateRequest(name="")
        with pytest.raises(ValidationError):
            DepartmentUpdateRequest(code="C" * 51)