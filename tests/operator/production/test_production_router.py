from decimal import Decimal
from unittest.mock import patch

from app.core.security import get_current_admin_user, get_current_operator_user
from app.schemas.v1.production import ProductionBatchResponse, ProductionListResponse
import pytest


class TestSubmitProductionEndpointIntegration:
    """Integration tests for POST /api/operator/production."""

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.production_router.operator_production_service.create_entry")
    async def test_submit_production_route_success(
        self, mock_service_create, app, client, sample_admin_user, valid_production_payload, sample_production_response
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_admin_user
        mock_service_create.return_value = sample_production_response

        response = await client.post("/api/operator/production", json=valid_production_payload)

        assert response.status_code == 201
        data = response.json()["data"]
        assert Decimal(str(data["totalAmount"])) == Decimal("1275.00")
        assert data["status"] == "submitted"
        assert data["productionPublicId"] == "prod_test12345"
        app.dependency_overrides.clear()


class TestSubmitProductionBatchEndpointIntegration:
    """Integration tests for POST /api/operator/production/batch."""

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.production_router.operator_production_service.create_batch_entries")
    async def test_submit_production_batch_route_success(
        self, mock_service_batch, app, client, sample_admin_user, sample_production_response
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_admin_user
        mock_service_batch.return_value = (
            ProductionBatchResponse(
                totalSubmitted=1,
                totalSuccessful=1,
                totalFailed=0,
                createdEntries=[sample_production_response],
                errors=[],
            ),
            "All 1 production entries recorded successfully.",
        )

        batch_payload = {
            "productionDate": "2024-01-15T00:00:00Z",
            "items": [
                {
                    "workerPublicId": "wrk_12345678",
                    "departmentPublicId": "dept_12345678",
                    "articlePublicId": "art_12345678",
                    "operationPublicId": "op_12345678",
                    "quantity": 50,
                }
            ],
        }

        response = await client.post("/api/operator/production/batch", json=batch_payload)

        assert response.status_code == 201
        data = response.json()["data"]
        assert data["totalSuccessful"] == 1


class TestAdminProductionEndpointsIntegration:
    """Integration tests for Admin production management endpoints."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_router.production_service.get_entries")
    async def test_admin_get_all_production_entries_route_success(
        self, mock_service_get_all, app, client, sample_admin_user, sample_production_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_get_all.return_value = ProductionListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_production_response],
        )

        response = await client.get("/api/admin/production?status=submitted")

        assert response.status_code == 200
        data = response.json()["data"]
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["productionPublicId"] == "prod_test12345"