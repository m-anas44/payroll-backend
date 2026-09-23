from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

from app.schemas.index import WorkerStatus
from app.schemas.v1.production import ProductionItemCreate, ProductionWorkerInput
from app.services.v1.admin.production_service import production_service
from beanie import PydanticObjectId
from fastapi import HTTPException
import pytest


class TestDuplicateProductionHandling:

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.production_target_repository.get_target_by_article_and_month", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.production_repository.find_existing_entry", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.worker_repository.get_worker_by_identifier", new_callable=AsyncMock)
    async def test_duplicate_single_worker_raises_400(
        self,
        mock_get_worker,
        mock_find_existing,
        mock_get_dept,
        mock_get_article,
        mock_get_op,
        mock_get_rate,
        mock_get_target,
        sample_admin_user,
    ):
        mock_dept = MagicMock(id=PydanticObjectId())
        mock_get_dept.return_value = mock_dept

        mock_article = MagicMock(id=PydanticObjectId(), article_number="ART-001")
        mock_get_article.return_value = mock_article

        mock_op = MagicMock(id=PydanticObjectId(), name="Stitching", required_workers=1)
        mock_get_op.return_value = mock_op

        mock_get_rate.return_value = MagicMock(id=PydanticObjectId(), amount=Decimal("25.50"))
        mock_get_target.return_value = None

        mock_worker = MagicMock(id=PydanticObjectId(), status=WorkerStatus.ACTIVE)
        mock_worker.name = "Nayab Worker"
        mock_get_worker.return_value = mock_worker

        mock_find_existing.return_value = MagicMock()

        payload = ProductionItemCreate(
            workerPublicId="wrk_nayab",
            departmentPublicId="dept_stitch",
            articlePublicId="art_001",
            operationPublicId="op_stitch",
            quantity=Decimal("500.0"),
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
    @patch("app.services.v1.admin.production_service.production_target_repository.get_target_by_article_and_month", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_identifier", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.production_repository.find_existing_entry", new_callable=AsyncMock)
    @patch("app.services.v1.admin.production_service.worker_repository.get_worker_by_identifier", new_callable=AsyncMock)
    async def test_duplicate_group_worker_raises_400(
        self,
        mock_get_worker,
        mock_find_existing,
        mock_get_dept,
        mock_get_article,
        mock_get_op,
        mock_get_rate,
        mock_get_target,
        sample_admin_user,
    ):
        mock_dept = MagicMock(id=PydanticObjectId())
        mock_get_dept.return_value = mock_dept

        mock_article = MagicMock(id=PydanticObjectId(), article_number="ART-001")
        mock_get_article.return_value = mock_article

        mock_op = MagicMock(id=PydanticObjectId(), required_workers=2)
        mock_op.name = "Group Operation"
        mock_get_op.return_value = mock_op

        mock_get_rate.return_value = MagicMock(id=PydanticObjectId(), amount=Decimal("25.50"))
        mock_get_target.return_value = None

        w1_id = PydanticObjectId()
        w2_id = PydanticObjectId()

        mock_w1 = MagicMock(id=w1_id, status=WorkerStatus.ACTIVE)
        mock_w1.name = "Worker 1"
        mock_w2 = MagicMock(id=w2_id, status=WorkerStatus.ACTIVE)
        mock_w2.name = "Worker 2"
        mock_get_worker.side_effect = lambda wid: mock_w1 if wid == "wrk_1" else mock_w2

        # Return existing record when checking worker 2
        async def async_find_existing(**kwargs):
            return MagicMock() if kwargs.get("worker_id") == w2_id else None

        mock_find_existing.side_effect = async_find_existing

        payload = ProductionItemCreate(
            departmentPublicId="dept_stitch",
            articlePublicId="art_001",
            operationPublicId="op_group",
            isGroupTask=True,
            totalGroupQuantity=Decimal("1000.0"),
            splitMode="equal",
            workers=[
                ProductionWorkerInput(workerPublicId="wrk_1"),
                ProductionWorkerInput(workerPublicId="wrk_2"),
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
