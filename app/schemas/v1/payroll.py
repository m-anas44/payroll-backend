from datetime import date, datetime
from decimal import Decimal

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field

from app.schemas.base import CamelModel
from app.schemas.index import PayrollItemStatus, PayrollStatus


class PayrollQueryParams(CamelModel):
    month: str | None = Field(default=None, description="Month in YYYY-MM format")
    start_date: date | None = Field(default=None, alias="startDate")
    end_date: date | None = Field(default=None, alias="endDate")
    department_id: PydanticObjectId | None = Field(default=None, alias="departmentId")
    worker_id: PydanticObjectId | None = Field(default=None, alias="workerId")
    status: PayrollStatus | None = Field(default=None)
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=100)


class PayrollItemResponse(CamelModel):
    id: str = Field(..., alias="_id")
    payroll_id: str = Field(..., alias="payrollId")
    worker_id: str = Field(..., alias="workerId")
    worker_code: str | None = Field(default=None, alias="workerCode")
    worker_name: str | None = Field(default=None, alias="workerName")
    cnic: str | None = Field(default=None)
    department_id: str = Field(..., alias="departmentId")
    department_name: str | None = Field(default=None, alias="departmentName")

    working_days: Decimal = Field(default=Decimal("0.0"), alias="workingDays")
    sunday_days: Decimal = Field(default=Decimal("0.0"), alias="sundayDays")
    total_days: Decimal = Field(default=Decimal("0.0"), alias="totalDays")

    production_quantity: Decimal = Field(default=Decimal("0.0"), alias="productionQuantity")
    production_amount: Decimal = Field(default=Decimal("0.0"), alias="productionAmount")
    other_earnings: Decimal = Field(default=Decimal("0.0"), alias="otherEarnings")
    allowance_amount: Decimal = Field(default=Decimal("0.0"), alias="allowanceAmount")
    minimum_wage_adjustment: Decimal = Field(default=Decimal("0.0"), alias="minimumWageAdjustment")
    gross_amount: Decimal = Field(default=Decimal("0.0"), alias="grossAmount")

    advance_amount: Decimal = Field(default=Decimal("0.0"), alias="advanceAmount")
    eobi_amount: Decimal = Field(default=Decimal("0.0"), alias="eobiAmount")
    other_deductions: Decimal = Field(default=Decimal("0.0"), alias="otherDeductions")
    deduction_amount: Decimal = Field(default=Decimal("0.0"), alias="deductionAmount")

    net_amount: Decimal = Field(default=Decimal("0.0"), alias="netAmount")
    status: PayrollItemStatus = Field(default=PayrollItemStatus.GENERATED)


class PayrollSummaryResponse(CamelModel):
    id: str = Field(..., alias="_id")
    payroll_month: int = Field(..., alias="payrollMonth")
    payroll_year: int = Field(..., alias="payrollYear")
    period_start: date = Field(..., alias="periodStart")
    period_end: date = Field(..., alias="periodEnd")
    month_string: str = Field(..., alias="monthString")
    status: PayrollStatus = Field(...)
    total_workers: int = Field(..., alias="totalWorkers")
    total_production_quantity: Decimal = Field(default=Decimal("0.0"), alias="totalProductionQuantity")
    total_production_amount: Decimal = Field(..., alias="totalProduction")
    total_gross_amount: Decimal = Field(..., alias="totalGrossAmount")
    total_deduction_amount: Decimal = Field(..., alias="totalDeduction")
    total_net_amount: Decimal = Field(..., alias="totalNetAmount")
    generated_at: datetime | None = Field(default=None, alias="generatedAt")
    items: list[PayrollItemResponse] = Field(default_factory=list)


class MonthlyPayrollListResponse(CamelModel):
    total: int = Field(default=0)
    page: int = Field(default=1)
    limit: int = Field(default=20)
    items: list[PayrollSummaryResponse] = Field(default_factory=list)


class PayrollAdjustmentRequest(CamelModel):
    payroll_id: PydanticObjectId = Field(..., alias="payrollId")
    worker_id: PydanticObjectId = Field(..., alias="workerId")
    # Attendance (admin-editable)
    working_days: Decimal | None = Field(default=None, alias="workingDays", ge=Decimal("0"))
    sunday_days: Decimal | None = Field(default=None, alias="sundayDays", ge=Decimal("0"))
    # Earnings adjustments (admin-editable)
    other_earnings: Decimal | None = Field(default=None, alias="otherEarnings", ge=Decimal("0"))
    allowance_amount: Decimal | None = Field(default=None, alias="allowanceAmount", ge=Decimal("0"))
    minimum_wage_adjustment: Decimal | None = Field(
        default=None, alias="minimumWageAdjustment", ge=Decimal("0")
    )
    # Deductions (admin-editable)
    advance_amount: Decimal | None = Field(default=None, alias="advanceAmount", ge=Decimal("0"))
    eobi_amount: Decimal | None = Field(default=None, alias="eobiAmount", ge=Decimal("0"))
    other_deductions: Decimal | None = Field(default=None, alias="otherDeductions", ge=Decimal("0"))


class PayrollStatusUpdateRequest(CamelModel):
    payroll_id: PydanticObjectId = Field(..., alias="payrollId")
    status: PayrollStatus = Field(...)
