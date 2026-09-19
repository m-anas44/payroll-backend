import asyncio
from datetime import UTC, date, datetime

from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.core.utils import get_current_time
from app.models.article import Article
from app.models.operation import Operation
from app.models.rate import Rate
from app.repository.v1.article_repository import article_repository
from app.repository.v1.operation_repository import operation_repository
from app.repository.v1.rate_repository import rate_repository
from app.schemas.index import RateStatus
from app.schemas.v1.rate import (
    RateCreateRequest,
    RateListResponse,
    RateResponse,
    RateUpdateRequest,
)


class RateService:

    async def create_or_revise_rate(self, payload: RateCreateRequest) -> RateResponse:
        article = await article_repository.get_article_by_identifier(payload.article_id)
        if not article:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article '{payload.article_id}' does not exist.",
            )

        operation = await operation_repository.get_operation_by_identifier(payload.operation_id)
        if not operation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Operation '{payload.operation_id}' does not exist.",
            )

        effective_start = payload.effective_from or get_current_time()

        # Supersede any currently active rate for this (article, operation) pair
        previous_rate = await rate_repository.get_active_rate_for_article_operation(
            article_id=article.id,
            operation_id=operation.id,
        )

        if previous_rate:
            close_date = effective_start
            if close_date < previous_rate.effective_from:
                close_date = previous_rate.effective_from

            previous_rate.effective_to = close_date
            previous_rate.status = RateStatus.SUPERSEDED
            previous_rate.updated_at = get_current_time()
            await rate_repository.update_rate(previous_rate)

        new_rate = Rate(
            article_id=article.id,
            operation_id=operation.id,
            amount=payload.amount,
            effective_from=effective_start,
            effective_to=payload.effective_to,
            status=payload.status or RateStatus.ACTIVE,
        )

        saved = await rate_repository.create_rate(new_rate)
        return self._to_response(saved, article=article, operation=operation)

    async def update_rate(
        self,
        rate_identifier: str,
        payload: RateUpdateRequest,
    ) -> RateResponse:
        rate = await self._get_rate_model(rate_identifier)

        if rate.status != RateStatus.ACTIVE or rate.effective_to is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only active rates without an expiration date can be revised.",
            )

        effective_start = payload.effective_from or get_current_time()
        rate.effective_to = effective_start
        rate.status = RateStatus.SUPERSEDED
        rate.updated_at = get_current_time()
        await rate_repository.update_rate(rate)

        new_rate = Rate(
            article_id=rate.article_id,
            operation_id=rate.operation_id,
            amount=payload.amount,
            effective_from=effective_start,
            effective_to=payload.effective_to,
            status=RateStatus.ACTIVE,
        )
        saved = await rate_repository.create_rate(new_rate)

        article = await article_repository.get_article_by_id(saved.article_id)
        operation = await operation_repository.get_operation_by_id(str(saved.operation_id))
        return self._to_response(saved, article=article, operation=operation)

    async def get_rates(
        self,
        article_id: str | None = None,
        operation_id: str | None = None,
        status_filter: RateStatus | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> RateListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        art_oid: PydanticObjectId | None = None
        if article_id:
            art = await article_repository.get_article_by_identifier(article_id)
            if not art:
                return RateListResponse(total=0, page=page, limit=limit, items=[])
            art_oid = art.id

        op_oid: PydanticObjectId | None = None
        if operation_id:
            op = await operation_repository.get_operation_by_identifier(operation_id)
            if not op:
                return RateListResponse(total=0, page=page, limit=limit, items=[])
            op_oid = op.id

        items = await rate_repository.get_rates(
            article_id=art_oid,
            operation_id=op_oid,
            status=status_filter,
            skip=skip,
            limit=limit,
        )
        total = await rate_repository.count_rates(
            article_id=art_oid,
            operation_id=op_oid,
            status=status_filter,
        )

        if not items:
            return RateListResponse(total=total, page=page, limit=limit, items=[])

        # Batch prefetch associated articles and operations
        art_ids = list({r.article_id for r in items})
        op_ids = list({r.operation_id for r in items})

        articles, operations = await asyncio.gather(
            article_repository.get_articles_by_ids(art_ids),
            operation_repository.get_operations_by_ids(op_ids),
        )

        art_map = {a.id: a for a in articles}
        op_map = {o.id: o for o in operations}

        response_items = [
            self._to_response(
                r,
                article=art_map.get(r.article_id),
                operation=op_map.get(r.operation_id),
            )
            for r in items
        ]

        return RateListResponse(
            total=total,
            page=page,
            limit=limit,
            items=response_items,
        )

    async def get_effective_rate(
        self,
        article_id: str,
        operation_id: str,
        target_date: date | None = None,
    ) -> RateResponse:
        article = await article_repository.get_article_by_identifier(article_id)
        if not article:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article '{article_id}' does not exist.",
            )

        operation = await operation_repository.get_operation_by_identifier(operation_id)
        if not operation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Operation '{operation_id}' does not exist.",
            )

        lookup_dt = (
            datetime.combine(target_date, datetime.max.time(), tzinfo=UTC)
            if target_date
            else get_current_time()
        )

        rate = await rate_repository.get_effective_rate_on_date(
            article_id=article.id,
            operation_id=operation.id,
            target_date=lookup_dt,
        )

        if not rate:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No active rate found for article '{article.article_number}' and operation '{operation.name}'.",
            )

        return self._to_response(rate, article=article, operation=operation)

    async def get_rate_by_id(self, rate_identifier: str) -> RateResponse:
        rate = await self._get_rate_model(rate_identifier)
        article = await article_repository.get_article_by_id(rate.article_id)
        operation = await operation_repository.get_operation_by_id(str(rate.operation_id))
        return self._to_response(rate, article=article, operation=operation)

    async def delete_rate(self, rate_identifier: str) -> dict[str, str]:
        rate = await self._get_rate_model(rate_identifier)
        await rate_repository.delete_rate(rate)
        return {"message": f"Rate '{rate.rate_public_id}' deleted successfully."}

    async def _get_rate_model(self, identifier: str) -> Rate:
        rate = await rate_repository.get_rate_by_identifier(identifier)
        if not rate:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Rate record '{identifier}' not found.",
            )
        return rate

    def _to_response(
        self,
        rate: Rate,
        article: Article | None = None,
        operation: Operation | None = None,
    ) -> RateResponse:
        return RateResponse(
            rate_public_id=rate.rate_public_id,
            article_id=article.article_public_id if article else str(rate.article_id),
            article_number=article.article_number if article else None,
            operation_id=operation.operation_public_id if operation else str(rate.operation_id),
            operation_name=operation.name if operation else None,
            operation_code=operation.code if operation else None,
            amount=rate.amount,
            effective_from=rate.effective_from,
            effective_to=rate.effective_to,
            status=rate.status,
            created_at=rate.created_at,
            updated_at=rate.updated_at,
        )


rate_service = RateService()