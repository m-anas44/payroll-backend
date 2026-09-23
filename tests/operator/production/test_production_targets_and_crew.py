from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

from app.schemas.index import WorkerStatus
from app.schemas.v1.production import (
    ProductionBatchCreateRequest,
    ProductionCreateRequest,
    ProductionItemCreate,
    ProductionWorkerInput,
)
from app.services.v1.admin.production_service import production_service
from beanie import PydanticObjectId
from fastapi import HTTPException
import pytest


class TestCrewSizeAndTargetValidation:
    """Unit tests for Crew Size Invariance and Strict Monthly Target Enforcement."""

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_identifier")
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_identifier")
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date")
    @patch("app.services.v1.admin.production_service.production_target_repository.get_target_by_article_and_month")
    async def test_single_worker_operation_rejects_group_task(
        self,
        mock_get_target,
        mock_get_rate,
        mock_get_op,
        mock_get_art,
        mock_get_dept,
        sample_admin_user,
    ):
        mock_dept = MagicMock(id=PydanticObjectId())
        mock_get_dept.return_value = mock_dept
        mock_art = MagicMock(id=PydanticObjectId(), article_number="ART-100")
        mock_get_art.return_value = mock_art

        # Operation requires exactly 1 worker
        mock_op = MagicMock(id=PydanticObjectId(), name="Single Op", required_workers=1)
        mock_get_op.return_value = mock_op

        mock_rate = MagicMock(id=PydanticObjectId(), amount=Decimal("15.00"))
        mock_get_rate.return_value = mock_rate
        mock_get_target.return_value = None

        # Attempting to submit as group task with 2 workers
        req = ProductionCreateRequest(
            departmentPublicId="dept_1",
            articlePublicId="art_1",
            operationPublicId="op_1",
            productionDate=datetime.now(timezone.utc),
            isGroupTask=True,
            totalGroupQuantity=Decimal("100"),
            workers=[
                ProductionWorkerInput(workerPublicId="wrk_1"),
                ProductionWorkerInput(workerPublicId="wrk_2"),
            ],
        )

        with pytest.raises(HTTPException) as exc:
            await production_service.create_entry(req, sample_admin_user)

        assert exc.value.status_code == 400
        assert "single-worker task and does not support group submissions" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_identifier")
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_identifier")
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date")
    @patch("app.services.v1.admin.production_service.production_target_repository.get_target_by_article_and_month")
    async def test_group_operation_requires_exact_crew_size(
        self,
        mock_get_target,
        mock_get_rate,
        mock_get_op,
        mock_get_art,
        mock_get_dept,
        sample_admin_user,
    ):
        mock_dept = MagicMock(id=PydanticObjectId())
        mock_get_dept.return_value = mock_dept
        mock_art = MagicMock(id=PydanticObjectId(), article_number="ART-200")
        mock_get_art.return_value = mock_art

        # Operation requires exactly 3 workers
        mock_op = MagicMock(id=PydanticObjectId(), name="Triple Crew Op", required_workers=3)
        mock_get_op.return_value = mock_op

        mock_rate = MagicMock(id=PydanticObjectId(), amount=Decimal("20.00"))
        mock_get_rate.return_value = mock_rate
        mock_get_target.return_value = None

        # Only 2 workers provided
        req = ProductionCreateRequest(
            departmentPublicId="dept_1",
            articlePublicId="art_1",
            operationPublicId="op_1",
            productionDate=datetime.now(timezone.utc),
            isGroupTask=True,
            totalGroupQuantity=Decimal("300"),
            workers=[
                ProductionWorkerInput(workerPublicId="wrk_1"),
                ProductionWorkerInput(workerPublicId="wrk_2"),
            ],
        )

        with pytest.raises(HTTPException) as exc:
            await production_service.create_entry(req, sample_admin_user)

        assert exc.value.status_code == 400
        assert "requires a group task with exactly 3 workers, but 2 were provided" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.production_service.department_repository.get_department_by_identifier")
    @patch("app.services.v1.admin.production_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.production_service.operation_repository.get_operation_by_identifier")
    @patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date")
    @patch("app.services.v1.admin.production_service.production_target_repository.get_target_by_article_and_month")
    @patch("app.services.v1.admin.production_service.production_repository.get_monthly_operation_production_total")
    async def test_strict_monthly_target_exceeded_raises_400(
        self,
        mock_get_monthly_total,
        mock_get_target,
        mock_get_rate,
        mock_get_op,
        mock_get_art,
        mock_get_dept,
        sample_admin_user,
    ):
        mock_dept = MagicMock(id=PydanticObjectId())
        mock_get_dept.return_value = mock_dept
        mock_art = MagicMock(id=PydanticObjectId(), article_number="ART-300")
        mock_get_art.return_value = mock_art

        mock_op = MagicMock(id=PydanticObjectId(), name="Cutting", required_workers=1)
        mock_get_op.return_value = mock_op

        mock_rate = MagicMock(id=PydanticObjectId(), amount=Decimal("12.00"))
        mock_get_rate.return_value = mock_rate

        # Strict target: 500 units max
        mock_target = MagicMock()
        mock_target.is_strict = True
        mock_target.target_quantity = Decimal("500")
        mock_get_target.return_value = mock_target

        # Already recorded: 450 units
        mock_get_monthly_total.return_value = Decimal("450")

        # Adding 100 units -> 550 > 500
        req = ProductionCreateRequest(
            departmentPublicId="dept_1",
            articlePublicId="art_1",
            operationPublicId="op_1",
            productionDate=datetime.now(timezone.utc),
            quantity=Decimal("100"),
            workerPublicId="wrk_1",
        )

        with pytest.raises(HTTPException) as exc:
            await production_service.create_entry(req, sample_admin_user)

        assert exc.value.status_code == 400
        assert "exceeds strict monthly target of 500" in exc.value.detail
