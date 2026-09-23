from app.core.utils import get_current_time
from app.schemas.index import Status
from app.schemas.v1.department import (
    DepartmentCreateRequest,
    DepartmentListResponse,
    DepartmentResponse,
    DepartmentUpdateRequest,
)


class TestDepartmentSchemasUnit:

    def test_department_create_schema_valid(self, valid_department_payload):
        req = DepartmentCreateRequest(**valid_department_payload)
        assert req.name == "Engineering"
        assert req.code == "ENG-01"
        assert req.status == Status.ACTIVE

    def test_department_update_schema_partial(self):
        req = DepartmentUpdateRequest(name="New Name")
        assert req.name == "New Name"
        assert req.code is None

    def test_department_response_alias_serialization(self):
        now = get_current_time()
        resp = DepartmentResponse(
            department_public_id="dep_test12345678901234567",
            name="Engineering",
            code="ENG-01",
            description="Test Dept",
            status=Status.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        data = resp.model_dump(by_alias=True)
        assert data["departmentPublicId"] == "dep_test12345678901234567"
        assert "_id" not in data
        assert "createdAt" in data
        assert "updatedAt" in data

    def test_department_list_response(self):
        now = get_current_time()
        item = DepartmentResponse(
            department_public_id="dep_test12345678901234567",
            name="Engineering",
            code="ENG-01",
            description="Test Dept",
            status=Status.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        list_resp = DepartmentListResponse(
            total=1, page=1, limit=20, items=[item]
        )
        assert list_resp.total == 1
        assert len(list_resp.items) == 1
        assert list_resp.items[0].department_public_id == "dep_test12345678901234567"