import asyncio
import calendar
from datetime import datetime, timezone
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from beanie.operators import In
from fastapi import HTTPException, status

from app.models.article import Article
from app.models.department import Department
from app.models.operation import Operation
from app.models.payroll import Payroll
from app.models.payroll_item import PayrollItem
from app.models.production_entry import ProductionEntry
from app.models.production_target import ArticleMonthlyTarget
from app.schemas.index import ProductionStatus
from app.schemas.v1.dashboard import (
    ArticleTargetProgress,
    DailyProductionTrend,
    DashboardKPIs,
    DashboardResponse,
    DepartmentDistributionItem,
    OperationTargetProgress,
    PayrollFinancialBreakdown,
    TopOperationLeaderboard,
)


def _round_curr(val: Decimal | float | int) -> Decimal:
    if not isinstance(val, Decimal):
        val = Decimal(str(val))
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class DashboardService:

    async def get_dashboard_data(self, month_str: str | None = None) -> DashboardResponse:
        now = datetime.now(timezone.utc)
        if month_str:
            try:
                parts = month_str.strip().split("-")
                year = int(parts[0])
                month = int(parts[1])
            except Exception:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Month must be in YYYY-MM format.",
                )
        else:
            year = now.year
            month = now.month
            month_str = f"{year}-{month:02d}"

        _, last_day = calendar.monthrange(year, month)
        start_dt = datetime(year, month, 1, 0, 0, 0, tzinfo=timezone.utc)
        end_dt = datetime(year, month, last_day, 23, 59, 59, 999999, tzinfo=timezone.utc)

        # 1. Fetch records concurrently without status restrictions
        entries_task = ProductionEntry.find(
            ProductionEntry.production_date >= start_dt,
            ProductionEntry.production_date <= end_dt,
            ProductionEntry.status != ProductionStatus.REJECTED,
        ).to_list()

        payroll_task = Payroll.find_one(
            Payroll.payroll_year == year,
            Payroll.payroll_month == month,
        )

        targets_task = ArticleMonthlyTarget.find(
            ArticleMonthlyTarget.year == year,
            ArticleMonthlyTarget.month == month,
        ).to_list()

        entries, payroll, targets = await asyncio.gather(
            entries_task, payroll_task, targets_task
        )

        payroll_items: list[PayrollItem] = []
        if payroll and payroll.id:
            payroll_items = await PayrollItem.find(
                PayrollItem.payroll_id == payroll.id
            ).to_list()

        # 2. Gather IDs for dictionary mapping
        article_ids = set()
        dept_ids = set()
        op_ids = set()

        for e in entries:
            if e.article_id:
                article_ids.add(e.article_id)
            if e.department_id:
                dept_ids.add(e.department_id)
            if e.operation_id:
                op_ids.add(e.operation_id)

        for t in targets:
            if t.article_id:
                article_ids.add(t.article_id)

        for pi in payroll_items:
            if pi.department_id:
                dept_ids.add(pi.department_id)

        articles_task = (
            Article.find(In(Article.id, list(article_ids))).to_list()
            if article_ids
            else asyncio.sleep(0, result=[])
        )
        depts_task = (
            Department.find(In(Department.id, list(dept_ids))).to_list()
            if dept_ids
            else asyncio.sleep(0, result=[])
        )
        ops_task = (
            Operation.find(In(Operation.id, list(op_ids))).to_list()
            if op_ids
            else asyncio.sleep(0, result=[])
        )

        target_article_ids = [t.article_id for t in targets if t.article_id]
        target_ops_task = (
            Operation.find(In(Operation.article_id, target_article_ids)).to_list()
            if target_article_ids
            else asyncio.sleep(0, result=[])
        )

        articles_res, depts_res, ops_res, target_ops_res = await asyncio.gather(
            articles_task, depts_task, ops_task, target_ops_task
        )

        # Consistent string-based keying for fast and reliable lookups
        article_map: dict[str, Article] = {
            str(a.id): a for a in (articles_res or []) if a and a.id
        }
        dept_map: dict[str, Department] = {
            str(d.id): d for d in (depts_res or []) if d and d.id
        }
        op_map: dict[str, Operation] = {
            str(o.id): o for o in (ops_res or []) if o and o.id
        }
        for o in (target_ops_res or []):
            if o and o.id and str(o.id) not in op_map:
                op_map[str(o.id)] = o

        article_ops_map: dict[str, list[Operation]] = defaultdict(list)
        for o in (target_ops_res or []):
            if o and hasattr(o, "article_id") and o.article_id:
                article_ops_map[str(o.article_id)].append(o)

        # 3. Production Data Aggregation
        total_pieces = 0
        total_labour_cost = Decimal("0.00")
        unique_workers: set[str] = set()

        daily_agg: dict[int, dict[str, Any]] = {
            d: {"pieces": 0, "amount": Decimal("0.00")} for d in range(1, last_day + 1)
        }
        dept_agg: dict[str, dict[str, Any]] = {}
        article_produced_pieces: dict[str, int] = {}
        article_op_produced_pieces: dict[tuple[str, str], int] = defaultdict(int)
        op_agg: dict[str, dict[str, Any]] = {}

        for entry in entries:
            qty_val = (
                entry.total_group_quantity
                if entry.is_group_task and entry.total_group_quantity
                else entry.quantity
            )
            pcs = int(qty_val or 0)
            amt = entry.total_amount or Decimal("0.00")

            total_pieces += pcs
            total_labour_cost += amt

            if entry.workers:
                for w in entry.workers:
                    unique_workers.add(str(w.worker_id))
            elif entry.worker_id:
                unique_workers.add(str(entry.worker_id))

            entry_day = entry.production_date.day
            if entry_day in daily_agg:
                daily_agg[entry_day]["pieces"] += pcs
                daily_agg[entry_day]["amount"] += amt

            d_id = str(entry.department_id)
            if d_id not in dept_agg:
                dept_agg[d_id] = {"pieces": 0, "amount": Decimal("0.00"), "workers": set()}
            dept_agg[d_id]["pieces"] += pcs
            dept_agg[d_id]["amount"] += amt
            if entry.workers:
                for w in entry.workers:
                    dept_agg[d_id]["workers"].add(str(w.worker_id))
            elif entry.worker_id:
                dept_agg[d_id]["workers"].add(str(entry.worker_id))

            art_id_str = str(entry.article_id)
            op_id_str = str(entry.operation_id)
            article_produced_pieces[art_id_str] = (
                article_produced_pieces.get(art_id_str, 0) + pcs
            )
            article_op_produced_pieces[(art_id_str, op_id_str)] += pcs

            if op_id_str not in op_agg:
                op_agg[op_id_str] = {"pieces": 0, "amount": Decimal("0.00")}
            op_agg[op_id_str]["pieces"] += pcs
            op_agg[op_id_str]["amount"] += amt

        # 4. Daily Trends List
        daily_trends = [
            DailyProductionTrend(
                date=f"{year}-{month:02d}-{d:02d}",
                day=d,
                pieces=daily_agg[d]["pieces"],
                labourCost=_round_curr(daily_agg[d]["amount"]),
            )
            for d in range(1, last_day + 1)
        ]

        # 5. Department Distribution
        department_distribution: list[DepartmentDistributionItem] = []
        for d_id, data in dept_agg.items():
            dept = dept_map.get(d_id)
            dept_pub_id = dept.department_public_id if dept else ""
            dept_name = dept.name if dept else "General"
            share = (data["pieces"] / total_pieces * 100) if total_pieces > 0 else 0.0

            department_distribution.append(
                DepartmentDistributionItem(
                    departmentPublicId=dept_pub_id,
                    departmentName=dept_name,
                    pieces=data["pieces"],
                    labourCost=_round_curr(data["amount"]),
                    activeWorkers=len(data["workers"]),
                    percentageShare=round(share, 1),
                )
            )
        department_distribution.sort(key=lambda x: x.pieces, reverse=True)

        # 6. Article Target Progress (normalized across all operations for the article)
        article_targets: list[ArticleTargetProgress] = []
        total_target_all = 0
        total_achieved_for_targets = 0

        for t in targets:
            art = article_map.get(str(t.article_id))
            art_id_str = str(t.article_id)
            target_pcs = int(t.target_quantity or 0)

            ops_for_art = article_ops_map.get(art_id_str, [])
            total_ops = len(ops_for_art)

            op_progress_list: list[OperationTargetProgress] = []

            if total_ops > 0:
                # Every operation has a limit of target_pcs.
                # Compute stage pieces per operation and normalized article progress.
                total_op_pieces = 0
                for op in ops_for_art:
                    op_pcs = article_op_produced_pieces.get((art_id_str, str(op.id)), 0)
                    total_op_pieces += op_pcs
                    op_completion = round((op_pcs / target_pcs * 100), 1) if target_pcs > 0 else 0.0
                    op_pub_id = getattr(op, "operation_public_id", "") or ""
                    op_name = op.name if (hasattr(op, "name") and isinstance(op.name, str)) else str(getattr(op, "name", "Operation") or "Operation")
                    op_progress_list.append(
                        OperationTargetProgress(
                            operationPublicId=op_pub_id,
                            operationName=op_name,
                            targetPieces=target_pcs,
                            actualPieces=op_pcs,
                            completionPercentage=op_completion,
                        )
                    )
                # Normalized article output across manufacturing operations
                actual_pcs = int(round(total_op_pieces / total_ops))
            else:
                actual_pcs = article_produced_pieces.get(art_id_str, 0)

            total_target_all += target_pcs
            total_achieved_for_targets += min(actual_pcs, target_pcs)

            completion = (actual_pcs / target_pcs * 100) if target_pcs > 0 else 0.0

            # Safe attribute extractions resolving unresolved-attribute warnings
            art_pub_id = art.article_public_id if art else ""
            art_num = art.article_number if art else "-"
            art_name = art.name if (art and hasattr(art, "name") and isinstance(art.name, str)) else art_num

            article_targets.append(
                ArticleTargetProgress(
                    articlePublicId=art_pub_id,
                    articleNumber=art_num,
                    articleName=art_name,
                    targetPieces=target_pcs,
                    actualPieces=actual_pcs,
                    completionPercentage=round(completion, 1),
                    isStrict=t.is_strict,
                    totalOperations=total_ops or 1,
                    operations=op_progress_list,
                )
            )

        overall_target_progress = (
            round((total_achieved_for_targets / total_target_all * 100), 1)
            if total_target_all > 0
            else 0.0
        )

        # 7. Financial Breakdown (free of status constraints)
        if payroll_items:
            prod_earn = sum((p.production_amount for p in payroll_items), Decimal("0.00"))
            other_earn = sum((p.other_earnings for p in payroll_items), Decimal("0.00"))
            allowances = sum((p.allowance_amount for p in payroll_items), Decimal("0.00"))
            min_adj = sum((p.minimum_wage_adjustment for p in payroll_items), Decimal("0.00"))
            gross = sum((p.gross_amount for p in payroll_items), Decimal("0.00"))
            adv = sum((p.advance_amount for p in payroll_items), Decimal("0.00"))
            eobi = sum((p.eobi_amount for p in payroll_items), Decimal("0.00"))
            other_ded = sum((p.other_deductions for p in payroll_items), Decimal("0.00"))
            total_ded = sum((p.deduction_amount for p in payroll_items), Decimal("0.00"))
            net = sum((p.net_amount for p in payroll_items), Decimal("0.00"))

            payroll_breakdown = PayrollFinancialBreakdown(
                productionEarnings=_round_curr(prod_earn),
                otherEarnings=_round_curr(other_earn),
                allowances=_round_curr(allowances),
                minimumWageAdjustments=_round_curr(min_adj),
                grossEarnings=_round_curr(gross),
                advanceSalary=_round_curr(adv),
                eobi=_round_curr(eobi),
                otherDeductions=_round_curr(other_ded),
                totalDeductions=_round_curr(total_ded),
                netPayable=_round_curr(net),
            )
        else:
            payroll_breakdown = PayrollFinancialBreakdown(
                productionEarnings=_round_curr(total_labour_cost),
                grossEarnings=_round_curr(total_labour_cost),
                netPayable=_round_curr(total_labour_cost),
            )

        # 8. Top Operations Leaderboard (with safe null-guards & snake_case sort key)
        top_operations: list[TopOperationLeaderboard] = []
        for op_id_str, data in op_agg.items():
            op = op_map.get(op_id_str)
            op_pub_id = op.operation_public_id if (op and hasattr(op, "operation_public_id") and isinstance(op.operation_public_id, str)) else ""
            op_name = op.name if (op and hasattr(op, "name") and isinstance(op.name, str)) else "Operation"
            op_code = op.code if (op and hasattr(op, "code") and isinstance(op.code, str)) else "OP"

            dept_id_val = str(op.department_id) if (op and hasattr(op, "department_id") and op.department_id) else ""
            dept = dept_map.get(dept_id_val) if dept_id_val else None
            dept_name = dept.name if (dept and hasattr(dept, "name") and isinstance(dept.name, str)) else "-"

            top_operations.append(
                TopOperationLeaderboard(
                    operationPublicId=op_pub_id,
                    operationName=op_name,
                    operationCode=op_code,
                    departmentName=dept_name,
                    totalPieces=data["pieces"],
                    totalAmount=_round_curr(data["amount"]),
                )
            )

        # Sorted by python attribute total_pieces (not camelCase alias)
        top_operations.sort(key=lambda x: x.total_pieces, reverse=True)
        top_operations = top_operations[:5]

        # 9. Top-Level KPIs
        avg_cost = (
            (total_labour_cost / Decimal(total_pieces))
            if total_pieces > 0
            else Decimal("0.00")
        )
        kpis = DashboardKPIs(
            totalPieces=total_pieces,
            totalLabourCost=_round_curr(total_labour_cost),
            activeWorkers=len(unique_workers),
            avgCostPerPiece=_round_curr(avg_cost),
            overallTargetProgress=overall_target_progress,
        )

        return DashboardResponse(
            month=month_str,
            year=year,
            kpis=kpis,
            dailyTrends=daily_trends,
            departmentDistribution=department_distribution,
            articleTargets=article_targets,
            payrollBreakdown=payroll_breakdown,
            topOperations=top_operations,
        )


dashboard_service = DashboardService()