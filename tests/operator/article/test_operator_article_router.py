from datetime import datetime, timezone
from unittest.mock import patch

import pytest
from app.core.security import get_current_operator_user
from app.schemas.index import Status
from app.schemas.v1.article import ArticleListResponse, ArticleResponse
from fastapi import HTTPException


@pytest.fixture
def sample_article_response():
    return ArticleResponse(
        article_public_id="art_test123",
        article_number="ART-100",
        name="Jogger Shoe",
        status=Status.ACTIVE,
        total_operations=5,
        total_workers=12,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


class TestOperatorArticleRouterIntegration:
    """Integration tests for GET /api/operator/articles."""

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.article_router.article_service.get_articles")
    async def test_operator_get_articles_success(
        self, mock_get_articles, app, client, sample_operator_user, sample_article_response
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_articles.return_value = ArticleListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_article_response],
        )

        response = await client.get("/api/operator/articles?search=Jogger")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["total"] == 1
        assert res_json["data"]["items"][0]["articlePublicId"] == "art_test123"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.article_router.article_service.get_article_by_id")
    async def test_operator_get_article_by_id_success(
        self, mock_get_article, app, client, sample_operator_user, sample_article_response
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_article.return_value = sample_article_response

        response = await client.get("/api/operator/articles/art_test123")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["articleNumber"] == "ART-100"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.article_router.article_service.get_article_by_id")
    async def test_operator_get_article_by_id_not_found(
        self, mock_get_article, app, client, sample_operator_user
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_article.side_effect = HTTPException(status_code=404, detail="Article not found")

        response = await client.get("/api/operator/articles/art_nonexistent")

        assert response.status_code == 404
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_operator_articles_unauthenticated_raises_401(self, client):
        response = await client.get("/api/operator/articles")
        assert response.status_code == 401
