from unittest.mock import patch

from app.core.security import get_current_admin_user
from app.core.utils import get_current_time
from app.schemas.index import Status
from app.schemas.v1.department import DepartmentListResponse, DepartmentResponse
from fastapi import HTTPException, status
import pytest


class TestDepartmentRouterIntegration:

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_service.create_department")
    async def test_create_department_route(
        self, mock_create, client, valid_department_payload, sample_admin_user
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
        assert "id" not in data
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_service.create_department")
    async def test_create_department_duplicate_raises_400(
        self, mock_create, client, valid_department_payload, sample_admin_user
    ):
        from app.main import app

        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_create.side_effect = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Department with name 'Engineering' already exists."
        )

        response = await client.post("/api/admin/departments", json=valid_department_payload)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_service.get_departments")
    async def test_get_departments_route(
        self, mock_get_all, client, sample_admin_user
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
        assert data["items"][0]["departmentPublicId"] == "dep_test12345678901234567"
        assert "_id" not in data["items"][0]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_service.get_department_by_id")
    async def test_get_department_by_id_route(
        self, mock_get_by_id, client, sample_admin_user
    ):
        from app.main import app

        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        now = get_current_time()
        mock_get_by_id.return_value = DepartmentResponse(
            department_public_id="dep_test12345678901234567",
            name="Engineering",
            code="ENG-01",
            description="Software Engineering Department",
            status=Status.ACTIVE,
            created_at=now,
            updated_at=now,
        )

        response = await client.get("/api/admin/departments/dep_test12345678901234567")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()["data"]
        assert data["departmentPublicId"] == "dep_test12345678901234567"
        assert "_id" not in data
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_service.get_department_by_id")
    async def test_get_department_by_id_not_found_raises_404(
        self, mock_get_by_id, client, sample_admin_user
    ):
        from app.main import app

        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_get_by_id.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Department not found."
        )

        response = await client.get("/api/admin/departments/dep_nonexistent")
        assert response.status_code == status.HTTP_404_NOT_FOUND
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_service.update_department")
    async def test_update_department_route(
        self, mock_update, client, sample_admin_user
    ):
        from app.main import app

        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        now = get_current_time()
        mock_update.return_value = DepartmentResponse(
            department_public_id="dep_test12345678901234567",
            name="Updated Engineering",
            code="ENG-01",
            description="Updated Department",
            status=Status.ACTIVE,
            created_at=now,
            updated_at=now,
        )

        response = await client.put(
            "/api/admin/departments/dep_test12345678901234567",
            json={"name": "Updated Engineering"},
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()["data"]
        assert data["departmentPublicId"] == "dep_test12345678901234567"
        assert "_id" not in data
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_service.delete_department")
    async def test_delete_department_route(
        self, mock_delete, client, sample_admin_user
    ):
        from app.main import app

        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_delete.return_value = {"message": "Department 'Engineering' deleted successfully."}

        response = await client.delete("/api/admin/departments/dep_test12345678901234567")

        assert response.status_code == status.HTTP_200_OK
        res_json = response.json()
        assert res_json["success"] is True
        assert "deleted successfully" in res_json["data"]["message"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.department_service.department_service.delete_department")
    async def test_delete_department_not_found_raises_404(
        self, mock_delete, client, sample_admin_user
    ):
        from app.main import app

        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_delete.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Department not found."
        )

        response = await client.delete("/api/admin/departments/dep_nonexistent")
        assert response.status_code == status.HTTP_404_NOT_FOUND
        app.dependency_overrides.clear()