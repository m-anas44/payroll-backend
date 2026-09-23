from unittest.mock import AsyncMock, patch

from app.models.article import Article
from app.schemas.v1.article import ArticleCreateRequest, ArticleUpdateRequest
from app.services.v1.admin.article_service import article_service
from fastapi import HTTPException
import pytest


class TestArticleServiceUnit:
    """Unit tests for ArticleService business logic."""

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.article_service.article_repository.get_article_by_number")
    @patch("app.services.v1.admin.article_service.article_repository.create_article")
    async def test_create_article_success(
        self, mock_create, mock_get_number, valid_article_payload, sample_article_document
    ):
        mock_get_number.return_value = None
        mock_create.return_value = sample_article_document

        req = ArticleCreateRequest(**valid_article_payload)
        res = await article_service.create_article(req)

        assert res.article_number == "ART-001"
        assert res.article_public_id == "art_test12345678901234567"
        mock_create.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.article_service.article_repository.get_article_by_number")
    async def test_create_article_duplicate_number_raises_400(
        self, mock_get_number, valid_article_payload, sample_article_document
    ):
        mock_get_number.return_value = sample_article_document
        req = ArticleCreateRequest(**valid_article_payload)

        with pytest.raises(HTTPException) as exc:
            await article_service.create_article(req)

        assert exc.value.status_code == 400
        assert "already exists" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.article_service.article_repository.get_article_by_identifier")
    async def test_get_article_by_id_success(self, mock_get_by_ident, sample_article_document):
        mock_get_by_ident.return_value = sample_article_document

        res = await article_service.get_article_by_id("art_test12345678901234567")
        assert res.article_public_id == "art_test12345678901234567"
        assert res.article_number == "ART-001"

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.article_service.article_repository.get_article_by_identifier")
    async def test_get_article_by_id_not_found_raises_404(self, mock_get_by_ident):
        mock_get_by_ident.return_value = None

        with pytest.raises(HTTPException) as exc:
            await article_service.get_article_by_id("art_nonexistent")

        assert exc.value.status_code == 404
        assert "not found" in exc.value.detail.lower()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.article_service.article_repository.count_articles")
    @patch("app.services.v1.admin.article_service.article_repository.get_articles")
    async def test_get_articles_paginated(self, mock_get_articles, mock_count, sample_article_document):
        mock_get_articles.return_value = [sample_article_document]
        mock_count.return_value = 1

        res = await article_service.get_articles(search="denim", page=1, limit=10)
        assert res.total == 1
        assert len(res.items) == 1
        assert res.items[0].article_number == "ART-001"

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.article_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.article_service.article_repository.get_article_by_number")
    @patch("app.services.v1.admin.article_service.article_repository.update_article")
    async def test_update_article_success(
        self, mock_update, mock_get_number, mock_get_ident, sample_article_document
    ):
        mock_get_ident.return_value = sample_article_document
        mock_get_number.return_value = None
        mock_update.return_value = sample_article_document

        req = ArticleUpdateRequest(name="Updated Name", description="Updated Desc")
        res = await article_service.update_article("art_test12345678901234567", req)

        assert res.article_public_id == "art_test12345678901234567"
        mock_update.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.article_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.article_service.article_repository.get_article_by_number")
    async def test_update_article_duplicate_number_raises_400(
        self, mock_get_number, mock_get_ident, sample_article_document
    ):
        mock_get_ident.return_value = sample_article_document

        other_article = Article(
            article_public_id="art_other",
            article_number="ART-002",
        )
        mock_get_number.return_value = other_article

        req = ArticleUpdateRequest(article_number="ART-002")
        with pytest.raises(HTTPException) as exc:
            await article_service.update_article("art_test12345678901234567", req)

        assert exc.value.status_code == 400
        assert "already exists" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.article_service.article_repository.get_article_by_identifier")
    async def test_update_article_not_found_raises_404(self, mock_get_ident):
        mock_get_ident.return_value = None

        req = ArticleUpdateRequest(name="Updated Name")
        with pytest.raises(HTTPException) as exc:
            await article_service.update_article("art_nonexistent", req)

        assert exc.value.status_code == 404
        assert "not found" in exc.value.detail.lower()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.article_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.article_service.article_repository.delete_article")
    async def test_delete_article_success(self, mock_delete, mock_get_ident, sample_article_document):
        mock_get_ident.return_value = sample_article_document
        res = await article_service.delete_article("art_test12345678901234567")

        assert "deleted successfully" in res["message"]
        mock_delete.assert_called_once_with(sample_article_document)

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.article_service.article_repository.get_article_by_identifier")
    async def test_delete_article_not_found_raises_404(self, mock_get_ident):
        mock_get_ident.return_value = None

        with pytest.raises(HTTPException) as exc:
            await article_service.delete_article("art_nonexistent")

        assert exc.value.status_code == 404
        assert "not found" in exc.value.detail.lower()