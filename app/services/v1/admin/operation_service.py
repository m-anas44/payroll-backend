from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.core.utils import generate_code, get_current_time
from app.models.operation import Operation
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
        # 1. Validate Department
        department = await department_repository.get_department_by_id(
            payload.department_id
        )
        if not department:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Department with ID '{payload.department_id}' not found.",
            )

        # 2. Validate Article (Resolve by public ID or ObjectId)
        article = await article_repository.get_article_by_identifier(
            payload.article_public_id
        )
        if not article:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article '{payload.article_public_id}' not found.",
            )

        # 3. Check duplicate name strictly within this article
        existing_name = await operation_repository.get_operation_by_name_and_article(
            name=payload.name.strip(),
            article_id=article.id,
        )
        if existing_name:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Operation '{payload.name}' already exists for this article.",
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
                detail=f"Operation with code '{op_code}' already exists for this article.",
            )

        # 5. Create Operation with denormalized article data for query efficiency
        operation = Operation(
            name=payload.name.strip(),
            code=op_code,
            department_id=payload.department_id,
            article_id=article.id,
            article_public_id=article.article_public_id,
            article_number=article.article_number,
            required_workers=payload.required_workers,
            status=payload.status or Status.ACTIVE,
        )

        saved = await operation_repository.create_operation(operation)
        return self._to_response(saved, department_name=department.name)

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

        # Resolve Article filter
        article_oid: PydanticObjectId | None = None
        if article_identifier:
            article = await article_repository.get_article_by_identifier(
                article_identifier
            )
            if not article:
                return OperationListResponse(total=0, page=page, limit=limit, items=[])
            article_oid = article.id

        # Resolve Department filter
        dept_oid: PydanticObjectId | None = None
        if department_identifier and PydanticObjectId.is_valid(department_identifier):
            dept_oid = PydanticObjectId(department_identifier)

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

        # Batch load departments to eliminate N+1 queries
        dept_ids = list({item.department_id for item in items if item.department_id})
        departments = await department_repository.get_departments_by_ids(dept_ids)
        dept_map = {d.id: d.name for d in departments}

        return OperationListResponse(
            total=total,
            page=page,
            limit=limit,
            items=[
                self._to_response(
                    item, department_name=dept_map.get(item.department_id)
                )
                for item in items
            ],
        )

    async def get_operation_by_id(self, operation_identifier: str) -> OperationResponse:
        operation = await self._get_operation_model(operation_identifier)
        dept = await department_repository.get_department_by_id(operation.department_id)
        return self._to_response(operation, department_name=dept.name if dept else None)

    async def update_operation(
        self,
        operation_identifier: str,
        payload: OperationUpdateRequest,
    ) -> OperationResponse:
        operation = await self._get_operation_model(operation_identifier)

        # Department update
        if payload.department_id and payload.department_id != operation.department_id:
            dept = await department_repository.get_department_by_id(
                payload.department_id
            )
            if not dept:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Department with ID '{payload.department_id}' not found.",
                )
            operation.department_id = payload.department_id

        # Name update (check uniqueness against current operation's article)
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

        # Code update
        if payload.code is not None:
            code_val = payload.code.strip()
            if code_val and code_val != operation.code:
                existing_code = (
                    await operation_repository.get_operation_by_code_and_article(
                        code=code_val,
                        article_id=operation.article_id,
                    )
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

        dept = await department_repository.get_department_by_id(updated.department_id)
        return self._to_response(updated, department_name=dept.name if dept else None)

    async def delete_operation(self, operation_identifier: str) -> dict[str, str]:
        operation = await self._get_operation_model(operation_identifier)

        # In production payroll: verify no piece rates or production tickets exist before deleting
        # Example check:
        # has_rates = await piece_rate_repository.exists_for_operation(operation.id)
        # if has_rates:
        #     raise HTTPException(
        #         status_code=status.HTTP_400_BAD_REQUEST,
        #         detail="Cannot delete operation that has active piece rates or payroll history. Deactivate it instead."
        #     )

        await operation_repository.delete_operation(operation)
        return {"message": f"Operation '{operation.name}' deleted successfully."}

    async def _get_operation_model(self, identifier: str) -> Operation:
        operation = await operation_repository.get_operation_by_identifier(identifier)
        if not operation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Operation '{identifier}' not found.",
            )
        return operation

    def _to_response(
        self,
        operation: Operation,
        department_name: str | None = None,
    ) -> OperationResponse:
        return OperationResponse(
            operation_public_id=operation.operation_public_id,
            name=operation.name,
            code=operation.code,
            department_id=str(operation.department_id),
            department_name=department_name or "",
            article_public_id=getattr(operation, "article_public_id", ""),
            article_number=getattr(operation, "article_number", ""),
            required_workers=operation.required_workers,
            status=operation.status,
            created_at=operation.created_at,
            updated_at=operation.updated_at,
        )


operation_service = OperationService()
