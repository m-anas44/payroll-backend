from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import patch

from app.core.security import get_current_admin_user
from app.schemas.v1.production_target import (
    MonthlyTargetListResponse,
    MonthlyTargetResponse,
)
import pytest


@pytest.fixture
def sample_target_response():
    return MonthlyTargetResponse(
        targetPublicId="tgt_test12345",
        articlePublicId="art_test12345",
        articleNumber="ART-999",
        articleName="Polo Shirt",
        year=2026,
        month=10,
        targetQuantity=Decimal("5000.00"),
        isStrict=True,
        notes="Q4 Target",
        createdAt=datetime.now(timezone.utc),
        updatedAt=datetime.now(timezone.utc),
    )


class TestProductionTargetEndpointsIntegration:
    """Integration tests for /api/admin/production/targets."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_target_router.production_target_service.create_target")
    async def test_create_target_success(
        self, mock_create, app, client, sample_admin_user, sample_target_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_create.return_value = sample_target_response

        payload = {
            "articlePublicId": "art_test12345",
            "year": 2026,
            "month": 10,
            "targetQuantity": 5000,
            "isStrict": True,
            "notes": "Q4 Target",
        }

        response = await client.post("/api/admin/production/targets", json=payload)

        assert response.status_code == 201
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["targetPublicId"] == "tgt_test12345"
        assert data["articlePublicId"] == "art_test12345"
        assert data["isStrict"] is True
        assert Decimal(str(data["targetQuantity"])) == Decimal("5000.00")
        assert "_id" not in data
        assert "id" not in data
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_target_router.production_target_service.get_targets")
    async def test_list_targets_success(
        self, mock_list, app, client, sample_admin_user, sample_target_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_list.return_value = MonthlyTargetListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_target_response],
        )

        response = await client.get("/api/admin/production/targets?year=2026&month=10")

        assert response.status_code == 200
        data = response.json()["data"]
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["targetPublicId"] == "tgt_test12345"
        assert "_id" not in data["items"][0]
        assert "id" not in data["items"][0]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_target_router.production_target_service.get_target_by_id")
    async def test_get_target_by_id_success(
        self, mock_get_by_id, app, client, sample_admin_user, sample_target_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_get_by_id.return_value = sample_target_response

        response = await client.get("/api/admin/production/targets/tgt_test12345")

        assert response.status_code == 200
        data = response.json()["data"]
        assert data["targetPublicId"] == "tgt_test12345"
        assert "_id" not in data
        assert "id" not in data
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_target_router.production_target_service.update_target")
    async def test_update_target_success(
        self, mock_update, app, client, sample_admin_user, sample_target_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_update.return_value = sample_target_response

        payload = {
            "targetQuantity": 6000,
            "isStrict": False,
        }

        response = await client.put("/api/admin/production/targets/tgt_test12345", json=payload)

        assert response.status_code == 200
        data = response.json()["data"]
        assert data["targetPublicId"] == "tgt_test12345"
        assert "_id" not in data
        assert "id" not in data
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_target_router.production_target_service.delete_target")
    async def test_delete_target_success(
        self, mock_delete, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_delete.return_value = {"message": "Monthly target deleted successfully."}

        response = await client.delete("/api/admin/production/targets/tgt_test12345")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["message"] == "Monthly target deleted successfully."
        app.dependency_overrides.clear()
