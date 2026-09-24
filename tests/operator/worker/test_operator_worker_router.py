from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from beanie import PydanticObjectId
from app.core.security import get_current_operator_user
from app.models.department import Department
from app.schemas.index import Gender, PoliceVerificationStatus, Status, WorkerStatus
from app.schemas.v1.worker import WorkerListResponse, WorkerResponse


@pytest.fixture
def sample_assigned_dept():
    return Department(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99"),
        department_public_id="dep_assigned123",
        name="Stitching",
        code="ST",
        status=Status.ACTIVE,
    )


@pytest.fixture
def sample_unauthorized_dept():
    return Department(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f88"),
        department_public_id="dep_unauth456",
        name="Finishing",
        code="FN",
        status=Status.ACTIVE,
    )


@pytest.fixture
def sample_worker_response():
    return WorkerResponse(
        worker_public_id="wor_assigned001",
        name="Muhammad Ali",
        cnic="3520112345671",
        formatted_cnic="35201-1234567-1",
        is_foreign=False,
        date_of_joining=date(2022, 1, 1),
        date_of_birth=date(1995, 1, 1),
        father_husband_name="Ali",
        department_public_id="dep_assigned123",
        department_name="Stitching",
        police_verification=PoliceVerificationStatus.YES,
        status=WorkerStatus.ACTIVE,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


class TestOperatorWorkerRouterIntegration:
    """Integration tests for operator worker scoping and authorization."""

    @pytest.mark.asyncio
    async def test_operator_with_no_departments_returns_empty_list(
        self, app, client, sample_operator_user
    ):
        sample_operator_user.department_ids = []
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user

        response = await client.get("/api/operator/workers")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["total"] == 0
        assert res_json["data"]["items"] == []
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.worker_router.department_repository.get_department_by_identifier")
    @patch("app.router.v1.operator.worker_router.department_repository.get_departments_by_ids")
    async def test_operator_requesting_unauthorized_dept_raises_403(
        self,
        mock_get_depts,
        mock_get_target_dept,
        app,
        client,
        sample_operator_user,
        sample_assigned_dept,
        sample_unauthorized_dept,
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_depts.return_value = [sample_assigned_dept]
        mock_get_target_dept.return_value = sample_unauthorized_dept

        response = await client.get("/api/operator/workers?departmentPublicId=dep_unauth456")

        assert response.status_code == 403
        assert "not authorized" in response.json()["detail"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.worker_router.worker_service.get_workers")
    @patch("app.router.v1.operator.worker_router.department_repository.get_departments_by_ids")
    async def test_operator_get_scoped_workers_success(
        self,
        mock_get_depts,
        mock_get_workers,
        app,
        client,
        sample_operator_user,
        sample_assigned_dept,
        sample_worker_response,
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_depts.return_value = [sample_assigned_dept]
        mock_get_workers.return_value = WorkerListResponse(
            total=1,
            page=1,
            limit=100,
            items=[sample_worker_response],
        )

        response = await client.get("/api/operator/workers")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["total"] == 1
        assert res_json["data"]["items"][0]["workerPublicId"] == "wor_assigned001"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_operator_workers_unauthenticated_raises_401(self, client):
        response = await client.get("/api/operator/workers")
        assert response.status_code == 401
