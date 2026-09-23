from unittest.mock import patch

from app.core.security import get_current_admin_user
from app.schemas.v1.article import ArticleListResponse
from fastapi import HTTPException, status
import pytest


class TestArticleRouterIntegration:
    """Integration tests for /api/admin/articles."""

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.article_router.article_service.create_article")
    async def test_create_article_route_as_admin_success(
        self, mock_service_create, app, client, mock_admin_user, valid_article_payload, sample_article_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_create.return_value = sample_article_response

        response = await client.post("/api/admin/articles", json=valid_article_payload)

        assert response.status_code == status.HTTP_201_CREATED
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["articleNumber"] == "ART-001"
        assert data["articlePublicId"] == "art_test12345678901234567"
        assert "_id" not in data
        assert "id" not in data
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.article_router.article_service.create_article")
    async def test_create_article_duplicate_raises_400(
        self, mock_service_create, app, client, mock_admin_user, valid_article_payload
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_create.side_effect = HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Article with number 'ART-001' already exists."
        )

        response = await client.post("/api/admin/articles", json=valid_article_payload)

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        res_json = response.json()
        assert "already exists" in (res_json.get("message") or res_json.get("detail", ""))
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_create_article_invalid_payload_raises_422(self, app, client, mock_admin_user):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user

        response = await client.post("/api/admin/articles", json={"articleNumber": ""})
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        app.dependency_overrides.clear()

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

        assert response.status_code == status.HTTP_200_OK
        res_json = response.json()
        assert res_json["success"] is True
        data = res_json["data"]
        assert data["total"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["articleNumber"] == "ART-001"
        assert data["items"][0]["articlePublicId"] == "art_test12345678901234567"
        assert "_id" not in data["items"][0]
        assert "id" not in data["items"][0]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.article_router.article_service.get_article_by_id")
    async def test_get_article_by_id_route_success(
        self, mock_service_get_id, app, client, mock_admin_user, sample_article_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_id.return_value = sample_article_response

        response = await client.get("/api/admin/articles/art_test12345678901234567")

        assert response.status_code == status.HTTP_200_OK
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["articlePublicId"] == "art_test12345678901234567"
        assert "_id" not in res_json["data"]
        assert "id" not in res_json["data"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.article_router.article_service.get_article_by_id")
    async def test_get_article_by_id_not_found_raises_404(
        self, mock_service_get_id, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_get_id.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Article 'art_unknown' not found."
        )

        response = await client.get("/api/admin/articles/art_unknown")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.article_router.article_service.update_article")
    async def test_update_article_route_success(
        self, mock_service_update, app, client, mock_admin_user, sample_article_response
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_update.return_value = sample_article_response

        response = await client.put(
            "/api/admin/articles/art_test12345678901234567",
            json={"name": "Updated Denim Jacket"},
        )

        assert response.status_code == status.HTTP_200_OK
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["articlePublicId"] == "art_test12345678901234567"
        assert "_id" not in res_json["data"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.article_router.article_service.update_article")
    async def test_update_article_not_found_raises_404(
        self, mock_service_update, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_update.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Article not found."
        )

        response = await client.put(
            "/api/admin/articles/art_unknown",
            json={"name": "Updated Jacket"},
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.article_router.article_service.delete_article")
    async def test_delete_article_route_success(
        self, mock_service_delete, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_delete.return_value = {"message": "Article 'ART-001' deleted successfully."}

        response = await client.delete("/api/admin/articles/art_test12345678901234567")

        assert response.status_code == status.HTTP_200_OK
        res_json = response.json()
        assert res_json["success"] is True
        assert "deleted successfully" in res_json["data"]["message"]
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.admin.article_router.article_service.delete_article")
    async def test_delete_article_not_found_raises_404(
        self, mock_service_delete, app, client, mock_admin_user
    ):
        app.dependency_overrides[get_current_admin_user] = lambda: mock_admin_user
        mock_service_delete.side_effect = HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Article not found."
        )

        response = await client.delete("/api/admin/articles/art_unknown")

        assert response.status_code == status.HTTP_404_NOT_FOUND
        app.dependency_overrides.clear()