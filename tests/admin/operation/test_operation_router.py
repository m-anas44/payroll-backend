from unittest.mock import patch

import pytest

from app.core.security import get_current_admin_user
from app.schemas.v1.operation import OperationListResponse


class TestCreateOperationEndpointIntegration:
    """Integration tests for POST /api/admin/operations."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.operation_router.operation_service.create_operation")
    async def test_create_operation_route_as_admin_success(
        self, mock_service_create, app, client, mock_admin_user, valid_operation_payload, sample_operation_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_create.return_value = sample_operation_response

        response = await client.post("/api/admin/operations", json=valid_operation_payload)

        assert response.status_code == 201
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["name"] == "Sleeve Stitching"
        assert data["code"] == "OP-STITCH-01"
        assert data["operationPublicId"] == "op_stitch_001"
        assert "_id" not in data
        assert "id" not in data
        app.dependency_overrides.clear()


class TestGetOperationsEndpointIntegration:
    """Integration tests for GET /api/admin/operations."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.operation_router.operation_service.get_operations")
    async def test_get_operations_list_route_success(
        self, mock_service_get_all, app, client, mock_admin_user, sample_operation_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_all.return_value = OperationListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_operation_response],
        )

        response = await client.get("/api/admin/operations?search=stitching")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["operationPublicId"] == "op_stitch_001"
        assert data["items"][0]["name"] == "Sleeve Stitching"
        assert "_id" not in data["items"][0]
        assert "id" not in data["items"][0]
        app.dependency_overrides.clear()


class TestGetOperationByIdEndpointIntegration:
    """Integration tests for GET /api/admin/operations/{operation_id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.operation_router.operation_service.get_operation_by_id")
    async def test_get_operation_by_id_route_success(
        self, mock_service_get_id, app, client, mock_admin_user, sample_operation_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_id.return_value = sample_operation_response

        response = await client.get("/api/admin/operations/op_stitch_001")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["operationPublicId"] == "op_stitch_001"
        assert "_id" not in res_json["data"]
        assert "id" not in res_json["data"]
        app.dependency_overrides.clear()


class TestUpdateOperationEndpointIntegration:
    """Integration tests for PUT /api/admin/operations/{operation_id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.operation_router.operation_service.update_operation")
    async def test_update_operation_route_success(
        self, mock_service_update, app, client, mock_admin_user, sample_operation_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_update.return_value = sample_operation_response

        response = await client.put(
            "/api/admin/operations/op_stitch_001",
            json={"name": "Updated Sleeve Stitching"},
        )

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["operationPublicId"] == "op_stitch_001"
        app.dependency_overrides.clear()


class TestDeleteOperationEndpointIntegration:
    """Integration tests for DELETE /api/admin/operations/{operation_id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.operation_router.operation_service.delete_operation")
    async def test_delete_operation_route_success(
        self, mock_service_delete, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_delete.return_value = {"message": "Operation 'Sleeve Stitching' deleted successfully."}

        response = await client.delete("/api/admin/operations/op_stitch_001")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert "deleted successfully" in res_json["data"]["message"]
        app.dependency_overrides.clear()