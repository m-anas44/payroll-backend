from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from app.schemas.v1.production_target import (
    MonthlyTargetCreateRequest,
    MonthlyTargetUpdateRequest,
)
from app.services.v1.admin.production_target_service import (
    production_target_service,
)


class TestProductionTargetServiceUnit:
    """Unit tests for ProductionTargetService business logic."""

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_target_service.article_repository.get_article_by_identifier")
    async def test_create_target_article_not_found_raises_404(
        self, mock_get_article, valid_target_create_payload, sample_admin_user
    ):
        mock_get_article.return_value = None
        req = MonthlyTargetCreateRequest(**valid_target_create_payload)

        with pytest.raises(HTTPException) as exc:
            await production_target_service.create_target(req, sample_admin_user)

        assert exc.value.status_code == 404
        assert "not found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_target_service.production_target_repository.get_target_by_article_and_month")
    @patch("app.services.v1.admin.production_target_service.article_repository.get_article_by_identifier")
    async def test_create_target_duplicate_raises_409(
        self,
        mock_get_article,
        mock_get_existing,
        valid_target_create_payload,
        sample_target_article,
        sample_target_document,
        sample_admin_user,
    ):
        mock_get_article.return_value = sample_target_article
        mock_get_existing.return_value = sample_target_document
        req = MonthlyTargetCreateRequest(**valid_target_create_payload)

        with pytest.raises(HTTPException) as exc:
            await production_target_service.create_target(req, sample_admin_user)

        assert exc.value.status_code == 409
        assert "already exists" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_target_service.production_target_repository.create_target")
    @patch("app.services.v1.admin.production_target_service.production_target_repository.get_target_by_article_and_month")
    @patch("app.services.v1.admin.production_target_service.article_repository.get_article_by_identifier")
    async def test_create_target_success(
        self,
        mock_get_article,
        mock_get_existing,
        mock_create,
        valid_target_create_payload,
        sample_target_article,
        sample_target_document,
        sample_admin_user,
    ):
        mock_get_article.return_value = sample_target_article
        mock_get_existing.return_value = None
        mock_create.return_value = sample_target_document
        req = MonthlyTargetCreateRequest(**valid_target_create_payload)

        res = await production_target_service.create_target(req, sample_admin_user)

        assert res.target_public_id == sample_target_document.target_public_id
        assert res.article_public_id == sample_target_article.article_public_id
        assert res.target_quantity == Decimal("1500.00")
        assert res.year == 2026
        assert res.month == 9

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_target_service.production_target_repository.get_target_by_identifier")
    async def test_get_target_by_id_not_found_raises_404(self, mock_get_target):
        mock_get_target.return_value = None

        with pytest.raises(HTTPException) as exc:
            await production_target_service.get_target_by_id("tar_nonexistent")

        assert exc.value.status_code == 404
        assert "not found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_target_service.article_repository.get_article_by_id")
    @patch("app.services.v1.admin.production_target_service.production_target_repository.get_target_by_identifier")
    async def test_get_target_by_id_success(
        self, mock_get_target, mock_get_article, sample_target_document, sample_target_article
    ):
        mock_get_target.return_value = sample_target_document
        mock_get_article.return_value = sample_target_article

        res = await production_target_service.get_target_by_id(sample_target_document.target_public_id)

        assert res.target_public_id == sample_target_document.target_public_id
        assert res.article_number == sample_target_article.article_number

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_target_service.article_repository.get_article_by_id")
    @patch("app.services.v1.admin.production_target_service.production_target_repository.update_target")
    @patch("app.services.v1.admin.production_target_service.production_target_repository.get_target_by_identifier")
    async def test_update_target_success(
        self, mock_get_target, mock_update, mock_get_article, sample_target_document, sample_target_article
    ):
        mock_get_target.return_value = sample_target_document
        sample_target_document.target_quantity = Decimal("1800.00")
        mock_update.return_value = sample_target_document
        mock_get_article.return_value = sample_target_article

        req = MonthlyTargetUpdateRequest(targetQuantity=Decimal("1800.00"), isStrict=False)
        res = await production_target_service.update_target(sample_target_document.target_public_id, req)

        assert res.target_quantity == Decimal("1800.00")

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_target_service.production_target_repository.delete_target")
    @patch("app.services.v1.admin.production_target_service.production_target_repository.get_target_by_identifier")
    async def test_delete_target_success(self, mock_get_target, mock_delete, sample_target_document):
        mock_get_target.return_value = sample_target_document
        mock_delete.return_value = None

        res = await production_target_service.delete_target(sample_target_document.target_public_id)

        assert "deleted successfully" in res["message"]
