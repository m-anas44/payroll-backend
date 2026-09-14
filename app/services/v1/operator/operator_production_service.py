import asyncio
from datetime import date, datetime, time, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.models.production_entry import ProductionEntry, ProductionWorkerEntry
from app.models.user import User
from app.repository.v1.article_repository import article_repository
from app.repository.v1.department_repository import department_repository
from app.repository.v1.operation_repository import operation_repository
from app.repository.v1.production_repository import production_repository
from app.repository.v1.rate_repository import rate_repository
from app.repository.v1.worker_repository import worker_repository
from app.schemas.index import ProductionStatus, WorkerStatus
from app.schemas.v1.production import (
    ProductionBatchCreateRequest,
    ProductionBatchResponse,
    ProductionCreateRequest,
    ProductionItemCreate,
    ProductionListResponse,
    ProductionResponse,
    ProductionUpdateRequest,
    ProductionWorkerInput,
    ProductionWorkerResponse,
)
from beanie import PydanticObjectId
from fastapi import HTTPException, status


def round_curr(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class OperatorProductionService:

    def _validate_operator_department_access(self, department_id: PydanticObjectId | str, current_user: User) -> None:
        """Ensures operator can only interact with departments assigned to their user profile."""
        user_dept_ids = {str(d) for d in (current_user.department_ids or [])}
        if str(department_id) not in user_dept_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"You are not authorized to submit or view production for department ID '{department_id}'.",
            )

    async def create_batch_entries(
        self,
        payload: ProductionBatchCreateRequest,
        current_user: User,
    ) -> tuple[ProductionBatchResponse, str]:
        prod_date = payload.production_date
        user_dept_ids = {str(d) for d in (current_user.department_ids or [])}

        all_worker_ids: set[PydanticObjectId] = set()
        dept_ids: set[PydanticObjectId] = set()
        article_ids: set[PydanticObjectId] = set()
        op_ids: set[PydanticObjectId] = set()

        for item in payload.items:
            dept_ids.add(item.department_id)
            article_ids.add(item.article_id)
            op_ids.add(item.operation_id)
            if item.worker_id:
                all_worker_ids.add(item.worker_id)
            if item.workers:
                for w in item.workers:
                    all_worker_ids.add(w.worker_id)

        workers_task = worker_repository.get_workers_by_ids(list(all_worker_ids))
        depts_task = department_repository.get_departments_by_ids(list(dept_ids))
        articles_task = article_repository.get_articles_by_ids(list(article_ids))
        ops_task = operation_repository.get_operations_by_ids(list(op_ids))
        existing_task = production_repository.get_existing_entries_for_workers_on_date(
            list(all_worker_ids), prod_date
        )

        workers, depts, articles, ops, existing_entries = await asyncio.gather(
            workers_task, depts_task, articles_task, ops_task, existing_task
        )

        worker_map = {w.id: w for w in workers}
        dept_map = {d.id: d for d in depts}
        article_map = {a.id: a for a in articles}
        op_map = {o.id: o for o in ops}

        rates = await asyncio.gather(
            *[rate_repository.get_effective_rate_on_date(op_id, prod_date) for op_id in op_ids]
        )
        rate_map = {op_id: r for op_id, r in zip(op_ids, rates, strict=False) if r}

        seen_worker_logs: set[tuple[PydanticObjectId, PydanticObjectId, PydanticObjectId]] = set()
        for entry in existing_entries:
            if entry.worker_id:
                seen_worker_logs.add((entry.worker_id, entry.article_id, entry.operation_id))
            if entry.workers:
                for w in entry.workers:
                    seen_worker_logs.add((w.worker_id, entry.article_id, entry.operation_id))

        created_entries: list[ProductionEntry] = []
        errors: list[dict[str, Any]] = []

        for idx, item in enumerate(payload.items):
            try:
                # String comparison prevents 403 object mismatch between ObjectId and string[cite: 2]
                if str(item.department_id) not in user_dept_ids:
                    raise ValueError(f"You are not assigned to department ID '{item.department_id}'.")

                if item.department_id not in dept_map:
                    raise ValueError(f"Department ID '{item.department_id}' not found.")
                if item.article_id not in article_map:
                    raise ValueError(f"Article ID '{item.article_id}' not found.")
                if item.operation_id not in op_map:
                    raise ValueError(f"Operation ID '{item.operation_id}' not found.")

                rate = rate_map.get(item.operation_id)
                if not rate:
                    raise ValueError(
                        f"No active rate found for operation '{op_map[item.operation_id].name}' on {prod_date.strftime('%Y-%m-%d')}."
                    )
                applied_rate = Decimal(str(rate.amount))

                worker_inputs = item.workers or []
                if not worker_inputs and item.worker_id:
                    worker_inputs = [ProductionWorkerInput(workerId=item.worker_id, quantity=item.quantity)]

                if not worker_inputs:
                    raise ValueError("At least one worker must be assigned.")

                is_group = bool(item.is_group_task)
                total_group_qty = item.total_group_quantity

                # Group Task Processing[cite: 2]
                if is_group:
                    if not total_group_qty or total_group_qty <= Decimal(0):
                        raise ValueError("Group task requires a positive total group quantity.")

                    for w_in in worker_inputs:
                        worker_obj = worker_map.get(w_in.worker_id)
                        if not worker_obj:
                            raise ValueError(f"Worker '{w_in.worker_id}' does not exist.")
                        if worker_obj.status != WorkerStatus.ACTIVE:
                            raise ValueError(f"Worker '{worker_obj.name}' is inactive.")

                        duplicate_key = (w_in.worker_id, item.article_id, item.operation_id)
                        if duplicate_key in seen_worker_logs:
                            art_name = article_map[item.article_id].article_number
                            op_name = op_map[item.operation_id].name
                            raise ValueError(
                                f"Production for worker '{worker_obj.name}' on {art_name} ({op_name}) has already been recorded for today."
                            )

                    group_worker_entries: list[ProductionWorkerEntry] = []
                    if (item.split_mode or "equal") == "equal":
                        per_worker_qty = round(total_group_qty / Decimal(len(worker_inputs)), 4)
                        for i, w_in in enumerate(worker_inputs):
                            w_rate = Decimal(str(w_in.effective_rate or applied_rate))
                            if i == len(worker_inputs) - 1:
                                current_qty = total_group_qty - (per_worker_qty * Decimal(len(worker_inputs) - 1))
                            else:
                                current_qty = per_worker_qty
                            
                            group_worker_entries.append(
                                ProductionWorkerEntry(
                                    workerId=w_in.worker_id,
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
                            w_qty = w_in.quantity or Decimal(0)
                            w_rate = Decimal(str(w_in.effective_rate or applied_rate))
                            group_worker_entries.append(
                                ProductionWorkerEntry(
                                    workerId=w_in.worker_id,
                                    quantity=w_qty,
                                    effectiveRate=w_rate,
                                    earnedAmount=round_curr(w_qty * w_rate),
                                )
                            )

                    entry = ProductionEntry(
                        workerId=worker_inputs[0].worker_id if len(worker_inputs) == 1 else None,
                        departmentId=item.department_id,
                        articleId=item.article_id,
                        operationId=item.operation_id,
                        productionDate=prod_date,
                        quantity=total_group_qty,
                        rateId=rate.id,
                        appliedRate=applied_rate,
                        totalAmount=sum(w.earned_amount for w in group_worker_entries),
                        workers=group_worker_entries,
                        isGroupTask=True,
                        totalGroupQuantity=total_group_qty,
                        status=ProductionStatus.SUBMITTED,
                        enteredBy=current_user.id,
                        notes=item.notes,
                    )
                    created_entries.append(entry)
                    for w_in in worker_inputs:
                        seen_worker_logs.add((w_in.worker_id, item.article_id, item.operation_id))

                # Individual Task Processing[cite: 2]
                else:
                    for w_in in worker_inputs:
                        worker_obj = worker_map.get(w_in.worker_id)
                        if not worker_obj:
                            errors.append({"index": idx, "workerId": str(w_in.worker_id), "error": f"Worker '{w_in.worker_id}' does not exist."})
                            continue

                        if worker_obj.status != WorkerStatus.ACTIVE:
                            errors.append({"index": idx, "workerId": str(w_in.worker_id), "error": f"Worker '{worker_obj.name}' is inactive."})
                            continue

                        duplicate_key = (w_in.worker_id, item.article_id, item.operation_id)
                        if duplicate_key in seen_worker_logs:
                            art_name = article_map[item.article_id].article_number
                            op_name = op_map[item.operation_id].name
                            errors.append({
                                "index": idx,
                                "workerId": str(w_in.worker_id),
                                "error": f"Production for worker '{worker_obj.name}' on {art_name} ({op_name}) has already been recorded for today.",
                            })
                            continue

                        w_qty = w_in.quantity or item.quantity or Decimal(0)
                        if w_qty <= Decimal(0):
                            errors.append({"index": idx, "workerId": str(w_in.worker_id), "error": f"Worker '{worker_obj.name}' quantity must be greater than 0."})
                            continue

                        w_rate = Decimal(str(w_in.effective_rate or applied_rate))
                        w_earned = round_curr(w_qty * w_rate)

                        worker_sub_entry = ProductionWorkerEntry(
                            workerId=w_in.worker_id,
                            quantity=w_qty,
                            effectiveRate=w_rate,
                            earnedAmount=w_earned,
                        )

                        individual_entry = ProductionEntry(
                            workerId=w_in.worker_id,
                            departmentId=item.department_id,
                            articleId=item.article_id,
                            operationId=item.operation_id,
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

            except ValueError as e:
                first_w_id = str(item.worker_id) if item.worker_id else (
                    str(item.workers[0].worker_id) if item.workers else ""
                )
                errors.append({"index": idx, "workerId": first_w_id, "error": str(e)})

        if not created_entries and errors:
            unique_error_messages = list(dict.fromkeys(e["error"] for e in errors))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=" | ".join(unique_error_messages),
            )

        saved_entries: list[ProductionEntry] = []
        if created_entries:
            saved_entries = await production_repository.create_entries_batch(created_entries)
            from app.services.v1.admin.payroll_service import payroll_service
            await payroll_service.auto_reconcile_for_production(prod_date)

        str_worker_map = {str(w.id): w.name for w in workers}
        if errors:
            success_message = (
                f"{len(saved_entries)} entries saved. "
                f"{len(errors)} duplicate/invalid entries were skipped."
            )
        else:
            success_message = f"All {len(saved_entries)} production entries recorded successfully."

        response_data = ProductionBatchResponse(
            totalSubmitted=len(saved_entries) + len(errors),
            totalSuccessful=len(saved_entries),
            totalFailed=len(errors),
            createdEntries=[
                self._to_response(
                    e,
                    worker_map=str_worker_map,
                    department_name=dept_map.get(e.department_id).name if dept_map.get(e.department_id) else None,
                    article_number=article_map.get(e.article_id).article_number if article_map.get(e.article_id) else None,
                    operation_name=op_map.get(e.operation_id).name if op_map.get(e.operation_id) else None,
                )
                for e in saved_entries
            ],
            errors=errors,
        )
        return response_data, success_message

    async def create_entry(
        self,
        payload: ProductionCreateRequest,
        current_user: User,
    ) -> ProductionResponse:
        self._validate_operator_department_access(payload.department_id, current_user)
        batch_payload = ProductionBatchCreateRequest(
            productionDate=payload.production_date,
            items=[
                ProductionItemCreate(
                    workerId=payload.worker_id,
                    workers=payload.workers,
                    departmentId=payload.department_id,
                    articleId=payload.article_id,
                    operationId=payload.operation_id,
                    quantity=payload.quantity,
                    isGroupTask=payload.is_group_task,
                    totalGroupQuantity=payload.total_group_quantity,
                    splitMode=payload.split_mode,
                    notes=payload.notes,
                )
            ],
        )
        batch_res, _ = await self.create_batch_entries(batch_payload, current_user)
        return batch_res.created_entries[0]

    async def get_operator_entries(
        self,
        current_user: User,
        production_date: date | None = None,
        department_id: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> ProductionListResponse:
        if department_id:
            self._validate_operator_department_access(department_id, current_user)

        start_dt = None
        end_dt = None
        if production_date:
            start_dt = datetime.combine(production_date, time.min, tzinfo=timezone.utc)
            end_dt = datetime.combine(production_date, time.max, tzinfo=timezone.utc)

        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        d_id = PydanticObjectId(department_id) if department_id and PydanticObjectId.is_valid(department_id) else None

        # Operators can only see entries they entered
        items = await production_repository.get_entries(
            start_date=start_dt,
            end_date=end_dt,
            department_id=d_id,
            entered_by=current_user.id,
            skip=skip,
            limit=limit,
        )
        total = await production_repository.count_entries(
            start_date=start_dt,
            end_date=end_dt,
            department_id=d_id,
            entered_by=current_user.id,
        )

        all_worker_ids = set()
        dept_ids = set()
        article_ids = set()
        operation_ids = set()

        for item in items:
            if item.worker_id:
                all_worker_ids.add(item.worker_id)
            if item.workers:
                for w in item.workers:
                    all_worker_ids.add(w.worker_id)
            if item.department_id:
                dept_ids.add(item.department_id)
            if item.article_id:
                article_ids.add(item.article_id)
            if item.operation_id:
                operation_ids.add(item.operation_id)

        workers, departments, articles, operations = await asyncio.gather(
            worker_repository.get_workers_by_ids(list(all_worker_ids)),
            department_repository.get_departments_by_ids(list(dept_ids)),
            article_repository.get_articles_by_ids(list(article_ids)),
            operation_repository.get_operations_by_ids(list(operation_ids)),
        )

        worker_map = {str(w.id): w.name for w in workers}
        dept_map = {str(d.id): d.name for d in departments}
        article_map = {str(a.id): a.article_number for a in articles}
        op_map = {str(o.id): o.name for o in operations}

        enriched_items = [
            self._to_response(
                item,
                worker_map=worker_map,
                worker_name=worker_map.get(str(item.worker_id)) if item.worker_id else None,
                department_name=dept_map.get(str(item.department_id)),
                article_number=article_map.get(str(item.article_id)),
                operation_name=op_map.get(str(item.operation_id)),
            )
            for item in items
        ]

        return ProductionListResponse(
            total=total,
            page=page,
            limit=limit,
            items=enriched_items,
        )

    async def get_operator_entry_by_id(self, entry_id: str, current_user: User) -> ProductionResponse:
        entry = await self._get_entry_model(entry_id)
        if entry.entered_by != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only view entries submitted by your account.",
            )
        return await self._to_enriched_response(entry)

    async def update_operator_entry(
        self,
        entry_id: str,
        payload: ProductionUpdateRequest,
        current_user: User,
    ) -> ProductionResponse:
        entry = await self._get_entry_model(entry_id)

        # Restrict modification to creator and submitted state[cite: 2]
        if entry.entered_by != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are only authorized to edit entries submitted by yourself.",
            )
        if entry.status != ProductionStatus.SUBMITTED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot edit entry in '{entry.status.value}' state. Only submitted entries can be modified.",
            )

        # Operators cannot manipulate review status
        payload.status = None

        recalculate_amount = False

        if payload.article_id is not None and payload.article_id != entry.article_id:
            article = await article_repository.get_article_by_id(payload.article_id)
            if not article:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Article ID '{payload.article_id}' not found.")
            entry.article_id = payload.article_id

        if payload.operation_id is not None and payload.operation_id != entry.operation_id:
            op = await operation_repository.get_operation_by_id(payload.operation_id)
            if not op:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Operation ID '{payload.operation_id}' not found.")
            entry.operation_id = payload.operation_id
            recalculate_amount = True

        if payload.production_date is not None and payload.production_date != entry.production_date:
            entry.production_date = payload.production_date
            recalculate_amount = True

        if payload.is_group_task is not None:
            entry.is_group_task = payload.is_group_task

        if payload.total_group_quantity is not None:
            entry.total_group_quantity = payload.total_group_quantity

        if payload.quantity is not None and payload.quantity != entry.quantity:
            entry.quantity = payload.quantity
            recalculate_amount = True

        effective_rate = await rate_repository.get_effective_rate_on_date(
            operation_id=entry.operation_id,
            target_date=entry.production_date,
        )
        if not effective_rate:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No active rate found on {entry.production_date.strftime('%Y-%m-%d')} for this operation.",
            )

        entry.rate_id = effective_rate.id
        entry.applied_rate = effective_rate.amount

        if payload.workers is not None and len(payload.workers) > 0:
            num_workers = len(payload.workers)
            for w_in in payload.workers:
                worker = await worker_repository.get_worker_by_id(w_in.worker_id)
                if not worker:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Worker '{w_in.worker_id}' not found.")
                if worker.status != WorkerStatus.ACTIVE:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Worker '{worker.name}' is inactive.")

            new_worker_entries: list[ProductionWorkerEntry] = []
            if entry.is_group_task:
                group_qty = payload.total_group_quantity or entry.total_group_quantity or entry.quantity or Decimal(0)
                split_mode = payload.split_mode or "equal"
                if split_mode == "equal":
                    per_worker_qty = round(group_qty / Decimal(num_workers), 4)
                    for w_in in payload.workers:
                        w_rate = Decimal(str(w_in.effective_rate or effective_rate.amount))
                        new_worker_entries.append(
                            ProductionWorkerEntry(
                                workerId=w_in.worker_id,
                                quantity=per_worker_qty,
                                effectiveRate=w_rate,
                                earnedAmount=round(per_worker_qty * w_rate, 4),
                            )
                        )
                else:
                    custom_sum = sum((w.quantity or Decimal(0)) for w in payload.workers)
                    if abs(custom_sum - group_qty) > Decimal("0.001"):
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Custom quantities sum ({custom_sum}) does not equal total ({group_qty}).",
                        )
                    for w_in in payload.workers:
                        w_qty = w_in.quantity or Decimal(0)
                        w_rate = Decimal(str(w_in.effective_rate or effective_rate.amount))
                        new_worker_entries.append(
                            ProductionWorkerEntry(
                                workerId=w_in.worker_id,
                                quantity=w_qty,
                                effectiveRate=w_rate,
                                earnedAmount=round(w_qty * w_rate, 4),
                            )
                        )
                entry.total_group_quantity = group_qty
                entry.quantity = group_qty
            else:
                for w_in in payload.workers:
                    w_qty = w_in.quantity or Decimal(0)
                    w_rate = Decimal(str(w_in.effective_rate or effective_rate.amount))
                    new_worker_entries.append(
                        ProductionWorkerEntry(
                            workerId=w_in.worker_id,
                            quantity=w_qty,
                            effectiveRate=w_rate,
                            earnedAmount=round(w_qty * w_rate, 4),
                        )
                    )
                entry.quantity = sum(w.quantity for w in new_worker_entries)

            entry.workers = new_worker_entries
            entry.total_amount = sum(w.earned_amount for w in new_worker_entries)
            entry.worker_id = new_worker_entries[0].worker_id if len(new_worker_entries) == 1 else None

        elif recalculate_amount:
            if entry.workers:
                orig_sum_qty = sum(w.quantity for w in entry.workers) or Decimal("1.0")
                ratio = (entry.quantity or Decimal(0)) / orig_sum_qty
                updated_workers = []
                for w in entry.workers:
                    new_w_qty = round(w.quantity * ratio, 4)
                    updated_workers.append(
                        ProductionWorkerEntry(
                            workerId=w.worker_id,
                            quantity=new_w_qty,
                            effectiveRate=effective_rate.amount,
                            earnedAmount=round(new_w_qty * effective_rate.amount, 4),
                        )
                    )
                entry.workers = updated_workers
                entry.total_amount = sum(w.earned_amount for w in updated_workers)
            else:
                entry.total_amount = round((entry.quantity or Decimal(0)) * effective_rate.amount, 4)

        if payload.notes is not None:
            entry.notes = payload.notes

        entry.updated_at = datetime.now(timezone.utc)
        updated = await production_repository.update_entry(entry)
        from app.services.v1.admin.payroll_service import payroll_service
        await payroll_service.auto_reconcile_for_production(updated.production_date)
        return await self._to_enriched_response(updated)

    async def delete_operator_entry(self, entry_id: str, current_user: User) -> dict[str, str]:
        entry = await self._get_entry_model(entry_id)

        if entry.entered_by != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only delete entries submitted by yourself.",
            )
        if entry.status != ProductionStatus.SUBMITTED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot delete entry in '{entry.status.value}' state. Only submitted entries can be removed.",
            )

        prod_date = entry.production_date
        await production_repository.delete_entry(entry)
        from app.services.v1.admin.payroll_service import payroll_service
        await payroll_service.auto_reconcile_for_production(prod_date)
        return {"message": "Production entry deleted successfully."}

    async def _get_entry_model(self, entry_id: str) -> ProductionEntry:
        if not PydanticObjectId.is_valid(entry_id):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid entry ID format.")
        entry = await production_repository.get_entry_by_id(PydanticObjectId(entry_id))
        if not entry:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Production entry not found.")
        return entry

    async def _to_enriched_response(self, entry: ProductionEntry) -> ProductionResponse:
        all_wids = set()
        if entry.worker_id:
            all_wids.add(entry.worker_id)
        if entry.workers:
            for w in entry.workers:
                all_wids.add(w.worker_id)

        workers, dept, article, op = await asyncio.gather(
            worker_repository.get_workers_by_ids(list(all_wids)),
            department_repository.get_department_by_id(entry.department_id),
            article_repository.get_article_by_id(entry.article_id),
            operation_repository.get_operation_by_id(entry.operation_id),
        )
        worker_map = {str(w.id): w.name for w in workers}

        return self._to_response(
            entry,
            worker_map=worker_map,
            worker_name=worker_map.get(str(entry.worker_id)) if entry.worker_id else None,
            department_name=dept.name if dept else None,
            article_number=article.article_number if article else None,
            operation_name=op.name if op else None,
        )

    def _to_response(
        self,
        entry: ProductionEntry,
        worker_map: dict[str, str] | None = None,
        worker_name: str | None = None,
        department_name: str | None = None,
        article_number: str | None = None,
        operation_name: str | None = None,
    ) -> ProductionResponse:
        worker_map = worker_map or {}
        worker_responses: list[ProductionWorkerResponse] = []

        if entry.workers:
            for w in entry.workers:
                w_str_id = str(w.worker_id)
                worker_responses.append(
                    ProductionWorkerResponse(
                        workerId=w_str_id,
                        workerName=worker_map.get(w_str_id),
                        quantity=w.quantity,
                        effectiveRate=w.effective_rate,
                        earnedAmount=w.earned_amount,
                    )
                )
        elif entry.worker_id:
            w_str_id = str(entry.worker_id)
            worker_responses.append(
                ProductionWorkerResponse(
                    workerId=w_str_id,
                    workerName=worker_name or worker_map.get(w_str_id),
                    quantity=entry.quantity or Decimal(0),
                    effectiveRate=entry.applied_rate or Decimal(0),
                    earnedAmount=entry.total_amount or Decimal(0),
                )
            )

        return ProductionResponse(
            id=str(entry.id),
            worker_id=str(entry.worker_id) if entry.worker_id else (worker_responses[0].worker_id if worker_responses else None),
            worker_name=worker_name or (worker_responses[0].worker_name if worker_responses else None),
            department_id=str(entry.department_id),
            department_name=department_name,
            article_id=str(entry.article_id),
            article_number=article_number,
            operation_id=str(entry.operation_id),
            operation_name=operation_name,
            production_date=entry.production_date,
            quantity=entry.quantity if entry.quantity is not None else sum(w.quantity for w in worker_responses),
            rate_id=str(entry.rate_id),
            applied_rate=entry.applied_rate,
            total_amount=entry.total_amount,
            workers=worker_responses,
            is_group_task=bool(entry.is_group_task),
            total_group_quantity=entry.total_group_quantity,
            status=entry.status,
            entered_by=str(entry.entered_by),
            notes=entry.notes,
            created_at=entry.created_at,
            updated_at=entry.updated_at,
        )


operator_production_service = OperatorProductionService()