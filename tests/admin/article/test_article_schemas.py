from datetime import datetime, timezone

from app.schemas.index import Status
from app.schemas.v1.article import (
    ArticleCreateRequest,
    ArticleListResponse,
    ArticleResponse,
    ArticleUpdateRequest,
)
import pytest


class TestArticleRequestSchemaUnit:
    """Unit tests for Article request and response schema models."""

    def test_article_create_schema_instantiation(self, valid_article_payload):
        req = ArticleCreateRequest(**valid_article_payload)
        assert req.article_number == "ART-001"
        assert req.name == "Men Denim Jacket"
        assert req.status == Status.ACTIVE

    def test_article_create_schema_defaults(self):
        req = ArticleCreateRequest(articleNumber="ART-999")
        assert req.article_number == "ART-999"
        assert req.name is None
        assert req.description is None
        assert req.status == Status.ACTIVE

    def test_article_update_schema_partial_instantiation(self):
        req = ArticleUpdateRequest(name="Updated Jacket")
        assert req.name == "Updated Jacket"
        assert req.article_number is None
        assert req.status is None

    def test_article_response_schema_serialization(self, sample_article_response):
        data = sample_article_response.model_dump(by_alias=True)
        assert data["articlePublicId"] == "art_test12345678901234567"
        assert data["articleNumber"] == "ART-001"
        assert data["totalOperations"] == 0
        assert data["totalWorkers"] == 0
        assert "_id" not in data
        assert "id" not in data

    def test_article_response_schema_with_custom_stats(self):
        resp = ArticleResponse(
            article_public_id="art_123",
            article_number="ART-100",
            status=Status.ACTIVE,
            total_operations=4,
            total_workers=9,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        data = resp.model_dump(by_alias=True)
        assert data["totalOperations"] == 4
        assert data["totalWorkers"] == 9

    def test_article_list_response_schema(self, sample_article_response):
        list_resp = ArticleListResponse(
            total=1,
            page=1,
            limit=10,
            items=[sample_article_response],
        )
        assert list_resp.total == 1
        assert len(list_resp.items) == 1
        data = list_resp.model_dump(by_alias=True)
        assert data["items"][0]["articlePublicId"] == "art_test12345678901234567"
        assert data["items"][0]["totalOperations"] == 0
        assert data["items"][0]["totalWorkers"] == 0