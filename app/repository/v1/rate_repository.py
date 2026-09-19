from datetime import UTC, datetime

from beanie import PydanticObjectId
from beanie.operators import Eq, In, Or
from loguru import logger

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

    async def get_active_rate_for_article_operation(
        self,
        article_id: PydanticObjectId,
        operation_id: PydanticObjectId,
    ) -> Rate | None:
        """Finds currently active rate for an article's specific operation."""
        return await Rate.find_one(
            Rate.article_id == article_id,
            Rate.operation_id == operation_id,
            Rate.status == RateStatus.ACTIVE,
            Or(
                Eq(Rate.effective_to, None),
                Rate.effective_to >= datetime.now(UTC),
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
        logger.debug(f"Lookup rate for article {article_id}, op {operation_id} on {target_date}")
        return await Rate.find_one(
            Rate.article_id == article_id,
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
        article_id: PydanticObjectId | None = None,
        operation_id: PydanticObjectId | None = None,
        status: RateStatus | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Rate]:
        conditions = []
        if article_id:
            conditions.append(Rate.article_id == article_id)
        if operation_id:
            conditions.append(Rate.operation_id == operation_id)
        if status:
            conditions.append(Rate.status == status)

        query = Rate.find(*conditions) if conditions else Rate.find_all()
        return await query.skip(skip).limit(limit).sort("-effectiveFrom").to_list()

    async def count_rates(
        self,
        article_id: PydanticObjectId | None = None,
        operation_id: PydanticObjectId | None = None,
        status: RateStatus | None = None,
    ) -> int:
        conditions = []
        if article_id:
            conditions.append(Rate.article_id == article_id)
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