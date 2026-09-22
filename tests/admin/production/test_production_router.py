from decimal import Decimal
from unittest.mock import patch
from fastapi import HTTPException, status
import pytest

from app.core.security import get_current_admin_user
from app.schemas.v1.production import (
    ProductionBatchResponse,
    ProductionListResponse,
)


class TestCreateProductionEndpointIntegration:
    """Integration tests for POST /api/admin/production."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_router.production_service.create_entry")
    async def test_create_production_entry_success(
        self, mock_service_create, app, client, sample_admin_user, valid_production_payload, sample_production_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_create.return_value = sample_production_response

        response = await client.post("/api/admin/production", json=valid_production_payload)

        assert response.status_code == 201
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["productionPublicId"] == "prod_test12345"
        assert data["workerPublicId"] == "wrk_12345678"
        assert data["departmentPublicId"] == "dept_12345678"
        assert Decimal(str(data["totalAmount"])) == Decimal("1275.00")
        assert "_id" not in data
        assert "id" not in data
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_router.production_service.create_entry")
    async def test_create_production_entry_worker_not_found_raises_404(
        self, mock_service_create, app, client, sample_admin_user, valid_production_payload
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_create.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Worker not found."
        )

        response = await client.post("/api/admin/production", json=valid_production_payload)

        assert response.status_code == 404
        assert "Worker not found." in response.json()["detail"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_router.production_service.create_entry")
    async def test_create_production_entry_duplicate_raises_400(
        self, mock_service_create, app, client, sample_admin_user, valid_production_payload
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_create.side_effect = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Production record already exists."
        )

        response = await client.post("/api/admin/production", json=valid_production_payload)

        assert response.status_code == 400
        assert "already exists" in response.json()["detail"]
        app.dependency_overrides.clear()


class TestCreateBatchProductionEndpointIntegration:
    """Integration tests for POST /api/admin/production/batch."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_router.production_service.create_batch_entries")
    async def test_create_batch_production_success(
        self, mock_service_batch, app, client, sample_admin_user, sample_production_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_batch.return_value = (
            ProductionBatchResponse(
                totalSubmitted=1,
                totalSuccessful=1,
                totalFailed=0,
                createdEntries=[sample_production_response],
                errors=[],
            ),
            "1 production entries recorded successfully.",
        )

        batch_payload = {
            "productionDate": "2026-01-15T00:00:00Z",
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

        response = await client.post("/api/admin/production/batch", json=batch_payload)

        assert response.status_code == 201
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["totalSuccessful"] == 1
        app.dependency_overrides.clear()


class TestGetProductionListEndpointIntegration:
    """Integration tests for GET /api/admin/production."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_router.production_service.get_entries")
    async def test_get_production_entries_list_success(
        self, mock_service_get, app, client, sample_admin_user, sample_production_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_get.return_value = ProductionListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_production_response],
        )

        response = await client.get("/api/admin/production?status=submitted&workerPublicId=wrk_12345678")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["productionPublicId"] == "prod_test12345"
        app.dependency_overrides.clear()


class TestGetProductionByIdEndpointIntegration:
    """Integration tests for GET /api/admin/production/{entry_id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_router.production_service.get_entry_by_id")
    async def test_get_production_entry_by_id_success(
        self, mock_service_get_id, app, client, sample_admin_user, sample_production_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_get_id.return_value = sample_production_response

        response = await client.get("/api/admin/production/prod_test12345")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["productionPublicId"] == "prod_test12345"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_router.production_service.get_entry_by_id")
    async def test_get_production_entry_not_found_raises_404(
        self, mock_service_get_id, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_get_id.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Production entry not found."
        )

        response = await client.get("/api/admin/production/prod_nonexistent")

        assert response.status_code == 404
        app.dependency_overrides.clear()


class TestUpdateProductionEndpointIntegration:
    """Integration tests for PUT /api/admin/production/{entry_id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_router.production_service.update_entry")
    async def test_update_production_entry_success(
        self, mock_service_update, app, client, sample_admin_user, sample_production_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_update.return_value = sample_production_response

        response = await client.put(
            "/api/admin/production/prod_test12345",
            json={"quantity": 60},
        )

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["productionPublicId"] == "prod_test12345"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_router.production_service.update_entry")
    async def test_update_production_entry_bad_request_raises_400(
        self, mock_service_update, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_update.side_effect = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot update approved entry."
        )

        response = await client.put(
            "/api/admin/production/prod_test12345",
            json={"quantity": 60},
        )

        assert response.status_code == 400
        app.dependency_overrides.clear()


class TestBulkStatusProductionEndpointIntegration:
    """Integration tests for PATCH /api/admin/production/status."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_router.production_service.update_bulk_status")
    async def test_bulk_status_update_success(
        self, mock_bulk_status, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_bulk_status.return_value = {"message": "Updated status of 2 entries."}

        response = await client.patch(
            "/api/admin/production/status",
            json={"status": "approved", "entryIds": ["prod_1", "prod_2"]},
        )

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert "Updated status" in res_json["data"]["message"]
        app.dependency_overrides.clear()


class TestDeleteProductionEndpointIntegration:
    """Integration tests for DELETE /api/admin/production/{entry_id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_router.production_service.delete_entry")
    async def test_delete_production_entry_success(
        self, mock_service_delete, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_delete.return_value = {"message": "Production entry deleted successfully."}

        response = await client.delete("/api/admin/production/prod_test12345")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert "deleted successfully" in res_json["data"]["message"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.production_router.production_service.delete_entry")
    async def test_delete_production_entry_not_found_raises_404(
        self, mock_service_delete, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service_delete.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Production entry not found."
        )

        response = await client.delete("/api/admin/production/prod_nonexistent")

        assert response.status_code == 404
        app.dependency_overrides.clear()
