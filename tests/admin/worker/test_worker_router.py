from unittest.mock import patch
import pytest

from app.core.security import get_current_admin_user
from app.schemas.v1.worker import WorkerListResponse


class TestCreateWorkerEndpointIntegration:
    """Integration tests for POST /api/admin/workers."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.create_worker")
    async def test_create_worker_route_as_admin_success(
        self, mock_service_create, app, client, mock_admin_user, valid_worker_payload, sample_worker_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_create.return_value = sample_worker_response

        response = await client.post("/api/admin/workers", json=valid_worker_payload)

        assert response.status_code == 201
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["name"] == "Muhammad Ali"
        assert data["cnic"] == "35202-1234567-1"
        assert data["workerPublicId"] == "wor_test12345678901234567"
        assert "_id" not in data
        assert "id" not in data
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.create_workers_batch")
    async def test_create_workers_batch_route_success(
        self, mock_service_batch, app, client, mock_admin_user, valid_worker_payload
    ):
        from app.schemas.v1.worker import WorkerBatchResponse
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_batch.return_value = WorkerBatchResponse(
            totalSubmitted=1,
            totalCreated=1,
            totalSkipped=0,
            skippedRecords=[],
        )

        batch_payload = {"workers": [valid_worker_payload]}
        response = await client.post("/api/admin/workers/batch", json=batch_payload)

        assert response.status_code == 201
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["totalSubmitted"] == 1
        assert data["totalCreated"] == 1
        assert data["totalSkipped"] == 0
        app.dependency_overrides.clear()


class TestGetWorkersEndpointIntegration:
    """Integration tests for GET /api/admin/workers."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.get_workers")
    async def test_get_workers_list_route_success(
        self, mock_service_get_all, app, client, mock_admin_user, sample_worker_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_all.return_value = WorkerListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_worker_response],
        )

        response = await client.get("/api/admin/workers?status=active&search=Ali")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["name"] == "Muhammad Ali"
        assert data["items"][0]["workerPublicId"] == "wor_test12345678901234567"
        assert "_id" not in data["items"][0]
        assert "id" not in data["items"][0]
        app.dependency_overrides.clear()


class TestGetWorkerByIdEndpointIntegration:
    """Integration tests for GET /api/admin/workers/{id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.get_worker_by_id")
    async def test_get_worker_by_id_route_success(
        self, mock_service_get_id, app, client, mock_admin_user, sample_worker_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_id.return_value = sample_worker_response

        response = await client.get("/api/admin/workers/wor_test12345678901234567")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["workerPublicId"] == "wor_test12345678901234567"
        assert "_id" not in res_json["data"]
        assert "id" not in res_json["data"]
        app.dependency_overrides.clear()


class TestUpdateWorkerEndpointIntegration:
    """Integration tests for PUT /api/admin/workers/{id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.update_worker")
    async def test_update_worker_route_success(
        self, mock_service_update, app, client, mock_admin_user, sample_worker_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_update.return_value = sample_worker_response

        response = await client.put(
            "/api/admin/workers/60c72b2f9b1d8b2a3c8e4f88",
            json={"name": "Muhammad Ali Updated"},
        )

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        app.dependency_overrides.clear()


class TestDeleteWorkerEndpointIntegration:
    """Integration tests for DELETE /api/admin/workers/{id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.delete_worker")
    async def test_delete_worker_route_success(
        self, mock_service_delete, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_delete.return_value = {"message": "Worker 'Muhammad Ali' deleted successfully."}

        response = await client.delete("/api/admin/workers/60c72b2f9b1d8b2a3c8e4f88")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert "deleted successfully" in res_json["data"]["message"]
        app.dependency_overrides.clear()