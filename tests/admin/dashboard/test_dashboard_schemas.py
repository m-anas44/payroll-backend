from decimal import Decimal
import pytest
from pydantic import ValidationError

from app.schemas.v1.dashboard import (
    ArticleTargetProgress,
    DailyProductionTrend,
    DashboardKPIs,
    DashboardResponse,
    DepartmentDistributionItem,
    PayrollFinancialBreakdown,
    TopOperationLeaderboard,
)


class TestDashboardSchemasUnit:
    """Unit tests for dashboard schemas, validation, defaults, and aliases."""

    def test_dashboard_kpis_defaults(self):
        kpis = DashboardKPIs()
        assert kpis.total_pieces == 0
        assert kpis.total_labour_cost == Decimal("0.00")
        assert kpis.active_workers == 0
        assert kpis.avg_cost_per_piece == Decimal("0.00")
        assert kpis.overall_target_progress == 0.0

    def test_dashboard_kpis_serialization_aliases(self, sample_dashboard_kpis):
        dump = sample_dashboard_kpis.model_dump(by_alias=True)
        assert dump["totalPieces"] == 1500
        assert dump["totalLabourCost"] == Decimal("45000.00")
        assert dump["activeWorkers"] == 25
        assert dump["avgCostPerPiece"] == Decimal("30.00")
        assert dump["overallTargetProgress"] == 75.5

    def test_daily_production_trend_required_fields(self):
        with pytest.raises(ValidationError):
            DailyProductionTrend(date="2026-09-01")

        trend = DailyProductionTrend(
            date="2026-09-01",
            day=1,
            pieces=100,
            labourCost=Decimal("3000.00"),
        )
        assert trend.day == 1
        assert trend.pieces == 100
        assert trend.labour_cost == Decimal("3000.00")

    def test_department_distribution_item_aliases(self, sample_department_distribution):
        dump = sample_department_distribution.model_dump(by_alias=True)
        assert dump["departmentPublicId"] == "dep_cutting123"
        assert dump["departmentName"] == "Cutting"
        assert dump["labourCost"] == Decimal("15000.00")
        assert dump["activeWorkers"] == 10
        assert dump["percentageShare"] == 33.3

    def test_article_target_progress_aliases(self, sample_article_target):
        dump = sample_article_target.model_dump(by_alias=True)
        assert dump["articlePublicId"] == "art_shoe001"
        assert dump["articleNumber"] == "SHOE-001"
        assert dump["targetPieces"] == 1000
        assert dump["actualPieces"] == 750
        assert dump["completionPercentage"] == 75.0
        assert dump["isStrict"] is True

    def test_payroll_financial_breakdown_defaults(self):
        breakdown = PayrollFinancialBreakdown()
        assert breakdown.production_earnings == Decimal("0.00")
        assert breakdown.net_payable == Decimal("0.00")
        assert breakdown.total_deductions == Decimal("0.00")

    def test_payroll_financial_breakdown_aliases(self, sample_payroll_breakdown):
        dump = sample_payroll_breakdown.model_dump(by_alias=True)
        assert dump["productionEarnings"] == Decimal("40000.00")
        assert dump["grossEarnings"] == Decimal("45000.00")
        assert dump["totalDeductions"] == Decimal("7000.00")
        assert dump["netPayable"] == Decimal("38000.00")

    def test_top_operation_leaderboard_aliases(self, sample_top_operation):
        dump = sample_top_operation.model_dump(by_alias=True)
        assert dump["operationPublicId"] == "op_stitching01"
        assert dump["operationName"] == "Upper Stitching"
        assert dump["operationCode"] == "ST-01"
        assert dump["totalPieces"] == 400
        assert dump["totalAmount"] == Decimal("12000.00")

    def test_dashboard_response_full_serialization(self, sample_dashboard_response):
        dump = sample_dashboard_response.model_dump(by_alias=True)
        assert dump["month"] == "2026-09"
        assert dump["year"] == 2026
        assert "kpis" in dump
        assert "dailyTrends" in dump
        assert "departmentDistribution" in dump
        assert "articleTargets" in dump
        assert "payrollBreakdown" in dump
        assert "topOperations" in dump
