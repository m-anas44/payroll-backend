from fastapi import HTTPException, status

from app.core.utils import get_current_time
from app.models.article import Article
from app.repository.v1.article_repository import article_repository
from app.schemas.index import Status
from app.schemas.v1.article import (
    ArticleCreateRequest,
    ArticleListResponse,
    ArticleResponse,
    ArticleUpdateRequest,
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
        )

        saved = await article_repository.create_article(article)
        return self._to_response(saved)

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

        return ArticleListResponse(
            total=total,
            page=page,
            limit=limit,
            items=[self._to_response(item) for item in items],
        )

    async def get_article_by_id(self, article_identifier: str) -> ArticleResponse:
        article = await self._get_article_model(article_identifier)
        return self._to_response(article)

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
        return self._to_response(updated_article)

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

    @staticmethod
    def _to_response(article: Article) -> ArticleResponse:
        return ArticleResponse(
            article_public_id=article.article_public_id,
            article_number=article.article_number,
            name=article.name,
            description=article.description,
            status=article.status,
            created_at=article.created_at,
            updated_at=article.updated_at,
        )


article_service = ArticleService()