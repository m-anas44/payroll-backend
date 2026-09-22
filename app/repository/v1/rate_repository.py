from datetime import UTC, datetime

from beanie import PydanticObjectId
from beanie.operators import Eq, GT, GTE, In, Or

from app.models.rate import Rate
from app.schemas.index import RateStatus


class RateRepository:

    async def create_rate(self, rate: Rate) -> Rate:
        return await rate.insert()

    async def get_rate_by_public_id(self, public_id: str) -> Rate | None:
        return await Rate.find_one(Rate.rate_public_id == public_id)

    async def get_rate_by_identifier(self, identifier: str) -> Rate | None:
        """Finds rate by rate_public_id or BSON ObjectId."""
        rate = await Rate.find_one(Rate.rate_public_id == identifier)
        if not rate and PydanticObjectId.is_valid(identifier):
            rate = await Rate.get(PydanticObjectId(identifier))
        return rate

    async def get_rate_by_id(self, rate_id: PydanticObjectId) -> Rate | None:
        return await Rate.get(rate_id)

    async def get_rates_by_ids(self, ids: list[PydanticObjectId]) -> list[Rate]:
        if not ids:
            return []
        return await Rate.find(In(Rate.id, ids)).to_list()

    async def get_active_rate_for_article_operation(
        self,
        article_id: PydanticObjectId,
        operation_id: PydanticObjectId,
    ) -> Rate | None:
        """Finds currently active rate for an article's specific operation."""
        now = datetime.now(UTC)
        return await Rate.find_one(
            Rate.article_id == article_id,
            Rate.operation_id == operation_id,
            Rate.status == RateStatus.ACTIVE,
            Or(
                Eq(Rate.effective_to, None),
                GTE(Rate.effective_to, now),
            ),
            sort=[("effectiveFrom", -1)],
        )

    async def get_effective_rate_on_date(
        self,
        article_id: PydanticObjectId,
        operation_id: PydanticObjectId,
        target_date: datetime,
    ) -> Rate | None:
        """Finds the rate in effect for an (article, operation) pair on a given date."""
        if target_date.time() == datetime.min.time():
            lookup_dt = target_date.replace(hour=23, minute=59, second=59, microsecond=999999)
        else:
            lookup_dt = target_date

        if lookup_dt.tzinfo is None:
            lookup_dt = lookup_dt.replace(tzinfo=UTC)

        rate = await Rate.find_one(
            Rate.article_id == article_id,
            Rate.operation_id == operation_id,
            Rate.effective_from <= lookup_dt,
            Or(
                Eq(Rate.effective_to, None),
                GTE(Rate.effective_to, lookup_dt),
            ),
            In(Rate.status, [RateStatus.ACTIVE, RateStatus.SUPERSEDED, "active", "superseded"]),
            sort=[("effectiveFrom", -1)],
        )

        # 3. Fallback: If no date-matched rate exists (e.g. rate was created today,
        # but entering yesterday's tickets), use the currently active rate
        if not rate:
            rate = await self.get_active_rate_for_article_operation(article_id, operation_id)

        return rate

    async def get_rates(
        self,
        article_id: PydanticObjectId,
        operation_id: PydanticObjectId | None = None,
        status: RateStatus | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Rate]:
        conditions = [Rate.article_id == article_id]
        if operation_id:
            conditions.append(Rate.operation_id == operation_id)
        if status:
            conditions.append(Rate.status == status)

        return (
            await Rate.find(*conditions)
            .skip(skip)
            .limit(limit)
            .sort("-effectiveFrom")
            .to_list()
        )

    async def count_rates(
        self,
        article_id: PydanticObjectId,
        operation_id: PydanticObjectId | None = None,
        status: RateStatus | None = None,
    ) -> int:
        conditions = [Rate.article_id == article_id]
        if operation_id:
            conditions.append(Rate.operation_id == operation_id)
        if status:
            conditions.append(Rate.status == status)

        return await Rate.find(*conditions).count()

    async def update_rate(self, rate: Rate) -> Rate:
        return await rate.save()

    async def delete_rate(self, rate: Rate) -> None:
        await rate.delete()

    async def delete_rates_by_operation(self, operation_id: PydanticObjectId) -> int:
        """Deletes all active and historical rate records for a given operation."""
        result = await Rate.find(Rate.operation_id == operation_id).delete()
        return result.deleted_count if result else 0


rate_repository = RateRepository()