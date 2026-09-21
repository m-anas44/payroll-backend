from typing import Any

from app.models.payroll import Payroll
from app.models.payroll_item import PayrollItem
from app.schemas.index import PayrollStatus
from beanie import PydanticObjectId


class PayrollRepository:

    async def get_payroll_by_year_month(self, year: int, month: int) -> Payroll | None:
        return await Payroll.find_one(
            Payroll.payroll_year == year,
            Payroll.payroll_month == month,
        )

    async def get_payroll_by_id(self, payroll_id: PydanticObjectId) -> Payroll | None:
        return await Payroll.get(payroll_id)

    async def get_payroll_by_identifier(self, identifier: str) -> Payroll | None:
        """Finds payroll by payroll_public_id or BSON ObjectId."""
        payroll = await Payroll.find_one(Payroll.payroll_public_id == identifier)
        if not payroll and PydanticObjectId.is_valid(identifier):
            payroll = await Payroll.get(PydanticObjectId(identifier))
        return payroll

    async def get_payrolls(
        self,
        year: int | None = None,
        month: int | None = None,
        status: PayrollStatus | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Payroll]:
        conditions = []
        if year:
            conditions.append(Payroll.payroll_year == year)
        if month:
            conditions.append(Payroll.payroll_month == month)
        if status:
            conditions.append(Payroll.status == status)

        query = Payroll.find(*conditions) if conditions else Payroll.find_all()
        return await query.skip(skip).limit(limit).sort("-payrollYear", "-payrollMonth").to_list()

    async def count_payrolls(
        self,
        year: int | None = None,
        month: int | None = None,
        status: PayrollStatus | None = None,
    ) -> int:
        conditions = []
        if year:
            conditions.append(Payroll.payroll_year == year)
        if month:
            conditions.append(Payroll.payroll_month == month)
        if status:
            conditions.append(Payroll.status == status)

        query = Payroll.find(*conditions) if conditions else Payroll.find_all()
        return await query.count()

    async def create_payroll(self, payroll: Payroll) -> Payroll:
        return await payroll.insert()

    async def update_payroll(self, payroll: Payroll) -> Payroll:
        return await payroll.save()

    async def get_payroll_items(self, payroll_id: PydanticObjectId) -> list[PayrollItem]:
        return await PayrollItem.find(PayrollItem.payroll_id == payroll_id).to_list()

    async def get_payroll_item_by_worker(
        self, payroll_id: PydanticObjectId, worker_id: PydanticObjectId
    ) -> PayrollItem | None:
        return await PayrollItem.find_one(
            PayrollItem.payroll_id == payroll_id,
            PayrollItem.worker_id == worker_id,
        )

    async def save_payroll_item(self, item: PayrollItem) -> PayrollItem:
        if item.id is None:
            return await item.insert()
        return await item.save()

    async def get_payroll_item_by_id(self, item_id: PydanticObjectId) -> PayrollItem | None:
        return await PayrollItem.get(item_id)

    async def get_payroll_item_by_identifier(self, identifier: str) -> PayrollItem | None:
        """Finds payroll item by payroll_item_public_id or BSON ObjectId."""
        item = await PayrollItem.find_one(PayrollItem.payroll_item_public_id == identifier)
        if not item and PydanticObjectId.is_valid(identifier):
            item = await PayrollItem.get(PydanticObjectId(identifier))
        return item

    async def delete_payroll_items_by_payroll(self, payroll_id: PydanticObjectId) -> None:
        await PayrollItem.find(PayrollItem.payroll_id == payroll_id).delete()

    async def increment_payroll_totals(
        self,
        payroll_id: PydanticObjectId,
        gross_delta: Any,
        deduction_delta: Any,
        net_delta: Any,
    ) -> None:
        payroll = await self.get_payroll_by_id(payroll_id)
        if payroll:
            payroll.total_gross_amount = round(payroll.total_gross_amount + gross_delta, 2)
            payroll.total_deduction = round(payroll.total_deduction + deduction_delta, 2)
            payroll.total_net_amount = round(payroll.total_net_amount + net_delta, 2)
            await self.update_payroll(payroll)


payroll_repository = PayrollRepository()
