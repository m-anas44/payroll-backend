from unittest.mock import patch

import pytest

from app.core.security import get_current_admin_user
from app.schemas.v1.production_target import MonthlyTargetListResponse


class TestProductionTargetRouterIntegration:
    """Integration tests for /api/admin/targets endpoints."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_target_router.production_target_service.create_target")
    async def test_create_target_route_as_admin_success(
        self, mock_create, app, client, sample_admin_user, valid_target_create_payload, sample_target_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_create.return_value = sample_target_response

        response = await client.post("/api/admin/targets", json=valid_target_create_payload)

        assert response.status_code == 201
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["targetPublicId"] == sample_target_response.target_public_id
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_create_target_invalid_payload_raises_422(self, app, client, sample_admin_user):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user

        response = await client.post("/api/admin/targets", json={"targetQuantity": -5})

        assert response.status_code == 422
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_target_router.production_target_service.get_targets")
    async def test_list_targets_route_success(
        self, mock_get_targets, app, client, sample_admin_user, sample_target_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_get_targets.return_value = MonthlyTargetListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_target_response],
        )

        response = await client.get("/api/admin/targets?year=2026&month=9")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["total"] == 1
        assert len(res_json["data"]["items"]) == 1
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_target_router.production_target_service.get_target_by_id")
    async def test_get_target_by_id_route_success(
        self, mock_get_id, app, client, sample_admin_user, sample_target_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_get_id.return_value = sample_target_response

        response = await client.get("/api/admin/targets/tar_target12345")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["targetPublicId"] == "tar_target12345"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_target_router.production_target_service.update_target")
    async def test_update_target_route_success(
        self, mock_update, app, client, sample_admin_user, sample_target_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_update.return_value = sample_target_response

        response = await client.put(
            "/api/admin/targets/tar_target12345",
            json={"targetQuantity": "2000.00", "isStrict": False},
        )

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_target_router.production_target_service.delete_target")
    async def test_delete_target_route_success(
        self, mock_delete, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_delete.return_value = {"message": "Monthly target deleted successfully."}

        response = await client.delete("/api/admin/targets/tar_target12345")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert "deleted successfully" in res_json["data"]["message"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_target_endpoints_unauthenticated_raises_401(self, client):
        response = await client.get("/api/admin/targets")
        assert response.status_code == 401
