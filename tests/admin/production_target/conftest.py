from datetime import datetime, timezone
from decimal import Decimal
import pytest
from beanie import PydanticObjectId

from app.models.article import Article
from app.models.production_target import ArticleMonthlyTarget
from app.schemas.v1.production_target import (
    MonthlyTargetCreateRequest,
    MonthlyTargetResponse,
    MonthlyTargetUpdateRequest,
)


@pytest.fixture
def sample_target_article():
    return Article(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f50"),
        article_public_id="art_prodtarget01",
        article_number="ART-999",
        name="Target Sneaker",
    )


@pytest.fixture
def valid_target_create_payload():
    return {
        "articlePublicId": "art_prodtarget01",
        "year": 2026,
        "month": 9,
        "targetQuantity": "1500.00",
        "isStrict": True,
        "notes": "Target for September 2026 rush.",
    }


@pytest.fixture
def sample_target_document(sample_target_article):
    return ArticleMonthlyTarget(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f51"),
        target_public_id="tar_target12345",
        article_id=sample_target_article.id,
        year=2026,
        month=9,
        target_quantity=Decimal("1500.00"),
        is_strict=True,
        notes="Target for September 2026 rush.",
        created_by=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f11"),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def sample_target_response(sample_target_document, sample_target_article):
    return MonthlyTargetResponse(
        target_public_id=sample_target_document.target_public_id,
        article_public_id=sample_target_article.article_public_id,
        article_number=sample_target_article.article_number,
        article_name=sample_target_article.name,
        year=sample_target_document.year,
        month=sample_target_document.month,
        target_quantity=sample_target_document.target_quantity,
        is_strict=sample_target_document.is_strict,
        notes=sample_target_document.notes,
        created_at=sample_target_document.created_at,
        updated_at=sample_target_document.updated_at,
    )
