from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock, patch

from app.schemas.index import WorkerStatus
from app.schemas.v1.production import (
    ProductionItemCreate,
    ProductionWorkerInput,
)
from app.services.v1.admin.production_service import production_service
from beanie import PydanticObjectId
from fastapi import HTTPException
import pytest


class TestMultiWorkerProductionService:
    """Unit tests for Multi-Worker production entries and group tasks."""

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.production_target_repository.get_target_by_article_and_month")
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date")
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_identifier")
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_identifier")
    @patch("app.services.v1.admin.production_service.worker_repository.get_worker_by_identifier")
    @patch("app.services.v1.admin.production_service.production_repository.find_existing_entry")
    async def test_build_group_task_equal_split_success(
        self,
        mock_find_existing,
        mock_get_worker,
        mock_get_dept,
        mock_get_article,
        mock_get_op,
        mock_get_rate,
        mock_get_target,
        sample_admin_user,
    ):
        mock_find_existing.return_value = None

        mock_w1 = MagicMock()
        mock_w1.id = PydanticObjectId()
        mock_w1.status = WorkerStatus.ACTIVE
        mock_w1.name = "Worker 1"

        mock_w2 = MagicMock()
        mock_w2.id = PydanticObjectId()
        mock_w2.status = WorkerStatus.ACTIVE
        mock_w2.name = "Worker 2"

        mock_get_worker.side_effect = [mock_w1, mock_w2]
        mock_get_dept.return_value = MagicMock(id=PydanticObjectId())
        mock_get_article.return_value = MagicMock(id=PydanticObjectId(), article_number="ART-001")
        mock_get_op.return_value = MagicMock(id=PydanticObjectId(), name="Group Op", required_workers=2)

        mock_rate = MagicMock()
        mock_rate.id = PydanticObjectId()
        mock_rate.amount = Decimal("10.0")
        mock_get_rate.return_value = mock_rate
        mock_get_target.return_value = None

        payload = ProductionItemCreate(
            departmentPublicId="dept_1",
            articlePublicId="art_1",
            operationPublicId="op_1",
            isGroupTask=True,
            totalGroupQuantity=Decimal("1000.0"),
            splitMode="equal",
            workers=[
                ProductionWorkerInput(workerPublicId="wrk_1"),
                ProductionWorkerInput(workerPublicId="wrk_2"),
            ],
        )

        prod_date = datetime.now(timezone.utc)
        entry = await production_service._build_production_model(
            payload=payload,
            production_date=prod_date,
            current_user=sample_admin_user,
        )

        assert entry.is_group_task is True
        assert entry.total_group_quantity == Decimal("1000.0")
        assert len(entry.workers) == 2
        assert entry.workers[0].quantity == Decimal("500.0")
        assert entry.workers[0].earned_amount == Decimal("5000.0")
        assert entry.workers[1].quantity == Decimal("500.0")
        assert entry.workers[1].earned_amount == Decimal("5000.0")
        assert entry.total_amount == Decimal("10000.0")

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.production_target_repository.get_target_by_article_and_month")
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date")
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_identifier")
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_identifier")
    @patch("app.services.v1.admin.production_service.worker_repository.get_worker_by_identifier")
    @patch("app.services.v1.admin.production_service.production_repository.find_existing_entry")
    async def test_build_group_task_custom_split_mismatch_raises_400(
        self,
        mock_find_existing,
        mock_get_worker,
        mock_get_dept,
        mock_get_article,
        mock_get_op,
        mock_get_rate,
        mock_get_target,
        sample_admin_user,
    ):
        mock_find_existing.return_value = None

        mock_w1 = MagicMock(id=PydanticObjectId(), status=WorkerStatus.ACTIVE, name="Worker 1")
        mock_w2 = MagicMock(id=PydanticObjectId(), status=WorkerStatus.ACTIVE, name="Worker 2")
        mock_get_worker.side_effect = [mock_w1, mock_w2]
        mock_get_dept.return_value = MagicMock(id=PydanticObjectId())
        mock_get_article.return_value = MagicMock(id=PydanticObjectId(), article_number="ART-001")
        mock_get_op.return_value = MagicMock(id=PydanticObjectId(), name="Group Op", required_workers=2)

        mock_rate = MagicMock(id=PydanticObjectId(), amount=Decimal("10.0"))
        mock_get_rate.return_value = mock_rate
        mock_get_target.return_value = None

        payload = ProductionItemCreate(
            departmentPublicId="dept_1",
            articlePublicId="art_1",
            operationPublicId="op_1",
            isGroupTask=True,
            totalGroupQuantity=Decimal("1000.0"),
            splitMode="custom",
            workers=[
                ProductionWorkerInput(workerPublicId="wrk_1", quantity=Decimal("400.0")),
                ProductionWorkerInput(workerPublicId="wrk_2", quantity=Decimal("400.0")),  # Sum = 800 != 1000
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
