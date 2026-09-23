import asyncio
from datetime import UTC, date, datetime

from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.core.utils import get_current_time, ensure_utc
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
        # 1. Resolve Article
        article = await article_repository.get_article_by_identifier(payload.article_public_id)
        if not article or not article.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article '{payload.article_public_id}' does not exist.",
            )

        # 2. Resolve Operation
        operation = await operation_repository.get_operation_by_identifier(payload.operation_public_id)
        if not operation or not operation.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Operation '{payload.operation_public_id}' does not exist.",
            )

        # 3. Integrity Check: Ensure Operation belongs to Article
        if operation.article_id != article.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Operation '{operation.name}' does not belong to article '{article.article_number}'.",
            )

        effective_start = ensure_utc(payload.effective_from)

        # 4. Supersede active rate if one exists
        previous_rate = await rate_repository.get_active_rate_for_article_operation(
            article_id=article.id,
            operation_id=operation.id,
        )

        if previous_rate:
            prev_effective_from = ensure_utc(previous_rate.effective_from)
            close_date = max(effective_start, prev_effective_from)
            previous_rate.effective_to = close_date
            previous_rate.status = RateStatus.SUPERSEDED
            previous_rate.updated_at = get_current_time()
            await rate_repository.update_rate(previous_rate)

        # 5. Insert new rate with Mongo ObjectIds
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

        effective_start = ensure_utc(payload.effective_from)
        rate_effective_from = ensure_utc(rate.effective_from)

        if effective_start < rate_effective_from:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New effective date cannot be earlier than the current rate's start date.",
            )

        # Supersede current rate
        rate.effective_to = effective_start
        rate.status = RateStatus.SUPERSEDED
        rate.updated_at = get_current_time()
        await rate_repository.update_rate(rate)

        # Create revised rate record
        new_rate = Rate(
            article_id=rate.article_id,
            operation_id=rate.operation_id,
            amount=payload.amount,
            effective_from=effective_start,
            effective_to=payload.effective_to,
            status=RateStatus.ACTIVE,
        )
        saved = await rate_repository.create_rate(new_rate)

        article = await article_repository.get_article_by_identifier(str(saved.article_id))
        operation = await operation_repository.get_operation_by_identifier(str(saved.operation_id))
        if not article or not operation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Associated article or operation not found.",
            )

        return self._to_response(saved, article=article, operation=operation)

    async def get_rates(
        self,
        article_identifier: str,
        operation_identifier: str | None = None,
        status_filter: RateStatus | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> RateListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        # 1. Resolve Article
        article = await article_repository.get_article_by_identifier(article_identifier)
        if not article or not article.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article '{article_identifier}' not found.",
            )

        # 2. Resolve Operation filter if specified
        op_oid: PydanticObjectId | None = None
        if operation_identifier:
            op = await operation_repository.get_operation_by_identifier(operation_identifier)
            if not op or not op.id:
                return RateListResponse(total=0, page=page, limit=limit, items=[])
            if op.article_id != article.id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Operation '{op.name}' does not belong to article '{article.article_number}'.",
                )
            op_oid = op.id

        # 3. Query Rates directly for this article
        items = await rate_repository.get_rates(
            article_id=article.id,
            operation_id=op_oid,
            status=status_filter,
            skip=skip,
            limit=limit,
        )
        total = await rate_repository.count_rates(
            article_id=article.id,
            operation_id=op_oid,
            status=status_filter,
        )

        if not items:
            return RateListResponse(total=total, page=page, limit=limit, items=[])

        # 4. Fetch operations for this article once
        operations = await operation_repository.get_operations_by_article(article.id)
        op_map = {o.id: o for o in operations}

        response_items = [
            self._to_response(
                r,
                article=article,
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
        article_identifier: str,
        operation_identifier: str,
        target_date: date | None = None,
    ) -> RateResponse:
        article = await article_repository.get_article_by_identifier(article_identifier)
        if not article or not article.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article '{article_identifier}' not found.",
            )

        operation = await operation_repository.get_operation_by_identifier(operation_identifier)
        if not operation or not operation.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Operation '{operation_identifier}' not found.",
            )

        if operation.article_id != article.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Operation '{operation.name}' does not belong to article '{article.article_number}'.",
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
        article_task = article_repository.get_article_by_identifier(str(rate.article_id))
        operation_task = operation_repository.get_operation_by_identifier(str(rate.operation_id))

        article, operation = await asyncio.gather(article_task, operation_task)
        if not article or not operation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Associated article or operation for this rate was not found.",
            )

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

    @staticmethod
    def _to_response(
        rate: Rate,
        article: Article,
        operation: Operation | None = None,
    ) -> RateResponse:
        return RateResponse(
            rate_public_id=rate.rate_public_id,
            article_public_id=article.article_public_id,
            article_number=article.article_number,
            operation_public_id=operation.operation_public_id if operation else "",
            operation_name=operation.name if operation else "",
            operation_code=operation.code if operation else None,
            amount=rate.amount,
            effective_from=rate.effective_from,
            effective_to=rate.effective_to,
            status=rate.status,
            created_at=rate.created_at,
            updated_at=rate.updated_at,
        )


rate_service = RateService()