import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, List, Dict
from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.models.user import User
from app.models.production_entry import ProductionEntry, ProductionWorkerEntry
from app.repository.v1.production_repository import production_repository
from app.repository.v1.worker_repository import worker_repository
from app.repository.v1.department_repository import department_repository
from app.repository.v1.article_repository import article_repository
from app.repository.v1.operation_repository import operation_repository
from app.repository.v1.rate_repository import rate_repository
from app.schemas.v1.production import (
    ProductionCreateRequest,
    ProductionItemCreate,
    ProductionBatchCreateRequest,
    ProductionUpdateRequest,
    ProductionStatusUpdateRequest,
    ProductionResponse,
    ProductionWorkerResponse,
    ProductionListResponse,
    ProductionBatchResponse,
)
from app.schemas.index import UserRole, ProductionStatus, WorkerStatus


class ProductionService:

    async def create_entry(
        self,
        payload: ProductionCreateRequest,
        current_user: User,
    ) -> ProductionResponse:
        entry = await self._build_production_model(
            payload=payload,
            production_date=payload.production_date,
            current_user=current_user,
        )
        saved = await production_repository.create_entry(entry)
        from app.services.v1.payroll_service import payroll_service
        await payroll_service.auto_reconcile_for_production(payload.production_date)
        return await self._to_enriched_response(saved)


    async def create_batch_entries(
        self,
        payload: ProductionBatchCreateRequest,
        current_user: User,
    ) -> ProductionBatchResponse:
        """Batch entry endpoint for submitting daily production logs for single or multiple workers at once."""
        created_entries: List[ProductionEntry] = []
        errors: List[dict] = []

        for idx, item in enumerate(payload.items):
            try:
                entry = await self._build_production_model(
                    payload=item,
                    production_date=payload.production_date,
                    current_user=current_user,
                )
                created_entries.append(entry)
            except HTTPException as e:
                first_w_id = str(item.worker_id) if item.worker_id else (str(item.workers[0].worker_id) if item.workers else "")
                errors.append({"index": idx, "workerId": first_w_id, "error": e.detail})

        saved_entries: List[ProductionEntry] = []
        if created_entries:
            saved_entries = await production_repository.create_entries_batch(created_entries)
            from app.services.v1.payroll_service import payroll_service
            await payroll_service.auto_reconcile_for_production(payload.production_date)


        all_worker_ids = set()
        for e in saved_entries:
            if e.worker_id:
                all_worker_ids.add(str(e.worker_id))
            if e.workers:
                for w in e.workers:
                    all_worker_ids.add(str(w.worker_id))

        workers = await worker_repository.get_workers_by_ids([self._parse_required_object_id(wid, "workerId") for wid in all_worker_ids if PydanticObjectId.is_valid(wid)])
        worker_map = {str(w.id): w.name for w in workers}

        return ProductionBatchResponse(
            totalSubmitted=len(payload.items),
            totalSuccessful=len(saved_entries),
            totalFailed=len(errors),
            createdEntries=[self._to_response(e, worker_map=worker_map) for e in saved_entries],
            errors=errors,
        )

    async def get_entries(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        worker_id: Optional[str] = None,
        department_id: Optional[str] = None,
        article_id: Optional[str] = None,
        operation_id: Optional[str] = None,
        status_filter: Optional[ProductionStatus] = None,
        entered_by: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
    ) -> ProductionListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        w_id = self._parse_object_id(worker_id, "workerId")
        d_id = self._parse_object_id(department_id, "departmentId")
        a_id = self._parse_object_id(article_id, "articleId")
        o_id = self._parse_object_id(operation_id, "operationId")
        u_id = self._parse_object_id(entered_by, "enteredBy")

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

        # Fetch rate if recalculation needed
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

        # Update workers if explicit worker payload passed
        if payload.workers is not None and len(payload.workers) > 0:
            num_workers = len(payload.workers)
            for w_in in payload.workers:
                worker = await worker_repository.get_worker_by_id(w_in.worker_id)
                if not worker:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Worker '{w_in.worker_id}' not found.")
                if worker.status != WorkerStatus.ACTIVE:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Worker '{worker.name}' is inactive.")

            new_worker_entries: List[ProductionWorkerEntry] = []
            if entry.is_group_task:
                group_qty = payload.total_group_quantity or entry.total_group_quantity or entry.quantity
                split_mode = payload.split_mode or "equal"
                if split_mode == "equal":
                    per_worker_qty = round(group_qty / num_workers, 4)
                    for w_in in payload.workers:
                        w_rate = w_in.effective_rate or effective_rate.amount
                        w_earned = round(per_worker_qty * w_rate, 4)
                        new_worker_entries.append(
                            ProductionWorkerEntry(
                                worker_id=w_in.worker_id,
                                quantity=per_worker_qty,
                                effective_rate=w_rate,
                                earned_amount=w_earned,
                            )
                        )
                else:
                    custom_sum = sum((w.quantity or 0.0) for w in payload.workers)
                    if abs(custom_sum - group_qty) > 0.001:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Custom worker quantities sum ({custom_sum}) does not equal total group quantity ({group_qty}).",
                        )
                    for w_in in payload.workers:
                        w_qty = w_in.quantity or 0.0
                        w_rate = w_in.effective_rate or effective_rate.amount
                        w_earned = round(w_qty * w_rate, 4)
                        new_worker_entries.append(
                            ProductionWorkerEntry(
                                worker_id=w_in.worker_id,
                                quantity=w_qty,
                                effective_rate=w_rate,
                                earned_amount=w_earned,
                            )
                        )
                entry.total_group_quantity = group_qty
                entry.quantity = group_qty
            else:
                for w_in in payload.workers:
                    w_qty = w_in.quantity or 0.0
                    w_rate = w_in.effective_rate or effective_rate.amount
                    w_earned = round(w_qty * w_rate, 4)
                    new_worker_entries.append(
                        ProductionWorkerEntry(
                            worker_id=w_in.worker_id,
                            quantity=w_qty,
                            effective_rate=w_rate,
                            earned_amount=w_earned,
                        )
                    )
                entry.quantity = sum(w.quantity for w in new_worker_entries)

            entry.workers = new_worker_entries
            entry.total_amount = sum(w.earned_amount for w in new_worker_entries)
            if len(new_worker_entries) == 1:
                entry.worker_id = new_worker_entries[0].worker_id
            else:
                entry.worker_id = None

        elif recalculate_amount:
            # Re-proportion existing workers if only overall quantity or rate changed
            if entry.workers:
                orig_sum_qty = sum(w.quantity for w in entry.workers) or 1.0
                ratio = entry.quantity / orig_sum_qty
                updated_workers = []
                for w in entry.workers:
                    new_w_qty = round(w.quantity * ratio, 4)
                    new_earned = round(new_w_qty * effective_rate.amount, 4)
                    updated_workers.append(
                        ProductionWorkerEntry(
                            worker_id=w.worker_id,
                            quantity=new_w_qty,
                            effective_rate=effective_rate.amount,
                            earned_amount=new_earned,
                        )
                    )
                entry.workers = updated_workers
                entry.total_amount = sum(w.earned_amount for w in updated_workers)
            else:
                entry.total_amount = round(entry.quantity * effective_rate.amount, 4)

        if payload.notes is not None:
            entry.notes = payload.notes
        if payload.status is not None:
            entry.status = payload.status

        entry.updated_at = datetime.now(timezone.utc)
        updated = await production_repository.update_entry(entry)
        from app.services.v1.payroll_service import payroll_service
        await payroll_service.auto_reconcile_for_production(updated.production_date)
        return await self._to_enriched_response(updated)


    async def update_bulk_status(self, payload: ProductionStatusUpdateRequest) -> dict:
        modified_count = await production_repository.update_bulk_status(
            entry_ids=payload.entry_ids,
            new_status=payload.status,
        )
        return {"message": f"Successfully updated status to '{payload.status.value}' for {modified_count} entries."}

    async def delete_entry(self, entry_id: str) -> dict:
        entry = await self._get_entry_model(entry_id)
        prod_date = entry.production_date
        await production_repository.delete_entry(entry)
        from app.services.v1.payroll_service import payroll_service
        await payroll_service.auto_reconcile_for_production(prod_date)
        return {"message": "Production entry deleted successfully."}


    async def _build_production_model(
        self,
        payload: ProductionItemCreate,
        production_date: datetime,
        current_user: User,
    ) -> ProductionEntry:
        department_id = payload.department_id
        article_id = payload.article_id
        operation_id = payload.operation_id

        # 1. Operator Department Authorization Check
        if current_user.role == UserRole.OPERATOR:
            if department_id not in current_user.department_ids:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Operator is not authorized to submit production for this department.",
                )

        # 2. Department, Article, Operation Validation
        dept = await department_repository.get_department_by_id(department_id)
        if not dept:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Department ID '{department_id}' not found.")

        article = await article_repository.get_article_by_id(article_id)
        if not article:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Article ID '{article_id}' not found.")

        operation = await operation_repository.get_operation_by_id(operation_id)
        if not operation:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Operation ID '{operation_id}' not found.")

        # 3. Effective Rate Resolution
        effective_rate = await rate_repository.get_effective_rate_on_date(
            operation_id=operation_id,
            target_date=production_date,
        )
        if not effective_rate:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No active rate found for this operation on {production_date.strftime('%Y-%m-%d')}.",
            )

        applied_rate = effective_rate.amount

        # 4. Multi-Worker vs Single Worker Construction
        worker_entries: List[ProductionWorkerEntry] = []
        is_group = bool(payload.is_group_task)
        total_group_qty = payload.total_group_quantity

        if payload.workers and len(payload.workers) > 0:
            num_workers = len(payload.workers)

            # Validate all workers existence & status
            for w_in in payload.workers:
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

                existing_log = await production_repository.find_existing_entry(
                    worker_id=w_in.worker_id,
                    article_id=article_id,
                    operation_id=operation_id,
                    production_date=production_date,
                )
                if existing_log:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"A production log already exists for worker '{worker.name}' on {production_date.strftime('%Y-%m-%d')} for this article and operation.",
                    )

            if is_group:
                if not total_group_qty or total_group_qty <= 0:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Group task requires a positive totalGroupQuantity.",
                    )

                split_mode = payload.split_mode or "equal"
                if split_mode == "equal":
                    per_worker_qty = round(total_group_qty / num_workers, 4)
                    for w_in in payload.workers:
                        w_rate = w_in.effective_rate or applied_rate
                        w_earned = round(per_worker_qty * w_rate, 4)
                        worker_entries.append(
                            ProductionWorkerEntry(
                                worker_id=w_in.worker_id,
                                quantity=per_worker_qty,
                                effective_rate=w_rate,
                                earned_amount=w_earned,
                            )
                        )
                else:  # Custom allocation mode
                    custom_sum = sum((w.quantity or 0.0) for w in payload.workers)
                    if abs(custom_sum - total_group_qty) > 0.001:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Custom worker quantities sum ({custom_sum}) does not equal total group quantity ({total_group_qty}).",
                        )
                    for w_in in payload.workers:
                        w_qty = w_in.quantity or 0.0
                        if w_qty <= 0:
                            raise HTTPException(
                                status_code=status.HTTP_400_BAD_REQUEST,
                                detail="Every assigned worker in custom allocation must have a positive quantity.",
                            )
                        w_rate = w_in.effective_rate or applied_rate
                        w_earned = round(w_qty * w_rate, 4)
                        worker_entries.append(
                            ProductionWorkerEntry(
                                worker_id=w_in.worker_id,
                                quantity=w_qty,
                                effective_rate=w_rate,
                                earned_amount=w_earned,
                            )
                        )
            else:
                # Individual multi-worker entries
                for w_in in payload.workers:
                    w_qty = w_in.quantity or 0.0
                    if w_qty <= 0:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Worker quantity must be greater than 0.",
                        )
                    w_rate = w_in.effective_rate or applied_rate
                    w_earned = round(w_qty * w_rate, 4)
                    worker_entries.append(
                        ProductionWorkerEntry(
                            worker_id=w_in.worker_id,
                            quantity=w_qty,
                            effective_rate=w_rate,
                            earned_amount=w_earned,
                        )
                    )

            total_qty = total_group_qty if is_group else sum(w.quantity for w in worker_entries)
            total_amount = sum(w.earned_amount for w in worker_entries)
            first_worker_id = payload.workers[0].worker_id if len(payload.workers) == 1 else None

            return ProductionEntry(
                worker_id=first_worker_id,
                department_id=department_id,
                article_id=article_id,
                operation_id=operation_id,
                production_date=production_date,
                quantity=total_qty,
                rate_id=effective_rate.id,
                applied_rate=applied_rate,
                total_amount=total_amount,
                workers=worker_entries,
                is_group_task=is_group,
                total_group_quantity=total_group_qty,
                status=ProductionStatus.SUBMITTED,
                entered_by=current_user.id,
                notes=payload.notes,
            )

        else:
            # Single Worker Entry (Legacy Compatibility)
            w_id = payload.worker_id
            w_qty = payload.quantity or 0.0
            if w_qty <= 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Quantity must be greater than 0.",
                )

            worker = await worker_repository.get_worker_by_id(w_id)
            if not worker:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Worker with ID '{w_id}' does not exist.",
                )
            if worker.status != WorkerStatus.ACTIVE:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Worker '{worker.name}' is not currently active.",
                )

            existing_log = await production_repository.find_existing_entry(
                worker_id=w_id,
                article_id=article_id,
                operation_id=operation_id,
                production_date=production_date,
            )
            if existing_log:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"A production log already exists for worker '{worker.name}' on {production_date.strftime('%Y-%m-%d')} for this article and operation.",
                )

            total_amount = round(w_qty * applied_rate, 4)
            single_worker_entry = ProductionWorkerEntry(
                worker_id=w_id,
                quantity=w_qty,
                effective_rate=applied_rate,
                earned_amount=total_amount,
            )

            return ProductionEntry(
                worker_id=w_id,
                department_id=department_id,
                article_id=article_id,
                operation_id=operation_id,
                production_date=production_date,
                quantity=w_qty,
                rate_id=effective_rate.id,
                applied_rate=applied_rate,
                total_amount=total_amount,
                workers=[single_worker_entry],
                is_group_task=False,
                entered_by=current_user.id,
                notes=payload.notes,
            )

    async def _get_entry_model(self, entry_id: str) -> ProductionEntry:
        obj_id = self._parse_required_object_id(entry_id, "entryId")
        entry = await production_repository.get_entry_by_id(obj_id)
        if not entry:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Production entry not found.")
        return entry

    def _parse_object_id(self, val: Optional[str], field_name: str) -> Optional[PydanticObjectId]:
        if not val:
            return None
        return self._parse_required_object_id(val, field_name)

    def _parse_required_object_id(self, val: str, field_name: str) -> PydanticObjectId:
        if not PydanticObjectId.is_valid(val):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid {field_name} format.")
        return PydanticObjectId(val)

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
        single_worker_name = worker_map.get(str(entry.worker_id)) if entry.worker_id else None

        return self._to_response(
            entry,
            worker_map=worker_map,
            worker_name=single_worker_name,
            department_name=dept.name if dept else None,
            article_number=article.article_number if article else None,
            operation_name=op.name if op else None,
        )

    def _to_response(
        self,
        entry: ProductionEntry,
        worker_map: Optional[Dict[str, str]] = None,
        worker_name: Optional[str] = None,
        department_name: Optional[str] = None,
        article_number: Optional[str] = None,
        operation_name: Optional[str] = None,
    ) -> ProductionResponse:
        worker_map = worker_map or {}
        worker_responses: List[ProductionWorkerResponse] = []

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
                    quantity=entry.quantity or 0.0,
                    effectiveRate=entry.applied_rate or 0.0,
                    earnedAmount=entry.total_amount or 0.0,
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