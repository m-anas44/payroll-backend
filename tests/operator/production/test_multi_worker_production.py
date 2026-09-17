from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from app.schemas.index import WorkerStatus
from app.schemas.v1.production import (
    ProductionItemCreate,
    ProductionWorkerInput,
)
from app.services.v1.admin.production_service import production_service
from beanie import PydanticObjectId
from fastapi import HTTPException


class TestMultiWorkerProductionService:
    """Unit tests for Multi-Worker production entries and group tasks."""

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date")
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_id")
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_id")
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.production_service.worker_repository.get_worker_by_id")
    @patch("app.services.v1.admin.production_service.production_repository.find_existing_entry")
    async def test_build_group_task_equal_split_success(
        self,
        mock_find_existing,
        mock_get_worker,
        mock_get_dept,
        mock_get_article,
        mock_get_op,
        mock_get_rate,
        sample_admin_user,
    ):
        mock_find_existing.return_value = None

        mock_w1 = MagicMock()
        mock_w1.status = WorkerStatus.ACTIVE
        mock_w1.name = "Worker 1"

        mock_w2 = MagicMock()
        mock_w2.status = WorkerStatus.ACTIVE
        mock_w2.name = "Worker 2"

        mock_get_worker.side_effect = [mock_w1, mock_w2]
        mock_get_dept.return_value = MagicMock()
        mock_get_article.return_value = MagicMock()
        mock_get_op.return_value = MagicMock()

        mock_rate = MagicMock()
        mock_rate.id = PydanticObjectId()
        mock_rate.amount = 10.0
        mock_get_rate.return_value = mock_rate

        w1_id = PydanticObjectId()
        w2_id = PydanticObjectId()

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

        prod_date = datetime.now(timezone.utc)
        entry = await production_service._build_production_model(
            payload=payload,
            production_date=prod_date,
            current_user=sample_admin_user,
        )

        assert entry.is_group_task is True
        assert entry.total_group_quantity == 1000.0
        assert len(entry.workers) == 2
        assert entry.workers[0].quantity == 500.0
        assert entry.workers[0].earned_amount == 5000.0
        assert entry.workers[1].quantity == 500.0
        assert entry.workers[1].earned_amount == 5000.0
        assert entry.total_amount == 10000.0

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date")
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_id")
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_id")
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.production_service.worker_repository.get_worker_by_id")
    @patch("app.services.v1.admin.production_service.production_repository.find_existing_entry")
    async def test_build_group_task_custom_split_mismatch_raises_400(
        self,
        mock_find_existing,
        mock_get_worker,
        mock_get_dept,
        mock_get_article,
        mock_get_op,
        mock_get_rate,
        sample_admin_user,
    ):
        mock_find_existing.return_value = None

        mock_w1 = MagicMock(status=WorkerStatus.ACTIVE, name="Worker 1")
        mock_w2 = MagicMock(status=WorkerStatus.ACTIVE, name="Worker 2")
        mock_get_worker.side_effect = [mock_w1, mock_w2]
        mock_get_dept.return_value = MagicMock()
        mock_get_article.return_value = MagicMock()
        mock_get_op.return_value = MagicMock()

        mock_rate = MagicMock(id=PydanticObjectId(), amount=10.0)
        mock_get_rate.return_value = mock_rate

        w1_id = PydanticObjectId()
        w2_id = PydanticObjectId()

        payload = ProductionItemCreate(
            departmentId=PydanticObjectId(),
            articleId=PydanticObjectId(),
            operationId=PydanticObjectId(),
            isGroupTask=True,
            totalGroupQuantity=1000.0,
            splitMode="custom",
            workers=[
                ProductionWorkerInput(workerId=w1_id, quantity=400.0),
                ProductionWorkerInput(workerId=w2_id, quantity=400.0),  # Sum = 800 != 1000
            ],
        )

        with pytest.raises(HTTPException) as exc:
            await production_service._build_production_model(
                payload=payload,
                production_date=datetime.now(timezone.utc),
                current_user=sample_admin_user,
            )

        assert exc.value.status_code == 400
        assert "does not equal total group quantity" in exc.value.detail
