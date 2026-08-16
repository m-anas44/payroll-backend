import pytest
from unittest.mock import patch

from app.core.security import get_current_admin_user
from app.schemas.v1.article import ArticleListResponse


class TestCreateArticleEndpointIntegration:
    """Integration tests for POST /api/admin/articles."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.article_router.article_service.create_article")
    async def test_create_article_route_as_admin_success(
        self, mock_service_create, app, client, mock_admin_user, valid_article_payload, sample_article_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_create.return_value = sample_article_response

        response = await client.post("/api/admin/articles", json=valid_article_payload)

        assert response.status_code == 201
        data = response.json()
        assert data["articleNumber"] == "ART-001"
        assert data["name"] == "Men Denim Jacket"


class TestGetArticlesEndpointIntegration:
    """Integration tests for GET /api/admin/articles."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.article_router.article_service.get_articles")
    async def test_get_articles_list_route_success(
        self, mock_service_get_all, app, client, mock_admin_user, sample_article_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_all.return_value = ArticleListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_article_response],
        )

        response = await client.get("/api/admin/articles?search=denim")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["articleNumber"] == "ART-001"


class TestGetArticleByIdEndpointIntegration:
    """Integration tests for GET /api/admin/articles/{id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.article_router.article_service.get_article_by_id")
    async def test_get_article_by_id_route_success(
        self, mock_service_get_id, app, client, mock_admin_user, sample_article_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_id.return_value = sample_article_response

        response = await client.get("/api/admin/articles/60c72b2f9b1d8b2a3c8e4f77")

        assert response.status_code == 200
        assert response.json()["_id"] == "60c72b2f9b1d8b2a3c8e4f77"


class TestUpdateArticleEndpointIntegration:
    """Integration tests for PUT /api/admin/articles/{id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.article_router.article_service.update_article")
    async def test_update_article_route_success(
        self, mock_service_update, app, client, mock_admin_user, sample_article_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_update.return_value = sample_article_response

        response = await client.put(
            "/api/admin/articles/60c72b2f9b1d8b2a3c8e4f77",
            json={"name": "Updated Denim Jacket"},
        )

        assert response.status_code == 200


class TestDeleteArticleEndpointIntegration:
    """Integration tests for DELETE /api/admin/articles/{id}."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.article_router.article_service.delete_article")
    async def test_delete_article_route_success(
        self, mock_service_delete, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_delete.return_value = {"message": "Article 'ART-001' deleted successfully."}

        response = await client.delete("/api/admin/articles/60c72b2f9b1d8b2a3c8e4f77")

        assert response.status_code == 200
        assert "deleted successfully" in response.json()["message"]