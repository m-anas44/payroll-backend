from unittest.mock import patch

import pytest
from app.core.security import get_current_admin_user
from app.schemas.index import PoliceVerificationStatus, WorkerStatus
from app.schemas.v1.worker import (
    SkippedWorkerRecord,
    WorkerBatchResponse,
    WorkerExportPdfResponse,
    WorkerListResponse,
)
from fastapi import HTTPException, status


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
        assert data["cnic"] == "3520212345671"
        assert data["formattedCnic"] == "35202-1234567-1"
        assert data["workerPublicId"] == "wor_test12345678901234567"
        assert data["departmentPublicId"] == sample_worker_response.department_public_id
        assert data["departmentName"] == sample_worker_response.department_name
        assert "_id" not in data
        assert "id" not in data
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.create_worker")
    async def test_create_worker_route_duplicate_cnic_conflict(
        self, mock_service_create, app, client, mock_admin_user, valid_worker_payload
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_create.side_effect = HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Worker with ID/CNIC '35202-1234567-1' already exists.",
        )

        response = await client.post("/api/admin/workers", json=valid_worker_payload)

        assert response.status_code == 409
        res_json = response.json()
        assert "already exists" in res_json["detail"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.create_worker")
    async def test_create_worker_route_department_not_found(
        self, mock_service_create, app, client, mock_admin_user, valid_worker_payload
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_create.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Department 'dep_nonexistent' does not exist.",
        )

        response = await client.post("/api/admin/workers", json=valid_worker_payload)

        assert response.status_code == 404
        res_json = response.json()
        assert "does not exist" in res_json["detail"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_create_worker_route_validation_error_missing_field(
        self, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user

        response = await client.post("/api/admin/workers", json={"name": "Muhammad Ali"})

        assert response.status_code == 422
        app.dependency_overrides.clear()


class TestCreateWorkersBatchEndpointIntegration:
    """Integration tests for POST /api/admin/workers/batch."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.create_workers_batch")
    async def test_create_workers_batch_route_success(
        self, mock_service_batch, app, client, mock_admin_user, valid_worker_payload
    ):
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
        assert data["skippedRecords"] == []
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.create_workers_batch")
    async def test_create_workers_batch_route_with_skipped_records(
        self, mock_service_batch, app, client, mock_admin_user, valid_worker_payload
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_batch.return_value = WorkerBatchResponse(
            totalSubmitted=2,
            totalCreated=1,
            totalSkipped=1,
            skippedRecords=[
                SkippedWorkerRecord(
                    cnic="35202-1234567-1",
                    name="Muhammad Ali",
                    reason="Department 'dep_missing' does not exist.",
                )
            ],
        )

        batch_payload = {"workers": [valid_worker_payload, valid_worker_payload]}
        response = await client.post("/api/admin/workers/batch", json=batch_payload)

        assert response.status_code == 201
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["totalSubmitted"] == 2
        assert data["totalCreated"] == 1
        assert data["totalSkipped"] == 1
        assert len(data["skippedRecords"]) == 1
        assert data["skippedRecords"][0]["reason"] == "Department 'dep_missing' does not exist."
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_create_workers_batch_empty_payload_raises_422(
        self, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user

        response = await client.post("/api/admin/workers/batch", json={"workers": []})

        assert response.status_code == 422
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

        response = await client.get(
            "/api/admin/workers?status=active&departmentPublicId=dep_test123&policeVerification=no&search=Ali&page=1&limit=20"
        )

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["name"] == "Muhammad Ali"
        assert data["items"][0]["workerPublicId"] == "wor_test12345678901234567"
        assert data["items"][0]["formattedCnic"] == "35202-1234567-1"
        assert "_id" not in data["items"][0]
        assert "id" not in data["items"][0]

        mock_service_get_all.assert_awaited_once_with(
            status_filter=WorkerStatus.ACTIVE,
            department_public_id="dep_test123",
            police_verification=PoliceVerificationStatus.NO,
            search="Ali",
            page=1,
            limit=20,
        )
        app.dependency_overrides.clear()


class TestExportWorkersPdfEndpointIntegration:
    """Integration tests for GET /api/admin/workers/export/pdf."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_pdf_service.export_workers_pdf")
    async def test_export_workers_pdf_route_success(
        self, mock_pdf_service, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_pdf_service.return_value = WorkerExportPdfResponse(
            filename="workers_report_2026.pdf",
            contentType="application/pdf",
            fileBase64="JVBERi0xLjQKJ...",
        )

        response = await client.get("/api/admin/workers/export/pdf?status=active")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["filename"] == "workers_report_2026.pdf"
        assert data["fileBase64"] == "JVBERi0xLjQKJ..."
        assert data["contentType"] == "application/pdf"
        app.dependency_overrides.clear()


class TestGetWorkerByIdEndpointIntegration:
    """Integration tests for GET /api/admin/workers/{worker_identifier}."""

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

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.get_worker_by_id")
    async def test_get_worker_by_id_route_not_found(
        self, mock_service_get_id, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_id.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Worker 'wor_unknown' not found.",
        )

        response = await client.get("/api/admin/workers/wor_unknown")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
        app.dependency_overrides.clear()


class TestUpdateWorkerEndpointIntegration:
    """Integration tests for PUT /api/admin/workers/{worker_identifier}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.update_worker")
    async def test_update_worker_route_success(
        self, mock_service_update, app, client, mock_admin_user, sample_worker_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_update.return_value = sample_worker_response

        response = await client.put(
            "/api/admin/workers/wor_test12345678901234567",
            json={"name": "Muhammad Ali Updated", "departmentPublicId": "dep_new123"},
        )

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.update_worker")
    async def test_update_worker_route_bad_request(
        self, mock_service_update, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_update.side_effect = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pakistani CNIC must be exactly 13 digits.",
        )

        response = await client.put(
            "/api/admin/workers/wor_test12345678901234567",
            json={"isForeign": False},
        )

        assert response.status_code == 400
        assert "13 digits" in response.json()["detail"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.update_worker")
    async def test_update_worker_route_conflict(
        self, mock_service_update, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_update.side_effect = HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Worker with ID '35202-9999999-9' already exists.",
        )

        response = await client.put(
            "/api/admin/workers/wor_test12345678901234567",
            json={"cnic": "35202-9999999-9"},
        )

        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.update_worker")
    async def test_update_worker_route_not_found(
        self, mock_service_update, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_update.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Worker 'wor_unknown' not found.",
        )

        response = await client.put(
            "/api/admin/workers/wor_unknown",
            json={"name": "New Name"},
        )

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
        app.dependency_overrides.clear()


class TestDeleteWorkerEndpointIntegration:
    """Integration tests for DELETE /api/admin/workers/{worker_identifier}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.delete_worker")
    async def test_delete_worker_route_success(
        self, mock_service_delete, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_delete.return_value = {"message": "Worker 'Muhammad Ali' deleted successfully."}

        response = await client.delete("/api/admin/workers/wor_test12345678901234567")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert "deleted successfully" in res_json["data"]["message"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.worker_router.worker_service.delete_worker")
    async def test_delete_worker_route_not_found(
        self, mock_service_delete, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_delete.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Worker 'wor_unknown' not found.",
        )

        response = await client.delete("/api/admin/workers/wor_unknown")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
        app.dependency_overrides.clear()