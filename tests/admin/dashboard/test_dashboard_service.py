from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from beanie import PydanticObjectId
from fastapi import HTTPException

from app.services.v1.admin.dashboard_service import dashboard_service


class TestDashboardServiceUnit:
    """Unit tests for DashboardService aggregation logic and edge cases."""

    @pytest.mark.asyncio
    async def test_get_dashboard_invalid_month_format_raises_400(self):
        with pytest.raises(HTTPException) as exc:
            await dashboard_service.get_dashboard_data(month_str="invalid-month")
        assert exc.value.status_code == 400
        assert "YYYY-MM" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.dashboard_service.ArticleMonthlyTarget.find")
    @patch("app.services.v1.admin.dashboard_service.Payroll.find_one", new_callable=AsyncMock)
    @patch("app.services.v1.admin.dashboard_service.ProductionEntry.find")
    async def test_get_dashboard_empty_data_returns_zeros(
        self, mock_prod_find, mock_payroll_find, mock_target_find
    ):
        mock_prod_find.return_value.to_list = AsyncMock(return_value=[])
        mock_payroll_find.return_value = None
        mock_target_find.return_value.to_list = AsyncMock(return_value=[])

        res = await dashboard_service.get_dashboard_data(month_str="2026-09")

        assert res.month == "2026-09"
        assert res.year == 2026
        assert res.kpis.total_pieces == 0
        assert res.kpis.total_labour_cost == Decimal("0.00")
        assert res.kpis.active_workers == 0
        assert len(res.daily_trends) == 30  # 30 days in September
        assert res.daily_trends[0].pieces == 0
        assert res.department_distribution == []
        assert res.article_targets == []
        assert res.top_operations == []
        assert res.payroll_breakdown.gross_earnings == Decimal("0.00")

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.dashboard_service.Operation.find")
    @patch("app.services.v1.admin.dashboard_service.Department.find")
    @patch("app.services.v1.admin.dashboard_service.Article.find")
    @patch("app.services.v1.admin.dashboard_service.PayrollItem.find")
    @patch("app.services.v1.admin.dashboard_service.ArticleMonthlyTarget.find")
    @patch("app.services.v1.admin.dashboard_service.Payroll.find_one", new_callable=AsyncMock)
    @patch("app.services.v1.admin.dashboard_service.ProductionEntry.find")
    async def test_get_dashboard_with_production_and_payroll(
        self,
        mock_prod_find,
        mock_payroll_find,
        mock_target_find,
        mock_item_find,
        mock_art_find,
        mock_dept_find,
        mock_op_find,
    ):
        art_id = PydanticObjectId()
        dept_id = PydanticObjectId()
        op_id = PydanticObjectId()
        payroll_id = PydanticObjectId()

        # Mock production entry
        mock_entry = MagicMock()
        mock_entry.production_date = datetime(2026, 9, 15, 10, 0, 0, tzinfo=timezone.utc)
        mock_entry.article_id = art_id
        mock_entry.department_id = dept_id
        mock_entry.operation_id = op_id
        mock_entry.worker_id = PydanticObjectId()
        mock_entry.workers = None
        mock_entry.quantity = Decimal("100.00")
        mock_entry.total_amount = Decimal("3000.00")
        mock_entry.is_group_task = False
        mock_entry.total_group_quantity = None

        mock_prod_find.return_value.to_list = AsyncMock(return_value=[mock_entry])

        # Mock payroll
        mock_payroll = MagicMock()
        mock_payroll.id = payroll_id
        mock_payroll_find.return_value = mock_payroll

        # Mock payroll item
        mock_item = MagicMock()
        mock_item.payroll_id = payroll_id
        mock_item.department_id = dept_id
        mock_item.production_amount = Decimal("3000.00")
        mock_item.other_earnings = Decimal("0.00")
        mock_item.allowance_amount = Decimal("500.00")
        mock_item.minimum_wage_adjustment = Decimal("0.00")
        mock_item.gross_amount = Decimal("3500.00")
        mock_item.advance_amount = Decimal("500.00")
        mock_item.eobi_amount = Decimal("200.00")
        mock_item.other_deductions = Decimal("0.00")
        mock_item.deduction_amount = Decimal("700.00")
        mock_item.net_amount = Decimal("2800.00")
        mock_item_find.return_value.to_list = AsyncMock(return_value=[mock_item])

        # Mock target
        mock_target = MagicMock()
        mock_target.article_id = art_id
        mock_target.target_quantity = 500
        mock_target.is_strict = True
        mock_target_find.return_value.to_list = AsyncMock(return_value=[mock_target])

        # Mock metadata lookups
        mock_art = MagicMock(id=art_id, article_public_id="art_1", article_number="A1")
        mock_art.name = "Article One"
        mock_art_find.return_value.to_list = AsyncMock(return_value=[mock_art])

        mock_dept = MagicMock(id=dept_id, department_public_id="dep_1")
        mock_dept.name = "Cutting"
        mock_dept_find.return_value.to_list = AsyncMock(return_value=[mock_dept])

        mock_op = MagicMock(id=op_id, operation_public_id="op_1", code="PC-1", department_id=dept_id, article_id=art_id)
        mock_op.name = "Pattern Cut"
        mock_op_find.return_value.to_list = AsyncMock(return_value=[mock_op])

        res = await dashboard_service.get_dashboard_data(month_str="2026-09")

        assert res.kpis.total_pieces == 100
        assert res.kpis.total_labour_cost == Decimal("3000.00")
        assert res.kpis.active_workers == 1
        assert len(res.daily_trends) == 30
        assert res.daily_trends[14].pieces == 100  # day 15 is index 14
        assert len(res.article_targets) == 1
        assert res.article_targets[0].target_pieces == 500
        assert res.article_targets[0].actual_pieces == 100
        assert res.article_targets[0].completion_percentage == 20.0
        assert res.payroll_breakdown.gross_earnings == Decimal("3500.00")
        assert res.payroll_breakdown.net_payable == Decimal("2800.00")

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.dashboard_service.Payroll.find_one", new_callable=AsyncMock)
    @patch("app.services.v1.admin.dashboard_service.ProductionEntry.find")
    @patch("app.services.v1.admin.dashboard_service.ArticleMonthlyTarget.find")
    @patch("app.services.v1.admin.dashboard_service.Article.find")
    @patch("app.services.v1.admin.dashboard_service.Department.find")
    @patch("app.services.v1.admin.dashboard_service.Operation.find")
    async def test_article_target_progress_normalized_for_multiple_operations(
        self,
        mock_op_find,
        mock_dept_find,
        mock_art_find,
        mock_target_find,
        mock_prod_find,
        mock_payroll_find,
    ):
        mock_payroll_find.return_value = None

        art_id = PydanticObjectId()
        op1_id = PydanticObjectId()
        op2_id = PydanticObjectId()

        # 2 operations for ART-387: Cutting and Polishing
        # Target is 20 pieces. Each operation has 15 pieces recorded.
        entry1 = MagicMock(
            id=PydanticObjectId(),
            article_id=art_id,
            operation_id=op1_id,
            department_id=PydanticObjectId(),
            production_date=datetime(2026, 9, 10, tzinfo=timezone.utc),
            quantity=Decimal("15"),
            total_group_quantity=None,
            is_group_task=False,
            total_amount=Decimal("150.00"),
            workers=[],
            worker_id=PydanticObjectId(),
        )
        entry2 = MagicMock(
            id=PydanticObjectId(),
            article_id=art_id,
            operation_id=op2_id,
            department_id=PydanticObjectId(),
            production_date=datetime(2026, 9, 12, tzinfo=timezone.utc),
            quantity=Decimal("15"),
            total_group_quantity=None,
            is_group_task=False,
            total_amount=Decimal("150.00"),
            workers=[],
            worker_id=PydanticObjectId(),
        )
        mock_prod_find.return_value.to_list = AsyncMock(return_value=[entry1, entry2])

        mock_target = MagicMock()
        mock_target.article_id = art_id
        mock_target.target_quantity = Decimal("20")
        mock_target.is_strict = True
        mock_target_find.return_value.to_list = AsyncMock(return_value=[mock_target])

        mock_art = MagicMock(id=art_id, article_public_id="art_387", article_number="ART-387")
        mock_art.name = "Shoe 387"
        mock_art_find.return_value.to_list = AsyncMock(return_value=[mock_art])

        dept_id = PydanticObjectId()
        mock_dept = MagicMock(id=dept_id, department_public_id="dep_1")
        mock_dept.name = "Manufacturing"
        mock_dept_find.return_value.to_list = AsyncMock(return_value=[mock_dept])

        op1 = MagicMock(id=op1_id, operation_public_id="op_cut", code="CUT", department_id=dept_id, article_id=art_id)
        op1.name = "Cutting"
        op2 = MagicMock(id=op2_id, operation_public_id="op_pol", code="POL", department_id=dept_id, article_id=art_id)
        op2.name = "Polishing"
        mock_op_find.return_value.to_list = AsyncMock(return_value=[op1, op2])

        res = await dashboard_service.get_dashboard_data(month_str="2026-09")

        assert len(res.article_targets) == 1
        tgt_item = res.article_targets[0]
        # Target defined by admin is 20
        assert tgt_item.target_pieces == 20
        # Instead of 15 + 15 = 30 (150%), normalized output across the 2 operations is 15 pieces
        assert tgt_item.actual_pieces == 15
        assert tgt_item.completion_percentage == 75.0
        assert tgt_item.total_operations == 2
        assert len(tgt_item.operations) == 2
        assert tgt_item.operations[0].actual_pieces == 15
        assert tgt_item.operations[0].target_pieces == 20
        assert tgt_item.operations[0].completion_percentage == 75.0
        assert tgt_item.operations[1].actual_pieces == 15
        assert tgt_item.operations[1].target_pieces == 20
        assert tgt_item.operations[1].completion_percentage == 75.0
