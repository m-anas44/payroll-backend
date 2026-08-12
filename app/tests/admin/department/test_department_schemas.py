from app.schemas.v1.department import DepartmentCreateRequest, DepartmentUpdateRequest
from app.schemas.index import Status


class TestDepartmentRequestSchemaUnit:
    """Unit tests for Department request schema models."""

    def test_department_create_schema_instantiation(self, valid_department_payload):
        req = DepartmentCreateRequest(**valid_department_payload)
        assert req.name == "Cutting Department"
        assert req.code == "CUT-01"
        assert req.status == Status.ACTIVE

    def test_department_update_schema_partial_instantiation(self):
        req = DepartmentUpdateRequest(name="Updated Cutting")
        assert req.name == "Updated Cutting"
        assert req.code is None
        assert req.status is None