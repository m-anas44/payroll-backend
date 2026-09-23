from unittest.mock import AsyncMock, MagicMock, patch

from app.models.article import Article
from app.repository.v1.article_repository import article_repository
from beanie import PydanticObjectId
import pytest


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
        mock_find_one.return_value = sample_article_document
        result = await article_repository.get_article_by_number("ART-001")

        assert result.name == "Men Denim Jacket"
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.article.Article.find_one", new_callable=AsyncMock)
    async def test_get_article_by_public_id(self, mock_find_one, sample_article_document):
        mock_find_one.return_value = sample_article_document
        result = await article_repository.get_article_by_public_id("art_test12345678901234567")

        assert result.article_public_id == "art_test12345678901234567"
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.article.Article.find_one", new_callable=AsyncMock)
    async def test_get_article_by_identifier_public_id(self, mock_find_one, sample_article_document):
        mock_find_one.return_value = sample_article_document
        result = await article_repository.get_article_by_identifier("art_test12345678901234567")

        assert result.article_public_id == "art_test12345678901234567"
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.article.Article.get", new_callable=AsyncMock)
    @patch("app.models.article.Article.find_one", new_callable=AsyncMock)
    async def test_get_article_by_identifier_bson_fallback(self, mock_find_one, mock_get, sample_article_document):
        mock_find_one.return_value = None
        mock_get.return_value = sample_article_document

        result = await article_repository.get_article_by_identifier("60c72b2f9b1d8b2a3c8e4f77")
        assert result.id == sample_article_document.id
        mock_get.assert_called_once()

    @pytest.mark.asyncio
    @patch.object(Article, "insert", new_callable=AsyncMock)
    async def test_create_article(self, mock_insert, sample_article_document):
        mock_insert.return_value = sample_article_document
        result = await article_repository.create_article(sample_article_document)
        assert result.article_number == "ART-001"

    @pytest.mark.asyncio
    @patch.object(Article, "save", new_callable=AsyncMock)
    async def test_update_article(self, mock_save, sample_article_document):
        mock_save.return_value = sample_article_document
        result = await article_repository.update_article(sample_article_document)
        assert result.article_number == "ART-001"

    @pytest.mark.asyncio
    @patch.object(Article, "delete", new_callable=AsyncMock)
    async def test_delete_article(self, mock_delete, sample_article_document):
        await article_repository.delete_article(sample_article_document)
        mock_delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_articles_by_identifiers_empty(self):
        result = await article_repository.get_articles_by_identifiers([])
        assert result == []

    @pytest.mark.asyncio
    async def test_get_articles_by_ids_empty(self):
        result = await article_repository.get_articles_by_ids([])
        assert result == []