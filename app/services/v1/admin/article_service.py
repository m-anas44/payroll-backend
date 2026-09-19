import asyncio
from datetime import UTC, datetime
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

    async def create_article(self, payload: ArticleCreateRequest) -> ArticleResponse:
        existing = await article_repository.get_article_by_number(payload.article_number)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Article with number '{payload.article_number}' already exists.",
            )

        article = Article(
            article_number=payload.article_number,
            name=payload.name,
            description=payload.description,
            status=payload.status or Status.ACTIVE,
            operations=[],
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

        enriched_items = [
            ArticleResponse(
                id=item.article_public_id,
                article_public_id=item.article_public_id,
                article_number=item.article_number,
                name=item.name,
                description=item.description,
                status=item.status,
                total_operations=len(item.operations or []),
                total_crew_required=sum(op.required_workers for op in (item.operations or [])),
                total_piece_rate=Decimal("0.00"),
                operations=[],
                created_at=item.created_at,
                updated_at=item.updated_at,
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
        op_identifiers = [op.operation_id for op in (article.operations or [])]

        # 1. Fetch operations by public IDs
        ops_task = operation_repository.get_operations_by_identifiers(op_identifiers)
        # 2. Fetch rates strictly bound to this article
        rates_task = rate_repository.get_rates(
            article_id=article.id,
            status=None if include_rate_history else RateStatus.ACTIVE,
            limit=100,
        )

        operations, rates = await asyncio.gather(ops_task, rates_task)
        op_map = {op.operation_public_id: op for op in operations}

        active_rate_map: dict[str, Rate] = {}
        all_rates_map: dict[str, list[Rate]] = {}

        now = datetime.now(UTC)
        for r in rates:
            # We need to map rate.operation_id (ObjectId) back to operation_public_id for the frontend response
            op_doc_match = next((op for op in operations if op.id == r.operation_id), None)
            if not op_doc_match:
                continue

            pub_id = op_doc_match.operation_public_id
            if r.status == RateStatus.ACTIVE and pub_id not in active_rate_map:
                if r.effective_to is None or r.effective_to >= now:
                    active_rate_map[pub_id] = r

            if include_rate_history:
                all_rates_map.setdefault(pub_id, []).append(r)

        dept_ids = list({op.department_id for op in operations if op.department_id})
        departments = await department_repository.get_departments_by_ids(dept_ids)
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
        op_map: dict[str, Operation],
        dept_map: dict[PydanticObjectId, str],
        active_rate_map: dict[str, Rate],
        all_rates_map: dict[str, list[Rate]] | None = None,
    ) -> ArticleResponse:
        enriched_operations: list[ArticleOperationResponse] = []
        total_crew = 0
        total_piece_rate = Decimal("0.00")

        for op_ref in (article.operations or []):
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
                            rate_public_id=r.rate_public_id,
                            amount=r.amount,
                            effective_from=r.effective_from,
                            effective_to=r.effective_to,
                            status=r.status,
                        )
                    )

            enriched_operations.append(
                ArticleOperationResponse(
                    operation_id=op_ref.operation_id,
                    operation_public_id=op_doc.operation_public_id if op_doc else op_ref.operation_id,
                    operation_name=op_doc.name if op_doc else None,
                    operation_code=op_doc.code if op_doc else None,
                    department_id=str(op_doc.department_id) if op_doc and op_doc.department_id else None,
                    department_name=dept_map.get(op_doc.department_id) if op_doc and op_doc.department_id else None,
                    required_workers=op_ref.required_workers,
                    current_rate=rate_amount,
                    rate_history=rate_history_records,
                )
            )

        return ArticleResponse(
            id=article.article_public_id,
            article_public_id=article.article_public_id,
            article_number=article.article_number,
            name=article.name,
            description=article.description,
            status=article.status,
            total_operations=len(enriched_operations),
            total_crew_required=total_crew,
            total_piece_rate=total_piece_rate,
            operations=enriched_operations,
            created_at=article.created_at,
            updated_at=article.updated_at,
        )


article_service = ArticleService()