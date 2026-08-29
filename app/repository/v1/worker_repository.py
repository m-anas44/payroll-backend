from typing import Optional, List
from beanie import PydanticObjectId
from beanie.odm.queries.find import FindMany
from beanie.operators import RegEx, Or, In

from app.models.worker import Worker
from app.schemas.index import WorkerStatus, PoliceVerificationStatus


class WorkerRepository:

    async def create_worker(self, worker: Worker) -> Worker:
        return await worker.insert()

    async def get_worker_by_id(self, worker_id: PydanticObjectId) -> Optional[Worker]:
        return await Worker.get(worker_id)

    async def get_workers_by_ids(self, ids: List[PydanticObjectId]) -> List[Worker]:
        if not ids:
            return []
        return await Worker.find(In(Worker.id, ids)).to_list()

    async def get_worker_by_cnic(self, cnic: str) -> Optional[Worker]:
        return await Worker.find_one(Worker.cnic == cnic)

    async def get_workers(
        self,
        status: Optional[WorkerStatus] = None,
        department_id: Optional[PydanticObjectId] = None,
        police_verification: Optional[PoliceVerificationStatus] = None,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> List[Worker]:
        query = self._build_filter_query(
            status=status,
            department_id=department_id,
            police_verification=police_verification,
            search=search,
        )
        return await query.skip(skip).limit(limit).sort("-createdAt").to_list()

    async def count_workers(
        self,
        status: Optional[WorkerStatus] = None,
        department_id: Optional[PydanticObjectId] = None,
        police_verification: Optional[PoliceVerificationStatus] = None,
        search: Optional[str] = None,
    ) -> int:
        query = self._build_filter_query(
            status=status,
            department_id=department_id,
            police_verification=police_verification,
            search=search,
        )
        return await query.count()

    async def update_worker(self, worker: Worker) -> Worker:
        return await worker.save()

    async def delete_worker(self, worker: Worker) -> None:
        await worker.delete()

    def _build_filter_query(
        self,
        status: Optional[WorkerStatus] = None,
        department_id: Optional[PydanticObjectId] = None,
        police_verification: Optional[PoliceVerificationStatus] = None,
        search: Optional[str] = None,
    ) -> FindMany[Worker]:
        conditions = []

        if status:
            conditions.append(Worker.status == status)

        if department_id:
            conditions.append(Worker.department_id == department_id)

        if police_verification:
            conditions.append(Worker.police_verification == police_verification)

        if search and search.strip():
            s = search.strip()
            conditions.append(
                Or(
                    RegEx(Worker.name, s, "i"),
                    RegEx(Worker.cnic, s, "i"),
                    RegEx(Worker.contact_number, s, "i"),
                    RegEx(Worker.skill, s, "i"),
                )
            )

        if conditions:
            return Worker.find(*conditions)
        return Worker.find_all()


worker_repository = WorkerRepository()