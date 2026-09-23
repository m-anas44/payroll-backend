from datetime import datetime, timezone

from app.models.article import Article
from app.schemas.index import Status
from app.schemas.v1.article import ArticleResponse
from beanie import PydanticObjectId
import pytest


@pytest.fixture
def valid_article_payload():
    return {
        "articleNumber": "ART-001",
        "name": "Men Denim Jacket",
        "description": "High quality denim jacket",
        "status": Status.ACTIVE.value,
    }


@pytest.fixture
def sample_article_document():
    return Article(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f77"),
        article_public_id="art_test12345678901234567",
        article_number="ART-001",
        name="Men Denim Jacket",
        description="High quality denim jacket",
        status=Status.ACTIVE,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def sample_article_response(sample_article_document):
    return ArticleResponse(
        article_public_id=sample_article_document.article_public_id,
        article_number=sample_article_document.article_number,
        name=sample_article_document.name,
        description=sample_article_document.description,
        status=sample_article_document.status,
        created_at=sample_article_document.created_at,
        updated_at=sample_article_document.updated_at,
    )