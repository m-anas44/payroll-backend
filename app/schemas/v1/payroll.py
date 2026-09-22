from datetime import date, datetime
from decimal import Decimal

from app.schemas.base import CamelModel
from app.schemas.index import PayrollItemStatus, PayrollStatus
from pydantic import ConfigDict, Field, model_validator


class PayrollQueryParams(CamelModel):
    month: str | None = Field(default=None, description="Month in YYYY-MM format") 
    start_date: date | None = Field(default=None, alias="startDate") 
    end_date: date | None = Field(default=None, alias="endDate") 
    department_public_id: str | None = Field(default=None, alias="departmentPublicId") 
    worker_public_id: str | None = Field(default=None, alias="workerPublicId") 
    status: PayrollStatus | None = None 
    page: int = Field(default=1, ge=1) 
    limit: int = Field(default=20, ge=1, le=100) 


class PayrollItemResponse(CamelModel):
    payroll_item_public_id: str = Field(..., alias="payrollItemPublicId") 
    payroll_public_id: str = Field(..., alias="payrollPublicId") 
    worker_public_id: str = Field(..., alias="workerPublicId") 
    worker_code: str | None = Field(default=None, alias="workerCode") 
    worker_name: str | None = Field(default=None, alias="workerName") 
    cnic: str | None = Field(default=None) 
    department_public_id: str = Field(..., alias="departmentPublicId") 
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

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    ) 


class PayrollSummaryResponse(CamelModel):
    payroll_public_id: str = Field(..., alias="payrollPublicId") 
    payroll_month: int = Field(..., alias="payrollMonth") 
    payroll_year: int = Field(..., alias="payrollYear") 
    period_start: date = Field(..., alias="periodStart") 
    period_end: date = Field(..., alias="periodEnd") 
    month_string: str = Field(..., alias="monthString") 
    status: PayrollStatus = Field(...) 
    total_workers: int = Field(..., alias="totalWorkers") 
    total_production_quantity: Decimal = Field(default=Decimal("0.0"), alias="totalProductionQuantity") 
    total_production: Decimal = Field(default=Decimal("0.0"), alias="totalProduction")
    total_gross_amount: Decimal = Field(default=Decimal("0.0"), alias="totalGrossAmount") 
    total_deduction: Decimal = Field(default=Decimal("0.0"), alias="totalDeduction")
    total_net_amount: Decimal = Field(default=Decimal("0.0"), alias="totalNetAmount") 
    generated_at: datetime | None = Field(default=None, alias="generatedAt") 
    items: list[PayrollItemResponse] = Field(default_factory=list) 

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    ) 


class MonthlyPayrollListResponse(CamelModel):
    total: int = Field(default=0) 
    page: int = Field(default=1) 
    limit: int = Field(default=10) 
    items: list[PayrollSummaryResponse] = Field(default_factory=list) 


class PayrollAdjustmentRequest(CamelModel):
    payroll_item_public_id: str | None = Field(default=None, alias="payrollItemPublicId") 
    payroll_public_id: str | None = Field(default=None, alias="payrollPublicId") 
    worker_public_id: str | None = Field(default=None, alias="workerPublicId") 

    working_days: Decimal | None = Field(default=None, alias="workingDays", ge=Decimal(0)) 
    sunday_days: Decimal | None = Field(default=None, alias="sundayDays", ge=Decimal(0)) 

    other_earnings: Decimal | None = Field(default=None, alias="otherEarnings", ge=Decimal(0)) 
    allowance_amount: Decimal | None = Field(default=None, alias="allowanceAmount", ge=Decimal(0)) 
    minimum_wage_adjustment: Decimal | None = Field(
        default=None, alias="minimumWageAdjustment", ge=Decimal(0)
    ) 

    advance_amount: Decimal | None = Field(default=None, alias="advanceAmount", ge=Decimal(0)) 
    eobi_amount: Decimal | None = Field(default=None, alias="eobiAmount", ge=Decimal(0)) 
    other_deductions: Decimal | None = Field(default=None, alias="otherDeductions", ge=Decimal(0)) 

    @model_validator(mode="after")
    def validate_target_item(self) -> "PayrollAdjustmentRequest":
        if not self.payroll_item_public_id and not (self.payroll_public_id and self.worker_public_id):
            raise ValueError(
                "Either 'payrollItemPublicId' or both 'payrollPublicId' and 'workerPublicId' must be provided."
            ) 
        return self 


class PayrollStatusUpdateRequest(CamelModel):
    payroll_public_id: str = Field(..., alias="payrollPublicId") 
    status: PayrollStatus = Field(...) 


# --- Typed Report Schemas (Frontend Ready) ---


class LabourWiseReportItem(CamelModel):
    worker_public_id: str = Field(..., alias="workerPublicId")
    worker_code: str = Field(..., alias="workerCode")
    worker_name: str = Field(..., alias="workerName")
    department_name: str = Field(..., alias="departmentName")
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

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class LabourWiseReportResponse(CamelModel):
    month: str
    year: int
    items: list[LabourWiseReportItem] = Field(default_factory=list)


class DepartmentWiseReportItem(CamelModel):
    department_public_id: str = Field(..., alias="departmentPublicId")
    department_name: str = Field(..., alias="departmentName")
    total_workers: int = Field(default=0, alias="totalWorkers")
    total_production: Decimal = Field(default=Decimal("0.0"), alias="totalProduction")
    total_amount: Decimal = Field(default=Decimal("0.0"), alias="totalAmount")
    total_net_amount: Decimal = Field(default=Decimal("0.0"), alias="totalNetAmount")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class DepartmentWiseReportResponse(CamelModel):
    month: str
    year: int
    items: list[DepartmentWiseReportItem] = Field(default_factory=list)