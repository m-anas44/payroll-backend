from app.core.utils import get_current_time
from app.models.article import Article
from app.models.production_target import ArticleMonthlyTarget
from app.models.user import User
from app.repository.v1.article_repository import article_repository
from app.repository.v1.production_target_repository import (
    production_target_repository,
)
from app.schemas.v1.production_target import (
    MonthlyTargetCreateRequest,
    MonthlyTargetListResponse,
    MonthlyTargetResponse,
    MonthlyTargetUpdateRequest,
)
from beanie import PydanticObjectId
from fastapi import HTTPException, status


class ProductionTargetService:

    @staticmethod
    def _to_response(
        target: ArticleMonthlyTarget,
        article: Article | None = None,
    ) -> MonthlyTargetResponse:
        return MonthlyTargetResponse(
            target_public_id=target.target_public_id,
            article_public_id=article.article_public_id if article else "",
            article_number=article.article_number if article else "",
            article_name=article.name if article else None,
            year=target.year,
            month=target.month,
            target_quantity=target.target_quantity,
            is_strict=target.is_strict,
            notes=target.notes,
            created_at=target.created_at,
            updated_at=target.updated_at,
        )

    async def _get_target_model(self, identifier: str) -> ArticleMonthlyTarget:
        target = await production_target_repository.get_target_by_identifier(identifier)
        if not target:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Production target '{identifier}' not found.",
            )
        return target

    async def create_target(
        self,
        payload: MonthlyTargetCreateRequest,
        current_user: User,
    ) -> MonthlyTargetResponse:
        article = await article_repository.get_article_by_identifier(payload.article_public_id)
        if not article or not article.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Article '{payload.article_public_id}' not found.",
            )

        existing = await production_target_repository.get_target_by_article_and_month(
            article_id=article.id,
            year=payload.year,
            month=payload.month,
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Monthly target already exists for article '{article.article_number}' in {payload.year}-{payload.month:02d}.",
            )

        target = ArticleMonthlyTarget(
            article_id=article.id,
            year=payload.year,
            month=payload.month,
            target_quantity=payload.target_quantity,
            is_strict=payload.is_strict,
            notes=payload.notes,
            created_by=current_user.id or PydanticObjectId(),
        )

        saved = await production_target_repository.create_target(target)
        return self._to_response(saved, article=article)

    async def get_targets(
        self,
        article_public_id: str | None = None,
        year: int | None = None,
        month: int | None = None,
        page: int = 1,
        limit: int = 20,
    ) -> MonthlyTargetListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        article_oid: PydanticObjectId | None = None
        if article_public_id:
            article = await article_repository.get_article_by_identifier(article_public_id)
            if not article or not article.id:
                return MonthlyTargetListResponse(total=0, page=page, limit=limit, items=[])
            article_oid = article.id

        items = await production_target_repository.get_targets(
            article_id=article_oid,
            year=year,
            month=month,
            skip=skip,
            limit=limit,
        )
        total = await production_target_repository.count_targets(
            article_id=article_oid,
            year=year,
            month=month,
        )

        art_ids = list({t.article_id for t in items})
        articles = await article_repository.get_articles_by_ids(art_ids)
        art_map = {a.id: a for a in articles}

        return MonthlyTargetListResponse(
            total=total,
            page=page,
            limit=limit,
            items=[self._to_response(t, art_map.get(t.article_id)) for t in items],
        )

    async def get_target_by_id(self, target_identifier: str) -> MonthlyTargetResponse:
        target = await self._get_target_model(target_identifier)
        article = await article_repository.get_article_by_id(target.article_id)
        return self._to_response(target, article)

    async def update_target(
        self,
        target_identifier: str,
        payload: MonthlyTargetUpdateRequest,
    ) -> MonthlyTargetResponse:
        target = await self._get_target_model(target_identifier)

        if payload.target_quantity is not None:
            target.target_quantity = payload.target_quantity
        if payload.is_strict is not None:
            target.is_strict = payload.is_strict
        if payload.notes is not None:
            target.notes = payload.notes

        target.updated_at = get_current_time()
        updated = await production_target_repository.update_target(target)
        article = await article_repository.get_article_by_id(updated.article_id)
        return self._to_response(updated, article)

    async def delete_target(self, target_identifier: str) -> dict[str, str]:
        target = await self._get_target_model(target_identifier)
        await production_target_repository.delete_target(target)
        return {"message": f"Monthly target for {target.year}-{target.month:02d} deleted successfully."}


production_target_service = ProductionTargetService()
