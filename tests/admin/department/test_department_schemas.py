from datetime import datetime, timezone
from app.schemas.v1.department import (
    DepartmentCreateRequest,
    DepartmentUpdateRequest,
    DepartmentResponse,
    DepartmentListResponse,
)
from app.schemas.index import Status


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

    def test_department_response_alias_serialization(self, mock_object_id):
        now = datetime.now(timezone.utc)
        resp = DepartmentResponse(
            _id=mock_object_id,
            name="Engineering",
            code="ENG-01",
            description="Test Dept",
            status=Status.ACTIVE,
            createdAt=now,
            updatedAt=now,
        )
        data = resp.model_dump(by_alias=True)
        assert data["_id"] == mock_object_id
        assert "createdAt" in data
        assert "updatedAt" in data

    def test_department_list_response(self, mock_object_id):
        now = datetime.now(timezone.utc)
        item = DepartmentResponse(
            _id=mock_object_id,
            name="Engineering",
            code="ENG-01",
            description="Test Dept",
            status=Status.ACTIVE,
            createdAt=now,
            updatedAt=now,
        )
        list_resp = DepartmentListResponse(
            total=1, page=1, limit=20, items=[item]
        )
        assert list_resp.total == 1
        assert len(list_resp.items) == 1