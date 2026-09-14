from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from app.schemas.index import WorkerStatus
from app.schemas.v1.production import ProductionItemCreate, ProductionWorkerInput
from app.services.v1.admin.production_service import production_service
from beanie import PydanticObjectId
from fastapi import HTTPException


class TestDuplicateProductionHandling:

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date")
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_id")
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_id")
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.production_service.production_repository.find_existing_entry")
    @patch("app.services.v1.admin.production_service.worker_repository.get_worker_by_id")
    async def test_duplicate_single_worker_raises_400(
        self,
        mock_get_worker,
        mock_find_existing,
        mock_get_dept,
        mock_get_article,
        mock_get_op,
        mock_get_rate,
        sample_admin_user,
    ):
        mock_get_dept.return_value = MagicMock()
        mock_get_article.return_value = MagicMock()
        mock_get_op.return_value = MagicMock()
        mock_get_rate.return_value = MagicMock(amount=Decimal("25.50"))

        mock_worker = MagicMock(status=WorkerStatus.ACTIVE, name="Nayab Worker")
        mock_get_worker.return_value = mock_worker

        # Existing entry simulation
        mock_existing = MagicMock()
        mock_find_existing.return_value = mock_existing

        w_id = PydanticObjectId()
        payload = ProductionItemCreate(
            workerId=w_id,
            departmentId=PydanticObjectId(),
            articleId=PydanticObjectId(),
            operationId=PydanticObjectId(),
            quantity=500.0,
        )

        with pytest.raises(HTTPException) as exc:
            await production_service._build_production_model(
                payload=payload,
                production_date=datetime.now(timezone.utc),
                current_user=sample_admin_user,
            )

        assert exc.value.status_code == 400
        assert "already exists for worker" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date")
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_id")
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_id")
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.production_service.production_repository.find_existing_entry")
    @patch("app.services.v1.admin.production_service.worker_repository.get_worker_by_id")
    async def test_duplicate_group_worker_raises_400(
        self,
        mock_get_worker,
        mock_find_existing,
        mock_get_dept,
        mock_get_article,
        mock_get_op,
        mock_get_rate,
        sample_admin_user,
    ):
        mock_get_dept.return_value = MagicMock()
        mock_get_article.return_value = MagicMock()
        mock_get_op.return_value = MagicMock()
        mock_get_rate.return_value = MagicMock(amount=Decimal("25.50"))

        w1_id = PydanticObjectId()
        w2_id = PydanticObjectId()

        mock_w1 = MagicMock(status=WorkerStatus.ACTIVE, name="Worker 1")
        mock_w2 = MagicMock(status=WorkerStatus.ACTIVE, name="Worker 2")
        mock_get_worker.side_effect = lambda wid: mock_w1 if wid == w1_id else mock_w2

        # Return existing record when checking worker 2
        mock_find_existing.side_effect = lambda **kwargs: MagicMock() if kwargs.get("worker_id") == w2_id else None

        payload = ProductionItemCreate(
            departmentId=PydanticObjectId(),
            articleId=PydanticObjectId(),
            operationId=PydanticObjectId(),
            isGroupTask=True,
            totalGroupQuantity=1000.0,
            splitMode="equal",
            workers=[
                ProductionWorkerInput(workerId=w1_id),
                ProductionWorkerInput(workerId=w2_id),
            ],
        )

        with pytest.raises(HTTPException) as exc:
            await production_service._build_production_model(
                payload=payload,
                production_date=datetime.now(timezone.utc),
                current_user=sample_admin_user,
            )

        assert exc.value.status_code == 400
        assert "already exists for worker 'Worker 2'" in exc.value.detail
