from app.schemas.v1.article import ArticleCreateRequest, ArticleUpdateRequest
from app.schemas.index import Status


class TestArticleRequestSchemaUnit:
    """Unit tests for Article request schema models."""

    def test_article_create_schema_instantiation(self, valid_article_payload):
        req = ArticleCreateRequest(**valid_article_payload)
        assert req.article_number == "ART-001"
        assert req.name == "Men Denim Jacket"
        assert req.status == Status.ACTIVE

    def test_article_update_schema_partial_instantiation(self):
        req = ArticleUpdateRequest(name="Updated Jacket")
        assert req.name == "Updated Jacket"
        assert req.article_number is None
        assert req.status is None