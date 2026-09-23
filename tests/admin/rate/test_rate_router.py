from decimal import Decimal
from unittest.mock import patch
from fastapi import HTTPException, status
import pytest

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
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert Decimal(str(data["amount"])) == Decimal("25.5")
        assert data["ratePublicId"] == "rat_001_stitch"
        assert data["articlePublicId"] == "art_derby_101"
        assert data["operationPublicId"] == "op_stitch_001"
        assert "_id" not in data
        assert "id" not in data
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.create_or_revise_rate")
    async def test_create_rate_article_not_found_raises_404(
        self, mock_service_create, app, client, mock_admin_user, valid_rate_payload
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_create.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Article not found."
        )

        response = await client.post("/api/admin/rates", json=valid_rate_payload)

        assert response.status_code == 404
        assert "Article not found." in response.json()["detail"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.create_or_revise_rate")
    async def test_create_rate_operation_mismatch_raises_400(
        self, mock_service_create, app, client, mock_admin_user, valid_rate_payload
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_create.side_effect = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Operation does not belong to article."
        )

        response = await client.post("/api/admin/rates", json=valid_rate_payload)

        assert response.status_code == 400
        assert "does not belong" in response.json()["detail"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_create_rate_invalid_payload_raises_422(self, app, client, mock_admin_user):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user

        response = await client.post("/api/admin/rates", json={"amount": -5})

        assert response.status_code == 422
        app.dependency_overrides.clear()


class TestGetRatesEndpointIntegration:
    """Integration tests for GET /api/admin/rates."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.get_rates")
    async def test_get_rates_list_route_success(
        self, mock_service_get_rates, app, client, mock_admin_user, sample_rate_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_rates.return_value = RateListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_rate_response],
        )

        response = await client.get("/api/admin/rates?articleId=art_derby_101&operationId=op_stitch_001")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["ratePublicId"] == "rat_001_stitch"
        assert "_id" not in data["items"][0]
        assert "id" not in data["items"][0]
        app.dependency_overrides.clear()


class TestGetRateHistoryEndpointIntegration:
    """Integration tests for GET /api/admin/rates/history."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.get_rates")
    async def test_get_rate_history_route_success(
        self, mock_service_get_rates, app, client, mock_admin_user, sample_rate_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_rates.return_value = RateListResponse(
            total=1,
            page=1,
            limit=10,
            items=[sample_rate_response],
        )

        response = await client.get("/api/admin/rates/history?articleId=art_derby_101&operationId=op_stitch_001")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["ratePublicId"] == "rat_001_stitch"
        app.dependency_overrides.clear()


class TestGetEffectiveRateEndpointIntegration:
    """Integration tests for GET /api/admin/rates/effective."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.get_effective_rate")
    async def test_get_effective_rate_route_success(
        self, mock_service_effective, app, client, mock_admin_user, sample_rate_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_effective.return_value = sample_rate_response

        url = "/api/admin/rates/effective?articleId=art_derby_101&operationId=op_stitch_001&date=2026-01-15"
        response = await client.get(url)

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["ratePublicId"] == "rat_001_stitch"
        assert "_id" not in res_json["data"]
        assert "id" not in res_json["data"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.get_effective_rate")
    async def test_get_effective_rate_not_found_raises_404(
        self, mock_service_effective, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_effective.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No active rate found."
        )

        url = "/api/admin/rates/effective?articleId=art_derby_101&operationId=op_stitch_001"
        response = await client.get(url)

        assert response.status_code == 404
        assert "No active rate found" in response.json()["detail"]
        app.dependency_overrides.clear()


class TestGetRateByIdEndpointIntegration:
    """Integration tests for GET /api/admin/rates/{rate_id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.get_rate_by_id")
    async def test_get_rate_by_id_success(
        self, mock_service_get_id, app, client, mock_admin_user, sample_rate_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_id.return_value = sample_rate_response

        response = await client.get("/api/admin/rates/rat_001_stitch")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["ratePublicId"] == "rat_001_stitch"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.get_rate_by_id")
    async def test_get_rate_by_id_not_found_raises_404(
        self, mock_service_get_id, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_id.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rate record not found."
        )

        response = await client.get("/api/admin/rates/rat_nonexistent")

        assert response.status_code == 404
        app.dependency_overrides.clear()


class TestUpdateRateEndpointIntegration:
    """Integration tests for PUT /api/admin/rates/{rate_id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.update_rate")
    async def test_update_rate_route_success(
        self, mock_service_update, app, client, mock_admin_user, sample_rate_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_update.return_value = sample_rate_response

        response = await client.put(
            "/api/admin/rates/rat_001_stitch",
            json={"amount": 30.00},
        )

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["ratePublicId"] == "rat_001_stitch"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.update_rate")
    async def test_update_rate_invalid_revision_raises_400(
        self, mock_service_update, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_update.side_effect = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Only active rates can be revised."
        )

        response = await client.put(
            "/api/admin/rates/rat_001_stitch",
            json={"amount": 30.00},
        )

        assert response.status_code == 400
        assert "Only active rates" in response.json()["detail"]
        app.dependency_overrides.clear()


class TestDeleteRateEndpointIntegration:
    """Integration tests for DELETE /api/admin/rates/{rate_id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.delete_rate")
    async def test_delete_rate_route_success(
        self, mock_service_delete, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_delete.return_value = {"message": "Rate 'rat_001_stitch' deleted successfully."}

        response = await client.delete("/api/admin/rates/rat_001_stitch")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert "deleted successfully" in res_json["data"]["message"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.rate_router.rate_service.delete_rate")
    async def test_delete_rate_not_found_raises_404(
        self, mock_service_delete, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_delete.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rate record not found."
        )

        response = await client.delete("/api/admin/rates/rat_nonexistent")

        assert response.status_code == 404
        app.dependency_overrides.clear()