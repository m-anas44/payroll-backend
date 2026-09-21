import re
from beanie import PydanticObjectId
from beanie.odm.queries.find import FindMany
from beanie.operators import In, Or, RegEx

from app.models.department import Department
from app.schemas.index import Status


class DepartmentRepository:
    def _build_filter_query(
        self,
        status: Status | None = None,
        search: str | None = None,
    ) -> FindMany[Department]:
        conditions = []

        if status:
            conditions.append(Department.status == status)

        if search and search.strip():
            search_regex = re.escape(search.strip())
            conditions.append(
                Or(
                    RegEx(Department.name, search_regex, "i"),
                    RegEx(Department.code, search_regex, "i"),
                    RegEx(Department.department_public_id, search_regex, "i"),
                )
            )

        if conditions:
            return Department.find(*conditions)
        return Department.find_all()

    async def create_department(self, department: Department) -> Department:
        return await department.insert()

    async def get_all_departments(self) -> list[Department]:
        """Resolves: Object of type 'DepartmentRepository' has no attribute 'get_all_departments'"""
        return await Department.find_all().to_list()

    async def get_department_by_public_id(self, public_id: str) -> Department | None:
        return await Department.find_one(Department.department_public_id == public_id)

    async def get_department_by_identifier(self, identifier: str) -> Department | None:
        dept = await Department.find_one(Department.department_public_id == identifier)
        if not dept and PydanticObjectId.is_valid(identifier):
            dept = await Department.get(PydanticObjectId(identifier))
        return dept

    async def get_departments_by_public_ids(self, public_ids: list[str]) -> list[Department]:
        if not public_ids:
            return []
        return await Department.find(In(Department.department_public_id, public_ids)).to_list()

    async def get_departments_by_identifiers(self, identifiers: list[str]) -> list[Department]:
        if not identifiers:
            return []
        valid_oids = [
            PydanticObjectId(i) for i in identifiers if PydanticObjectId.is_valid(i)
        ]
        return await Department.find(
            Or(
                In(Department.department_public_id, identifiers),
                In(Department.id, valid_oids),
            )
        ).to_list()

    async def get_department_by_id(self, dept_id: PydanticObjectId) -> Department | None:
        return await Department.get(dept_id)

    async def get_departments_by_ids(self, ids: list[PydanticObjectId]) -> list[Department]:
        if not ids:
            return []
        return await Department.find(In(Department.id, ids)).to_list()

    async def get_department_by_name(self, name: str) -> Department | None:
        return await Department.find_one(Department.name == name)

    async def get_department_by_code(self, code: str) -> Department | None:
        return await Department.find_one(Department.code == code)

    async def get_departments(
        self,
        status: Status | None = None,
        search: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Department]:
        query = self._build_filter_query(status=status, search=search)
        return await query.skip(skip).limit(limit).sort("-createdAt").to_list()

    async def count_departments(
        self,
        status: Status | None = None,
        search: str | None = None,
    ) -> int:
        query = self._build_filter_query(status=status, search=search)
        return await query.count()

    async def update_department(self, department: Department) -> Department:
        return await department.save()

    async def delete_department(self, department: Department) -> None:
        await department.delete()


department_repository = DepartmentRepository()