from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field
from beanie import PydanticObjectId

from app.schemas.index import PayrollStatus, PayrollItemStatus


class PayrollQueryParams(BaseModel):
    month: Optional[str] = Field(default=None, description="Month in YYYY-MM format")
    start_date: Optional[date] = Field(default=None, alias="startDate")
    end_date: Optional[date] = Field(default=None, alias="endDate")
    department_id: Optional[PydanticObjectId] = Field(default=None, alias="departmentId")
    worker_id: Optional[PydanticObjectId] = Field(default=None, alias="workerId")
    status: Optional[PayrollStatus] = Field(default=None)
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=100)

    model_config = ConfigDict(populate_by_name=True)


class PayrollItemResponse(BaseModel):
    id: str = Field(..., alias="_id")
    payroll_id: str = Field(..., alias="payrollId")
    worker_id: str = Field(..., alias="workerId")
    worker_code: Optional[str] = Field(default=None, alias="workerCode")
    worker_name: Optional[str] = Field(default=None, alias="workerName")
    cnic: Optional[str] = Field(default=None)
    department_id: str = Field(..., alias="departmentId")
    department_name: Optional[str] = Field(default=None, alias="departmentName")

    working_days: float = Field(default=0.0, alias="workingDays")
    sunday_days: float = Field(default=0.0, alias="sundayDays")
    total_days: float = Field(default=0.0, alias="totalDays")

    production_quantity: float = Field(default=0.0, alias="productionQuantity")
    production_amount: float = Field(default=0.0, alias="productionAmount")
    other_earnings: float = Field(default=0.0, alias="otherEarnings")
    allowance_amount: float = Field(default=0.0, alias="allowanceAmount")
    minimum_wage_adjustment: float = Field(default=0.0, alias="minimumWageAdjustment")
    gross_amount: float = Field(default=0.0, alias="grossAmount")

    advance_amount: float = Field(default=0.0, alias="advanceAmount")
    eobi_amount: float = Field(default=0.0, alias="eobiAmount")
    other_deductions: float = Field(default=0.0, alias="otherDeductions")
    deduction_amount: float = Field(default=0.0, alias="deductionAmount")

    net_amount: float = Field(default=0.0, alias="netAmount")
    status: PayrollItemStatus = Field(default=PayrollItemStatus.GENERATED)

    model_config = ConfigDict(populate_by_name=True)


class PayrollSummaryResponse(BaseModel):
    id: str = Field(..., alias="_id")
    payroll_month: int = Field(..., alias="payrollMonth")
    payroll_year: int = Field(..., alias="payrollYear")
    period_start: date = Field(..., alias="periodStart")
    period_end: date = Field(..., alias="periodEnd")
    month_string: str = Field(..., alias="monthString")
    status: PayrollStatus = Field(...)
    total_workers: int = Field(..., alias="totalWorkers")
    total_production_quantity: float = Field(default=0.0, alias="totalProductionQuantity")
    total_production_amount: float = Field(..., alias="totalProduction")
    total_gross_amount: float = Field(..., alias="totalGrossAmount")
    total_deduction_amount: float = Field(..., alias="totalDeduction")
    total_net_amount: float = Field(..., alias="totalNetAmount")
    generated_at: Optional[datetime] = Field(default=None, alias="generatedAt")
    items: List[PayrollItemResponse] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True)


class MonthlyPayrollListResponse(BaseModel):
    total: int = Field(default=0)
    page: int = Field(default=1)
    limit: int = Field(default=20)
    items: List[PayrollSummaryResponse] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True)


class PayrollAdjustmentRequest(BaseModel):
    payroll_id: PydanticObjectId = Field(..., alias="payrollId")
    worker_id: PydanticObjectId = Field(..., alias="workerId")
    # Attendance (admin-editable)
    working_days: Optional[float] = Field(default=None, alias="workingDays", ge=0)
    sunday_days: Optional[float] = Field(default=None, alias="sundayDays", ge=0)
    # Earnings adjustments (admin-editable)
    other_earnings: Optional[float] = Field(default=None, alias="otherEarnings", ge=0)
    allowance_amount: Optional[float] = Field(default=None, alias="allowanceAmount", ge=0)
    minimum_wage_adjustment: Optional[float] = Field(
        default=None, alias="minimumWageAdjustment", ge=0
    )
    # Deductions (admin-editable)
    advance_amount: Optional[float] = Field(default=None, alias="advanceAmount", ge=0)
    eobi_amount: Optional[float] = Field(default=None, alias="eobiAmount", ge=0)
    other_deductions: Optional[float] = Field(default=None, alias="otherDeductions", ge=0)

    model_config = ConfigDict(populate_by_name=True)


class PayrollStatusUpdateRequest(BaseModel):
    payroll_id: PydanticObjectId = Field(..., alias="payrollId")
    status: PayrollStatus = Field(...)

    model_config = ConfigDict(populate_by_name=True)
