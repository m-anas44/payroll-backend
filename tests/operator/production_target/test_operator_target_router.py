from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import patch

import pytest
from app.core.security import get_current_operator_user
from app.schemas.v1.production_target import (
    MonthlyTargetListResponse,
    MonthlyTargetResponse,
)


@pytest.fixture
def sample_target_response():
    return MonthlyTargetResponse(
        target_public_id="tar_target12345",
        article_public_id="art_prodtarget01",
        article_number="ART-999",
        article_name="Target Sneaker",
        year=2026,
        month=9,
        target_quantity=Decimal("1500.00"),
        is_strict=True,
        notes="Target notes",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


class TestOperatorTargetRouterIntegration:
    """Integration tests for operator targets access (/api/operator/targets)."""

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.production_target_router.production_target_service.get_targets")
    async def test_operator_list_targets_success(
        self, mock_get_targets, app, client, sample_operator_user, sample_target_response
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_targets.return_value = MonthlyTargetListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_target_response],
        )

        response = await client.get("/api/operator/targets?year=2026&month=9")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["total"] == 1
        assert len(res_json["data"]["items"]) == 1
        assert res_json["data"]["items"][0]["targetPublicId"] == "tar_target12345"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.production_target_router.production_target_service.get_target_by_id")
    async def test_operator_get_target_by_id_success(
        self, mock_get_id, app, client, sample_operator_user, sample_target_response
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_id.return_value = sample_target_response

        response = await client.get("/api/operator/targets/tar_target12345")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["targetPublicId"] == "tar_target12345"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_operator_targets_unauthenticated_raises_401(self, client):
        response = await client.get("/api/operator/targets")
        assert response.status_code == 401
