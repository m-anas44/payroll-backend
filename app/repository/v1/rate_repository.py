from datetime import UTC, datetime

from beanie import PydanticObjectId
from beanie.operators import Eq, In, Or
from loguru import logger

from app.models.rate import Rate
from app.schemas.index import RateStatus


class RateRepository:

    async def create_rate(self, rate: Rate) -> Rate:
        return await rate.insert()

    async def get_rate_by_id(self, rate_id: PydanticObjectId) -> Rate | None:
        return await Rate.get(rate_id)

    async def get_active_rate_for_operation(
        self,
        operation_id: PydanticObjectId,
    ) -> Rate | None:
        """Finds current open-ended active rate for the given operation."""
        return await Rate.find_one(
            Rate.operation_id == operation_id,
            Rate.status == RateStatus.ACTIVE,
            Or(
                Eq(Rate.effective_to, None),
                Rate.effective_to >= datetime.now(UTC),
            ),
            sort=[("effectiveFrom", -1)],
        )

    async def get_active_rates_for_operations(
        self, operation_ids: list[PydanticObjectId]
    ) -> list[Rate]:
        """Bulk fetches active rates for multiple operations matching validity dates."""
        if not operation_ids:
            return []
        return await Rate.find(
            In(Rate.operation_id, operation_ids),
            Rate.status == RateStatus.ACTIVE,
            Or(
                Eq(Rate.effective_to, None),
                Rate.effective_to >= datetime.now(UTC),
            ),
        ).sort("-effectiveFrom").to_list()

    async def get_all_rates_for_operations(
        self, operation_ids: list[PydanticObjectId]
    ) -> list[Rate]:
        """Fetches full historical rate audits for the given operations."""
        if not operation_ids:
            return []
        return await Rate.find(
            In(Rate.operation_id, operation_ids)
        ).sort("-effectiveFrom").to_list()

    async def get_effective_rate_on_date(
        self,
        operation_id: PydanticObjectId,
        target_date: datetime,
    ) -> Rate | None:
        """Lookup active or historical rate in effect on a specific transaction date."""
        logger.debug(f"Lookup effective rate for operation {operation_id} on {target_date}")
        return await Rate.find_one(
            Rate.operation_id == operation_id,
            Rate.effective_from <= target_date,
            Or(
                Eq(Rate.effective_to, None),
                Rate.effective_to >= target_date,
            ),
            In(Rate.status, [RateStatus.ACTIVE, RateStatus.SUPERSEDED]),
            sort=[("effectiveFrom", -1)],
        )

    async def get_rates(
        self,
        operation_id: PydanticObjectId | None = None,
        status: RateStatus | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Rate]:
        """Paginated search for rates and revisions."""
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

    # Aliases for backwards-compatibility with existing calls
    get_rate_history = get_rates
    count_rate_history = count_rates

    async def update_rate(self, rate: Rate) -> Rate:
        return await rate.save()

    async def delete_rate(self, rate: Rate) -> None:
        await rate.delete()


rate_repository = RateRepository()