from datetime import datetime
from typing import Optional, List
from beanie import PydanticObjectId
from beanie.odm.queries.find import FindMany

from app.models.production_entry import ProductionEntry
from app.schemas.index import ProductionStatus


class ProductionRepository:

    async def create_entry(self, entry: ProductionEntry) -> ProductionEntry:
        return await entry.insert()

    async def create_entries_batch(self, entries: List[ProductionEntry]) -> List[ProductionEntry]:
        return await ProductionEntry.insert_many(entries)

    async def get_entry_by_id(self, entry_id: PydanticObjectId) -> Optional[ProductionEntry]:
        return await ProductionEntry.get(entry_id)

    async def get_entries(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        worker_id: Optional[PydanticObjectId] = None,
        department_id: Optional[PydanticObjectId] = None,
        article_id: Optional[PydanticObjectId] = None,
        operation_id: Optional[PydanticObjectId] = None,
        status: Optional[ProductionStatus] = None,
        entered_by: Optional[PydanticObjectId] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> List[ProductionEntry]:
        query = self._build_query(
            start_date=start_date,
            end_date=end_date,
            worker_id=worker_id,
            department_id=department_id,
            article_id=article_id,
            operation_id=operation_id,
            status=status,
            entered_by=entered_by,
        )
        return await query.skip(skip).limit(limit).sort("-productionDate", "-createdAt").to_list()

    async def count_entries(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        worker_id: Optional[PydanticObjectId] = None,
        department_id: Optional[PydanticObjectId] = None,
        article_id: Optional[PydanticObjectId] = None,
        operation_id: Optional[PydanticObjectId] = None,
        status: Optional[ProductionStatus] = None,
        entered_by: Optional[PydanticObjectId] = None,
    ) -> int:
        query = self._build_query(
            start_date=start_date,
            end_date=end_date,
            worker_id=worker_id,
            department_id=department_id,
            article_id=article_id,
            operation_id=operation_id,
            status=status,
            entered_by=entered_by,
        )
        return await query.count()

    async def update_entry(self, entry: ProductionEntry) -> ProductionEntry:
        return await entry.save()

    async def update_bulk_status(
        self,
        entry_ids: List[PydanticObjectId],
        new_status: ProductionStatus,
    ) -> int:
        result = await ProductionEntry.find(
            {"_id": {"$in": entry_ids}}
        ).update({"$set": {"status": new_status.value}})
        return result.modified_count

    async def delete_entry(self, entry: ProductionEntry) -> None:
        await entry.delete()

    def _build_query(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        worker_id: Optional[PydanticObjectId] = None,
        department_id: Optional[PydanticObjectId] = None,
        article_id: Optional[PydanticObjectId] = None,
        operation_id: Optional[PydanticObjectId] = None,
        status: Optional[ProductionStatus] = None,
        entered_by: Optional[PydanticObjectId] = None,
    ) -> FindMany[ProductionEntry]:
        conditions = []

        if start_date and end_date:
            conditions.append(ProductionEntry.production_date >= start_date)
            conditions.append(ProductionEntry.production_date <= end_date)
        elif start_date:
            conditions.append(ProductionEntry.production_date == start_date)

        if worker_id:
            conditions.append(ProductionEntry.worker_id == worker_id)
        if department_id:
            conditions.append(ProductionEntry.department_id == department_id)
        if article_id:
            conditions.append(ProductionEntry.article_id == article_id)
        if operation_id:
            conditions.append(ProductionEntry.operation_id == operation_id)
        if status:
            conditions.append(ProductionEntry.status == status)
        if entered_by:
            conditions.append(ProductionEntry.entered_by == entered_by)

        return ProductionEntry.find(*conditions) if conditions else ProductionEntry.find_all()


production_repository = ProductionRepository()