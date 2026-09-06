import calendar
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any

from beanie import PydanticObjectId
from fastapi import HTTPException, status
from loguru import logger

from app.models.payroll import Payroll
from app.models.payroll_item import PayrollItem
from app.repository.v1.department_repository import department_repository
from app.repository.v1.payroll_repository import payroll_repository
from app.repository.v1.production_repository import production_repository
from app.repository.v1.worker_repository import worker_repository
from app.schemas.index import PayrollItemStatus, PayrollStatus
from app.schemas.v1.payroll import (
    MonthlyPayrollListResponse,
    PayrollAdjustmentRequest,
    PayrollItemResponse,
    PayrollQueryParams,
    PayrollStatusUpdateRequest,
    PayrollSummaryResponse,
)


class PayrollService:

    async def get_monthly_payrolls(self, params: PayrollQueryParams) -> MonthlyPayrollListResponse:
        year = None
        month = None
        if params.month:
            try:
                parts = params.month.split("-")
                year = int(parts[0])
                month = int(parts[1])
            except Exception:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Month parameter must be in YYYY-MM format.",
                )

        skip = (params.page - 1) * params.limit
        payrolls = await payroll_repository.get_payrolls(
            year=year,
            month=month,
            status=params.status,
            skip=skip,
            limit=params.limit,
        )
        total = await payroll_repository.count_payrolls(
            year=year,
            month=month,
            status=params.status,
        )

        summaries = []
        for p in payrolls:
            summary = await self._to_payroll_summary_response(p)
            summaries.append(summary)

        return MonthlyPayrollListResponse(
            total=total,
            page=params.page,
            limit=params.limit,
            items=summaries,
        )

    async def get_payroll_by_month(self, month_str: str) -> PayrollSummaryResponse:
        try:
            parts = month_str.split("-")
            year = int(parts[0])
            month = int(parts[1])
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Month parameter must be in YYYY-MM format.",
            )

        payroll = await payroll_repository.get_payroll_by_year_month(year=year, month=month)
        logger.debug(f"Fetched payroll for month {month_str}: {payroll}")
        if not payroll:
            # Generate / Reconcile automatically if not present
            payroll = await self.generate_monthly_payroll(year=year, month=month, generated_by_user_id=None)

        return await self._to_payroll_summary_response(payroll, include_items=True)

    async def generate_monthly_payroll(
        self, year: int, month: int, generated_by_user_id: PydanticObjectId | None = None
    ) -> Payroll:
        _, last_day = calendar.monthrange(year, month)
        period_start = date(year, month, 1)
        period_end = date(year, month, last_day)

        start_dt = datetime(year, month, 1, 0, 0, 0, tzinfo=timezone.utc)
        end_dt = datetime(year, month, last_day, 23, 59, 59, 999999, tzinfo=timezone.utc)

        # 1. Query production entries for the month
        entries = await production_repository.get_entries(
            start_date=start_dt,
            end_date=end_dt,
            limit=100000,
        )

        # 2. Aggregate earnings per worker
        worker_earnings: dict[str, dict[str, Any]] = {}

        for entry in entries:
            prod_date: date | None = None
            if entry.production_date:
                if isinstance(entry.production_date, datetime):
                    prod_date = entry.production_date.date()
                elif isinstance(entry.production_date, date):
                    prod_date = entry.production_date

            if entry.workers and len(entry.workers) > 0:
                for w_entry in entry.workers:
                    w_id = str(w_entry.worker_id)
                    if w_id not in worker_earnings:
                        worker_earnings[w_id] = {
                            "worker_id": w_entry.worker_id,
                            "department_id": entry.department_id,
                            "total_qty": Decimal("0"),
                            "earned_amount": Decimal("0"),
                            "prod_dates": set(),
                        }
                    worker_earnings[w_id]["total_qty"] += w_entry.quantity or Decimal("0")
                    worker_earnings[w_id]["earned_amount"] += w_entry.earned_amount or Decimal("0")
                    if prod_date:
                        worker_earnings[w_id]["prod_dates"].add(prod_date)
            elif entry.worker_id:
                w_id = str(entry.worker_id)
                if w_id not in worker_earnings:
                    worker_earnings[w_id] = {
                        "worker_id": entry.worker_id,
                        "department_id": entry.department_id,
                        "total_qty": Decimal("0"),
                        "earned_amount": Decimal("0"),
                        "prod_dates": set(),
                    }
                worker_earnings[w_id]["total_qty"] += entry.quantity or Decimal("0")
                worker_earnings[w_id]["earned_amount"] += entry.total_amount or Decimal("0")
                if prod_date:
                    worker_earnings[w_id]["prod_dates"].add(prod_date)

        # 3. Find or create master Payroll record
        payroll = await payroll_repository.get_payroll_by_year_month(year=year, month=month)
        if not payroll:
            payroll = Payroll(
                payroll_month=month,
                payroll_year=year,
                period_start=period_start,
                period_end=period_end,
                status=PayrollStatus.DRAFT,
                total_workers=0,
                total_production=Decimal("0.0"),
                total_gross_amount=Decimal("0.0"),
                total_deduction=Decimal("0.0"),
                total_net_amount=Decimal("0.0"),
                generated_by=generated_by_user_id or PydanticObjectId(),
                generated_at=datetime.now(timezone.utc),
            )
            payroll = await payroll_repository.create_payroll(payroll)

        # 4. Fetch existing items to preserve manual adjustments
        existing_items = await payroll_repository.get_payroll_items(payroll.id)
        existing_map = {str(item.worker_id): item for item in existing_items}

        total_prod_amount = Decimal("0.0")
        total_gross = Decimal("0.0")
        total_ded = Decimal("0.0")
        total_net = Decimal("0.0")
        total_workers_count = len(worker_earnings)

        for w_id, agg in worker_earnings.items():
            worker_obj_id = agg["worker_id"]
            dept_obj_id = agg["department_id"]
            prod_amt = round(agg["earned_amount"], 2)

            prod_dates: set[date] = agg.get("prod_dates", set())
            computed_working_days = Decimal(sum(1 for d in prod_dates if d.weekday() != 6))
            computed_sunday_days = Decimal(sum(1 for d in prod_dates if d.weekday() == 6))

            existing_item = existing_map.get(w_id)
            if existing_item:
                allowance = existing_item.allowance_amount
                advance = existing_item.advance_amount
                eobi = existing_item.eobi_amount
                other_ded = existing_item.other_deductions
                other_earn = existing_item.other_earnings
                min_wage_adj = existing_item.minimum_wage_adjustment
                if existing_item.status == PayrollItemStatus.ADJUSTED:
                    working_days = existing_item.working_days
                    sunday_days = existing_item.sunday_days
                else:
                    working_days = computed_working_days
                    sunday_days = computed_sunday_days
            else:
                allowance = Decimal("0.0")
                advance = Decimal("0.0")
                eobi = Decimal("0.0")
                other_ded = Decimal("0.0")
                other_earn = Decimal("0.0")
                min_wage_adj = Decimal("0.0")
                working_days = computed_working_days
                sunday_days = computed_sunday_days

            total_days = working_days + sunday_days
            gross = prod_amt + other_earn + allowance + min_wage_adj
            deduction = advance + eobi + other_ded
            net = max(gross - deduction, Decimal("0.0"))

            if existing_item:
                existing_item.department_id = dept_obj_id
                existing_item.working_days = working_days
                existing_item.sunday_days = sunday_days
                existing_item.total_days = total_days
                existing_item.production_amount = prod_amt
                existing_item.other_earnings = other_earn
                existing_item.allowance_amount = allowance
                existing_item.minimum_wage_adjustment = min_wage_adj
                existing_item.gross_amount = gross
                existing_item.advance_amount = advance
                existing_item.eobi_amount = eobi
                existing_item.other_deductions = other_ded
                existing_item.deduction_amount = deduction
                existing_item.net_amount = net
                await payroll_repository.save_payroll_item(existing_item)
            else:
                item = PayrollItem(
                    payroll_id=payroll.id,
                    worker_id=worker_obj_id,
                    department_id=dept_obj_id,
                    working_days=working_days,
                    sunday_days=sunday_days,
                    total_days=total_days,
                    production_amount=prod_amt,
                    other_earnings=other_earn,
                    allowance_amount=allowance,
                    minimum_wage_adjustment=min_wage_adj,
                    gross_amount=gross,
                    advance_amount=advance,
                    eobi_amount=eobi,
                    other_deductions=other_ded,
                    deduction_amount=deduction,
                    net_amount=net,
                    status=PayrollItemStatus.GENERATED,
                )
                await payroll_repository.save_payroll_item(item)

            total_prod_amount += prod_amt
            total_gross += gross
            total_ded += deduction
            total_net += net

        payroll.total_workers = total_workers_count
        payroll.total_production = total_prod_amount
        payroll.total_gross_amount = total_gross
        payroll.total_deduction = total_ded
        payroll.total_net_amount = total_net
        payroll.generated_at = datetime.now(timezone.utc)
        await payroll_repository.update_payroll(payroll)

        return payroll

    async def update_payroll_adjustment(self, payload: PayrollAdjustmentRequest) -> PayrollItemResponse:
        payroll = await payroll_repository.get_payroll_by_id(payload.payroll_id)
        if not payroll:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll record not found.")

        item = await payroll_repository.get_payroll_item_by_worker(
            payroll_id=payload.payroll_id, worker_id=payload.worker_id
        )
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Worker payroll item not found.")

        if payload.working_days is not None:
            item.working_days = payload.working_days
        if payload.sunday_days is not None:
            item.sunday_days = payload.sunday_days
        item.total_days = item.working_days + item.sunday_days

        if payload.other_earnings is not None:
            item.other_earnings = payload.other_earnings
        if payload.allowance_amount is not None:
            item.allowance_amount = payload.allowance_amount
        if payload.minimum_wage_adjustment is not None:
            item.minimum_wage_adjustment = payload.minimum_wage_adjustment
        if payload.advance_amount is not None:
            item.advance_amount = payload.advance_amount
        if payload.eobi_amount is not None:
            item.eobi_amount = payload.eobi_amount
        if payload.other_deductions is not None:
            item.other_deductions = payload.other_deductions

        item.gross_amount = (
            item.production_amount
            + item.other_earnings
            + item.allowance_amount
            + item.minimum_wage_adjustment
        )
        item.deduction_amount = item.advance_amount + item.eobi_amount + item.other_deductions
        item.net_amount = max(item.gross_amount - item.deduction_amount, Decimal("0.0"))

        item.status = PayrollItemStatus.ADJUSTED

        await payroll_repository.save_payroll_item(item)

        items = await payroll_repository.get_payroll_items(payroll.id)
        payroll.total_gross_amount = sum((i.gross_amount for i in items), Decimal("0.0"))
        payroll.total_deduction = sum((i.deduction_amount for i in items), Decimal("0.0"))
        payroll.total_net_amount = sum((i.net_amount for i in items), Decimal("0.0"))
        await payroll_repository.update_payroll(payroll)

        worker = await worker_repository.get_worker_by_id(item.worker_id)
        dept = await department_repository.get_department_by_id(item.department_id)

        return self._build_item_response(item, worker, dept)

    async def update_payroll_status(self, payload: PayrollStatusUpdateRequest) -> PayrollSummaryResponse:
        payroll = await payroll_repository.get_payroll_by_id(payload.payroll_id)
        if not payroll:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll record not found.")

        payroll.status = payload.status
        updated = await payroll_repository.update_payroll(payroll)
        return await self._to_payroll_summary_response(updated)

    async def get_payroll_item(self, item_id: PydanticObjectId) -> PayrollItemResponse:
        """Fetch a single PayrollItem by ID for the edit modal."""
        item = await payroll_repository.get_payroll_item_by_id(item_id)
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll item not found.")

        worker = await worker_repository.get_worker_by_id(item.worker_id)
        dept = await department_repository.get_department_by_id(item.department_id)
        return self._build_item_response(item, worker, dept)

    def _build_item_response(self, item: PayrollItem, worker: Any, dept: Any) -> PayrollItemResponse:
        """Build a fully populated PayrollItemResponse from a PayrollItem document."""
        w_code = worker.cnic if (worker and hasattr(worker, "cnic") and isinstance(worker.cnic, str)) else "W-000"
        w_name = worker.name if (worker and hasattr(worker, "name") and isinstance(worker.name, str)) else "Worker"
        w_cnic = worker.cnic if (worker and hasattr(worker, "cnic") and isinstance(worker.cnic, str)) else "-"
        d_name = dept.name if (dept and hasattr(dept, "name") and isinstance(dept.name, str)) else "-"

        return PayrollItemResponse(
            _id=str(item.id or PydanticObjectId()),
            payrollId=str(item.payroll_id),
            workerId=str(item.worker_id),
            workerCode=w_code,
            workerName=w_name,
            cnic=w_cnic,
            departmentId=str(item.department_id),
            departmentName=d_name,
            workingDays=item.working_days,
            sundayDays=item.sunday_days,
            totalDays=item.total_days,
            productionQuantity=item.production_amount,
            productionAmount=item.production_amount,
            otherEarnings=item.other_earnings,
            allowanceAmount=item.allowance_amount,
            minimumWageAdjustment=item.minimum_wage_adjustment,
            grossAmount=item.gross_amount,
            advanceAmount=item.advance_amount,
            eobiAmount=item.eobi_amount,
            otherDeductions=item.other_deductions,
            deductionAmount=item.deduction_amount,
            netAmount=item.net_amount,
            status=item.status,
        )

    async def auto_reconcile_for_production(self, production_date: datetime) -> None:
        """Called automatically whenever a production record is created, updated, or deleted."""
        try:
            await self.generate_monthly_payroll(year=production_date.year, month=production_date.month)
        except Exception as e:
            logger.warning(f"Failed to reconcile payroll for {production_date}: {e}")

    async def _to_payroll_summary_response(
        self, payroll: Payroll, include_items: bool = False
    ) -> PayrollSummaryResponse:
        month_str = f"{payroll.payroll_year}-{payroll.payroll_month:02d}"

        items_resp: list[PayrollItemResponse] = []
        tot_qty = Decimal("0.0")

        if include_items:
            items = await payroll_repository.get_payroll_items(payroll.id)
            for item in items:
                worker = await worker_repository.get_worker_by_id(item.worker_id)
                dept = await department_repository.get_department_by_id(item.department_id)
                items_resp.append(self._build_item_response(item, worker, dept))

        return PayrollSummaryResponse(
            _id=str(payroll.id),
            payrollMonth=payroll.payroll_month,
            payrollYear=payroll.payroll_year,
            periodStart=payroll.period_start,
            periodEnd=payroll.period_end,
            monthString=month_str,
            status=payroll.status,
            totalWorkers=payroll.total_workers,
            totalProductionQuantity=tot_qty,
            totalProduction=payroll.total_production,
            totalGrossAmount=payroll.total_gross_amount,
            totalDeduction=payroll.total_deduction,
            totalNetAmount=payroll.total_net_amount,
            generatedAt=payroll.generated_at,
            items=items_resp,
        )

    async def get_worker_production_amount(
        self, worker_id: PydanticObjectId, start_date: datetime, end_date: datetime
    ) -> Decimal:
        """Calculate total production amount for a worker in a date range."""
        entries = await production_repository.get_entries(
            start_date=start_date,
            end_date=end_date,
            worker_id=worker_id,
            limit=100000,
        )

        total_amount = Decimal("0.0")
        for entry in entries:
            if entry.worker_id and entry.worker_id == worker_id:
                total_amount += entry.total_amount or Decimal("0.0")
            elif entry.workers:
                for w_entry in entry.workers:
                    if w_entry.worker_id == worker_id:
                        total_amount += w_entry.earned_amount or Decimal("0.0")

        return round(total_amount, 2)

    async def get_worker_production_quantity(
        self, worker_id: PydanticObjectId, start_date: datetime, end_date: datetime
    ) -> Decimal:
        """Calculate total production quantity for a worker in a date range."""
        entries = await production_repository.get_entries(
            start_date=start_date,
            end_date=end_date,
            worker_id=worker_id,
            limit=100000,
        )

        total_qty = Decimal("0.0")
        for entry in entries:
            if entry.worker_id and entry.worker_id == worker_id:
                total_qty += entry.quantity or Decimal("0.0")
            elif entry.workers:
                for w_entry in entry.workers:
                    if w_entry.worker_id == worker_id:
                        total_qty += w_entry.quantity or Decimal("0.0")

        return round(total_qty, 2)

    async def get_labour_wise_report(
        self, year: int, month: int
    ) -> list[dict[str, Any]]:
        """Generate labour-wise summary report for a month."""
        payroll = await payroll_repository.get_payroll_by_year_month(year=year, month=month)
        if not payroll:
            return []

        items = await payroll_repository.get_payroll_items(payroll.id)
        report_rows = []

        for item in items:
            worker = await worker_repository.get_worker_by_id(item.worker_id)
            dept = await department_repository.get_department_by_id(item.department_id)

            report_rows.append({
                "workerId": str(item.worker_id),
                "workerCode": worker.cnic if worker else "W-000",
                "workerName": worker.name if worker else "Worker",
                "departmentName": dept.name if dept else "-",
                "productionQuantity": item.production_amount,
                "productionAmount": item.production_amount,
                "otherEarnings": item.other_earnings,
                "allowanceAmount": item.allowance_amount,
                "minimumWageAdjustment": item.minimum_wage_adjustment,
                "grossAmount": item.gross_amount,
                "advanceAmount": item.advance_amount,
                "eobiAmount": item.eobi_amount,
                "otherDeductions": item.other_deductions,
                "deductionAmount": item.deduction_amount,
                "netAmount": item.net_amount,
            })

        return report_rows

    async def get_department_wise_report(
        self, year: int, month: int
    ) -> list[dict[str, Any]]:
        """Generate department-wise summary report for a month."""
        payroll = await payroll_repository.get_payroll_by_year_month(year=year, month=month)
        if not payroll:
            return []

        items = await payroll_repository.get_payroll_items(payroll.id)

        dept_map: dict[str, dict[str, Any]] = {}

        for item in items:
            dept_id = str(item.department_id)
            dept = await department_repository.get_department_by_id(item.department_id)
            dept_name = dept.name if dept else "-"

            if dept_id not in dept_map:
                dept_map[dept_id] = {
                    "departmentId": dept_id,
                    "departmentName": dept_name,
                    "totalWorkers": 0,
                    "totalProduction": Decimal("0.0"),
                    "totalAmount": Decimal("0.0"),
                    "totalNetAmount": Decimal("0.0"),
                }

            dept_map[dept_id]["totalWorkers"] += 1
            dept_map[dept_id]["totalProduction"] += item.production_amount
            dept_map[dept_id]["totalAmount"] += item.gross_amount
            dept_map[dept_id]["totalNetAmount"] += item.net_amount

        return list(dept_map.values())


payroll_service = PayrollService()
