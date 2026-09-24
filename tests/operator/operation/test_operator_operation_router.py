from datetime import datetime, timezone
from unittest.mock import patch

import pytest
from app.core.security import get_current_operator_user
from app.schemas.index import Status
from app.schemas.v1.operation import OperationListResponse, OperationResponse
from fastapi import HTTPException


@pytest.fixture
def sample_operation_response():
    return OperationResponse(
        operation_public_id="op_test123",
        article_public_id="art_test123",
        department_public_id="dep_test123",
        name="Cutting Upper",
        code="CUT-01",
        required_workers=2,
        status=Status.ACTIVE,
        article_number="ART-100",
        department_name="Cutting",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


class TestOperatorOperationRouterIntegration:
    """Integration tests for GET /api/operator/operations."""

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.operation_router.operation_service.get_operations")
    async def test_operator_get_operations_success(
        self, mock_get_ops, app, client, sample_operator_user, sample_operation_response
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_ops.return_value = OperationListResponse(
            total=1,
            page=1,
            limit=100,
            items=[sample_operation_response],
        )

        response = await client.get("/api/operator/operations?articlePublicId=art_test123")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["total"] == 1
        assert res_json["data"]["items"][0]["operationPublicId"] == "op_test123"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.operation_router.operation_service.get_operation_by_id")
    async def test_operator_get_operation_by_id_success(
        self, mock_get_op, app, client, sample_operator_user, sample_operation_response
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_op.return_value = sample_operation_response

        response = await client.get("/api/operator/operations/op_test123")

        assert response.status_code == 200
        res_json = response.json()
        assert res_json["success"] is True
        assert res_json["data"]["name"] == "Cutting Upper"
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    @patch("app.router.v1.operator.operation_router.operation_service.get_operation_by_id")
    async def test_operator_get_operation_not_found(
        self, mock_get_op, app, client, sample_operator_user
    ):
        app.dependency_overrides[get_current_operator_user] = lambda: sample_operator_user
        mock_get_op.side_effect = HTTPException(status_code=404, detail="Operation not found")

        response = await client.get("/api/operator/operations/op_nonexistent")

        assert response.status_code == 404
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_operator_operations_unauthenticated_raises_401(self, client):
        response = await client.get("/api/operator/operations")
        assert response.status_code == 401
