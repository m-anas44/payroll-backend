from typing import Optional, List
from beanie import PydanticObjectId
from app.models.payroll import Payroll
from app.models.payroll_item import PayrollItem
from app.schemas.index import PayrollStatus


class PayrollRepository:

    async def get_payroll_by_year_month(self, year: int, month: int) -> Optional[Payroll]:
        return await Payroll.find_one(
            Payroll.payroll_year == year,
            Payroll.payroll_month == month,
        )

    async def get_payroll_by_id(self, payroll_id: PydanticObjectId) -> Optional[Payroll]:
        return await Payroll.get(payroll_id)

    async def get_payrolls(
        self,
        year: Optional[int] = None,
        month: Optional[int] = None,
        status: Optional[PayrollStatus] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> List[Payroll]:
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
        year: Optional[int] = None,
        month: Optional[int] = None,
        status: Optional[PayrollStatus] = None,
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

    async def get_payroll_items(self, payroll_id: PydanticObjectId) -> List[PayrollItem]:
        return await PayrollItem.find(PayrollItem.payroll_id == payroll_id).to_list()

    async def get_payroll_item_by_worker(
        self, payroll_id: PydanticObjectId, worker_id: PydanticObjectId
    ) -> Optional[PayrollItem]:
        return await PayrollItem.find_one(
            PayrollItem.payroll_id == payroll_id,
            PayrollItem.worker_id == worker_id,
        )

    async def save_payroll_item(self, item: PayrollItem) -> PayrollItem:
        return await item.save()

    async def get_payroll_item_by_id(self, item_id: PydanticObjectId) -> Optional[PayrollItem]:
        return await PayrollItem.get(item_id)

    async def delete_payroll_items_by_payroll(self, payroll_id: PydanticObjectId) -> None:
        await PayrollItem.find(PayrollItem.payroll_id == payroll_id).delete()



payroll_repository = PayrollRepository()
