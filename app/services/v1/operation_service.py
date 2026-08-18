import asyncio
from datetime import datetime, timezone
from typing import Optional
from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.models.operation import Operation
from app.repository.v1.operation_repository import operation_repository
from app.repository.v1.article_repository import article_repository
from app.repository.v1.department_repository import department_repository
from app.schemas.v1.operation import (
    OperationCreateRequest,
    OperationUpdateRequest,
    OperationResponse,
    OperationListResponse,
)
from app.schemas.index import Status
from app.core.utils import generate_code

class OperationService:

    async def create_operation(self, payload: OperationCreateRequest) -> OperationResponse:
        # Validate unique name
        existing_name = await operation_repository.get_operation_by_name(payload.name)
        if existing_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Operation with name '{payload.name}' already exists.",
            )

        op_code = generate_code(prefix="OP")
        existing_code = await operation_repository.get_operation_by_code(op_code)
        if existing_code:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Operation with code '{op_code}' already exists.",
            )

        # Validate article existence
        article = await article_repository.get_article_by_id(payload.article_id)
        if not article:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Article with ID '{payload.article_id}' does not exist.",
            )

        # Validate department existence
        department = await department_repository.get_department_by_id(payload.department_id)
        if not department:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Department with ID '{payload.department_id}' does not exist.",
            )

        operation = Operation(
            name=payload.name,
            code=op_code,
            article_id=payload.article_id,
            department_id=payload.department_id,
            status=payload.status or Status.ACTIVE,
        )

        saved = await operation_repository.create_operation(operation)
        return self._to_response(saved)

    async def get_operations(
        self,
        search: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
    ) -> OperationListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        items = await operation_repository.get_operations(
            search=search,
            skip=skip,
            limit=limit,
        )
        total = await operation_repository.count_operations(
            search=search,
        )
        if not items:
            return OperationListResponse(
                total=total, page=page, limit=limit, items=[]
            )

        article_ids = list({item.article_id for item in items if item.article_id})
        department_ids = list({item.department_id for item in items if item.department_id})

        # 3. Batch fetch names in parallel (1 query per collection)
        articles, departments = await asyncio.gather(article_repository.get_articles_by_ids(article_ids), department_repository.get_departments_by_ids(department_ids))

        # Build fast lookup maps: {ObjectId: "Name"}
        article_map = {a.id: a.article_number for a in articles}
        department_map = {d.id: d.name for d in departments}

        return OperationListResponse(
            total=total,
            page=page,
            limit=limit,
            items=[
            self._to_response(
                item,
                article_number=article_map.get(item.article_id),
                department_name=department_map.get(item.department_id),
            )
            for item in items
        ],
        )

    async def get_operation_by_id(self, operation_id: str) -> OperationResponse:
        operation = await self._get_operation_model(operation_id)
        return self._to_response(operation)

    async def update_operation(
        self,
        operation_id: str,
        payload: OperationUpdateRequest,
    ) -> OperationResponse:
        operation = await self._get_operation_model(operation_id)

        # Validate duplicate name if changing
        if payload.name and payload.name != operation.name:
            existing_name = await operation_repository.get_operation_by_name(payload.name)
            if existing_name:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Operation with name '{payload.name}' already exists.",
                )
            operation.name = payload.name

        # Validate duplicate code if changing
        if payload.code is not None and payload.code != operation.code:
            if payload.code.strip():
                existing_code = await operation_repository.get_operation_by_code(payload.code)
                if existing_code and str(existing_code.id) != str(operation.id):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Operation with code '{payload.code}' already exists.",
                    )
                operation.code = payload.code
            else:
                operation.code = None

        # Validate article existence if changing
        if payload.article_id and payload.article_id != operation.article_id:
            article = await article_repository.get_article_by_id(payload.article_id)
            if not article:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Article with ID '{payload.article_id}' does not exist.",
                )
            operation.article_id = payload.article_id

        # Validate department existence if changing
        if payload.department_id and payload.department_id != operation.department_id:
            department = await department_repository.get_department_by_id(payload.department_id)
            if not department:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Department with ID '{payload.department_id}' does not exist.",
                )
            operation.department_id = payload.department_id

        if payload.status is not None:
            operation.status = payload.status

        operation.updated_at = datetime.now(timezone.utc)
        updated_operation = await operation_repository.update_operation(operation)

        return self._to_response(updated_operation)

    async def delete_operation(self, operation_id: str) -> dict:
        operation = await self._get_operation_model(operation_id)
        await operation_repository.delete_operation(operation)
        return {"message": f"Operation '{operation.name}' deleted successfully."}

    async def _get_operation_model(self, operation_id: str) -> Operation:
        if not PydanticObjectId.is_valid(operation_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid operation ID format.",
            )

        operation = await operation_repository.get_operation_by_id(PydanticObjectId(operation_id))
        if not operation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Operation not found.",
            )
        return operation

    def _to_response(
            self, 
            operation: Operation,
            article_number: Optional[str] = None,
            department_name: Optional[str] = None
        ) -> OperationResponse:
        return OperationResponse(
            _id=str(operation.id),
            name=operation.name,
            code=operation.code,
            articleId=str(operation.article_id),
            articleNumber=str(article_number),
            departmentId=str(operation.department_id),
            departmentName=str(department_name),
            status=operation.status,
            createdAt=operation.created_at,
            updatedAt=operation.updated_at,
        )


operation_service = OperationService()