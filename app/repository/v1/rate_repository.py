from datetime import UTC, datetime

from app.models.rate import Rate
from app.schemas.index import RateStatus
from beanie import PydanticObjectId
from beanie.operators import In, Or
from loguru import logger


class RateRepository:

    async def create_rate(self, rate: Rate) -> Rate:
        return await rate.insert()

    async def get_rate_by_id(self, rate_id: PydanticObjectId) -> Rate | None:
        return await Rate.get(rate_id)

    async def get_active_rate_for_operation(
        self,
        operation_id: PydanticObjectId,
    ) -> Rate | None:
        """Finds current open-ended active rate for the given operation tuple."""
        return await Rate.find_one(
            Rate.operation_id == operation_id,
            Rate.status == RateStatus.ACTIVE,
            Or(
                Rate.effective_to == None,
                Rate.effective_to >= datetime.now(UTC),
            ),
            sort=[("effectiveFrom", -1)],
        )

    async def get_effective_rate_on_date(
        self,
        operation_id: PydanticObjectId,
        target_date: datetime,
    ) -> Rate | None:
        """Lookup active or historical superseded rate for a specific target date."""
        logger.debug(f"Lookup effective rate for operation {operation_id} on {target_date}")
        return await Rate.find_one(
            Rate.operation_id == PydanticObjectId(operation_id),
            Rate.effective_from <= target_date,
            Or(
                Rate.effective_to == None,
                Rate.effective_to >= target_date,
            ),
            In(Rate.status, [RateStatus.ACTIVE, RateStatus.SUPERSEDED]),
            sort=[("effectiveFrom", -1)],
        )

    async def get_rate_history(
        self,
        operation_id: PydanticObjectId | None = None,
        status: RateStatus | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Rate]:
        """Returns rate revisions history (including SUPERSEDED rates) ordered by effectiveFrom DESC."""
        conditions = []
        if operation_id:
            conditions.append(Rate.operation_id == operation_id)
        if status:
            conditions.append(Rate.status == status)

        query = Rate.find(*conditions) if conditions else Rate.find_all()
        return await query.skip(skip).limit(limit).sort("-effectiveFrom").to_list()

    async def count_rate_history(
        self,
        operation_id: PydanticObjectId | None = None,
        status: RateStatus | None = None,
    ) -> int:
        conditions = []
        if operation_id:
            conditions.append(Rate.operation_id == operation_id)
        if status:
            conditions.append(Rate.status == status)

        query = Rate.find(*conditions) if conditions else Rate.find_all()
        return await query.count()

    async def get_rates(
        self,
        operation_id: PydanticObjectId | None = None,
        status: RateStatus | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Rate]:
        conditions = []
        if operation_id:
            conditions.append(Rate.operation_id == operation_id)
        if status:
            conditions.append(Rate.status == status)

        query = Rate.find(*conditions) if conditions else Rate.find_all()
        return await query.skip(skip).limit(limit).sort("-effectiveFrom").to_list()

    async def count_rates(
        self,
        operation_id: PydanticObjectId | None = None,
        status: RateStatus | None = None,
    ) -> int:
        conditions = []
        if operation_id:
            conditions.append(Rate.operation_id == operation_id)
        if status:
            conditions.append(Rate.status == status)

        query = Rate.find(*conditions) if conditions else Rate.find_all()
        return await query.count()

    async def update_rate(self, rate: Rate) -> Rate:
        return await rate.save()

    async def delete_rate(self, rate: Rate) -> None:
        await rate.delete()


rate_repository = RateRepository()