from decimal import Decimal
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException, status

from app.core.security import get_current_admin_user
from app.schemas.index import PayrollStatus
from app.schemas.v1.payroll import (
    DepartmentWiseReportItem,
    DepartmentWiseReportResponse,
    LabourWiseReportItem,
    LabourWiseReportResponse,
    MonthlyPayrollListResponse,
)


class TestPayrollRouterIntegration:

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_service.get_monthly_payrolls")
    async def test_get_payrolls_success(
        self, mock_get_payrolls, app, client, sample_admin_user, sample_payroll_summary_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_get_payrolls.return_value = MonthlyPayrollListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_payroll_summary_response],
        )

        response = await client.get("/api/admin/payroll?month=2026-01")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["payrollPublicId"] == "prl_test12345"
        assert "_id" not in data["items"][0]
        assert "id" not in data["items"][0]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_service.get_monthly_payrolls")
    async def test_get_payrolls_invalid_month_format(
        self, mock_get_payrolls, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_get_payrolls.side_effect = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Month parameter must be in YYYY-MM format.",
        )

        response = await client.get("/api/admin/payroll?month=invalid")

        assert response.status_code == 400
        assert "Month parameter must be in YYYY-MM format." in response.json()["detail"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_service.get_payroll_by_month")
    async def test_get_payroll_by_month_success(
        self, mock_get_month, app, client, sample_admin_user, sample_payroll_summary_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_get_month.return_value = sample_payroll_summary_response

        response = await client.get("/api/admin/payroll/2026-01")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["payrollPublicId"] == "prl_test12345"
        assert res_json["data"]["monthString"] == "2026-01"
        assert "_id" not in res_json["data"]
        assert "id" not in res_json["data"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_service.get_payroll_by_month")
    async def test_get_payroll_by_month_invalid_format(
        self, mock_get_month, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_get_month.side_effect = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Month parameter must be in YYYY-MM format.",
        )

        response = await client.get("/api/admin/payroll/invalid-month")

        assert response.status_code == 400
        assert "Month parameter must be in YYYY-MM format." in response.json()["detail"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_service._to_payroll_summary_response")
    @patch("app.router.v1.admin.payroll_router.payroll_service.generate_monthly_payroll")
    async def test_reconcile_payroll_success(
        self, mock_gen, mock_summary, app, client, sample_admin_user, sample_payroll_summary_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_gen.return_value = MagicMock()
        mock_summary.return_value = sample_payroll_summary_response

        response = await client.post("/api/admin/payroll/reconcile?month=2026-01")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["payrollPublicId"] == "prl_test12345"
        mock_gen.assert_called_once_with(year=2026, month=1, generated_by_user_id=sample_admin_user.id)
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_reconcile_payroll_missing_month_query_raises_422(
        self, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user

        response = await client.post("/api/admin/payroll/reconcile")

        assert response.status_code == 422
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_service.update_payroll_adjustment")
    async def test_update_payroll_adjustment_patch_success(
        self, mock_adjust, app, client, sample_admin_user, valid_payroll_adjustment_payload, sample_payroll_item_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_adjust.return_value = sample_payroll_item_response

        response = await client.patch("/api/admin/payroll/adjustments", json=valid_payroll_adjustment_payload)

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["payrollItemPublicId"] == "pri_test12345"
        assert "_id" not in data
        assert "id" not in data
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_service.update_payroll_adjustment")
    async def test_update_payroll_adjustment_put_success(
        self, mock_adjust, app, client, sample_admin_user, valid_payroll_adjustment_payload, sample_payroll_item_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_adjust.return_value = sample_payroll_item_response

        response = await client.put("/api/admin/payroll/adjustments", json=valid_payroll_adjustment_payload)

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_service.update_payroll_adjustment")
    async def test_update_payroll_adjustment_not_found_raises_404(
        self, mock_adjust, app, client, sample_admin_user, valid_payroll_adjustment_payload
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_adjust.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Payroll item not found."
        )

        response = await client.patch("/api/admin/payroll/adjustments", json=valid_payroll_adjustment_payload)

        assert response.status_code == 404
        assert "Payroll item not found." in response.json()["detail"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_service.update_payroll_status")
    async def test_update_payroll_status_success(
        self, mock_status, app, client, sample_admin_user, valid_payroll_status_update_payload, sample_payroll_summary_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        sample_payroll_summary_response.status = PayrollStatus.FINALIZED
        mock_status.return_value = sample_payroll_summary_response

        response = await client.patch("/api/admin/payroll/status", json=valid_payroll_status_update_payload)

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["status"] == "finalized"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_service.get_payroll_item")
    async def test_get_payroll_item_success(
        self, mock_get_item, app, client, sample_admin_user, sample_payroll_item_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_get_item.return_value = sample_payroll_item_response

        response = await client.get("/api/admin/payroll/items/pri_test12345")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["payrollItemPublicId"] == "pri_test12345"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_service.get_payroll_item")
    async def test_get_payroll_item_not_found(
        self, mock_get_item, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_get_item.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Payroll item not found"
        )

        response = await client.get("/api/admin/payroll/items/pri_nonexistent")

        assert response.status_code == 404
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_service.get_labour_wise_report")
    async def test_get_labour_wise_report(
        self, mock_report, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_report.return_value = LabourWiseReportResponse(
            month="2026-01",
            year=2026,
            items=[
                LabourWiseReportItem(
                    workerPublicId="wor_1",
                    workerCode="W-1",
                    workerName="Nayab",
                    departmentName="Cutting",
                    grossAmount=Decimal("10000.00"),
                )
            ],
        )

        response = await client.get("/api/admin/payroll/reports/labour-wise?month=2026-01")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["month"] == "2026-01"
        assert len(res_json["data"]["items"]) == 1
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_service.get_department_wise_report")
    async def test_get_department_wise_report(
        self, mock_report, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_report.return_value = DepartmentWiseReportResponse(
            month="2026-01",
            year=2026,
            items=[
                DepartmentWiseReportItem(
                    departmentPublicId="dep_1",
                    departmentName="Cutting",
                    totalWorkers=5,
                )
            ],
        )

        response = await client.get("/api/admin/payroll/reports/department-wise?month=2026-01")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["month"] == "2026-01"
        assert len(res_json["data"]["items"]) == 1
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_repository.get_payroll_item_by_identifier")
    async def test_get_payroll_pdf_not_found(
        self, mock_get_item, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_get_item.return_value = None

        response = await client.get("/api/admin/payroll/pdf/pri_nonexistent")

        assert response.status_code == 404
        assert "Payroll item not found" in response.json()["detail"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_pdf_service.generate_labour_wise_report_pdf")
    @patch("app.router.v1.admin.payroll_router.settings_service.get_system_settings")
    @patch("app.router.v1.admin.payroll_router.payroll_service.get_labour_wise_report")
    async def test_get_labour_wise_report_pdf(
        self, mock_report, mock_settings, mock_pdf, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_report.return_value = LabourWiseReportResponse(
            month="2026-01",
            year=2026,
            items=[],
        )
        mock_settings.return_value = MagicMock(company_name="Test", currency_code="PKR", currency_symbol="Rs.")
        buf = BytesIO(b"%PDF-mock-pdf-content")
        mock_pdf.return_value = buf

        response = await client.get("/api/admin/payroll/reports/labour-wise/pdf?month=2026-01")

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        assert "labour_wise_report_2026-01.pdf" in response.headers["content-disposition"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.payroll_router.payroll_pdf_service.generate_department_wise_report_pdf")
    @patch("app.router.v1.admin.payroll_router.settings_service.get_system_settings")
    @patch("app.router.v1.admin.payroll_router.payroll_service.get_department_wise_report")
    async def test_get_department_wise_report_pdf(
        self, mock_report, mock_settings, mock_pdf, app, client, sample_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: sample_admin_user
        mock_report.return_value = DepartmentWiseReportResponse(
            month="2026-01",
            year=2026,
            items=[],
        )
        mock_settings.return_value = MagicMock(company_name="Test", currency_code="PKR", currency_symbol="Rs.")
        buf = BytesIO(b"%PDF-mock-pdf-content")
        mock_pdf.return_value = buf

        response = await client.get("/api/admin/payroll/reports/department-wise/pdf?month=2026-01")

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        assert "department_wise_report_2026-01.pdf" in response.headers["content-disposition"]
        app.dependency_overrides.clear()
