import asyncio
from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.core.utils import generate_code, get_current_time
from app.models.operation import Operation
from app.repository.v1.rate_repository import rate_repository
from app.repository.v1.article_repository import article_repository
from app.repository.v1.department_repository import department_repository
from app.repository.v1.operation_repository import operation_repository
from app.schemas.index import Status
from app.schemas.v1.operation import (
    OperationCreateRequest,
    OperationListResponse,
    OperationResponse,
    OperationUpdateRequest,
)


class OperationService:
    async def create_operation(
        self, payload: OperationCreateRequest
    ) -> OperationResponse:
        # 1. Validate Department via public identifier
        department = await department_repository.get_department_by_identifier(
            payload.department_public_id
        )
        if not department or not department.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Department not found.",
            )

        # 2. Resolve Article using public ID (or ObjectId)
        article = await article_repository.get_article_by_identifier(
            payload.article_public_id
        )
        if not article or not article.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article not found.",
            )

        # 3. Check duplicate name strictly within this article
        existing_name = await operation_repository.get_operation_by_name_and_article(
            name=payload.name.strip(),
            article_id=article.id,
        )
        if existing_name:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Operation '{payload.name}' already exists for article '{article.article_number}'.",
            )

        # 4. Handle operation code (Unique per article)
        op_code = (
            payload.code.strip()
            if payload.code and payload.code.strip()
            else generate_code(prefix="OP")
        )
        existing_code = await operation_repository.get_operation_by_code_and_article(
            code=op_code,
            article_id=article.id,
        )
        if existing_code:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Operation with code '{op_code}' already exists for article '{article.article_number}'.",
            )

        # 5. Save operation with department and article MongoDB ObjectIds
        operation = Operation(
            name=payload.name.strip(),
            code=op_code,
            department_id=department.id,
            article_id=article.id,
            required_workers=payload.required_workers,
            status=payload.status or Status.ACTIVE,
        )

        saved = await operation_repository.create_operation(operation)
        return self._to_response(
            saved,
            department_public_id=department.department_public_id,
            department_name=department.name,
            article_public_id=article.article_public_id,
            article_number=article.article_number,
        )

    async def get_operations(
        self,
        article_identifier: str | None = None,
        department_identifier: str | None = None,
        search: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> OperationListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        # 1. Resolve Article filter
        article_oid: PydanticObjectId | None = None
        article_public_id = ""
        article_number = ""

        if article_identifier:
            article = await article_repository.get_article_by_identifier(article_identifier)
            if not article or not article.id:
                return OperationListResponse(total=0, page=page, limit=limit, items=[])
            article_oid = article.id
            article_public_id = article.article_public_id
            article_number = article.article_number

        # 2. Resolve Department filter if provided
        dept_oid: PydanticObjectId | None = None
        if department_identifier:
            dept_filter = await department_repository.get_department_by_identifier(
                department_identifier
            )
            if dept_filter and dept_filter.id:
                dept_oid = dept_filter.id
            elif PydanticObjectId.is_valid(department_identifier):
                dept_oid = PydanticObjectId(department_identifier)

        # 3. Query operations directly by article_id and department_id
        items = await operation_repository.get_operations(
            article_id=article_oid,
            department_id=dept_oid,
            search=search,
            skip=skip,
            limit=limit,
        )
        total = await operation_repository.count_operations(
            article_id=article_oid,
            department_id=dept_oid,
            search=search,
        )

        if not items:
            return OperationListResponse(total=total, page=page, limit=limit, items=[])

        # 4. Resolve Departments map (Id -> Department object for public_id and name)
        dept_ids = list({item.department_id for item in items if item.department_id})
        departments = await department_repository.get_departments_by_ids(dept_ids)
        dept_map = {d.id: d for d in departments}

        response_items = []
        for item in items:
            dept = dept_map.get(item.department_id)
            response_items.append(
                self._to_response(
                    item,
                    department_public_id=dept.department_public_id if dept else "",
                    department_name=dept.name if dept else "",
                    article_public_id=article_public_id,
                    article_number=article_number,
                )
            )

        return OperationListResponse(
            total=total,
            page=page,
            limit=limit,
            items=response_items,
        )

    async def get_operation_by_id(self, operation_identifier: str) -> OperationResponse:
        operation = await self._get_operation_model(operation_identifier)
        dept_task = department_repository.get_department_by_id(operation.department_id)
        art_task = article_repository.get_article_by_identifier(str(operation.article_id))

        dept, article = await asyncio.gather(dept_task, art_task)

        return self._to_response(
            operation,
            department_public_id=dept.department_public_id if dept else "",
            department_name=dept.name if dept else "",
            article_public_id=article.article_public_id if article else "",
            article_number=article.article_number if article else "",
        )

    async def update_operation(
        self,
        operation_identifier: str,
        payload: OperationUpdateRequest,
    ) -> OperationResponse:
        operation = await self._get_operation_model(operation_identifier)

        # Department update via department_public_id
        if payload.department_public_id:
            dept = await department_repository.get_department_by_identifier(
                payload.department_public_id
            )
            if not dept or dept.id is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Department not found.",
                )
            if dept.id != operation.department_id:
                operation.department_id = dept.id

        if payload.name and payload.name.strip() != operation.name:
            existing = await operation_repository.get_operation_by_name_and_article(
                name=payload.name.strip(),
                article_id=operation.article_id,
            )
            if existing and existing.id != operation.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Operation '{payload.name}' already exists in this article.",
                )
            operation.name = payload.name.strip()

        if payload.code is not None:
            code_val = payload.code.strip()
            if code_val and code_val != operation.code:
                existing_code = await operation_repository.get_operation_by_code_and_article(
                    code=code_val,
                    article_id=operation.article_id,
                )
                if existing_code and existing_code.id != operation.id:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"Operation with code '{code_val}' already exists in this article.",
                    )
                operation.code = code_val
            elif not code_val:
                operation.code = None

        if payload.required_workers is not None:
            operation.required_workers = payload.required_workers

        if payload.status is not None:
            operation.status = payload.status

        operation.updated_at = get_current_time()
        updated = await operation_repository.update_operation(operation)

        dept_task = department_repository.get_department_by_id(updated.department_id)
        art_task = article_repository.get_article_by_identifier(str(updated.article_id))
        dept, article = await asyncio.gather(dept_task, art_task)

        return self._to_response(
            updated,
            department_public_id=dept.department_public_id if dept else "",
            department_name=dept.name if dept else "",
            article_public_id=article.article_public_id if article else "",
            article_number=article.article_number if article else "",
        )

    async def delete_operation(self, operation_identifier: str) -> dict[str, str]:
        operation = await self._get_operation_model(operation_identifier)
        assert operation.id is not None
        await rate_repository.delete_rates_by_operation(operation.id)
        await operation_repository.delete_operation(operation)
        return {
            "message": f"Operation '{operation.name}' and all associated rate records deleted successfully."
        }

    async def _get_operation_model(self, identifier: str) -> Operation:
        operation = await operation_repository.get_operation_by_identifier(identifier)
        if not operation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Operation '{identifier}' not found.",
            )
        return operation

    @staticmethod
    def _to_response(
        operation: Operation,
        department_public_id: str | None = None,
        department_name: str | None = None,
        article_public_id: str = "",
        article_number: str = "",
    ) -> OperationResponse:
        return OperationResponse(
            operation_public_id=operation.operation_public_id,
            name=operation.name,
            code=operation.code,
            department_public_id=department_public_id or "",
            department_name=department_name or "",
            article_public_id=article_public_id,
            article_number=article_number,
            required_workers=operation.required_workers,
            status=operation.status,
            created_at=operation.created_at,
            updated_at=operation.updated_at,
        )


operation_service = OperationService()