from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from app.schemas.index import UserRole, WorkerStatus
from app.schemas.v1.production import ProductionCreateRequest
from app.services.v1.admin.production_service import production_service
from fastapi import HTTPException


class TestProductionServiceUnit:
    """Unit tests for ProductionService business logic."""

    @pytest.mark.asyncio
    async def test_create_entry_unauthorized_operator_department_raises_403(self, valid_production_payload, sample_admin_user):
        sample_admin_user.role = UserRole.OPERATOR
        sample_admin_user.department_ids = []  # No departments assigned
        req = ProductionCreateRequest(**valid_production_payload)

        with pytest.raises(HTTPException) as exc:
            await production_service.create_entry(req, sample_admin_user)

        assert exc.value.status_code == 403
        assert "not authorized" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date")
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_id")
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_id")
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.production_service.worker_repository.get_worker_by_id")
    async def test_create_entry_inactive_worker_raises_400(
        self,
        mock_get_worker,
        mock_get_dept,
        mock_get_article,
        mock_get_op,
        mock_get_rate,
        valid_production_payload,
        sample_admin_user,
    ):
        mock_get_dept.return_value = MagicMock()
        mock_get_article.return_value = MagicMock()
        mock_get_op.return_value = MagicMock()
        mock_get_rate.return_value = MagicMock(amount=Decimal("25.50"))

        mock_worker = MagicMock()
        mock_worker.status = WorkerStatus.INACTIVE
        mock_worker.name = "John Inactive"
        mock_get_worker.return_value = mock_worker

        sample_admin_user.department_ids = [MagicMock()]
        req = ProductionCreateRequest(**valid_production_payload)

        with pytest.raises(HTTPException) as exc:
            await production_service.create_entry(req, sample_admin_user)

        assert exc.value.status_code == 400
        assert "not currently active" in exc.value.detail