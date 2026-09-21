import calendar
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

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
from beanie import PydanticObjectId
from fastapi import HTTPException, status
from loguru import logger


def round_curr(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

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

        summaries = [await self._to_payroll_summary_response(p) for p in payrolls]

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
        except Exception as e:
            logger.error(f"Invalid month parameter format '{month_str}': {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Month parameter must be in YYYY-MM format.",
            )

        payroll = await payroll_repository.get_payroll_by_year_month(year=year, month=month)
        if not payroll or (payroll.status == PayrollStatus.DRAFT and payroll.total_workers == 0):
            payroll = await self.generate_monthly_payroll(year=year, month=month, generated_by_user_id=None)

        return await self._to_payroll_summary_response(payroll, include_items=True)

    async def generate_monthly_payroll(
        self, year: int, month: int, generated_by_user_id: PydanticObjectId | None = None
    ) -> Payroll:
        payroll = await payroll_repository.get_payroll_by_year_month(year=year, month=month)

        # Audit guardrail: Never automatically overwrite finalized payrolls
        if payroll and payroll.status == PayrollStatus.FINALIZED:
            logger.info(
                f"Payroll for {year}-{month:02d} is locked ('{payroll.status.value}'). Skipping auto-reconciliation."
            )
            return payroll

        _, last_day = calendar.monthrange(year, month)
        period_start = date(year, month, 1)
        period_end = date(year, month, last_day)

        start_dt = datetime(year, month, 1, 0, 0, 0, tzinfo=timezone.utc)
        end_dt = datetime(year, month, last_day, 23, 59, 59, 999999, tzinfo=timezone.utc)

        # 1. Query all production logs for this month
        entries = await production_repository.get_entries(
            start_date=start_dt,
            end_date=end_dt,
            limit=100000,
        )

        # 2. Aggregate earnings and attendance days per worker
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
                            "total_qty": Decimal("0.0"),
                            "earned_amount": Decimal("0.0"),
                            "prod_dates": set(),
                        }
                    worker_earnings[w_id]["total_qty"] += w_entry.quantity or Decimal("0.0")
                    worker_earnings[w_id]["earned_amount"] += w_entry.earned_amount or Decimal("0.0")
                    if prod_date:
                        worker_earnings[w_id]["prod_dates"].add(prod_date)
            elif entry.worker_id:
                w_id = str(entry.worker_id)
                if w_id not in worker_earnings:
                    worker_earnings[w_id] = {
                        "worker_id": entry.worker_id,
                        "department_id": entry.department_id,
                        "total_qty": Decimal("0.0"),
                        "earned_amount": Decimal("0.0"),
                        "prod_dates": set(),
                    }
                worker_earnings[w_id]["total_qty"] += entry.quantity or Decimal("0.0")
                worker_earnings[w_id]["earned_amount"] += entry.total_amount or Decimal("0.0")
                if prod_date:
                    worker_earnings[w_id]["prod_dates"].add(prod_date)

        # 3. Create master Payroll document if missing
        if not payroll:
            payroll = Payroll(
                payroll_month=month,
                payroll_year=year,
                period_start=period_start,
                period_end=period_end,
                status=PayrollStatus.DRAFT,
                total_workers=0,
                total_production=Decimal("0.00"),
                total_gross_amount=Decimal("0.00"),
                total_deduction=Decimal("0.00"),
                total_net_amount=Decimal("0.00"),
                generated_by=generated_by_user_id or PydanticObjectId(),
                generated_at=datetime.now(timezone.utc),
            )
            payroll = await payroll_repository.create_payroll(payroll)

        # 4. Fetch existing items to preserve adjustments
        existing_items = await payroll_repository.get_payroll_items(payroll.id)
        existing_map = {str(item.worker_id): item for item in existing_items}

        # Union of workers to prevent dropping non-production or salaried workers
        all_worker_ids = set(worker_earnings.keys()) | set(existing_map.keys())

        total_prod_amount = Decimal("0.00")
        total_gross = Decimal("0.00")
        total_ded = Decimal("0.00")
        total_net = Decimal("0.00")

        for w_id in all_worker_ids:
            agg = worker_earnings.get(w_id)
            existing_item = existing_map.get(w_id)

            if agg:
                worker_obj_id = agg["worker_id"]
                dept_obj_id = agg["department_id"]
                prod_amt = round_curr(agg["earned_amount"])
                prod_dates: set[date] = agg.get("prod_dates", set())
                computed_working_days = Decimal(sum(1 for d in prod_dates if d.weekday() != 6))
                computed_sunday_days = Decimal(sum(1 for d in prod_dates if d.weekday() == 6))
            else:
                worker_obj_id = existing_item.worker_id
                dept_obj_id = existing_item.department_id
                prod_amt = Decimal("0.00")
                computed_working_days = Decimal("0.0")
                computed_sunday_days = Decimal("0.0")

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
                allowance = Decimal("0.00")
                advance = Decimal("0.00")
                eobi = Decimal("0.00")
                other_ded = Decimal("0.00")
                other_earn = Decimal("0.00")
                min_wage_adj = Decimal("0.00")
                working_days = computed_working_days
                sunday_days = computed_sunday_days

            total_days = working_days + sunday_days
            gross = round_curr(prod_amt + other_earn + allowance + min_wage_adj)
            deduction = round_curr(advance + eobi + other_ded)
            
            # Ensure deduction doesn't exceed gross (no carry forward mechanism exists)
            deduction = min(gross, deduction)
            net = round_curr(gross - deduction)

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

        payroll.total_workers = len(all_worker_ids)
        payroll.total_production = round_curr(total_prod_amount)
        payroll.total_gross_amount = round_curr(total_gross)
        payroll.total_deduction = round_curr(total_ded)
        payroll.total_net_amount = round_curr(total_net)
        payroll.generated_at = datetime.now(timezone.utc)
        await payroll_repository.update_payroll(payroll)

        return payroll

    async def update_payroll_adjustment(
        self, payload: PayrollAdjustmentRequest, updated_by: str | Any | None = None
    ) -> PayrollItemResponse:
        # 1. Validation of identifiers
        if payload.payroll_item_public_id:
            item = await payroll_repository.get_payroll_item_by_identifier(payload.payroll_item_public_id)
            if not item:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll item not found.")
            payroll = await payroll_repository.get_payroll_by_id(item.payroll_id)
        elif payload.payroll_public_id and payload.worker_public_id:
            payroll = await payroll_repository.get_payroll_by_identifier(payload.payroll_public_id)
            if not payroll or payroll.id is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll record not found.")
            worker = await worker_repository.get_worker_by_identifier(payload.worker_public_id)
            if not worker or worker.id is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Worker not found.")
            item = await payroll_repository.get_payroll_item_by_worker(
                payroll_id=payroll.id, worker_id=worker.id
            )
            if not item:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll item not found.")
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Must provide either 'payrollItemPublicId' or both 'payrollPublicId' and 'workerPublicId'.",
            )

        if not payroll or payroll.id is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated payroll record not found.")

        # 2. Strict Status Guardrail (Allowlist approach)
        EDITABLE_STATUSES = {PayrollStatus.DRAFT, PayrollStatus.GENERATED}
        if payroll.status not in EDITABLE_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Payroll is in '{payroll.status.value}' status and cannot be adjusted.",
            )

        # Track pre-adjustment values for delta calculations & audit log
        old_gross = item.gross_amount
        old_deduction = item.deduction_amount
        old_net = item.net_amount

        # 3. Apply Attendance Adjustments
        if payload.working_days is not None:
            item.working_days = payload.working_days
        if payload.sunday_days is not None:
            item.sunday_days = payload.sunday_days
        item.total_days = item.working_days + item.sunday_days

        # 4. Apply Earnings Adjustments
        if payload.other_earnings is not None:
            item.other_earnings = round_curr(payload.other_earnings)
        if payload.allowance_amount is not None:
            item.allowance_amount = round_curr(payload.allowance_amount)
        if payload.minimum_wage_adjustment is not None:
            item.minimum_wage_adjustment = round_curr(payload.minimum_wage_adjustment)

        # 5. Apply Deduction Adjustments
        if payload.advance_amount is not None:
            item.advance_amount = round_curr(payload.advance_amount)
        if payload.eobi_amount is not None:
            item.eobi_amount = round_curr(payload.eobi_amount)
        if payload.other_deductions is not None:
            item.other_deductions = round_curr(payload.other_deductions)

        # 6. Recompute Item Totals
        item.gross_amount = round_curr(
            item.production_amount
            + item.other_earnings
            + item.allowance_amount
            + item.minimum_wage_adjustment
        )
        item.deduction_amount = round_curr(
            item.advance_amount + item.eobi_amount + item.other_deductions
        )

        # Guard against invalid negative net salary
        if item.deduction_amount > item.gross_amount:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Total deductions ({item.deduction_amount}) cannot exceed gross earnings ({item.gross_amount}).",
            )

        item.net_amount = round_curr(item.gross_amount - item.deduction_amount)
        item.status = PayrollItemStatus.ADJUSTED

        # 7. Persist item and update parent totals
        await payroll_repository.save_payroll_item(item)

        items = await payroll_repository.get_payroll_items(payroll.id)
        if items:
            payroll.total_gross_amount = round_curr(sum(i.gross_amount for i in items))
            payroll.total_deduction = round_curr(sum(i.deduction_amount for i in items))
            payroll.total_net_amount = round_curr(sum(i.net_amount for i in items))
            await payroll_repository.update_payroll(payroll)
        else:
            delta_gross = item.gross_amount - old_gross
            delta_deduction = item.deduction_amount - old_deduction
            delta_net = item.net_amount - old_net
            payroll.total_gross_amount = round_curr(getattr(payroll, "total_gross_amount", Decimal("0.00")) + delta_gross)
            payroll.total_deduction = round_curr(getattr(payroll, "total_deduction", Decimal("0.00")) + delta_deduction)
            payroll.total_net_amount = round_curr(getattr(payroll, "total_net_amount", Decimal("0.00")) + delta_net)
            await payroll_repository.update_payroll(payroll)

        worker = await worker_repository.get_worker_by_id(item.worker_id)
        dept = await department_repository.get_department_by_id(item.department_id)
        return self._build_item_response(item, worker, dept, payroll=payroll)

    async def update_payroll_status(
        self, payload: PayrollStatusUpdateRequest
    ) -> PayrollSummaryResponse:
        payroll = await payroll_repository.get_payroll_by_identifier(payload.payroll_public_id)
        if not payroll:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Payroll record not found."
            )

        payroll.status = payload.status
        updated = await payroll_repository.update_payroll(payroll)
        return await self._to_payroll_summary_response(updated)

    async def get_payroll_item(self, item_identifier: str) -> PayrollItemResponse:
        item = await payroll_repository.get_payroll_item_by_identifier(item_identifier)
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Payroll item not found."
            )

        worker = await worker_repository.get_worker_by_id(item.worker_id)
        dept = await department_repository.get_department_by_id(item.department_id)
        payroll = await payroll_repository.get_payroll_by_id(item.payroll_id)
        return self._build_item_response(item, worker, dept, payroll=payroll)

    def _build_item_response(
        self,
        item: PayrollItem,
        worker: Any,
        dept: Any,
        prod_qty: Decimal | None = None,
        payroll: Payroll | None = None,
    ) -> PayrollItemResponse:
        w_code = worker.cnic if (worker and hasattr(worker, "cnic") and isinstance(worker.cnic, str)) else "W-000"
        w_name = worker.name if (worker and hasattr(worker, "name") and isinstance(worker.name, str)) else "Worker"
        w_cnic = worker.cnic if (worker and hasattr(worker, "cnic") and isinstance(worker.cnic, str)) else "-"
        w_pub_id = worker.worker_public_id if (worker and hasattr(worker, "worker_public_id")) else str(item.worker_id)
        d_pub_id = dept.department_public_id if (dept and hasattr(dept, "department_public_id")) else str(item.department_id)
        d_name = dept.name if (dept and hasattr(dept, "name") and isinstance(dept.name, str)) else "-"
        p_pub_id = payroll.payroll_public_id if (payroll and hasattr(payroll, "payroll_public_id")) else str(item.payroll_id)

        return PayrollItemResponse(
            payrollItemPublicId=item.payroll_item_public_id,
            payrollPublicId=p_pub_id,
            workerPublicId=w_pub_id,
            workerCode=w_code,
            workerName=w_name,
            cnic=w_cnic,
            departmentPublicId=d_pub_id,
            departmentName=d_name,
            workingDays=item.working_days,
            sundayDays=item.sunday_days,
            totalDays=item.total_days,
            productionQuantity=prod_qty or item.production_amount,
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
        try:
            await self.generate_monthly_payroll(year=production_date.year, month=production_date.month)
        except Exception as e:
            logger.error(f"Failed to reconcile payroll for {production_date}: {e}", exc_info=True)

    async def _to_payroll_summary_response(
        self, payroll: Payroll, include_items: bool = False
    ) -> PayrollSummaryResponse:
        month_str = f"{payroll.payroll_year}-{payroll.payroll_month:02d}"
        items_resp: list[PayrollItemResponse] = []

        if include_items:
            items = await payroll_repository.get_payroll_items(payroll.id)
            for item in items:
                worker = await worker_repository.get_worker_by_id(item.worker_id)
                dept = await department_repository.get_department_by_id(item.department_id)
                items_resp.append(self._build_item_response(item, worker, dept, payroll=payroll))

        return PayrollSummaryResponse(
            payrollPublicId=payroll.payroll_public_id,
            payrollMonth=payroll.payroll_month,
            payrollYear=payroll.payroll_year,
            periodStart=payroll.period_start,
            periodEnd=payroll.period_end,
            monthString=month_str,
            status=payroll.status,
            totalWorkers=payroll.total_workers,
            totalProductionQuantity=payroll.total_production,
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

    async def get_labour_wise_report(self, year: int, month: int) -> list[dict[str, Any]]:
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

    async def get_department_wise_report(self, year: int, month: int) -> list[dict[str, Any]]:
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
                    "totalProduction": Decimal("0.00"),
                    "totalAmount": Decimal("0.00"),
                    "totalNetAmount": Decimal("0.00"),
                }

            dept_map[dept_id]["totalWorkers"] += 1
            dept_map[dept_id]["totalProduction"] += item.production_amount
            dept_map[dept_id]["totalAmount"] += item.gross_amount
            dept_map[dept_id]["totalNetAmount"] += item.net_amount

        return list(dept_map.values())


payroll_service = PayrollService()