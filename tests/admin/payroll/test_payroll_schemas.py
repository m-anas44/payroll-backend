from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.index import PayrollItemStatus, PayrollStatus
from app.schemas.v1.payroll import (
    MonthlyPayrollListResponse,
    PayrollAdjustmentRequest,
    PayrollItemResponse,
    PayrollQueryParams,
    PayrollStatusUpdateRequest,
    PayrollSummaryResponse,
)


class TestPayrollSchemasUnit:
    def test_payroll_query_params_defaults(self):
        params = PayrollQueryParams()
        assert params.page == 1
        assert params.limit == 20
        assert params.month is None
        assert params.status is None

    def test_payroll_query_params_custom_values(self):
        params = PayrollQueryParams(
            month="2026-02",
            status=PayrollStatus.FINALIZED,
            page=2,
            limit=50,
            departmentPublicId="dept_123",
            workerPublicId="wrk_123",
        )
        assert params.month == "2026-02"
        assert params.status == PayrollStatus.FINALIZED
        assert params.page == 2
        assert params.limit == 50
        assert params.department_public_id == "dept_123"
        assert params.worker_public_id == "wrk_123"

    def test_payroll_adjustment_request_valid_with_item_id(self):
        req = PayrollAdjustmentRequest(
            payrollItemPublicId="pri_test123",
            workingDays=Decimal("25"),
            allowanceAmount=Decimal("1000.00"),
            advanceAmount=Decimal("500.00"),
        )
        assert req.payroll_item_public_id == "pri_test123"
        assert req.working_days == Decimal("25")
        assert req.allowance_amount == Decimal("1000.00")
        assert req.advance_amount == Decimal("500.00")

    def test_payroll_adjustment_request_valid_with_payroll_and_worker_ids(self):
        req = PayrollAdjustmentRequest(
            payrollPublicId="prl_test123",
            workerPublicId="wrk_test123",
            workingDays=Decimal("20"),
        )
        assert req.payroll_public_id == "prl_test123"
        assert req.worker_public_id == "wrk_test123"

    def test_payroll_adjustment_request_missing_identifiers_raises(self):
        with pytest.raises(ValidationError) as exc:
            PayrollAdjustmentRequest(workingDays=Decimal("20"))
        assert "Either 'payrollItemPublicId' or both 'payrollPublicId' and 'workerPublicId' must be provided." in str(exc.value)

    def test_payroll_adjustment_request_only_payroll_id_raises(self):
        with pytest.raises(ValidationError) as exc:
            PayrollAdjustmentRequest(payrollPublicId="prl_test123")
        assert "Either 'payrollItemPublicId' or both 'payrollPublicId' and 'workerPublicId' must be provided." in str(exc.value)

    def test_payroll_adjustment_request_negative_amounts_raise(self):
        with pytest.raises(ValidationError):
            PayrollAdjustmentRequest(
                payrollItemPublicId="pri_test123",
                advanceAmount=Decimal("-500.00"),
            )
        with pytest.raises(ValidationError):
            PayrollAdjustmentRequest(
                payrollItemPublicId="pri_test123",
                workingDays=Decimal("-1.0"),
            )

    def test_payroll_status_update_request_valid(self):
        req = PayrollStatusUpdateRequest(
            payrollPublicId="prl_test123",
            status=PayrollStatus.FINALIZED,
        )
        assert req.payroll_public_id == "prl_test123"
        assert req.status == PayrollStatus.FINALIZED

    def test_payroll_item_response_serialization_no_raw_ids(self, sample_payroll_item_response):
        dumped = sample_payroll_item_response.model_dump(by_alias=True)
        assert "id" not in dumped
        assert "_id" not in dumped
        assert dumped["payrollItemPublicId"] == "pri_test12345"
        assert dumped["payrollPublicId"] == "prl_test12345"
        assert dumped["workerPublicId"] == "wrk_test12345"
        assert dumped["departmentPublicId"] == "dept_test12345"
        assert dumped["workingDays"] == Decimal("26.0")
        assert dumped["productionQuantity"] == Decimal("500.00")
        assert dumped["productionAmount"] == Decimal("15000.00")
        assert dumped["grossAmount"] == Decimal("18000.00")
        assert dumped["netAmount"] == Decimal("15500.00")

    def test_payroll_summary_response_serialization_no_raw_ids(self, sample_payroll_summary_response):
        dumped = sample_payroll_summary_response.model_dump(by_alias=True)
        assert "id" not in dumped
        assert "_id" not in dumped
        assert dumped["payrollPublicId"] == "prl_test12345"
        assert dumped["payrollMonth"] == 1
        assert dumped["payrollYear"] == 2026
        assert dumped["monthString"] == "2026-01"
        assert dumped["totalWorkers"] == 1
        assert dumped["totalProductionQuantity"] == Decimal("500.00")
        assert dumped["totalProduction"] == Decimal("15000.00")
        assert dumped["totalGrossAmount"] == Decimal("18000.00")
        assert dumped["totalDeduction"] == Decimal("2500.00")
        assert dumped["totalNetAmount"] == Decimal("15500.00")
        assert len(dumped["items"]) == 1

    def test_monthly_payroll_list_response(self, sample_payroll_summary_response):
        list_resp = MonthlyPayrollListResponse(
            total=1,
            page=1,
            limit=10,
            items=[sample_payroll_summary_response],
        )
        dumped = list_resp.model_dump(by_alias=True)
        assert dumped["total"] == 1
        assert len(dumped["items"]) == 1
        assert dumped["items"][0]["payrollPublicId"] == "prl_test12345"
