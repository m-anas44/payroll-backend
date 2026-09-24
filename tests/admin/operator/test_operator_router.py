from unittest.mock import patch

import pytest

from app.core.security import get_current_admin_user
from app.schemas.v1.operator import OperatorListResponse


class TestCreateOperatorEndpointIntegration:
    """Integration tests for POST /api/admin/operators."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.operator_router.operator_service.create_operator")
    async def test_create_operator_route_as_admin_success(
        self, mock_service_create, app, client, sample_admin_user, valid_operator_payload, sample_operator_create_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_create.return_value = sample_operator_create_response

        response = await client.post("/api/admin/operators", json=valid_operator_payload)

        assert response.status_code == 201
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["name"] == "Operator Jane"
        assert data["email"] == "operator.jane@example.com"
        assert data["generatedPassword"] == "GeneratedPass123!"
        app.dependency_overrides.clear()


class TestGetOperatorsEndpointIntegration:
    """Integration tests for GET /api/admin/operators."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.operator_router.operator_service.get_operators")
    async def test_get_operators_list_route_success(
        self, mock_service_get_all, app, client, sample_admin_user, sample_operator_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_get_all.return_value = OperatorListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_operator_response],
        )

        response = await client.get("/api/admin/operators")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["name"] == "Operator Jane"
        app.dependency_overrides.clear()


class TestGetOperatorByIdEndpointIntegration:
    """Integration tests for GET /api/admin/operators/{id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.operator_router.operator_service.get_operator_by_id")
    async def test_get_operator_by_id_route_success(
        self, mock_service_get_id, app, client, sample_admin_user, sample_operator_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_get_id.return_value = sample_operator_response

        response = await client.get("/api/admin/operators/60c72b2f9b1d8b2a3c8e4f11")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["userPublicId"] == "usr_op12345678901234567"
        app.dependency_overrides.clear()


class TestUpdateOperatorEndpointIntegration:
    """Integration tests for PUT /api/admin/operators/{id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.operator_router.operator_service.update_operator")
    async def test_update_operator_route_success(
        self, mock_service_update, app, client, sample_admin_user, sample_operator_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_update.return_value = sample_operator_response

        response = await client.put(
            "/api/admin/operators/60c72b2f9b1d8b2a3c8e4f11",
            json={"name": "Updated Operator Jane"},
        )

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        app.dependency_overrides.clear()


class TestDeleteOperatorEndpointIntegration:
    """Integration tests for DELETE /api/admin/operators/{id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.operator_router.operator_service.delete_operator")
    async def test_delete_operator_route_success(
        self, mock_service_delete, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_delete.return_value = {"message": "Operator 'Operator Jane' deleted successfully."}

        response = await client.delete("/api/admin/operators/60c72b2f9b1d8b2a3c8e4f11")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert "deleted successfully" in res_json["data"]["message"]
        app.dependency_overrides.clear()


class TestRotateOperatorPasswordIntegration:
    """Integration tests for POST /api/admin/operators/{id}/rotate-password."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.operator_router.operator_service.rotate_operator_password")
    async def test_rotate_operator_password_success(
        self, mock_rotate, app, client, sample_admin_user
    ):
        from app.schemas.v1.operator import OperatorPasswordRotateResponse

        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_rotate.return_value = OperatorPasswordRotateResponse(
            userPublicId="usr_op123",
            name="Operator Jane",
            email="operator.jane@example.com",
            generatedPassword="NewSecurePass123!",
            message="Operator password rotated successfully.",
        )

        response = await client.post("/api/admin/operators/usr_op123/rotate-password")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["generatedPassword"] == "NewSecurePass123!"
        assert res_json["data"]["userPublicId"] == "usr_op123"
        app.dependency_overrides.clear()

