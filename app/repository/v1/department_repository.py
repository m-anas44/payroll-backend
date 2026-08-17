from typing import Optional, List
from beanie import PydanticObjectId
from beanie.odm.queries.find import FindMany
from beanie.operators import RegEx, Or, In

from app.models.department import Department
from app.schemas.index import Status


class DepartmentRepository:
    def _build_filter_query(
            self,
            status: Optional[Status] = None,
            search: Optional[str] = None,
        ) -> FindMany[Department]:
            conditions = []
    
            if status:
                conditions.append(Department.status == status)
    
            if search and search.strip():
                search_regex = search.strip()
                conditions.append(
                    Or(
                        RegEx(Department.name, search_regex, "i"),
                        RegEx(Department.code, search_regex, "i"),
                    )
                )
    
            if conditions:
                return Department.find(*conditions)
            return Department.find_all()

    async def create_department(self, department: Department) -> Department:
        return await department.insert()

    async def get_department_by_id(self, dept_id: PydanticObjectId) -> Optional[Department]:
        return await Department.get(dept_id)

    async def get_departments_by_ids(self, ids: List[PydanticObjectId]) -> List[Department]:
        if not ids:
            return []
        return await Department.find(In(Department.id, ids)).to_list()

    async def get_department_by_name(self, name: str) -> Optional[Department]:
        return await Department.find_one(Department.name == name)

    async def get_department_by_code(self, code: str) -> Optional[Department]:
        return await Department.find_one(Department.code == code)

    async def get_departments(
        self,
        status: Optional[Status] = None,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> List[Department]:
        query = self._build_filter_query(status=status, search=search)
        return await query.skip(skip).limit(limit).sort("-createdAt").to_list()

    async def count_departments(
        self,
        status: Optional[Status] = None,
        search: Optional[str] = None,
    ) -> int:
        query = self._build_filter_query(status=status, search=search)
        return await query.count()

    async def update_department(self, department: Department) -> Department:
        return await department.save()

    async def delete_department(self, department: Department) -> None:
        await department.delete()


department_repository = DepartmentRepository()