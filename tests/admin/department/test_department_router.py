import pytest
from unittest.mock import patch
from fastapi import HTTPException, status

from app.core.security import get_current_admin_user
from app.schemas.v1.department import DepartmentListResponse


class TestCreateDepartmentEndpointIntegration:
    """Integration tests for POST /api/v1/admin/departments."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.department_router.department_service.create_department")
    async def test_create_department_route_as_admin_success(
        self, mock_service_create, app, client, mock_admin_user, valid_department_payload, sample_department_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_create.return_value = sample_department_response

        response = await client.post("/api/v1/admin/departments", json=valid_department_payload)

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Cutting Department"
        assert data["code"] == "CUT-01"

    @pytest.mark.asyncio
    async def test_create_department_route_as_operator_blocked_403(self, app, client, valid_department_payload):
        def _mock_operator_forbidden():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: Administrator privileges required.",
            )

        app.dependency_overrides[get_current_admin_user] = _mock_operator_forbidden

        response = await client.post("/api/v1/admin/departments", json=valid_department_payload)

        assert response.status_code == 403
        assert "Administrator privileges required" in response.json()["detail"]


class TestGetDepartmentsEndpointIntegration:
    """Integration tests for GET /api/v1/admin/departments."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.department_router.department_service.get_departments")
    async def test_get_departments_list_route_success(
        self, mock_service_get_all, app, client, mock_admin_user, sample_department_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_all.return_value = DepartmentListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_department_response],
        )

        response = await client.get("/api/v1/admin/departments?status=ACTIVE&search=cutting")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["name"] == "Cutting Department"


class TestGetDepartmentByIdEndpointIntegration:
    """Integration tests for GET /api/v1/admin/departments/{id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.department_router.department_service.get_department_by_id")
    async def test_get_department_by_id_route_success(
        self, mock_service_get_id, app, client, mock_admin_user, sample_department_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_id.return_value = sample_department_response

        response = await client.get("/api/v1/admin/departments/60c72b2f9b1d8b2a3c8e4f99")

        assert response.status_code == 200
        assert response.json()["_id"] == "60c72b2f9b1d8b2a3c8e4f99"


class TestUpdateDepartmentEndpointIntegration:
    """Integration tests for PUT /api/v1/admin/departments/{id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.department_router.department_service.update_department")
    async def test_update_department_route_success(
        self, mock_service_update, app, client, mock_admin_user, sample_department_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_update.return_value = sample_department_response

        response = await client.put(
            "/api/v1/admin/departments/60c72b2f9b1d8b2a3c8e4f99",
            json={"name": "Updated Cutting"},
        )

        assert response.status_code == 200


class TestDeleteDepartmentEndpointIntegration:
    """Integration tests for DELETE /api/v1/admin/departments/{id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.department_router.department_service.delete_department")
    async def test_delete_department_route_success(
        self, mock_service_delete, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_delete.return_value = {"message": "Department deleted successfully."}

        response = await client.delete("/api/v1/admin/departments/60c72b2f9b1d8b2a3c8e4f99")

        assert response.status_code == 200
        assert "deleted successfully" in response.json()["message"]