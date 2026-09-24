import re

from beanie import PydanticObjectId
from beanie.odm.queries.find import FindMany
from beanie.operators import In, Or, RegEx

from app.models.operation import Operation


class OperationRepository:
    async def create_operation(self, operation: Operation) -> Operation:
        return await operation.insert()

    async def get_operation_by_id(self, operation_id: PydanticObjectId) -> Operation | None:
        return await Operation.get(operation_id)

    async def get_operations_by_ids(self, ids: list[PydanticObjectId]) -> list[Operation]:
        if not ids:
            return []
        return await Operation.find(In(Operation.id, ids)).to_list()

    async def get_operations_by_article(
        self, article_id: PydanticObjectId
    ) -> list[Operation]:
        """Fetch all operations belonging to a specific article."""
        return await Operation.find(Operation.article_id == article_id).to_list()

    async def get_operations_by_articles(
        self, article_ids: list[PydanticObjectId]
    ) -> list[Operation]:
        """Fetch all operations belonging to multiple articles."""
        if not article_ids:
            return []
        return await Operation.find(In(Operation.article_id, article_ids)).to_list()

    async def get_operation_by_public_id(self, public_id: str) -> Operation | None:
        return await Operation.find_one(Operation.operation_public_id == public_id)

    async def get_operation_by_identifier(self, identifier: str) -> Operation | None:
        """Finds operation by operation_public_id or BSON ObjectId."""
        operation = await Operation.find_one(
            Operation.operation_public_id == identifier
        )
        if not operation and PydanticObjectId.is_valid(identifier):
            operation = await Operation.get(PydanticObjectId(identifier))
        return operation

    async def get_operations_by_identifiers(self, identifiers: list[str]) -> list[Operation]:
        if not identifiers:
            return []
        valid_oids = [PydanticObjectId(i) for i in identifiers if PydanticObjectId.is_valid(i)]
        return await Operation.find(
            Or(
                In(Operation.operation_public_id, identifiers),
                In(Operation.id, valid_oids),
            )
        ).to_list()

    async def get_operation_by_name_and_article(
        self, name: str, article_id: PydanticObjectId
    ) -> Operation | None:
        # Case-insensitive match within the same article
        return await Operation.find_one(
            Operation.article_id == article_id,
            RegEx(Operation.name, f"^{re.escape(name)}$", "i"),
        )

    async def get_operation_by_code_and_article(
        self, code: str, article_id: PydanticObjectId
    ) -> Operation | None:
        return await Operation.find_one(
            Operation.code == code,
            Operation.article_id == article_id,
        )

    async def get_operations(
        self,
        article_id: PydanticObjectId | None = None,
        department_id: PydanticObjectId | None = None,
        search: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Operation]:
        query = self._build_search_query(
            article_id=article_id,
            department_id=department_id,
            search=search,
        )
        return await query.skip(skip).limit(limit).sort("-created_at").to_list()

    async def count_operations(
        self,
        article_id: PydanticObjectId | None = None,
        department_id: PydanticObjectId | None = None,
        search: str | None = None,
    ) -> int:
        query = self._build_search_query(
            article_id=article_id,
            department_id=department_id,
            search=search,
        )
        return await query.count()

    async def update_operation(self, operation: Operation) -> Operation:
        return await operation.save()

    async def delete_operation(self, operation: Operation) -> None:
        await operation.delete()

    def _build_search_query(
        self,
        article_id: PydanticObjectId | None = None,
        department_id: PydanticObjectId | None = None,
        search: str | None = None,
    ) -> FindMany[Operation]:
        conditions = []
        if article_id:
            conditions.append(Operation.article_id == article_id)

        if department_id:
            conditions.append(Operation.department_id == department_id)

        if search and search.strip():
            s = re.escape(search.strip())
            conditions.append(
                Or(
                    RegEx(Operation.name, s, "i"),
                    RegEx(Operation.code, s, "i"),
                    RegEx(Operation.operation_public_id, s, "i"),
                )
            )

        return Operation.find(*conditions) if conditions else Operation.find_all()


operation_repository = OperationRepository()