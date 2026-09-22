from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.v1.payroll import (
    PayrollAdjustmentRequest,
    PayrollQueryParams,
    PayrollStatusUpdateRequest,
)


class TestPayrollValidationsUnit:
    def test_payroll_query_params_invalid_page(self):
        with pytest.raises(ValidationError) as exc:
            PayrollQueryParams(page=0)
        assert "page" in str(exc.value)

    def test_payroll_query_params_invalid_limit(self):
        with pytest.raises(ValidationError) as exc:
            PayrollQueryParams(limit=101)
        assert "limit" in str(exc.value)

        with pytest.raises(ValidationError) as exc2:
            PayrollQueryParams(limit=0)
        assert "limit" in str(exc2.value)

    def test_adjustment_missing_both_identifiers_fails(self):
        with pytest.raises(ValidationError) as exc:
            PayrollAdjustmentRequest(allowanceAmount=Decimal("100"))
        assert "Either 'payrollItemPublicId' or both 'payrollPublicId' and 'workerPublicId' must be provided." in str(exc.value)

    def test_adjustment_missing_worker_when_payroll_provided_fails(self):
        with pytest.raises(ValidationError) as exc:
            PayrollAdjustmentRequest(payrollPublicId="prl_123", allowanceAmount=Decimal("100"))
        assert "Either 'payrollItemPublicId' or both 'payrollPublicId' and 'workerPublicId' must be provided." in str(exc.value)

    def test_adjustment_missing_payroll_when_worker_provided_fails(self):
        with pytest.raises(ValidationError) as exc:
            PayrollAdjustmentRequest(workerPublicId="wrk_123", allowanceAmount=Decimal("100"))
        assert "Either 'payrollItemPublicId' or both 'payrollPublicId' and 'workerPublicId' must be provided." in str(exc.value)

    def test_adjustment_negative_working_days_fails(self):
        with pytest.raises(ValidationError) as exc:
            PayrollAdjustmentRequest(
                payrollItemPublicId="pri_123",
                workingDays=Decimal("-0.5"),
            )
        assert "workingDays" in str(exc.value)

    def test_adjustment_negative_sunday_days_fails(self):
        with pytest.raises(ValidationError) as exc:
            PayrollAdjustmentRequest(
                payrollItemPublicId="pri_123",
                sundayDays=Decimal("-1.0"),
            )
        assert "sundayDays" in str(exc.value)

    def test_adjustment_negative_allowance_amount_fails(self):
        with pytest.raises(ValidationError) as exc:
            PayrollAdjustmentRequest(
                payrollItemPublicId="pri_123",
                allowanceAmount=Decimal("-50.00"),
            )
        assert "allowanceAmount" in str(exc.value)

    def test_adjustment_negative_advance_amount_fails(self):
        with pytest.raises(ValidationError) as exc:
            PayrollAdjustmentRequest(
                payrollItemPublicId="pri_123",
                advanceAmount=Decimal("-100.00"),
            )
        assert "advanceAmount" in str(exc.value)

    def test_status_update_missing_status_fails(self):
        with pytest.raises(ValidationError):
            PayrollStatusUpdateRequest(payrollPublicId="prl_123")

    def test_status_update_missing_public_id_fails(self):
        with pytest.raises(ValidationError):
            PayrollStatusUpdateRequest(status="APPROVED")
