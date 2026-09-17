import asyncio
from decimal import Decimal

from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.core.utils import get_current_time
from app.models.article import Article
from app.models.operation import Operation
from app.models.rate import Rate
from app.repository.v1.article_repository import article_repository
from app.repository.v1.department_repository import department_repository
from app.repository.v1.operation_repository import operation_repository
from app.repository.v1.rate_repository import rate_repository
from app.schemas.index import RateStatus, Status
from app.schemas.v1.article import (
    ArticleCreateRequest,
    ArticleListResponse,
    ArticleOperation,
    ArticleOperationResponse,
    ArticleResponse,
    ArticleUpdateRequest,
    OperationRateRecord,
)


class ArticleService:

    async def _validate_and_build_operations(
        self, operations_payload: list[ArticleOperation]
    ) -> list[ArticleOperation]:
        if not operations_payload:
            return []

        op_ids = [op.operation_id for op in operations_payload]
        existing_ops = await operation_repository.get_operations_by_ids(op_ids)
        existing_op_map = {op.id: op for op in existing_ops}

        missing_ids = [str(op_id) for op_id in op_ids if op_id not in existing_op_map]
        if missing_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Operation IDs do not exist: {', '.join(missing_ids)}",
            )

        article_operations: list[ArticleOperation] = []
        for idx, item in enumerate(operations_payload):
            seq = item.sequence if item.sequence is not None else (idx + 1)
            article_operations.append(
                ArticleOperation(
                    operation_id=item.operation_id,
                    required_workers=item.required_workers,
                    sequence=seq,
                )
            )

        article_operations.sort(key=lambda x: (x.sequence is None, x.sequence))
        return article_operations

    async def create_article(self, payload: ArticleCreateRequest) -> ArticleResponse:
        existing = await article_repository.get_article_by_number(payload.article_number)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Article with number '{payload.article_number}' already exists.",
            )

        validated_ops = await self._validate_and_build_operations(payload.operations)

        article = Article(
            article_number=payload.article_number,
            name=payload.name,
            description=payload.description,
            status=payload.status or Status.ACTIVE,
            operations=validated_ops,
        )

        saved = await article_repository.create_article(article)
        return await self._to_enriched_response(saved, include_rate_history=False)

    async def get_articles(
        self,
        search: str | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> ArticleListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        items = await article_repository.get_articles(search=search, skip=skip, limit=limit)
        total = await article_repository.count_articles(search=search)

        all_op_ids: set[PydanticObjectId] = {
            op.operation_id for art in items for op in art.operations
        }

        operations_task = operation_repository.get_operations_by_ids(list(all_op_ids))
        rates_task = rate_repository.get_active_rates_for_operations(list(all_op_ids))

        operations, active_rates = await asyncio.gather(operations_task, rates_task)
        op_map = {op.id: op for op in operations}

        active_rate_map: dict[PydanticObjectId, Rate] = {r.operation_id: r for r in active_rates}

        dept_ids = {op.department_id for op in operations if op.department_id}
        departments = await department_repository.get_departments_by_ids(list(dept_ids))
        dept_map = {dept.id: dept.name for dept in departments}

        enriched_items = [
            self._build_response(
                article=item,
                op_map=op_map,
                dept_map=dept_map,
                active_rate_map=active_rate_map,
                all_rates_map=None,
            )
            for item in items
        ]

        return ArticleListResponse(
            total=total,
            page=page,
            limit=limit,
            items=enriched_items,
        )

    async def get_article_by_id(self, article_identifier: str) -> ArticleResponse:
        """Retrieves article by public ID, including full operation routing and rate histories."""
        article = await self._get_article_model(article_identifier)
        return await self._to_enriched_response(article, include_rate_history=True)

    async def update_article(
        self,
        article_identifier: str,
        payload: ArticleUpdateRequest,
    ) -> ArticleResponse:
        article = await self._get_article_model(article_identifier)

        if payload.article_number and payload.article_number != article.article_number:
            existing = await article_repository.get_article_by_number(payload.article_number)
            if existing and existing.article_public_id != article.article_public_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Article with number '{payload.article_number}' already exists.",
                )
            article.article_number = payload.article_number

        if payload.name is not None:
            article.name = payload.name
        if payload.description is not None:
            article.description = payload.description
        if payload.status is not None:
            article.status = payload.status
        if payload.operations is not None:
            article.operations = await self._validate_and_build_operations(payload.operations)

        article.updated_at = get_current_time()
        updated_article = await article_repository.update_article(article)
        return await self._to_enriched_response(updated_article, include_rate_history=True)

    async def delete_article(self, article_identifier: str) -> dict[str, str]:
        article = await self._get_article_model(article_identifier)
        await article_repository.delete_article(article)
        return {"message": f"Article '{article.article_number}' deleted successfully."}

    async def _get_article_model(self, identifier: str) -> Article:
        article = await article_repository.get_article_by_identifier(identifier)
        if not article:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article '{identifier}' not found.",
            )
        return article

    async def _to_enriched_response(
        self, article: Article, include_rate_history: bool = False
    ) -> ArticleResponse:
        op_ids = [op.operation_id for op in article.operations]

        ops_task = operation_repository.get_operations_by_ids(op_ids)
        if include_rate_history:
            rates_task = rate_repository.get_all_rates_for_operations(op_ids)
        else:
            rates_task = rate_repository.get_active_rates_for_operations(op_ids)

        operations, rates = await asyncio.gather(ops_task, rates_task)
        op_map = {op.id: op for op in operations}

        active_rate_map: dict[PydanticObjectId, Rate] = {}
        all_rates_map: dict[PydanticObjectId, list[Rate]] = {}

        for r in rates:
            if r.status == RateStatus.ACTIVE and r.operation_id not in active_rate_map:
                active_rate_map[r.operation_id] = r
            if include_rate_history:
                all_rates_map.setdefault(r.operation_id, []).append(r)

        dept_ids = {op.department_id for op in operations if op.department_id}
        departments = await department_repository.get_departments_by_ids(list(dept_ids))
        dept_map = {dept.id: dept.name for dept in departments}

        return self._build_response(
            article=article,
            op_map=op_map,
            dept_map=dept_map,
            active_rate_map=active_rate_map,
            all_rates_map=all_rates_map if include_rate_history else None,
        )

    def _build_response(
        self,
        article: Article,
        op_map: dict[PydanticObjectId, Operation],
        dept_map: dict[PydanticObjectId, str],
        active_rate_map: dict[PydanticObjectId, Rate],
        all_rates_map: dict[PydanticObjectId, list[Rate]] | None = None,
    ) -> ArticleResponse:
        enriched_operations: list[ArticleOperationResponse] = []
        total_crew = 0
        total_piece_rate = Decimal("0.00")

        for op_ref in article.operations:
            op_doc = op_map.get(op_ref.operation_id)
            active_rate = active_rate_map.get(op_ref.operation_id)
            rate_amount = active_rate.amount if active_rate else Decimal("0.00")

            total_crew += op_ref.required_workers
            total_piece_rate += rate_amount

            rate_history_records: list[OperationRateRecord] = []
            if all_rates_map is not None:
                op_rates = all_rates_map.get(op_ref.operation_id, [])
                for r in op_rates:
                    rate_history_records.append(
                        OperationRateRecord(
                            ratePublicId=r.rate_public_id,
                            amount=r.amount,
                            effectiveFrom=r.effective_from,
                            effectiveTo=r.effective_to,
                            status=r.status,
                        )
                    )

            enriched_operations.append(
                ArticleOperationResponse(
                    operationId=str(op_ref.operation_id),
                    operationPublicId=op_doc.operation_public_id if op_doc else None,
                    operationName=op_doc.name if op_doc else None,
                    operationCode=op_doc.code if op_doc else None,
                    departmentId=str(op_doc.department_id) if op_doc and op_doc.department_id else None,
                    departmentName=dept_map.get(op_doc.department_id) if op_doc and op_doc.department_id else None,
                    requiredWorkers=op_ref.required_workers,
                    sequence=op_ref.sequence,
                    currentRate=rate_amount,
                    rateHistory=rate_history_records,
                )
            )

        return ArticleResponse(
            id=article.article_public_id,
            articlePublicId=article.article_public_id,
            articleNumber=article.article_number,
            name=article.name,
            description=article.description,
            status=article.status,
            totalOperations=len(enriched_operations),
            totalCrewRequired=total_crew,
            totalPieceRate=total_piece_rate,
            operations=enriched_operations,
            createdAt=article.created_at,
            updatedAt=article.updated_at,
        )


article_service = ArticleService()