from decimal import Decimal
import pytest

from app.schemas.v1.dashboard import (
    ArticleTargetProgress,
    DailyProductionTrend,
    DashboardKPIs,
    DashboardResponse,
    DepartmentDistributionItem,
    PayrollFinancialBreakdown,
    TopOperationLeaderboard,
)


@pytest.fixture
def sample_dashboard_kpis():
    return DashboardKPIs(
        total_pieces=1500,
        total_labour_cost=Decimal("45000.00"),
        active_workers=25,
        avg_cost_per_piece=Decimal("30.00"),
        overall_target_progress=75.5,
    )


@pytest.fixture
def sample_daily_trend():
    return DailyProductionTrend(
        date="2026-09-01",
        day=1,
        pieces=200,
        labour_cost=Decimal("6000.00"),
    )


@pytest.fixture
def sample_department_distribution():
    return DepartmentDistributionItem(
        department_public_id="dep_cutting123",
        department_name="Cutting",
        pieces=500,
        labour_cost=Decimal("15000.00"),
        active_workers=10,
        percentage_share=33.3,
    )


@pytest.fixture
def sample_article_target():
    return ArticleTargetProgress(
        article_public_id="art_shoe001",
        article_number="SHOE-001",
        article_name="Oxford Classic",
        target_pieces=1000,
        actual_pieces=750,
        completion_percentage=75.0,
        is_strict=True,
    )


@pytest.fixture
def sample_payroll_breakdown():
    return PayrollFinancialBreakdown(
        production_earnings=Decimal("40000.00"),
        other_earnings=Decimal("2000.00"),
        allowances=Decimal("3000.00"),
        minimum_wage_adjustments=Decimal("0.00"),
        gross_earnings=Decimal("45000.00"),
        advance_salary=Decimal("5000.00"),
        eobi=Decimal("1500.00"),
        other_deductions=Decimal("500.00"),
        total_deductions=Decimal("7000.00"),
        net_payable=Decimal("38000.00"),
    )


@pytest.fixture
def sample_top_operation():
    return TopOperationLeaderboard(
        operation_public_id="op_stitching01",
        operation_name="Upper Stitching",
        operation_code="ST-01",
        department_name="Stitching",
        total_pieces=400,
        total_amount=Decimal("12000.00"),
    )


@pytest.fixture
def sample_dashboard_response(
    sample_dashboard_kpis,
    sample_daily_trend,
    sample_department_distribution,
    sample_article_target,
    sample_payroll_breakdown,
    sample_top_operation,
):
    return DashboardResponse(
        month="2026-09",
        year=2026,
        kpis=sample_dashboard_kpis,
        daily_trends=[sample_daily_trend],
        department_distribution=[sample_department_distribution],
        article_targets=[sample_article_target],
        payroll_breakdown=sample_payroll_breakdown,
        top_operations=[sample_top_operation],
    )
