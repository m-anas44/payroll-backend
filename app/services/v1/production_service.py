from beanie.odm.utils import self_validation
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, List
from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.models.user import User
from app.models.production_entry import ProductionEntry
from app.repository.v1.production_repository import production_repository
from app.repository.v1.worker_repository import worker_repository
from app.repository.v1.department_repository import department_repository
from app.repository.v1.article_repository import article_repository
from app.repository.v1.operation_repository import operation_repository
from app.repository.v1.rate_repository import rate_repository
from app.schemas.v1.production import (
    ProductionCreateRequest,
    ProductionBatchCreateRequest,
    ProductionUpdateRequest,
    ProductionStatusUpdateRequest,
    ProductionResponse,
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
            worker_id=payload.worker_id,
            department_id=payload.department_id,
            article_id=payload.article_id,
            operation_id=payload.operation_id,
            production_date=payload.production_date,
            quantity=payload.quantity,
            notes=payload.notes,
            current_user=current_user,
        )
        saved = await production_repository.create_entry(entry)
        return self._to_response(saved)

    async def create_batch_entries(
        self,
        payload: ProductionBatchCreateRequest,
        current_user: User,
    ) -> ProductionBatchResponse:
        """Batch entry endpoint for submitting daily production logs for multiple workers at once."""
        created_entries: List[ProductionEntry] = []
        errors: List[dict] = []

        for idx, item in enumerate(payload.items):
            try:
                entry = await self._build_production_model(
                    worker_id=PydanticObjectId(item.worker_id),
                    department_id=PydanticObjectId(item.department_id),
                    article_id=PydanticObjectId(item.article_id),
                    operation_id=PydanticObjectId(item.operation_id),
                    production_date=payload.production_date,
                    quantity=item.quantity,
                    notes=item.notes,
                    current_user=current_user,
                )
                created_entries.append(entry)
            except HTTPException as e:
                errors.append({"index": idx, "workerId": str(item.worker_id), "error": e.detail})
        print("runs before creating entries")
        if created_entries:
            print("runs: ", created_entries)
            saved_entries = await production_repository.create_entries_batch(created_entries)

        return ProductionBatchResponse(
            totalSubmitted=len(payload.items),
            totalSuccessful=len(created_entries),
            totalFailed=len(errors),
            createdEntries=[self._to_response(e) for e in created_entries],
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

        return ProductionListResponse(
            total=total,
            page=page,
            limit=limit,
            items=[self._to_response(item) for item in items],
        )

    async def get_entry_by_id(self, entry_id: str) -> ProductionResponse:
        entry = await self._get_entry_model(entry_id)
        return self._to_response(entry)

    async def update_entry(
        self,
        entry_id: str,
        payload: ProductionUpdateRequest,
    ) -> ProductionResponse:
        entry = await self._get_entry_model(entry_id)

        recalculate_amount = False

        if payload.production_date is not None and payload.production_date != entry.production_date:
            entry.production_date = payload.production_date
            recalculate_amount = True

        if payload.quantity is not None and payload.quantity != entry.quantity:
            entry.quantity = payload.quantity
            recalculate_amount = True

        if recalculate_amount:
            # Re-fetch rate active on updated production date
            effective_rate = await rate_repository.get_effective_rate_on_date(
                department_id=entry.department_id,
                article_id=entry.article_id,
                operation_id=entry.operation_id,
                target_date=entry.production_date,
            )
            if not effective_rate:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No active rate found on {entry.production_date} for recalculation.",
                )
            entry.rate_id = effective_rate.id
            entry.applied_rate = effective_rate.amount
            entry.total_amount = Decimal(str(entry.quantity * effective_rate.amount))

        if payload.notes is not None:
            entry.notes = payload.notes
        if payload.status is not None:
            entry.status = payload.status

        entry.updated_at = datetime.now(timezone.utc)
        updated = await production_repository.update_entry(entry)
        return self._to_response(updated)

    async def update_bulk_status(self, payload: ProductionStatusUpdateRequest) -> dict:
        modified_count = await production_repository.update_bulk_status(
            entry_ids=payload.entry_ids,
            new_status=payload.status,
        )
        return {"message": f"Successfully updated status to '{payload.status.value}' for {modified_count} entries."}

    async def delete_entry(self, entry_id: str) -> dict:
        entry = await self._get_entry_model(entry_id)
        await production_repository.delete_entry(entry)
        return {"message": "Production entry deleted successfully."}

    async def _build_production_model(
        self,
        worker_id: PydanticObjectId,
        department_id: PydanticObjectId,
        article_id: PydanticObjectId,
        operation_id: PydanticObjectId,
        production_date: datetime,
        quantity: float,
        notes: Optional[str],
        current_user: User,
    ) -> ProductionEntry:
        # 1. Verify Operator Department Permission
        if current_user.role == UserRole.OPERATOR:
            if department_id not in current_user.department_ids:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Operator is not authorized to submit production for this department.",
                )

        # 2. Verify Worker
        worker = await worker_repository.get_worker_by_id(worker_id)
        if not worker:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Worker with ID '{worker_id}' does not exist.",
            )
        if worker.status != WorkerStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Worker '{worker.name}' is not currently active.",
            )

        # 3. Verify Department, Article, Operation
        dept = await department_repository.get_department_by_id(department_id)
        if not dept:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Department ID '{department_id}' not found.")

        article = await article_repository.get_article_by_id(article_id)
        if not article:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Article ID '{article_id}' not found.")

        operation = await operation_repository.get_operation_by_id(operation_id)
        if not operation:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Operation ID '{operation_id}' not found.")

        # 4. Resolve Active Rate on Production Date
        effective_rate = await rate_repository.get_effective_rate_on_date(
            department_id=department_id,
            article_id=article_id,
            operation_id=operation_id,
            target_date=production_date,
        )
        print(effective_rate, "rate found for current entry")
        if not effective_rate:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No active rate found for this operation on {production_date}.",
            )

        # 5. Compute Total Amount = Quantity * Applied Rate
        applied_rate = effective_rate.amount
        total_amount = float(str(quantity * applied_rate))

        return ProductionEntry(
            worker_id=worker_id,
            department_id=department_id,
            article_id=article_id,
            operation_id=operation_id,
            production_date=production_date,
            quantity=quantity,
            rate_id=effective_rate.id,
            applied_rate=applied_rate,
            total_amount=total_amount,
            status=ProductionStatus.SUBMITTED,
            entered_by=current_user.id,
            notes=notes,
        )

    async def _get_entry_model(self, entry_id: str) -> ProductionEntry:
        obj_id = self._parse_required_object_id(entry_id, "entryId")
        entry = await production_repository.get_entry_id(obj_id) if hasattr(production_repository, "get_entry_id") else await production_repository.get_entry_by_id(obj_id)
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

    def _to_response(self, entry: ProductionEntry) -> ProductionResponse:
        return ProductionResponse(
            _id=str(entry.id),
            workerId=str(entry.worker_id),
            departmentId=str(entry.department_id),
            articleId=str(entry.article_id),
            operationId=str(entry.operation_id),
            productionDate=entry.production_date,
            quantity=entry.quantity,
            rateId=str(entry.rate_id),
            appliedRate=entry.applied_rate,
            totalAmount=entry.total_amount,
            status=entry.status,
            enteredBy=str(entry.entered_by),
            notes=entry.notes,
            createdAt=entry.created_at,
            updatedAt=entry.updated_at,
        )


production_service = ProductionService()