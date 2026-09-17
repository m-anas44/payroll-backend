import pytest
from unittest.mock import patch, AsyncMock
from beanie import PydanticObjectId

from app.repository.v1.article_repository import article_repository


class TestArticleRepositoryUnit:
    """Unit tests for ArticleRepository MongoDB operations."""

    @pytest.mark.asyncio
    @patch("app.models.article.Article.get")
    async def test_get_article_by_id_queries_beanie(self, mock_get, sample_article_document):
        mock_get.return_value = sample_article_document

        article_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f77")
        result = await article_repository.get_article_by_id(article_id)

        assert result.article_number == "ART-001"
        mock_get.assert_called_once_with(article_id)

    @pytest.mark.asyncio
    @patch("app.models.article.Article.find_one", new_callable=AsyncMock)
    async def test_get_article_by_number_queries_beanie(self, mock_find_one, sample_article_document):
        # Now mock_find_one returns an awaitable resolving to sample_article_document
        mock_find_one.return_value = sample_article_document

        result = await article_repository.get_article_by_number("ART-001")

        assert result.name == "Men Denim Jacket"
        mock_find_one.assert_called_once()