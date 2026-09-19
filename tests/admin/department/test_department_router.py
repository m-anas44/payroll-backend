from unittest.mock import patch

import pytest
from fastapi import status

from app.core.security import get_current_admin_user
from app.core.utils import get_current_time
from app.schemas.index import Status
from app.schemas.v1.department import DepartmentListResponse, DepartmentResponse


class TestDepartmentRouterIntegration:

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_service.create_department")
    async def test_create_department_route(
        self, mock_create, client, valid_department_payload, sample_admin_user, mock_object_id
    ):
        from app.main import app

        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user

        now = get_current_time()
        mock_create.return_value = DepartmentResponse(
            department_public_id="dep_test12345678901234567",
            name="Engineering",
            code="ENG-01",
            description="Software Engineering Department",
            status=Status.ACTIVE,
            created_at=now,
            updated_at=now,
        )

        response = await client.post("/api/admin/departments", json=valid_department_payload)

        assert response.status_code == status.HTTP_201_CREATED
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["name"] == "Engineering"
        assert data["departmentPublicId"] == "dep_test12345678901234567"
        assert "_id" not in data
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_service.get_departments")
    async def test_get_departments_route(
        self, mock_get_all, client, sample_admin_user, mock_object_id
    ):
        from app.main import app

        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user

        now = get_current_time()
        mock_get_all.return_value = DepartmentListResponse(
            total=1,
            page=1,
            limit=20,
            items=[
                DepartmentResponse(
                    department_public_id="dep_test12345678901234567",
                    name="Engineering",
                    code="ENG-01",
                    description="Software Engineering Department",
                    status=Status.ACTIVE,
                    created_at=now,
                    updated_at=now,
                )
            ],
        )

        response = await client.get("/api/admin/departments?page=1&limit=20")

        assert response.status_code == status.HTTP_200_OK
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["total"] == 1
        assert len(data["items"]) == 1
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_service.delete_department")
    async def test_delete_department_route(
        self, mock_delete, client, sample_admin_user, mock_object_id
    ):
        from app.main import app

        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_delete.return_value = {"message": "Department 'Engineering' deleted successfully."}

        response = await client.delete(f"/api/admin/departments/{mock_object_id}")

        assert response.status_code == status.HTTP_200_OK
        res_json = response.json()
        assert res_json["success"] is True
        assert "deleted successfully" in res_json["data"]["message"]
        app.dependency_overrides.clear()