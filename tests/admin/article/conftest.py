import pytest
from datetime import datetime, timezone
from beanie import PydanticObjectId

from app.models.article import Article
from app.schemas.v1.article import ArticleResponse
from app.schemas.index import Status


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
        _id=str(sample_article_document.id),
        articleNumber=sample_article_document.article_number,
        name=sample_article_document.name,
        description=sample_article_document.description,
        status=sample_article_document.status,
        createdAt=sample_article_document.created_at,
        updatedAt=sample_article_document.updated_at,
    )