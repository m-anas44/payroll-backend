from typing import Optional, List
from beanie import PydanticObjectId
from beanie.operators import RegEx, Or, In
from beanie.odm.queries.find import FindMany

from app.models.operation import Operation


class OperationRepository:

    async def create_operation(self, operation: Operation) -> Operation:
        return await operation.insert()

    async def get_operation_by_id(self, operation_id: PydanticObjectId) -> Optional[Operation]:
        return await Operation.get(operation_id)

    async def get_operations_by_ids(self, ids: List[PydanticObjectId]) -> List[Operation]:
        if not ids:
            return []
        return await Operation.find(In(Operation.id, ids)).to_list()

    async def get_operation_by_name(self, name: str) -> Optional[Operation]:
        return await Operation.find_one(Operation.name == name)

    async def get_operation_by_code(self, code: str) -> Optional[Operation]:
        return await Operation.find_one(Operation.code == code)

    async def get_operations(
        self,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> List[Operation]:
        query = self._build_search_query(search=search)
        return await query.skip(skip).limit(limit).sort("-createdAt").to_list()

    async def count_operations(
        self,
        search: Optional[str] = None,
    ) -> int:
        query = self._build_search_query(search=search)
        return await query.count()

    async def update_operation(self, operation: Operation) -> Operation:
        return await operation.save()

    async def delete_operation(self, operation: Operation) -> None:
        await operation.delete()

    def _build_search_query(
        self,
        search: Optional[str] = None,
    ) -> FindMany[Operation]:
        if search and search.strip():
            s = search.strip()
            return Operation.find(
                Or(
                    RegEx(Operation.name, s, "i"),
                    RegEx(Operation.code, s, "i"),
                )
            )
        return Operation.find_all()


operation_repository = OperationRepository()