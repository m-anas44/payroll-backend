from datetime import datetime, timezone
from typing import Optional, List
from beanie import PydanticObjectId
from beanie.operators import Or, In

from app.models.rate import Rate
from app.schemas.index import RateStatus


class RateRepository:

    async def create_rate(self, rate: Rate) -> Rate:
        return await rate.insert()

    async def get_rate_by_id(self, rate_id: PydanticObjectId) -> Optional[Rate]:
        return await Rate.get(rate_id)

    async def get_active_rate_for_operation(
        self,
        # department_id: PydanticObjectId,
        # article_id: PydanticObjectId,
        operation_id: PydanticObjectId,
    ) -> Optional[Rate]:
        """Finds current open-ended active rate for the given operation tuple."""
        # FIX: Compare with current datetime instead of date.today()
        return await Rate.find_one(
            # Rate.department_id == department_id,
            # Rate.article_id == article_id,
            Rate.operation_id == operation_id,
            Rate.status == RateStatus.ACTIVE,
            Or(
                Rate.effective_to == None,
                Rate.effective_to >= datetime.now(timezone.utc),
            ),
            sort=[("effectiveFrom", -1)],
        )

    async def get_effective_rate_on_date(
        self,
        # department_id: PydanticObjectId,
        # article_id: PydanticObjectId,
        operation_id: PydanticObjectId,
        target_date: datetime, # FIX: Accept datetime instead of date
    ) -> Optional[Rate]:
        """Lookup active or historical superseded rate for a specific target date."""
        print("payload i am getting at getting effective rate: ", operation_id, target_date)
        return await Rate.find_one(
            # Rate.department_id == PydanticObjectId(department_id),
            # Rate.article_id == PydanticObjectId(article_id),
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
        # department_id: Optional[PydanticObjectId] = None,
        # article_id: Optional[PydanticObjectId] = None,
        operation_id: Optional[PydanticObjectId] = None,
        status: Optional[RateStatus] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> List[Rate]:
        """Returns rate revisions history (including SUPERSEDED rates) ordered by effectiveFrom DESC."""
        conditions = []
        # if department_id:
        #     conditions.append(Rate.department_id == department_id)
        # if article_id:
        #     conditions.append(Rate.article_id == article_id)
        if operation_id:
            conditions.append(Rate.operation_id == operation_id)
        if status:
            conditions.append(Rate.status == status)

        query = Rate.find(*conditions) if conditions else Rate.find_all()
        return await query.skip(skip).limit(limit).sort("-effectiveFrom").to_list()

    async def count_rate_history(
        self,
        # department_id: Optional[PydanticObjectId] = None,
        # article_id: Optional[PydanticObjectId] = None,
        operation_id: Optional[PydanticObjectId] = None,
        status: Optional[RateStatus] = None,
    ) -> int:
        conditions = []
        # if department_id:
        #     conditions.append(Rate.department_id == department_id)
        # if article_id:
        #     conditions.append(Rate.article_id == article_id)
        if operation_id:
            conditions.append(Rate.operation_id == operation_id)
        if status:
            conditions.append(Rate.status == status)

        query = Rate.find(*conditions) if conditions else Rate.find_all()
        return await query.count()

    async def get_rates(
        self,
        # department_id: Optional[PydanticObjectId] = None,
        # article_id: Optional[PydanticObjectId] = None,
        operation_id: Optional[PydanticObjectId] = None,
        status: Optional[RateStatus] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> List[Rate]:
        conditions = []
        # if department_id:
        #     conditions.append(Rate.department_id == department_id)
        # if article_id:
        #     conditions.append(Rate.article_id == article_id)
        if operation_id:
            conditions.append(Rate.operation_id == operation_id)
        if status:
            conditions.append(Rate.status == status)

        query = Rate.find(*conditions) if conditions else Rate.find_all()
        return await query.skip(skip).limit(limit).sort("-effectiveFrom").to_list()

    async def count_rates(
        self,
        # department_id: Optional[PydanticObjectId] = None,
        # article_id: Optional[PydanticObjectId] = None,
        operation_id: Optional[PydanticObjectId] = None,
        status: Optional[RateStatus] = None,
    ) -> int:
        conditions = []
        # if department_id:
        #     conditions.append(Rate.department_id == department_id)
        # if article_id:
        #     conditions.append(Rate.article_id == article_id)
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