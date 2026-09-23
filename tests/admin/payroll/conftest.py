from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from beanie import PydanticObjectId

from app.models.payroll import Payroll
from app.models.payroll_item import PayrollItem
from app.schemas.index import PayrollItemStatus, PayrollStatus
from app.schemas.v1.payroll import (
    PayrollAdjustmentRequest,
    PayrollItemResponse,
    PayrollStatusUpdateRequest,
    PayrollSummaryResponse,
)


@pytest.fixture
def sample_payroll_document():
    return Payroll(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4fa1"),
        payroll_public_id="prl_test12345",
        payroll_month=1,
        payroll_year=2026,
        period_start=date(2026, 1, 1),
        period_end=date(2026, 1, 31),
        status=PayrollStatus.DRAFT,
        total_workers=1,
        total_production_quantity=Decimal("500.00"),
        total_production=Decimal("15000.00"),
        total_gross_amount=Decimal("18000.00"),
        total_deduction=Decimal("2500.00"),
        total_net_amount=Decimal("15500.00"),
        generated_by=PydanticObjectId("60c72b2f9b1d8b2a3c8e4fa2"),
        generated_at=datetime(2026, 2, 1, 0, 0, 0, tzinfo=timezone.utc),
    )


@pytest.fixture
def sample_payroll_item_document(sample_payroll_document):
    return PayrollItem(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4fb1"),
        payroll_item_public_id="pri_test12345",
        payroll_id=sample_payroll_document.id,
        worker_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4fc1"),
        department_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4fd1"),
        working_days=Decimal("26.0"),
        sunday_days=Decimal("4.0"),
        total_days=Decimal("30.0"),
        production_quantity=Decimal("500.00"),
        production_amount=Decimal("15000.00"),
        other_earnings=Decimal("0.00"),
        allowance_amount=Decimal("3000.00"),
        minimum_wage_adjustment=Decimal("0.00"),
        gross_amount=Decimal("18000.00"),
        advance_amount=Decimal("2000.00"),
        eobi_amount=Decimal("500.00"),
        other_deductions=Decimal("0.00"),
        deduction_amount=Decimal("2500.00"),
        net_amount=Decimal("15500.00"),
        status=PayrollItemStatus.GENERATED,
    )


@pytest.fixture
def sample_payroll_item_response():
    return PayrollItemResponse(
        payrollItemPublicId="pri_test12345",
        payrollPublicId="prl_test12345",
        workerPublicId="wrk_test12345",
        workerCode="35201-1234567-1",
        workerName="Nayab Tariq",
        cnic="35201-1234567-1",
        departmentPublicId="dept_test12345",
        departmentName="Cutting Department",
        workingDays=Decimal("26.0"),
        sundayDays=Decimal("4.0"),
        totalDays=Decimal("30.0"),
        productionQuantity=Decimal("500.00"),
        productionAmount=Decimal("15000.00"),
        otherEarnings=Decimal("0.00"),
        allowanceAmount=Decimal("3000.00"),
        minimumWageAdjustment=Decimal("0.00"),
        grossAmount=Decimal("18000.00"),
        advanceAmount=Decimal("2000.00"),
        eobiAmount=Decimal("500.00"),
        otherDeductions=Decimal("0.00"),
        deductionAmount=Decimal("2500.00"),
        netAmount=Decimal("15500.00"),
        status=PayrollItemStatus.GENERATED,
    )


@pytest.fixture
def sample_payroll_summary_response(sample_payroll_item_response):
    return PayrollSummaryResponse(
        payrollPublicId="prl_test12345",
        payrollMonth=1,
        payrollYear=2026,
        periodStart=date(2026, 1, 1),
        periodEnd=date(2026, 1, 31),
        monthString="2026-01",
        status=PayrollStatus.DRAFT,
        totalWorkers=1,
        totalProductionQuantity=Decimal("500.00"),
        totalProduction=Decimal("15000.00"),
        totalGrossAmount=Decimal("18000.00"),
        totalDeduction=Decimal("2500.00"),
        totalNetAmount=Decimal("15500.00"),
        generatedAt=datetime(2026, 2, 1, 0, 0, 0, tzinfo=timezone.utc),
        items=[sample_payroll_item_response],
    )


@pytest.fixture
def valid_payroll_adjustment_payload():
    return {
        "payrollItemPublicId": "pri_test12345",
        "workingDays": 26.0,
        "sundayDays": 4.0,
        "allowanceAmount": 3000.0,
        "advanceAmount": 1500.0,
        "eobiAmount": 300.0,
    }


@pytest.fixture
def valid_payroll_status_update_payload():
    return {
        "payrollPublicId": "prl_test12345",
        "status": "finalized",
    }
