import pytest
from decimal import Decimal
from unittest.mock import patch

from app.core.security import get_current_admin_user
from app.schemas.v1.rate import RateListResponse


class TestCreateRateEndpointIntegration:
    """Integration tests for POST /api/admin/rates."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.create_or_revise_rate")
    async def test_create_rate_route_as_admin_success(
        self, mock_service_create, app, client, mock_admin_user, valid_rate_payload, sample_rate_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_create.return_value = sample_rate_response

        response = await client.post("/api/admin/rates", json=valid_rate_payload)

        assert response.status_code == 201
        data = response.json()["data"]
        assert Decimal(str(data["amount"])) == Decimal("25.5")
        assert data["status"] == "active"


class TestGetRateHistoryEndpointIntegration:
    """Integration tests for GET /api/admin/rates/history."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.get_rate_history")
    async def test_get_rate_history_route_success(
        self, mock_service_history, app, client, mock_admin_user, sample_rate_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_history.return_value = RateListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_rate_response],
        )

        response = await client.get("/api/admin/rates/history?departmentId=60c72b2f9b1d8b2a3c8e4f99")

        assert response.status_code == 200
        data = response.json()["data"]
        assert data["total"] == 1
        assert len(data["items"]) == 1


class TestGetEffectiveRateEndpointIntegration:
    """Integration tests for GET /api/admin/rates/effective."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.get_effective_rate")
    async def test_get_effective_rate_route_success(
        self, mock_service_effective, app, client, mock_admin_user, sample_rate_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_effective.return_value = sample_rate_response

        url = "/api/admin/rates/effective?departmentId=60c72b2f9b1d8b2a3c8e4f99&articleId=60c72b2f9b1d8b2a3c8e4f77&operationId=60c72b2f9b1d8b2a3c8e4f66&date=2024-01-15"
        response = await client.get(url)

        assert response.status_code == 200
        assert response.json()["data"]["_id"] == "60c72b2f9b1d8b2a3c8e4f55"


class TestUpdateRateEndpointIntegration:
    """Integration tests for PUT /api/admin/rates/{id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.update_rate")
    async def test_update_rate_route_success(
        self, mock_service_update, app, client, mock_admin_user, sample_rate_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_update.return_value = sample_rate_response

        response = await client.put(
            "/api/admin/rates/60c72b2f9b1d8b2a3c8e4f55",
            json={"amount": 30.00},
        )

        assert response.status_code == 200


class TestDeleteRateEndpointIntegration:
    """Integration tests for DELETE /api/admin/rates/{id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.delete_rate")
    async def test_delete_rate_route_success(
        self, mock_service_delete, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_delete.return_value = {"message": "Rate record deleted successfully."}

        response = await client.delete("/api/admin/rates/60c72b2f9b1d8b2a3c8e4f55")

        assert response.status_code == 200
        assert "deleted successfully" in response.json()["data"]["message"]