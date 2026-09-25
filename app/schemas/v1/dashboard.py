from decimal import Decimal
from pydantic import ConfigDict, Field

from app.schemas.base import CamelModel


class DashboardKPIs(CamelModel):
    total_pieces: int = Field(default=0, alias="totalPieces")
    total_labour_cost: Decimal = Field(default=Decimal("0.00"), alias="totalLabourCost")
    active_workers: int = Field(default=0, alias="activeWorkers")
    avg_cost_per_piece: Decimal = Field(default=Decimal("0.00"), alias="avgCostPerPiece")
    overall_target_progress: float = Field(default=0.0, alias="overallTargetProgress")


class DailyProductionTrend(CamelModel):
    date: str
    day: int
    pieces: int
    labour_cost: Decimal = Field(..., alias="labourCost")


class DepartmentDistributionItem(CamelModel):
    department_public_id: str = Field(..., alias="departmentPublicId")
    department_name: str = Field(..., alias="departmentName")
    pieces: int
    labour_cost: Decimal = Field(..., alias="labourCost")
    active_workers: int = Field(..., alias="activeWorkers")
    percentage_share: float = Field(default=0.0, alias="percentageShare")


class OperationTargetProgress(CamelModel):
    operation_public_id: str = Field(..., alias="operationPublicId")
    operation_name: str = Field(..., alias="operationName")
    target_pieces: int = Field(..., alias="targetPieces")
    actual_pieces: int = Field(..., alias="actualPieces")
    completion_percentage: float = Field(..., alias="completionPercentage")


class ArticleTargetProgress(CamelModel):
    article_public_id: str = Field(..., alias="articlePublicId")
    article_number: str = Field(..., alias="articleNumber")
    article_name: str = Field(..., alias="articleName")
    target_pieces: int = Field(..., alias="targetPieces")
    actual_pieces: int = Field(..., alias="actualPieces")
    completion_percentage: float = Field(..., alias="completionPercentage")
    is_strict: bool = Field(default=True, alias="isStrict")
    total_operations: int = Field(default=1, alias="totalOperations")
    operations: list[OperationTargetProgress] = Field(default_factory=list)


class PayrollFinancialBreakdown(CamelModel):
    production_earnings: Decimal = Field(default=Decimal("0.00"), alias="productionEarnings")
    other_earnings: Decimal = Field(default=Decimal("0.00"), alias="otherEarnings")
    allowances: Decimal = Field(default=Decimal("0.00"), alias="allowances")
    minimum_wage_adjustments: Decimal = Field(default=Decimal("0.00"), alias="minimumWageAdjustments")
    gross_earnings: Decimal = Field(default=Decimal("0.00"), alias="grossEarnings")
    advance_salary: Decimal = Field(default=Decimal("0.00"), alias="advanceSalary")
    eobi: Decimal = Field(default=Decimal("0.00"), alias="eobi")
    other_deductions: Decimal = Field(default=Decimal("0.00"), alias="otherDeductions")
    total_deductions: Decimal = Field(default=Decimal("0.00"), alias="totalDeductions")
    net_payable: Decimal = Field(default=Decimal("0.00"), alias="netPayable")


class TopOperationLeaderboard(CamelModel):
    operation_public_id: str = Field(..., alias="operationPublicId")
    operation_name: str = Field(..., alias="operationName")
    operation_code: str = Field(..., alias="operationCode")
    department_name: str = Field(..., alias="departmentName")
    total_pieces: int = Field(..., alias="totalPieces")
    total_amount: Decimal = Field(..., alias="totalAmount")


class DashboardResponse(CamelModel):
    month: str
    year: int
    kpis: DashboardKPIs
    daily_trends: list[DailyProductionTrend] = Field(default_factory=list, alias="dailyTrends")
    department_distribution: list[DepartmentDistributionItem] = Field(
        default_factory=list, alias="departmentDistribution"
    )
    article_targets: list[ArticleTargetProgress] = Field(
        default_factory=list, alias="articleTargets"
    )
    payroll_breakdown: PayrollFinancialBreakdown = Field(..., alias="payrollBreakdown")
    top_operations: list[TopOperationLeaderboard] = Field(
        default_factory=list, alias="topOperations"
    )

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )