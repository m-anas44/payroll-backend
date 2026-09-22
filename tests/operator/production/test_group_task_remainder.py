from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

from app.schemas.index import WorkerStatus
from app.schemas.v1.production import (
    ProductionBatchCreateRequest,
    ProductionItemCreate,
    ProductionWorkerInput,
)
from app.services.v1.admin.production_service import ProductionService
from beanie import PydanticObjectId
import pytest


@pytest.mark.asyncio
async def test_group_task_remainder_split():
    service = ProductionService()

    from app.schemas.index import UserRole
    mock_user = MagicMock()
    mock_user.id = PydanticObjectId()
    mock_user.name = "Admin User"
    mock_user.email = "admin@example.com"
    mock_user.role = UserRole.ADMIN

    w1_id = PydanticObjectId()
    w2_id = PydanticObjectId()
    w3_id = PydanticObjectId()

    dept_id = PydanticObjectId()
    article_id = PydanticObjectId()
    op_id = PydanticObjectId()

    payload = ProductionBatchCreateRequest(
        production_date=datetime.now(timezone.utc),
        items=[
            ProductionItemCreate(
                departmentPublicId="dept_1",
                articlePublicId="art_1",
                operationPublicId="op_1",
                isGroupTask=True,
                totalGroupQuantity=Decimal(100),
                splitMode="equal",
                workers=[
                    ProductionWorkerInput(workerPublicId="wrk_1"),
                    ProductionWorkerInput(workerPublicId="wrk_2"),
                    ProductionWorkerInput(workerPublicId="wrk_3"),
                ],
            )
        ],
    )

    with (
        patch(
            "app.services.v1.admin.production_service.worker_repository.get_workers_by_identifiers",
            new_callable=AsyncMock,
        ) as mock_get_workers,
        patch(
            "app.services.v1.admin.production_service.department_repository.get_departments_by_identifiers",
            new_callable=AsyncMock,
        ) as mock_get_depts,
        patch(
            "app.services.v1.admin.production_service.article_repository.get_articles_by_identifiers",
            new_callable=AsyncMock,
        ) as mock_get_articles,
        patch(
            "app.services.v1.admin.production_service.operation_repository.get_operations_by_identifiers",
            new_callable=AsyncMock,
        ) as mock_get_ops,
        patch(
            "app.services.v1.admin.production_service.production_target_repository.get_target_by_article_and_month",
            new_callable=AsyncMock,
        ) as mock_get_target,
        patch(
            "app.services.v1.admin.production_service.production_repository.get_existing_entries_for_workers_on_date",
            new_callable=AsyncMock,
        ) as mock_existing,
        patch(
            "app.services.v1.admin.production_service.production_repository.create_entries_batch",
            new_callable=AsyncMock,
        ) as mock_create_batch,
        patch(
            "app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date",
            new_callable=AsyncMock,
        ) as mock_rate,
        patch(
            "app.services.v1.admin.payroll_service.payroll_service.auto_reconcile_for_production",
            new_callable=AsyncMock,
        ),
    ):
        mock_w1 = MagicMock(id=w1_id, worker_public_id="wrk_1", status=WorkerStatus.ACTIVE)
        mock_w1.name = "W1"
        mock_w2 = MagicMock(id=w2_id, worker_public_id="wrk_2", status=WorkerStatus.ACTIVE)
        mock_w2.name = "W2"
        mock_w3 = MagicMock(id=w3_id, worker_public_id="wrk_3", status=WorkerStatus.ACTIVE)
        mock_w3.name = "W3"
        mock_get_workers.return_value = [mock_w1, mock_w2, mock_w3]

        mock_dept = MagicMock(id=dept_id, department_public_id="dept_1")
        mock_dept.name = "Dept 1"
        mock_get_depts.return_value = [mock_dept]

        mock_art = MagicMock(id=article_id, article_public_id="art_1")
        mock_art.article_number = "ART-1"
        mock_get_articles.return_value = [mock_art]

        mock_op = MagicMock(id=op_id, operation_public_id="op_1", required_workers=3)
        mock_op.name = "Op 1"
        mock_get_ops.return_value = [mock_op]

        mock_get_target.return_value = None
        mock_existing.return_value = []

        mock_rate_obj = MagicMock()
        mock_rate_obj.id = PydanticObjectId()
        mock_rate_obj.rate_public_id = "rate_1"
        mock_rate_obj.amount = Decimal("10.00")
        mock_rate.return_value = mock_rate_obj

        mock_create_batch.side_effect = lambda x: x

        # Execute
        batch_res, _ = await service.create_batch_entries(payload, mock_user)

        assert len(batch_res.created_entries) == 1
        entry = batch_res.created_entries[0]

        # 100 / 3 = 33.3333, 33.3333, 33.3334
        assert entry.workers[0].quantity == Decimal("33.3333")
        assert entry.workers[1].quantity == Decimal("33.3333")
        assert entry.workers[2].quantity == Decimal("33.3334")

        # Total should exactly match original total
        total = sum([w.quantity for w in entry.workers])
        assert total == Decimal(100)
