from unittest.mock import patch

import pytest

from app.core.security import get_current_admin_user


class TestDashboardRouterIntegration:
    """Integration tests for GET /api/admin/dashboard."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.dashboard_router.dashboard_service.get_dashboard_data")
    async def test_get_dashboard_as_admin_success(
        self, mock_service, app, client, sample_admin_user, sample_dashboard_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service.return_value = sample_dashboard_response

        response = await client.get("/api/admin/dashboard")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["message"] == "Dashboard metrics retrieved successfully"
        data = res_json["data"]
        assert data["month"] == "2026-09"
        assert data["kpis"]["totalPieces"] == 1500
        assert len(data["dailyTrends"]) == 1
        assert len(data["departmentDistribution"]) == 1
        assert len(data["articleTargets"]) == 1
        assert data["payrollBreakdown"]["netPayable"] == "38000.00"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.dashboard_router.dashboard_service.get_dashboard_data")
    async def test_get_dashboard_with_month_query(
        self, mock_service, app, client, sample_admin_user, sample_dashboard_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_service.return_value = sample_dashboard_response

        response = await client.get("/api/admin/dashboard?month=2026-09")

        assert response.status_code == 200
        mock_service.assert_called_once_with(month_str="2026-09")
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_get_dashboard_unauthenticated_raises_401(self, client):
        response = await client.get("/api/admin/dashboard")
        assert response.status_code == 401
