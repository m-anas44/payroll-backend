from pydantic import ValidationError

from app.schemas.v1.article import ArticleCreateRequest, ArticleUpdateRequest
import pytest


class TestArticleValidationHelpersUnit:
    """Unit tests for article constraint validation rules."""

    def test_article_number_empty_raises_validation_error(self, valid_article_payload):
        payload = valid_article_payload.copy()
        payload["articleNumber"] = ""  # Min length is 1
        with pytest.raises(ValidationError) as exc:
            ArticleCreateRequest(**payload)
        assert "articleNumber" in str(exc.value)

    def test_article_number_missing_raises_validation_error(self):
        with pytest.raises(ValidationError) as exc:
            ArticleCreateRequest()
        assert "articleNumber" in str(exc.value)

    def test_article_number_too_long_raises_validation_error(self, valid_article_payload):
        payload = valid_article_payload.copy()
        payload["articleNumber"] = "A" * 101  # Max length is 100
        with pytest.raises(ValidationError) as exc:
            ArticleCreateRequest(**payload)
        assert "articleNumber" in str(exc.value)

    def test_article_name_too_long_raises_validation_error(self, valid_article_payload):
        payload = valid_article_payload.copy()
        payload["name"] = "A" * 151  # Max length is 150
        with pytest.raises(ValidationError) as exc:
            ArticleCreateRequest(**payload)
        assert "name" in str(exc.value)

    def test_article_description_too_long_raises_validation_error(self, valid_article_payload):
        payload = valid_article_payload.copy()
        payload["description"] = "D" * 501  # Max length is 500
        with pytest.raises(ValidationError) as exc:
            ArticleCreateRequest(**payload)
        assert "description" in str(exc.value)

    def test_article_update_validations(self):
        with pytest.raises(ValidationError):
            ArticleUpdateRequest(articleNumber="")
        with pytest.raises(ValidationError):
            ArticleUpdateRequest(name="A" * 151)
        with pytest.raises(ValidationError):
            ArticleUpdateRequest(description="D" * 501)