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
from app.repository.v1.rate_repository import rate_repository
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
        and dynamic notifications for both partial and complete failures.
        """
        prod_date = payload.production_date

        # 1. Collect all unique IDs across the entire batch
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

        # 2. Bulk prefetch all entities in parallel (5 queries total)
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

        # 3. Seed duplicate tracker with existing DB entries
        seen_worker_logs: set[tuple[PydanticObjectId, PydanticObjectId, PydanticObjectId]] = set()
        for entry in existing_entries:
            if entry.worker_id:
                seen_worker_logs.add((entry.worker_id, entry.article_id, entry.operation_id))
            if entry.workers:
                for w in entry.workers:
                    seen_worker_logs.add((w.worker_id, entry.article_id, entry.operation_id))

        created_entries: list[ProductionEntry] = []
        errors: list[dict[str, Any]] = []

        # 4. Process each item in the batch
        for idx, item in enumerate(payload.items):
            try:
                if (current_user.role == UserRole.OPERATOR) and (
                    item.department_id not in (current_user.department_ids or [])
                ):
                    raise ValueError("Operator is not authorized to submit production for this department.")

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

                # -------------------------------------------------------------
                # CASE A: GROUP TASK (All-or-Nothing validation)
                # -------------------------------------------------------------
                if is_group:
                    if not total_group_qty or total_group_qty <= Decimal(0):
                        raise ValueError("Group task requires a positive total group quantity.")

                    # If ANY worker in the group has a duplicate, the entire group task fails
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

                # -------------------------------------------------------------
                # CASE B: INDIVIDUAL TASK (Per-Worker Isolated Validation)
                # -------------------------------------------------------------
                else:
                    for w_in in worker_inputs:
                        worker_obj = worker_map.get(w_in.worker_id)
                        if not worker_obj:
                            errors.append({
                                "index": idx,
                                "workerId": str(w_in.worker_id),
                                "error": f"Worker '{w_in.worker_id}' does not exist.",
                            })
                            continue

                        if worker_obj.status != WorkerStatus.ACTIVE:
                            errors.append({
                                "index": idx,
                                "workerId": str(w_in.worker_id),
                                "error": f"Worker '{worker_obj.name}' is inactive.",
                            })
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
                            errors.append({
                                "index": idx,
                                "workerId": str(w_in.worker_id),
                                "error": f"Worker '{worker_obj.name}' quantity must be greater than 0.",
                            })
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

        # 5. Handle complete failure: Raise 400 so the frontend catch block triggers
        if not created_entries and errors:
            unique_error_messages = list(dict.fromkeys(e["error"] for e in errors))
            summary_error = " | ".join(unique_error_messages)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=summary_error,
            )

        # 6. Save all valid entries
        saved_entries: list[ProductionEntry] = []
        if created_entries:
            saved_entries = await production_repository.create_entries_batch(created_entries)
            from app.services.v1.admin.payroll_service import payroll_service
            await payroll_service.auto_reconcile_for_production(prod_date)

        # 7. Build user message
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

    async def _build_production_model(
        self,
        payload: ProductionItemCreate,
        production_date: datetime,
        current_user: User,
    ) -> ProductionEntry:
        # 1. Authorization check for Operator
        if current_user.role == UserRole.OPERATOR:
            user_dept_ids = {str(d) for d in (current_user.department_ids or [])}
            if str(payload.department_id) not in user_dept_ids:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Operator is not authorized to submit production for this department.",
                )

        # 2. Fetch & validate department
        dept = await department_repository.get_department_by_id(payload.department_id)
        if not dept:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Department with ID '{payload.department_id}' does not exist.",
            )

        # 3. Fetch & validate article
        article = await article_repository.get_article_by_id(payload.article_id)
        if not article:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Article with ID '{payload.article_id}' does not exist.",
            )

        # 4. Fetch & validate operation
        operation = await operation_repository.get_operation_by_id(payload.operation_id)
        if not operation:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Operation with ID '{payload.operation_id}' does not exist.",
            )

        # 5. Fetch & validate rate
        rate = await rate_repository.get_effective_rate_on_date(payload.operation_id, production_date)
        if not rate:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No active rate found for operation '{operation.name}' on {production_date.strftime('%Y-%m-%d')}.",
            )
        applied_rate = Decimal(str(rate.amount))

        worker_inputs = payload.workers or []
        if not worker_inputs and payload.worker_id:
            worker_inputs = [ProductionWorkerInput(workerId=payload.worker_id, quantity=payload.quantity)]

        if not worker_inputs:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one worker must be specified.",
            )

        is_group = bool(payload.is_group_task)
        total_group_qty = Decimal(str(payload.total_group_quantity)) if payload.total_group_quantity is not None else None

        # Validate workers and duplicate checks
        for w_in in worker_inputs:
            worker = await worker_repository.get_worker_by_id(w_in.worker_id)
            if not worker:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Worker with ID '{w_in.worker_id}' does not exist.",
                )
            if worker.status != WorkerStatus.ACTIVE:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Worker '{worker.name}' is not currently active.",
                )
            existing = await production_repository.find_existing_entry(
                worker_id=w_in.worker_id,
                article_id=payload.article_id,
                operation_id=payload.operation_id,
                production_date=production_date,
            )
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Production entry already exists for worker '{worker.name}' on {production_date.strftime('%Y-%m-%d')}.",
                )

        if is_group:
            if not total_group_qty or total_group_qty <= Decimal(0):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Group task requires a positive total group quantity.",
                )

            group_worker_entries: list[ProductionWorkerEntry] = []
            if (payload.split_mode or "equal") == "equal":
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
                custom_sum = sum(Decimal(str(w.quantity or 0)) for w in worker_inputs)
                if abs(custom_sum - total_group_qty) > Decimal("0.001"):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Worker quantities sum ({custom_sum}) does not equal total group quantity ({total_group_qty}).",
                    )
                for w_in in worker_inputs:
                    w_qty = Decimal(str(w_in.quantity or 0))
                    w_rate = Decimal(str(w_in.effective_rate or applied_rate))
                    group_worker_entries.append(
                        ProductionWorkerEntry(
                            workerId=w_in.worker_id,
                            quantity=w_qty,
                            effectiveRate=w_rate,
                            earnedAmount=round_curr(w_qty * w_rate),
                        )
                    )

            return ProductionEntry(
                workerId=worker_inputs[0].worker_id if len(worker_inputs) == 1 else None,
                departmentId=payload.department_id,
                articleId=payload.article_id,
                operationId=payload.operation_id,
                productionDate=production_date,
                quantity=total_group_qty,
                rateId=rate.id,
                appliedRate=applied_rate,
                totalAmount=sum(w.earned_amount for w in group_worker_entries),
                workers=group_worker_entries,
                isGroupTask=True,
                totalGroupQuantity=total_group_qty,
                status=ProductionStatus.SUBMITTED,
                enteredBy=current_user.id,
                notes=payload.notes,
            )
        else:
            w_in = worker_inputs[0]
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
                    workerId=w_in.worker_id,
                    quantity=w_qty,
                    effectiveRate=w_rate,
                    earnedAmount=earned_amount,
                )
            ]
            return ProductionEntry(
                workerId=w_in.worker_id,
                departmentId=payload.department_id,
                articleId=payload.article_id,
                operationId=payload.operation_id,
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
        entry = await self._build_production_model(item, payload.production_date, current_user)
        saved = await production_repository.create_entry(entry)
        from app.services.v1.admin.payroll_service import payroll_service
        await payroll_service.auto_reconcile_for_production(payload.production_date)
        return await self._to_enriched_response(saved)

    async def get_entries(
        self,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        worker_id: str | None = None,
        department_id: str | None = None,
        article_id: str | None = None,
        operation_id: str | None = None,
        status_filter: ProductionStatus | None = None,
        entered_by: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> ProductionListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        w_id = PydanticObjectId(worker_id) if worker_id and PydanticObjectId.is_valid(worker_id) else None
        d_id = PydanticObjectId(department_id) if department_id and PydanticObjectId.is_valid(department_id) else None
        a_id = PydanticObjectId(article_id) if article_id and PydanticObjectId.is_valid(article_id) else None
        o_id = PydanticObjectId(operation_id) if operation_id and PydanticObjectId.is_valid(operation_id) else None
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

    async def get_entry_by_id(self, entry_id: str) -> ProductionResponse:
        entry = await self._get_entry_model(entry_id)
        return await self._to_enriched_response(entry)

    async def update_entry(
        self,
        entry_id: str,
        payload: ProductionUpdateRequest,
    ) -> ProductionResponse:
        entry = await self._get_entry_model(entry_id)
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
        if payload.status is not None:
            entry.status = payload.status

        entry.updated_at = datetime.now(timezone.utc)
        updated = await production_repository.update_entry(entry)
        from app.services.v1.admin.payroll_service import payroll_service
        await payroll_service.auto_reconcile_for_production(updated.production_date)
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


production_service = ProductionService()