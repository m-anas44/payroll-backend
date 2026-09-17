import pytest
from pydantic import ValidationError

from app.schemas.v1.article import ArticleCreateRequest


class TestArticleValidationHelpersUnit:
    """Unit tests for article constraint validation rules."""

    def test_article_number_empty_raises_validation_error(self, valid_article_payload):
        payload = valid_article_payload.copy()
        payload["articleNumber"] = ""  # Min length is 1
        with pytest.raises(ValidationError) as exc:
            ArticleCreateRequest(**payload)
        assert "articleNumber" in str(exc.value)

    def test_article_name_too_long_raises_validation_error(self, valid_article_payload):
        payload = valid_article_payload.copy()
        payload["name"] = "A" * 151  # Max length is 150
        with pytest.raises(ValidationError) as exc:
            ArticleCreateRequest(**payload)
        assert "name" in str(exc.value)