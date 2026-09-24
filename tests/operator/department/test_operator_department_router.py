from datetime import datetime, timezone
from unittest.mock import patch

import pytest
from beanie import PydanticObjectId
from app.core.security import get_current_operator_user
from app.models.department import Department
from app.schemas.index import Status


@pytest.fixture
def sample_active_dept():
    return Department(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99"),
        department_public_id="dep_active123",
        name="Stitching",
        code="ST",
        status=Status.ACTIVE,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def sample_inactive_dept():
    return Department(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f77"),
        department_public_id="dep_inactive456",
        name="Old Packing",
        code="OP",
        status=Status.INACTIVE,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


class TestOperatorDepartmentRouterIntegration:
    """Integration tests for GET /api/operator/departments."""

    @pytest.mark.asyncio
    async def test_operator_with_no_departments_returns_empty_list(
        self, app, client, sample_operator_user
    ):
        sample_operator_user.department_ids = []
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user

        response = await client.get("/api/operator/departments")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["total"] == 0
        assert res_json["data"]["items"] == []
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.department_router.department_repository.get_departments_by_ids")
    async def test_operator_get_departments_filters_only_active(
        self,
        mock_get_depts,
        app,
        client,
        sample_operator_user,
        sample_active_dept,
        sample_inactive_dept,
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_depts.return_value = [sample_active_dept, sample_inactive_dept]

        response = await client.get("/api/operator/departments")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["departmentPublicId"] == "dep_active123"
        assert data["items"][0]["status"] == "active"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_operator_departments_unauthenticated_raises_401(self, client):
        response = await client.get("/api/operator/departments")
        assert response.status_code == 401
