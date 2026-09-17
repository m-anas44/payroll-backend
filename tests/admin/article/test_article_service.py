from unittest.mock import patch

import pytest
from app.schemas.v1.article import ArticleCreateRequest
from app.services.v1.admin.article_service import article_service
from fastapi import HTTPException


class TestArticleServiceUnit:
    """Unit tests for ArticleService business logic."""

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.article_service.article_repository.get_article_by_number")
    async def test_create_article_duplicate_number_raises_400(self, mock_get_number, valid_article_payload, sample_article_document):
        mock_get_number.return_value = sample_article_document
        req = ArticleCreateRequest(**valid_article_payload)

        with pytest.raises(HTTPException) as exc:
            await article_service.create_article(req)

        assert exc.value.status_code == 400
        assert "already exists" in exc.value.detail

    @pytest.mark.asyncio
    async def test_get_article_by_id_invalid_objectid_raises_400(self):
        with pytest.raises(HTTPException) as exc:
            await article_service.get_article_by_id("invalid-hex-id")

        assert exc.value.status_code == 400
        assert "Invalid article ID format" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.article_service.article_repository.get_article_by_id")
    async def test_get_article_by_id_not_found_raises_404(self, mock_get_by_id):
        mock_get_by_id.return_value = None

        with pytest.raises(HTTPException) as exc:
            await article_service.get_article_by_id("60c72b2f9b1d8b2a3c8e4f77")

        assert exc.value.status_code == 404
        assert "Article not found" in exc.value.detail