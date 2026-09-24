from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import patch

import pytest
from app.core.security import get_current_operator_user
from app.schemas.index import RateStatus
from app.schemas.v1.rate import RateListResponse, RateResponse
from fastapi import HTTPException


@pytest.fixture
def sample_rate_response():
    return RateResponse(
        rate_public_id="rat_test123",
        article_public_id="art_test123",
        operation_public_id="op_test123",
        amount=Decimal("15.50"),
        effective_from=datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc),
        status=RateStatus.ACTIVE,
        article_number="ART-100",
        operation_name="Cutting Upper",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


class TestOperatorRateRouterIntegration:
    """Integration tests for operator rates endpoints (/api/operator/rates)."""

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.rate_router.rate_service.get_rates")
    async def test_operator_get_rates_success(
        self, mock_get_rates, app, client, sample_operator_user, sample_rate_response
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_rates.return_value = RateListResponse(
            total=1,
            page=1,
            limit=20,
            items=[sample_rate_response],
        )

        response = await client.get("/api/operator/rates?articleId=art_test123")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["total"] == 1
        assert res_json["data"]["items"][0]["ratePublicId"] == "rat_test123"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.rate_router.rate_service.get_effective_rate")
    async def test_operator_get_effective_rate_success(
        self, mock_get_effective, app, client, sample_operator_user, sample_rate_response
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_effective.return_value = sample_rate_response

        response = await client.get("/api/operator/rates/effective?articleId=art_test123&operationId=op_test123")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["amount"] == "15.50"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.rate_router.rate_service.get_rate_by_id")
    async def test_operator_get_rate_by_id_success(
        self, mock_get_rate, app, client, sample_operator_user, sample_rate_response
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_rate.return_value = sample_rate_response

        response = await client.get("/api/operator/rates/rat_test123")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["ratePublicId"] == "rat_test123"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.rate_router.rate_service.get_rate_by_id")
    async def test_operator_get_rate_by_id_not_found(
        self, mock_get_rate, app, client, sample_operator_user
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_rate.side_effect = HTTPException(status_code=404, detail="Rate not found")

        response = await client.get("/api/operator/rates/rat_nonexistent")

        assert response.status_code == 404
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_operator_rates_unauthenticated_raises_401(self, client):
        response = await client.get("/api/operator/rates?articleId=art_1")
        assert response.status_code == 401
