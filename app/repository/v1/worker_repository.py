from beanie import PydanticObjectId
from beanie.odm.queries.find import FindMany
from beanie.operators import In, Or, RegEx

from app.models.worker import Worker
from app.schemas.index import PoliceVerificationStatus, WorkerStatus


class WorkerRepository:

    async def create_worker(self, worker: Worker) -> Worker:
        return await worker.insert()

    async def get_worker_by_public_id(self, public_id: str) -> Worker | None:
        return await Worker.find_one(Worker.worker_public_id == public_id)

    async def get_worker_by_identifier(self, identifier: str) -> Worker | None:
        """Finds a worker by worker_public_id or MongoDB ObjectId."""
        worker = await Worker.find_one(Worker.worker_public_id == identifier)
        if not worker and PydanticObjectId.is_valid(identifier):
            worker = await Worker.get(PydanticObjectId(identifier))
        return worker

    async def get_workers_by_identifiers(
        self, identifiers: list[str]
    ) -> list[Worker]:
        """Resolves workers by either public IDs or ObjectIds."""
        if not identifiers:
            return []
        valid_oids = [
            PydanticObjectId(i) for i in identifiers if PydanticObjectId.is_valid(i)
        ]
        return await Worker.find(
            Or(
                In(Worker.worker_public_id, identifiers),
                In(Worker.id, valid_oids),
            )
        ).to_list()

    async def get_worker_by_id(self, worker_id: PydanticObjectId) -> Worker | None:
        return await Worker.get(worker_id)

    async def get_workers_by_ids(self, ids: list[PydanticObjectId]) -> list[Worker]:
        if not ids:
            return []
        return await Worker.find(In(Worker.id, ids)).to_list()

    async def get_worker_by_cnic(self, cnic: str) -> Worker | None:
        return await Worker.find_one(Worker.cnic == cnic)

    async def get_workers(
        self,
        status: WorkerStatus | None = None,
        department_id: PydanticObjectId | None = None,
        police_verification: PoliceVerificationStatus | None = None,
        search: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Worker]:
        query = self._build_filter_query(
            status=status,
            department_id=department_id,
            police_verification=police_verification,
            search=search,
        )
        return await query.skip(skip).limit(limit).sort("-createdAt").to_list()

    async def get_all_workers_filtered(
        self,
        status: WorkerStatus | None = None,
        department_id: PydanticObjectId | None = None,
        police_verification: PoliceVerificationStatus | None = None,
        search: str | None = None,
    ) -> list[Worker]:
        query = self._build_filter_query(
            status=status,
            department_id=department_id,
            police_verification=police_verification,
            search=search,
        )
        return await query.sort("-createdAt").to_list()

    async def count_workers(
        self,
        status: WorkerStatus | None = None,
        department_id: PydanticObjectId | None = None,
        police_verification: PoliceVerificationStatus | None = None,
        search: str | None = None,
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
        status: WorkerStatus | None = None,
        department_id: PydanticObjectId | None = None,
        police_verification: PoliceVerificationStatus | None = None,
        search: str | None = None,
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
                    RegEx(Worker.worker_public_id, s, "i"),
                    RegEx(Worker.contact_number, s, "i"),
                    RegEx(Worker.skill, s, "i"),
                )
            )

        if conditions:
            return Worker.find(*conditions)
        return Worker.find_all()


worker_repository = WorkerRepository()