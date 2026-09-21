from datetime import datetime
from decimal import Decimal

from app.models.production_entry import ProductionEntry
from app.schemas.index import ProductionStatus
from beanie import PydanticObjectId
from beanie.odm.queries.find import FindMany
from beanie.operators import Eq, In, Or, Set


class ProductionRepository:

    async def create_entry(self, entry: ProductionEntry) -> ProductionEntry:
        return await entry.insert()

    async def create_entries_batch(self, entries: list[ProductionEntry]) -> list[ProductionEntry]:
        if not entries:
            return []
        await ProductionEntry.insert_many(entries)
        return entries

    async def find_existing_entry(
        self,
        worker_id: PydanticObjectId,
        article_id: PydanticObjectId,
        operation_id: PydanticObjectId,
        production_date: datetime,
    ) -> ProductionEntry | None:
        """Check for existing production log for a worker + article + operation on a given date."""
        start_of_day = datetime(
            production_date.year, production_date.month, production_date.day, 0, 0, 0, tzinfo=production_date.tzinfo
        )
        end_of_day = datetime(
            production_date.year, production_date.month, production_date.day, 23, 59, 59, 999999, tzinfo=production_date.tzinfo
        )
        return await ProductionEntry.find_one(
            Or(
                ProductionEntry.worker_id == worker_id,
                Eq("workers.workerId", worker_id),
            ),
            ProductionEntry.article_id == article_id,
            ProductionEntry.operation_id == operation_id,
            ProductionEntry.production_date >= start_of_day,
            ProductionEntry.production_date <= end_of_day,
        )

    async def get_existing_entries_for_workers_on_date(
        self,
        worker_ids: list[PydanticObjectId],
        production_date: datetime,
    ) -> list[ProductionEntry]:
        """Bulk lookup of existing production records for multiple workers on a date."""
        if not worker_ids:
            return []
        start_of_day = datetime(
            production_date.year, production_date.month, production_date.day, 0, 0, 0, tzinfo=production_date.tzinfo
        )
        end_of_day = datetime(
            production_date.year, production_date.month, production_date.day, 23, 59, 59, 999999, tzinfo=production_date.tzinfo
        )
        return await ProductionEntry.find(
            Or(
                In(ProductionEntry.worker_id, worker_ids),
                In("workers.workerId", worker_ids),
            ),
            ProductionEntry.production_date >= start_of_day,
            ProductionEntry.production_date <= end_of_day,
        ).to_list()

    async def get_entry_by_id(self, entry_id: PydanticObjectId) -> ProductionEntry | None:
        return await ProductionEntry.get(entry_id)

    async def get_entry_by_identifier(self, identifier: str) -> ProductionEntry | None:
        """Finds production entry by production_public_id or BSON ObjectId."""
        entry = await ProductionEntry.find_one(ProductionEntry.production_public_id == identifier)
        if not entry and PydanticObjectId.is_valid(identifier):
            entry = await ProductionEntry.get(PydanticObjectId(identifier))
        return entry

    async def get_monthly_operation_production_total(
        self,
        article_id: PydanticObjectId,
        operation_id: PydanticObjectId,
        year: int,
        month: int,
    ) -> Decimal:
        """Sums all recorded quantities for an (article, operation) pair in a given month."""
        import calendar
        from datetime import timezone
        from decimal import Decimal
        _, last_day = calendar.monthrange(year, month)
        start_dt = datetime(year, month, 1, 0, 0, 0, tzinfo=timezone.utc)
        end_dt = datetime(year, month, last_day, 23, 59, 59, 999999, tzinfo=timezone.utc)

        entries = await ProductionEntry.find(
            ProductionEntry.article_id == article_id,
            ProductionEntry.operation_id == operation_id,
            ProductionEntry.production_date >= start_dt,
            ProductionEntry.production_date <= end_dt,
            ProductionEntry.status != ProductionStatus.REJECTED,
        ).to_list()

        total = Decimal("0.0")
        for entry in entries:
            if entry.is_group_task and entry.total_group_quantity:
                total += Decimal(str(entry.total_group_quantity))
            elif entry.quantity:
                total += Decimal(str(entry.quantity))
            elif entry.workers:
                total += sum(Decimal(str(w.quantity)) for w in entry.workers if w.quantity)
        return total

    async def get_entries(
        self,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        worker_id: PydanticObjectId | None = None,
        department_id: PydanticObjectId | None = None,
        article_id: PydanticObjectId | None = None,
        operation_id: PydanticObjectId | None = None,
        status: ProductionStatus | None = None,
        entered_by: PydanticObjectId | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[ProductionEntry]:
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
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        worker_id: PydanticObjectId | None = None,
        department_id: PydanticObjectId | None = None,
        article_id: PydanticObjectId | None = None,
        operation_id: PydanticObjectId | None = None,
        status: ProductionStatus | None = None,
        entered_by: PydanticObjectId | None = None,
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
        entry_ids: list[str] | list[PydanticObjectId],
        new_status: ProductionStatus,
    ) -> int:
        identifiers = [str(i) for i in entry_ids]
        valid_oids = [PydanticObjectId(i) for i in identifiers if PydanticObjectId.is_valid(i)]
        result = await ProductionEntry.find(
            Or(
                In(ProductionEntry.production_public_id, identifiers),
                In(ProductionEntry.id, valid_oids),
            )
        ).update(
            Set({ProductionEntry.status: new_status.value})
        )
        return result.modified_count

    async def delete_entry(self, entry: ProductionEntry) -> None:
        await entry.delete()

    def _build_query(
        self,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        worker_id: PydanticObjectId | None = None,
        department_id: PydanticObjectId | None = None,
        article_id: PydanticObjectId | None = None,
        operation_id: PydanticObjectId | None = None,
        status: ProductionStatus | None = None,
        entered_by: PydanticObjectId | None = None,
    ) -> FindMany[ProductionEntry]:
        conditions = []

        if start_date and end_date:
            conditions.append(ProductionEntry.production_date >= start_date)
            conditions.append(ProductionEntry.production_date <= end_date)
        elif start_date:
            conditions.append(ProductionEntry.production_date == start_date)

        if worker_id:
            conditions.append(
                Or(
                    ProductionEntry.worker_id == worker_id,
                    Eq("workers.workerId", worker_id),
                )
            )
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