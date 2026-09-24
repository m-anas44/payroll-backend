import asyncio
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.models.production_entry import ProductionEntry, ProductionWorkerEntry
from app.models.user import User
from app.repository.v1.article_repository import article_repository
from app.repository.v1.department_repository import department_repository
from app.repository.v1.operation_repository import operation_repository
from app.repository.v1.production_repository import production_repository
from app.repository.v1.production_target_repository import production_target_repository
from app.repository.v1.rate_repository import rate_repository
from app.repository.v1.user_repository import user_repository
from app.repository.v1.worker_repository import worker_repository
from app.schemas.index import ProductionStatus, UserRole, WorkerStatus
from app.schemas.v1.production import (
    ProductionBatchCreateRequest,
    ProductionBatchResponse,
    ProductionCreateRequest,
    ProductionItemCreate,
    ProductionListResponse,
    ProductionResponse,
    ProductionStatusUpdateRequest,
    ProductionUpdateRequest,
    ProductionWorkerInput,
    ProductionWorkerResponse,
)
from beanie import PydanticObjectId
from fastapi import HTTPException, status


def round_curr(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class ProductionService:

    async def create_batch_entries(
        self,
        payload: ProductionBatchCreateRequest,
        current_user: User,
    ) -> tuple[ProductionBatchResponse, str]:
        """
        Submits production entries with bulk prefetching, in-memory duplicate validation,
        crew size validation, monthly target enforcement, and recorder attribution.
        """
        prod_date = payload.production_date

        # 1. Collect all unique identifiers across the batch
        worker_identifiers: set[str] = set()
        dept_identifiers: set[str] = set()
        article_identifiers: set[str] = set()
        op_identifiers: set[str] = set()

        for item in payload.items:
            dept_identifiers.add(item.department_public_id)
            article_identifiers.add(item.article_public_id)
            op_identifiers.add(item.operation_public_id)
            if item.worker_public_id:
                worker_identifiers.add(item.worker_public_id)
            if item.workers:
                for w in item.workers:
                    worker_identifiers.add(w.worker_public_id)

        # 2. Bulk prefetch entities in parallel
        workers_task = worker_repository.get_workers_by_identifiers(list(worker_identifiers))
        depts_task = department_repository.get_departments_by_identifiers(list(dept_identifiers))
        articles_task = article_repository.get_articles_by_identifiers(list(article_identifiers))
        ops_task = operation_repository.get_operations_by_identifiers(list(op_identifiers))

        workers, depts, articles, ops = await asyncio.gather(
            workers_task, depts_task, articles_task, ops_task
        )

        # Maps by public ID and Mongo ID
        worker_map = {}
        for w in workers:
            worker_map[w.worker_public_id] = w
            if w.id is not None:
                worker_map[str(w.id)] = w

        dept_map = {}
        for d in depts:
            dept_map[d.department_public_id] = d
            if d.id is not None:
                dept_map[str(d.id)] = d

        article_map = {}
        for a in articles:
            article_map[a.article_public_id] = a
            if a.id is not None:
                article_map[str(a.id)] = a

        op_map = {}
        for o in ops:
            op_map[o.operation_public_id] = o
            if o.id is not None:
                op_map[str(o.id)] = o

        worker_oids = [w.id for w in workers if w.id is not None]
        existing_entries = await production_repository.get_existing_entries_for_workers_on_date(
            worker_oids, prod_date
        )

        # Prefetch rates for each (article_id, operation_id) pair
        article_op_pairs: set[tuple[PydanticObjectId, PydanticObjectId]] = set()
        for item in payload.items:
            art = article_map.get(item.article_public_id)
            op = op_map.get(item.operation_public_id)
            if art and op and art.id is not None and op.id is not None:
                article_op_pairs.add((art.id, op.id))

        rate_tasks = [
            rate_repository.get_effective_rate_on_date(art_id, op_id, prod_date)
            for art_id, op_id in article_op_pairs
        ]
        fetched_rates = await asyncio.gather(*rate_tasks)
        rate_map = {
            pair: r for pair, r in zip(article_op_pairs, fetched_rates, strict=False) if r
        }

        # Prefetch monthly targets for articles in this batch
        article_ids = list({art.id for art in articles if art.id is not None})
        target_tasks = [
            production_target_repository.get_target_by_article_and_month(a_id, prod_date.year, prod_date.month)
            for a_id in article_ids
        ]
        fetched_targets = await asyncio.gather(*target_tasks)
        target_map = {
            a_id: t for a_id, t in zip(article_ids, fetched_targets, strict=False) if t
        }

        # Prefetch initial monthly operation totals for any strict targets
        current_monthly_totals: dict[tuple[PydanticObjectId, PydanticObjectId], Decimal] = {}
        for (art_id, op_id) in article_op_pairs:
            tgt = target_map.get(art_id)
            if tgt and tgt.is_strict:
                total = await production_repository.get_monthly_operation_production_total(
                    art_id, op_id, prod_date.year, prod_date.month
                )
                current_monthly_totals[(art_id, op_id)] = total or Decimal(0)

        # Duplicate tracker seeded with existing DB entries
        seen_worker_logs: set[tuple[PydanticObjectId, PydanticObjectId, PydanticObjectId]] = set()
        for entry in existing_entries:
            if entry.worker_id and entry.article_id and entry.operation_id:
                seen_worker_logs.add((entry.worker_id, entry.article_id, entry.operation_id))
            if entry.workers and entry.article_id and entry.operation_id:
                for w in entry.workers:
                    if w.worker_id:
                        seen_worker_logs.add((w.worker_id, entry.article_id, entry.operation_id))

        created_entries: list[ProductionEntry] = []
        errors: list[dict[str, Any]] = []

        # 3. Process each item in the batch
        for idx, item in enumerate(payload.items):
            try:
                dept = dept_map.get(item.department_public_id)
                if not dept or dept.id is None:
                    raise ValueError(f"Department '{item.department_public_id}' not found.")

                if current_user.role == UserRole.OPERATOR:
                    user_dept_ids = {str(d) for d in (current_user.department_ids or [])}
                    if str(dept.id) not in user_dept_ids:
                        raise ValueError("Operator is not authorized to submit production for this department.")

                art = article_map.get(item.article_public_id)
                if not art or art.id is None:
                    raise ValueError(f"Article '{item.article_public_id}' not found.")

                op = op_map.get(item.operation_public_id)
                if not op or op.id is None:
                    raise ValueError(f"Operation '{item.operation_public_id}' not found.")

                rate = rate_map.get((art.id, op.id))
                if not rate:
                    raise ValueError(
                        f"No active rate found for article '{art.article_number}' and operation '{op.name}' on {prod_date.strftime('%Y-%m-%d')}."
                    )
                applied_rate = Decimal(str(rate.amount))

                # Normalize workers input
                worker_inputs = item.workers or []
                if not worker_inputs and item.worker_public_id:
                    worker_inputs = [
                        ProductionWorkerInput(workerPublicId=item.worker_public_id, quantity=item.quantity)
                    ]

                if not worker_inputs:
                    raise ValueError("At least one worker must be assigned.")

                # Crew size invariant validation based on operation.required_workers
                req_workers = op.required_workers or 1
                if req_workers == 1:
                    if item.is_group_task:
                        raise ValueError(f"Operation '{op.name}' is a single-worker task and does not support group submissions.")
                    if len(worker_inputs) > 1:
                        raise ValueError(f"Operation '{op.name}' requires exactly 1 worker, but {len(worker_inputs)} were provided.")
                    is_group = False
                else:
                    if len(worker_inputs) != req_workers:
                        raise ValueError(
                            f"Operation '{op.name}' requires a group task with exactly {req_workers} workers, but {len(worker_inputs)} were provided."
                        )
                    is_group = True

                total_group_qty = item.total_group_quantity

                # Strict monthly target enforcement check
                tgt = target_map.get(art.id)
                item_qty_sum_val = sum((w.quantity or item.quantity or Decimal(0)) for w in worker_inputs)
                batch_item_qty = total_group_qty if is_group and total_group_qty is not None else item_qty_sum_val
                if tgt and tgt.is_strict:
                    current_tot = current_monthly_totals.get((art.id, op.id), Decimal(0))
                    if (current_tot + batch_item_qty) > tgt.target_quantity:
                        raise ValueError(
                            f"Production of {batch_item_qty} exceeds strict monthly target of {tgt.target_quantity} "
                            f"for article '{art.article_number}' (current month total for operation '{op.name}': {current_tot})."
                        )

                # -------------------------------------------------------------
                # CASE A: GROUP TASK (All-or-Nothing validation)
                # -------------------------------------------------------------
                if is_group:
                    if not total_group_qty or total_group_qty <= Decimal(0):
                        raise ValueError("Group task requires a positive total group quantity.")

                    for w_in in worker_inputs:
                        w_obj = worker_map.get(w_in.worker_public_id)
                        if not w_obj or w_obj.id is None:
                            raise ValueError(f"Worker '{w_in.worker_public_id}' does not exist.")
                        if w_obj.status != WorkerStatus.ACTIVE:
                            raise ValueError(f"Worker '{w_obj.name}' is inactive.")

                        duplicate_key = (w_obj.id, art.id, op.id)
                        if duplicate_key in seen_worker_logs:
                            raise ValueError(
                                f"Production for worker '{w_obj.name}' on {art.article_number} ({op.name}) has already been recorded for today."
                            )

                    group_worker_entries: list[ProductionWorkerEntry] = []
                    if (item.split_mode or "equal") == "equal":
                        per_worker_qty = round(total_group_qty / Decimal(len(worker_inputs)), 4)
                        for i, w_in in enumerate(worker_inputs):
                            w_obj = worker_map[w_in.worker_public_id]
                            w_rate = Decimal(str(w_in.effective_rate or applied_rate))
                            if i == len(worker_inputs) - 1:
                                current_qty = total_group_qty - (per_worker_qty * Decimal(len(worker_inputs) - 1))
                            else:
                                current_qty = per_worker_qty

                            group_worker_entries.append(
                                ProductionWorkerEntry(
                                    workerId=w_obj.id,
                                    quantity=current_qty,
                                    effectiveRate=w_rate,
                                    earnedAmount=round_curr(current_qty * w_rate),
                                )
                            )
                    else:
                        custom_sum = sum((w.quantity or Decimal(0)) for w in worker_inputs)
                        if abs(custom_sum - total_group_qty) > Decimal("0.001"):
                            raise ValueError(
                                f"Worker quantities sum ({custom_sum}) does not equal total ({total_group_qty})."
                            )
                        for w_in in worker_inputs:
                            w_obj = worker_map[w_in.worker_public_id]
                            w_qty = w_in.quantity or Decimal(0)
                            w_rate = Decimal(str(w_in.effective_rate or applied_rate))
                            group_worker_entries.append(
                                ProductionWorkerEntry(
                                    workerId=w_obj.id,
                                    quantity=w_qty,
                                    effectiveRate=w_rate,
                                    earnedAmount=round_curr(w_qty * w_rate),
                                )
                            )

                    entry = ProductionEntry(
                        workerId=group_worker_entries[0].worker_id if len(group_worker_entries) == 1 else None,
                        departmentId=dept.id,
                        articleId=art.id,
                        operationId=op.id,
                        productionDate=prod_date,
                        quantity=total_group_qty,
                        rateId=rate.id,
                        appliedRate=applied_rate,
                        totalAmount=sum((w.earned_amount or Decimal(0) for w in group_worker_entries), Decimal(0)),
                        workers=group_worker_entries,
                        isGroupTask=True,
                        totalGroupQuantity=total_group_qty,
                        status=ProductionStatus.SUBMITTED,
                        enteredBy=current_user.id,
                        notes=item.notes,
                    )
                    created_entries.append(entry)
                    for w_in in worker_inputs:
                        w_obj = worker_map[w_in.worker_public_id]
                        if w_obj.id is not None:
                            seen_worker_logs.add((w_obj.id, art.id, op.id))

                    if tgt and tgt.is_strict:
                        current_monthly_totals[(art.id, op.id)] = (
                            current_monthly_totals.get((art.id, op.id), Decimal(0)) + batch_item_qty
                        )

                # -------------------------------------------------------------
                # CASE B: INDIVIDUAL TASK (Single worker isolation)
                # -------------------------------------------------------------
                else:
                    for w_in in worker_inputs:
                        w_obj = worker_map.get(w_in.worker_public_id)
                        if not w_obj or w_obj.id is None:
                            errors.append({
                                "index": idx,
                                "workerPublicId": w_in.worker_public_id,
                                "error": f"Worker '{w_in.worker_public_id}' does not exist.",
                            })
                            continue

                        if w_obj.status != WorkerStatus.ACTIVE:
                            errors.append({
                                "index": idx,
                                "workerPublicId": w_in.worker_public_id,
                                "error": f"Worker '{w_obj.name}' is inactive.",
                            })
                            continue

                        duplicate_key = (w_obj.id, art.id, op.id)
                        if duplicate_key in seen_worker_logs:
                            errors.append({
                                "index": idx,
                                "workerPublicId": w_in.worker_public_id,
                                "error": f"Production for worker '{w_obj.name}' on {art.article_number} ({op.name}) has already been recorded for today.",
                            })
                            continue

                        w_qty = w_in.quantity or item.quantity or Decimal(0)
                        if w_qty <= Decimal(0):
                            errors.append({
                                "index": idx,
                                "workerPublicId": w_in.worker_public_id,
                                "error": f"Worker '{w_obj.name}' quantity must be greater than 0.",
                            })
                            continue

                        w_rate = Decimal(str(w_in.effective_rate or applied_rate))
                        w_earned = round_curr(w_qty * w_rate)

                        worker_sub_entry = ProductionWorkerEntry(
                            workerId=w_obj.id,
                            quantity=w_qty,
                            effectiveRate=w_rate,
                            earnedAmount=w_earned,
                        )

                        individual_entry = ProductionEntry(
                            workerId=w_obj.id,
                            departmentId=dept.id,
                            articleId=art.id,
                            operationId=op.id,
                            productionDate=prod_date,
                            quantity=w_qty,
                            rateId=rate.id,
                            appliedRate=applied_rate,
                            totalAmount=w_earned,
                            workers=[worker_sub_entry],
                            isGroupTask=False,
                            totalGroupQuantity=None,
                            status=ProductionStatus.SUBMITTED,
                            enteredBy=current_user.id,
                            notes=item.notes,
                        )
                        created_entries.append(individual_entry)
                        seen_worker_logs.add(duplicate_key)

                        if tgt and tgt.is_strict:
                            current_monthly_totals[(art.id, op.id)] = (
                                current_monthly_totals.get((art.id, op.id), Decimal(0)) + w_qty
                            )

            except ValueError as e:
                first_w_id = item.worker_public_id or (item.workers[0].worker_public_id if item.workers else "")
                errors.append({"index": idx, "workerPublicId": first_w_id, "error": str(e)})

        # 4. Handle complete failure
        if not created_entries and errors:
            unique_error_messages = list(dict.fromkeys(e["error"] for e in errors))
            summary_error = " | ".join(unique_error_messages)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=summary_error,
            )

        # 5. Save valid entries and reconcile payroll
        saved_entries: list[ProductionEntry] = []
        if created_entries:
            saved_entries = await production_repository.create_entries_batch(created_entries)
            from app.services.v1.admin.payroll_service import payroll_service
            await payroll_service.auto_reconcile_for_production(prod_date)

        # 6. Build response
        worker_id_to_obj = {w.id: w for w in workers if w.id is not None}
        dept_id_to_obj = {d.id: d for d in depts if d.id is not None}
        art_id_to_obj = {a.id: a for a in articles if a.id is not None}
        op_id_to_obj = {o.id: o for o in ops if o.id is not None}
        rate_id_to_obj: dict[PydanticObjectId, Any] = {r.id: r for r in fetched_rates if r and r.id is not None}

        if errors:
            success_message = (
                f"{len(saved_entries)} entries saved. "
                f"{len(errors)} duplicate/invalid entries were skipped."
            )
        else:
            success_message = f"All {len(saved_entries)} production entries recorded successfully."

        response_entries = [
            self._to_response(
                e,
                worker_id_to_obj=worker_id_to_obj,
                dept_id_to_obj=dept_id_to_obj,
                art_id_to_obj=art_id_to_obj,
                op_id_to_obj=op_id_to_obj,
                rate_id_to_obj=rate_id_to_obj,
                user_id_to_obj={current_user.id: current_user} if current_user.id else {},
            )
            for e in saved_entries
        ]

        response_data = ProductionBatchResponse(
            totalSubmitted=len(saved_entries) + len(errors),
            totalSuccessful=len(saved_entries),
            totalFailed=len(errors),
            createdEntries=response_entries,
            errors=errors,
        )

        return response_data, success_message

    async def _build_production_model(
        self,
        payload: ProductionItemCreate,
        production_date: datetime,
        current_user: User,
    ) -> ProductionEntry:
        dept = await department_repository.get_department_by_identifier(payload.department_public_id)
        if not dept or dept.id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Department '{payload.department_public_id}' does not exist.",
            )

        if current_user.role == UserRole.OPERATOR:
            user_dept_ids = {str(d) for d in (current_user.department_ids or [])}
            if str(dept.id) not in user_dept_ids:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Operator is not authorized to submit production for this department.",
                )

        art = await article_repository.get_article_by_identifier(payload.article_public_id)
        if not art or art.id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Article '{payload.article_public_id}' does not exist.",
            )

        op = await operation_repository.get_operation_by_identifier(payload.operation_public_id)
        if not op or op.id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Operation '{payload.operation_public_id}' does not exist.",
            )

        rate = await rate_repository.get_effective_rate_on_date(art.id, op.id, production_date)
        if not rate:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No active rate found for operation '{op.name}' on {production_date.strftime('%Y-%m-%d')}.",
            )
        applied_rate = Decimal(str(rate.amount))

        worker_inputs = payload.workers or []
        if not worker_inputs and payload.worker_public_id:
            worker_inputs = [ProductionWorkerInput(workerPublicId=payload.worker_public_id, quantity=payload.quantity)]

        if not worker_inputs:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one worker must be specified.",
            )

        req_workers = op.required_workers or 1
        if req_workers == 1:
            if payload.is_group_task:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Operation '{op.name}' is a single-worker task and does not support group submissions.",
                )
            if len(worker_inputs) > 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Operation '{op.name}' requires exactly 1 worker, but {len(worker_inputs)} were provided.",
                )
            is_group = False
        else:
            if len(worker_inputs) != req_workers:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Operation '{op.name}' requires a group task with exactly {req_workers} workers, but {len(worker_inputs)} were provided.",
                )
            is_group = True

        total_group_qty = Decimal(str(payload.total_group_quantity)) if payload.total_group_quantity is not None else None
        first_w_qty = worker_inputs[0].quantity if worker_inputs[0].quantity is not None else Decimal(0)
        payload_qty = payload.quantity if payload.quantity is not None else Decimal(0)
        item_qty = total_group_qty if is_group and total_group_qty is not None else (first_w_qty or payload_qty)

        # Monthly target validation
        target = await production_target_repository.get_target_by_article_and_month(
            art.id, production_date.year, production_date.month
        )
        if target and target.is_strict:
            current_total = await production_repository.get_monthly_operation_production_total(
                art.id, op.id, production_date.year, production_date.month
            )
            curr_tot_dec = current_total if current_total is not None else Decimal(0)
            if (curr_tot_dec + item_qty) > target.target_quantity:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Production quantity {item_qty} exceeds strict monthly target of {target.target_quantity} "
                        f"for article '{art.article_number}' (current month total for operation '{op.name}': {curr_tot_dec})."
                    ),
                )

        resolved_workers = []
        for w_in in worker_inputs:
            worker = await worker_repository.get_worker_by_identifier(w_in.worker_public_id)
            if not worker or worker.id is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Worker '{w_in.worker_public_id}' does not exist.",
                )
            if worker.status != WorkerStatus.ACTIVE:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Worker '{worker.name}' is not currently active.",
                )
            existing = await production_repository.find_existing_entry(
                worker_id=worker.id,
                article_id=art.id,
                operation_id=op.id,
                production_date=production_date,
            )
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Production entry already exists for worker '{worker.name}' on {production_date.strftime('%Y-%m-%d')}.",
                )
            resolved_workers.append((w_in, worker))

        if is_group:
            if not total_group_qty or total_group_qty <= Decimal(0):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Group task requires a positive total group quantity.",
                )

            group_worker_entries: list[ProductionWorkerEntry] = []
            if (payload.split_mode or "equal") == "equal":
                per_worker_qty = round(total_group_qty / Decimal(len(resolved_workers)), 4)
                for i, (w_in, w_obj) in enumerate(resolved_workers):
                    w_rate = Decimal(str(w_in.effective_rate or applied_rate))
                    if i == len(resolved_workers) - 1:
                        current_qty = total_group_qty - (per_worker_qty * Decimal(len(resolved_workers) - 1))
                    else:
                        current_qty = per_worker_qty
                    group_worker_entries.append(
                        ProductionWorkerEntry(
                            workerId=w_obj.id,
                            quantity=current_qty,
                            effectiveRate=w_rate,
                            earnedAmount=round_curr(current_qty * w_rate),
                        )
                    )
            else:
                custom_sum = sum(Decimal(str(w.quantity or 0)) for w, _ in resolved_workers)
                if abs(custom_sum - total_group_qty) > Decimal("0.001"):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Worker quantities sum ({custom_sum}) does not equal total group quantity ({total_group_qty}).",
                    )
                for w_in, w_obj in resolved_workers:
                    w_qty = Decimal(str(w_in.quantity or 0))
                    w_rate = Decimal(str(w_in.effective_rate or applied_rate))
                    group_worker_entries.append(
                        ProductionWorkerEntry(
                            workerId=w_obj.id,
                            quantity=w_qty,
                            effectiveRate=w_rate,
                            earnedAmount=round_curr(w_qty * w_rate),
                        )
                    )

            total_amt_sum = sum((w.earned_amount for w in group_worker_entries if w.earned_amount is not None), Decimal(0))
            return ProductionEntry(
                workerId=group_worker_entries[0].worker_id if len(group_worker_entries) == 1 else None,
                departmentId=dept.id,
                articleId=art.id,
                operationId=op.id,
                productionDate=production_date,
                quantity=total_group_qty,
                rateId=rate.id,
                appliedRate=applied_rate,
                totalAmount=total_amt_sum,
                workers=group_worker_entries,
                isGroupTask=True,
                totalGroupQuantity=total_group_qty,
                status=ProductionStatus.SUBMITTED,
                enteredBy=current_user.id,
                notes=payload.notes,
            )
        else:
            w_in, w_obj = resolved_workers[0]
            w_qty = Decimal(str(w_in.quantity or payload.quantity or 0))
            if w_qty <= Decimal(0):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Quantity must be greater than 0.",
                )
            w_rate = Decimal(str(w_in.effective_rate or applied_rate))
            earned_amount = round_curr(w_qty * w_rate)

            worker_entries = [
                ProductionWorkerEntry(
                    workerId=w_obj.id,
                    quantity=w_qty,
                    effectiveRate=w_rate,
                    earnedAmount=earned_amount,
                )
            ]
            return ProductionEntry(
                workerId=w_obj.id,
                departmentId=dept.id,
                articleId=art.id,
                operationId=op.id,
                productionDate=production_date,
                quantity=w_qty,
                rateId=rate.id,
                appliedRate=applied_rate,
                totalAmount=earned_amount,
                workers=worker_entries,
                isGroupTask=False,
                totalGroupQuantity=None,
                status=ProductionStatus.SUBMITTED,
                enteredBy=current_user.id,
                notes=payload.notes,
            )

    async def create_entry(
        self,
        payload: ProductionCreateRequest,
        current_user: User,
    ) -> ProductionResponse:
        item = ProductionItemCreate(
            workerPublicId=payload.worker_public_id,
            workers=payload.workers,
            departmentPublicId=payload.department_public_id,
            articlePublicId=payload.article_public_id,
            operationPublicId=payload.operation_public_id,
            quantity=payload.quantity,
            isGroupTask=payload.is_group_task,
            totalGroupQuantity=payload.total_group_quantity,
            splitMode=payload.split_mode,
            notes=payload.notes,
        )
        entry = await self._build_production_model(item, payload.production_date, current_user)
        saved = await production_repository.create_entry(entry)
        from app.services.v1.admin.payroll_service import payroll_service
        await payroll_service.auto_reconcile_for_production(payload.production_date)
        return await self._to_enriched_response(saved)

    async def get_entries(
        self,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        worker_public_id: str | None = None,
        department_public_id: str | None = None,
        article_public_id: str | None = None,
        operation_public_id: str | None = None,
        status_filter: ProductionStatus | None = None,
        entered_by: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> ProductionListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        w_id = None
        if worker_public_id:
            w = await worker_repository.get_worker_by_identifier(worker_public_id)
            w_id = w.id if w and w.id else PydanticObjectId()

        d_id = None
        if department_public_id:
            d = await department_repository.get_department_by_identifier(department_public_id)
            d_id = d.id if d and d.id else PydanticObjectId()

        a_id = None
        if article_public_id:
            a = await article_repository.get_article_by_identifier(article_public_id)
            a_id = a.id if a and a.id else PydanticObjectId()

        o_id = None
        if operation_public_id:
            o = await operation_repository.get_operation_by_identifier(operation_public_id)
            o_id = o.id if o and o.id else PydanticObjectId()

        u_id = PydanticObjectId(entered_by) if entered_by and PydanticObjectId.is_valid(entered_by) else None

        items = await production_repository.get_entries(
            start_date=start_date,
            end_date=end_date,
            worker_id=w_id,
            department_id=d_id,
            article_id=a_id,
            operation_id=o_id,
            status=status_filter,
            entered_by=u_id,
            skip=skip,
            limit=limit,
        )
        total = await production_repository.count_entries(
            start_date=start_date,
            end_date=end_date,
            worker_id=w_id,
            department_id=d_id,
            article_id=a_id,
            operation_id=o_id,
            status=status_filter,
            entered_by=u_id,
        )

        all_worker_ids = set()
        dept_ids = set()
        article_ids = set()
        operation_ids = set()
        rate_ids = set()
        user_ids = set()

        for item in items:
            if item.worker_id:
                all_worker_ids.add(item.worker_id)
            if item.workers:
                for w in item.workers:
                    if w.worker_id:
                        all_worker_ids.add(w.worker_id)
            if item.department_id:
                dept_ids.add(item.department_id)
            if item.article_id:
                article_ids.add(item.article_id)
            if item.operation_id:
                operation_ids.add(item.operation_id)
            if item.rate_id:
                rate_ids.add(item.rate_id)
            if item.entered_by:
                user_ids.add(item.entered_by)

        workers, departments, articles, operations, rates, users = await asyncio.gather(
            worker_repository.get_workers_by_ids(list(all_worker_ids)),
            department_repository.get_departments_by_ids(list(dept_ids)),
            article_repository.get_articles_by_ids(list(article_ids)),
            operation_repository.get_operations_by_ids(list(operation_ids)),
            rate_repository.get_rates_by_ids(list(rate_ids)),
            user_repository.get_users_by_ids(list(user_ids)),
        )

        worker_id_to_obj = {w.id: w for w in workers if w.id is not None}
        dept_id_to_obj = {d.id: d for d in departments if d.id is not None}
        art_id_to_obj = {a.id: a for a in articles if a.id is not None}
        op_id_to_obj = {o.id: o for o in operations if o.id is not None}
        rate_id_to_obj = {r.id: r for r in rates if r.id is not None}
        user_id_to_obj = {u.id: u for u in users if u.id is not None}

        enriched_items = [
            self._to_response(
                item,
                worker_id_to_obj=worker_id_to_obj,
                dept_id_to_obj=dept_id_to_obj,
                art_id_to_obj=art_id_to_obj,
                op_id_to_obj=op_id_to_obj,
                rate_id_to_obj=rate_id_to_obj,
                user_id_to_obj=user_id_to_obj,
            )
            for item in items
        ]

        return ProductionListResponse(
            total=total,
            page=page,
            limit=limit,
            items=enriched_items,
        )

    async def get_entry_by_id(self, entry_id: str) -> ProductionResponse:
        entry = await self._get_entry_model(entry_id)
        return await self._to_enriched_response(entry)

    async def update_entry(
        self,
        entry_id: str,
        payload: ProductionUpdateRequest,
    ) -> ProductionResponse:
        entry = await self._get_entry_model(entry_id)
        old_prod_date = entry.production_date
        recalculate_amount = False

        if payload.article_public_id is not None:
            article = await article_repository.get_article_by_identifier(payload.article_public_id)
            if not article or article.id is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Article '{payload.article_public_id}' not found.",
                )
            if article.id != entry.article_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Article cannot be changed once production is recorded.",
                )

        if payload.department_public_id is not None:
            department = await department_repository.get_department_by_identifier(payload.department_public_id)
            if not department or department.id is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Department '{payload.department_public_id}' not found.",
                )
            if department.id != entry.department_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Department cannot be changed once production is recorded.",
                )

        if payload.operation_public_id is not None:
            requested_op = await operation_repository.get_operation_by_identifier(payload.operation_public_id)
            if not requested_op or requested_op.id is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Operation '{payload.operation_public_id}' not found.",
                )
            if requested_op.id != entry.operation_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Operation cannot be changed once production is recorded.",
                )
            op = requested_op
        else:
            op = None

        if payload.production_date is not None and payload.production_date != entry.production_date:
            entry.production_date = payload.production_date
            recalculate_amount = True

        if payload.is_group_task is not None:
            entry.is_group_task = payload.is_group_task

        if payload.total_group_quantity is not None and payload.total_group_quantity != entry.total_group_quantity:
            entry.total_group_quantity = payload.total_group_quantity
            entry.quantity = payload.total_group_quantity
            recalculate_amount = True

        if payload.quantity is not None and payload.quantity != entry.quantity:
            entry.quantity = payload.quantity
            if entry.is_group_task:
                entry.total_group_quantity = payload.quantity
            recalculate_amount = True

        effective_rate = await rate_repository.get_effective_rate_on_date(
            article_id=entry.article_id,
            operation_id=entry.operation_id,
            target_date=entry.production_date,
        )
        if not effective_rate or effective_rate.id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No active rate found on {entry.production_date.strftime('%Y-%m-%d')} for this operation.",
            )

        entry.rate_id = effective_rate.id
        entry.applied_rate = effective_rate.amount

        # Crew size validation if workers provided
        if payload.workers is not None and len(payload.workers) > 0:
            if not op and entry.operation_id:
                op = await operation_repository.get_operation_by_id(entry.operation_id)
            req_workers = op.required_workers if op and op.required_workers else 1
            if req_workers == 1 and (entry.is_group_task or len(payload.workers) > 1):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Operation '{op.name if op else ''}' is a single-worker task.",
                )
            if req_workers > 1 and len(payload.workers) != req_workers:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Operation requires exactly {req_workers} workers, but {len(payload.workers)} were provided.",
                )

            new_worker_entries: list[ProductionWorkerEntry] = []
            resolved_workers = []
            for w_in in payload.workers:
                worker = await worker_repository.get_worker_by_identifier(w_in.worker_public_id)
                if not worker or worker.id is None:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Worker '{w_in.worker_public_id}' not found.",
                    )
                if worker.status != WorkerStatus.ACTIVE:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Worker '{worker.name}' is inactive.",
                    )
                resolved_workers.append((w_in, worker))

            num_workers = len(resolved_workers)
            if entry.is_group_task:
                group_qty = (
                    payload.total_group_quantity
                    if payload.total_group_quantity is not None
                    else (
                        payload.quantity
                        if payload.quantity is not None
                        else (entry.total_group_quantity or entry.quantity or Decimal(0))
                    )
                )
                split_mode = payload.split_mode or "equal"
                if split_mode == "equal":
                    per_worker_qty = round(group_qty / Decimal(num_workers), 4)
                    for i, (w_in, w_obj) in enumerate(resolved_workers):
                        w_rate = Decimal(str(w_in.effective_rate or effective_rate.amount))
                        if i == num_workers - 1:
                            current_qty = group_qty - (per_worker_qty * Decimal(num_workers - 1))
                        else:
                            current_qty = per_worker_qty
                        new_worker_entries.append(
                            ProductionWorkerEntry(
                                workerId=w_obj.id,
                                quantity=current_qty,
                                effectiveRate=w_rate,
                                earnedAmount=round(current_qty * w_rate, 4),
                            )
                        )
                else:
                    custom_sum = sum((w.quantity or Decimal(0) for w, _ in resolved_workers), Decimal(0))
                    if abs(custom_sum - group_qty) > Decimal("0.001"):
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Custom quantities sum ({custom_sum}) does not equal total ({group_qty}).",
                        )
                    for w_in, w_obj in resolved_workers:
                        w_qty = w_in.quantity or Decimal(0)
                        w_rate = Decimal(str(w_in.effective_rate or effective_rate.amount))
                        new_worker_entries.append(
                            ProductionWorkerEntry(
                                workerId=w_obj.id,
                                quantity=w_qty,
                                effectiveRate=w_rate,
                                earnedAmount=round(w_qty * w_rate, 4),
                            )
                        )
                entry.total_group_quantity = group_qty
                entry.quantity = group_qty
            else:
                for w_in, w_obj in resolved_workers:
                    w_qty = w_in.quantity or Decimal(0)
                    w_rate = Decimal(str(w_in.effective_rate or effective_rate.amount))
                    new_worker_entries.append(
                        ProductionWorkerEntry(
                            workerId=w_obj.id,
                            quantity=w_qty,
                            effectiveRate=w_rate,
                            earnedAmount=round(w_qty * w_rate, 4),
                        )
                    )
                entry.quantity = sum((w.quantity or Decimal(0) for w in new_worker_entries), Decimal(0))

            entry.workers = new_worker_entries
            entry.total_amount = sum((w.earned_amount or Decimal(0) for w in new_worker_entries), Decimal(0))
            entry.worker_id = new_worker_entries[0].worker_id if len(new_worker_entries) == 1 else None

        elif recalculate_amount:
            if entry.workers:
                split_mode = payload.split_mode or "equal"
                if entry.is_group_task and split_mode == "equal":
                    num_w = len(entry.workers)
                    new_total = entry.quantity or Decimal(0)
                    per_w = round(new_total / Decimal(num_w), 4)
                    updated_workers = []
                    for i, w in enumerate(entry.workers):
                        current_qty = (new_total - (per_w * Decimal(num_w - 1))) if i == num_w - 1 else per_w
                        w_rate = w.effective_rate or effective_rate.amount
                        updated_workers.append(
                            ProductionWorkerEntry(
                                workerId=w.worker_id,
                                quantity=current_qty,
                                effectiveRate=w_rate,
                                earnedAmount=round(current_qty * w_rate, 4),
                            )
                        )
                    entry.workers = updated_workers
                    entry.total_amount = sum((w.earned_amount or Decimal(0) for w in updated_workers), Decimal(0))
                else:
                    orig_sum_qty = sum((w.quantity or Decimal(0) for w in entry.workers), Decimal(0)) or Decimal("1.0")
                    ratio = (entry.quantity or Decimal(0)) / orig_sum_qty
                    updated_workers = []
                    for w in entry.workers:
                        w_qty = w.quantity or Decimal(0)
                        new_w_qty = round(w_qty * ratio, 4)
                        w_rate = w.effective_rate or effective_rate.amount
                        updated_workers.append(
                            ProductionWorkerEntry(
                                workerId=w.worker_id,
                                quantity=new_w_qty,
                                effectiveRate=w_rate,
                                earnedAmount=round(new_w_qty * w_rate, 4),
                            )
                        )
                    entry.workers = updated_workers
                    entry.total_amount = sum((w.earned_amount or Decimal(0) for w in updated_workers), Decimal(0))
            else:
                entry.total_amount = round((entry.quantity or Decimal(0)) * effective_rate.amount, 4)

        if payload.notes is not None:
            entry.notes = payload.notes
        if payload.status is not None:
            entry.status = payload.status

        entry.updated_at = datetime.now(timezone.utc)
        updated = await production_repository.update_entry(entry)
        from app.services.v1.admin.payroll_service import payroll_service
        if updated.production_date:
            await payroll_service.auto_reconcile_for_production(updated.production_date)
        if (
            old_prod_date
            and updated.production_date
            and (
                old_prod_date.year != updated.production_date.year
                or old_prod_date.month != updated.production_date.month
            )
        ):
            await payroll_service.auto_reconcile_for_production(old_prod_date)
        return await self._to_enriched_response(updated)

    async def update_bulk_status(self, payload: ProductionStatusUpdateRequest) -> dict[str, str]:
        modified_count = await production_repository.update_bulk_status(
            entry_ids=payload.entry_ids,
            new_status=payload.status,
        )
        return {"message": f"Successfully updated status to '{payload.status.value}' for {modified_count} entries."}

    async def delete_entry(self, entry_id: str) -> dict[str, str]:
        entry = await self._get_entry_model(entry_id)
        prod_date = entry.production_date
        await production_repository.delete_entry(entry)
        from app.services.v1.admin.payroll_service import payroll_service
        await payroll_service.auto_reconcile_for_production(prod_date)
        return {"message": "Production entry deleted successfully."}

    async def _get_entry_model(self, entry_id: str) -> ProductionEntry:
        entry = await production_repository.get_entry_by_identifier(entry_id)
        if not entry:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Production entry not found.")
        return entry

    async def _to_enriched_response(self, entry: ProductionEntry) -> ProductionResponse:
        all_wids = set()
        if entry.worker_id:
            all_wids.add(entry.worker_id)
        if entry.workers:
            for w in entry.workers:
                if w.worker_id:
                    all_wids.add(w.worker_id)

        workers, dept, article, op, rate, user = await asyncio.gather(
            worker_repository.get_workers_by_ids(list(all_wids)),
            department_repository.get_department_by_id(entry.department_id) if entry.department_id else asyncio.sleep(0, result=None),
            article_repository.get_article_by_id(entry.article_id) if entry.article_id else asyncio.sleep(0, result=None),
            operation_repository.get_operation_by_id(entry.operation_id) if entry.operation_id else asyncio.sleep(0, result=None),
            rate_repository.get_rate_by_id(entry.rate_id) if entry.rate_id else asyncio.sleep(0, result=None),
            user_repository.get_user_by_id(entry.entered_by) if entry.entered_by else asyncio.sleep(0, result=None),
        )

        worker_id_to_obj = {w.id: w for w in workers if w.id is not None}
        dept_id_to_obj = {dept.id: dept} if dept and dept.id is not None else {}
        art_id_to_obj = {article.id: article} if article and article.id is not None else {}
        op_id_to_obj = {op.id: op} if op and op.id is not None else {}
        rate_id_to_obj = {rate.id: rate} if rate and rate.id is not None else {}
        user_id_to_obj = {user.id: user} if user and user.id is not None else {}

        return self._to_response(
            entry,
            worker_id_to_obj=worker_id_to_obj,
            dept_id_to_obj=dept_id_to_obj,
            art_id_to_obj=art_id_to_obj,
            op_id_to_obj=op_id_to_obj,
            rate_id_to_obj=rate_id_to_obj,
            user_id_to_obj=user_id_to_obj,
        )

    def _to_response(
        self,
        entry: ProductionEntry,
        worker_id_to_obj: dict[PydanticObjectId, Any] | None = None,
        dept_id_to_obj: dict[PydanticObjectId, Any] | None = None,
        art_id_to_obj: dict[PydanticObjectId, Any] | None = None,
        op_id_to_obj: dict[PydanticObjectId, Any] | None = None,
        rate_id_to_obj: dict[PydanticObjectId, Any] | None = None,
        user_id_to_obj: dict[PydanticObjectId, Any] | None = None,
    ) -> ProductionResponse:
        worker_id_to_obj = worker_id_to_obj or {}
        dept_id_to_obj = dept_id_to_obj or {}
        art_id_to_obj = art_id_to_obj or {}
        op_id_to_obj = op_id_to_obj or {}
        rate_id_to_obj = rate_id_to_obj or {}
        user_id_to_obj = user_id_to_obj or {}

        dept = dept_id_to_obj.get(entry.department_id) if entry.department_id else None
        article = art_id_to_obj.get(entry.article_id) if entry.article_id else None
        op = op_id_to_obj.get(entry.operation_id) if entry.operation_id else None
        rate = rate_id_to_obj.get(entry.rate_id) if entry.rate_id else None
        user = user_id_to_obj.get(entry.entered_by) if entry.entered_by else None

        worker_responses: list[ProductionWorkerResponse] = []
        if entry.workers:
            for w in entry.workers:
                w_obj = worker_id_to_obj.get(w.worker_id) if w.worker_id else None
                worker_responses.append(
                    ProductionWorkerResponse(
                        workerPublicId=w_obj.worker_public_id if w_obj else str(w.worker_id),
                        workerName=w_obj.name if w_obj else None,
                        quantity=w.quantity,
                        effectiveRate=w.effective_rate,
                        earnedAmount=w.earned_amount,
                    )
                )
        elif entry.worker_id:
            w_obj = worker_id_to_obj.get(entry.worker_id)
            worker_responses.append(
                ProductionWorkerResponse(
                    workerPublicId=w_obj.worker_public_id if w_obj else str(entry.worker_id),
                    workerName=w_obj.name if w_obj else None,
                    quantity=entry.quantity or Decimal(0),
                    effectiveRate=entry.applied_rate or Decimal(0),
                    earnedAmount=entry.total_amount or Decimal(0),
                )
            )

        primary_worker = worker_id_to_obj.get(entry.worker_id) if entry.worker_id else None
        primary_w_pub_id = primary_worker.worker_public_id if primary_worker else (
            worker_responses[0].worker_public_id if worker_responses else None
        )
        primary_w_name = primary_worker.name if primary_worker else (
            worker_responses[0].worker_name if worker_responses else None
        )

        calc_quantity = entry.quantity if entry.quantity is not None else sum((w.quantity or Decimal(0)) for w in worker_responses)

        return ProductionResponse(
            productionPublicId=entry.production_public_id,
            workerPublicId=primary_w_pub_id,
            workerName=primary_w_name,
            departmentPublicId=dept.department_public_id if dept else (str(entry.department_id) if entry.department_id else ""),
            departmentName=dept.name if dept else None,
            articlePublicId=article.article_public_id if article else (str(entry.article_id) if entry.article_id else ""),
            articleNumber=article.article_number if article else None,
            operationPublicId=op.operation_public_id if op else (str(entry.operation_id) if entry.operation_id else ""),
            operationName=op.name if op else None,
            productionDate=entry.production_date,
            quantity=calc_quantity,
            ratePublicId=rate.rate_public_id if rate else None,
            appliedRate=entry.applied_rate,
            totalAmount=entry.total_amount,
            workers=worker_responses,
            isGroupTask=bool(entry.is_group_task),
            totalGroupQuantity=entry.total_group_quantity,
            status=entry.status,
            enteredByName=user.name if user else None,
            enteredByRole=user.role.value if user and user.role else None,
            enteredByEmail=user.email if user else None,
            notes=entry.notes,
            createdAt=entry.created_at,
            updatedAt=entry.updated_at,
        )


production_service = ProductionService()