import pytest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
from beanie import PydanticObjectId
from fastapi import HTTPException

from app.schemas.v1.production import ProductionItemCreate, ProductionWorkerInput
from app.schemas.index import WorkerStatus
from app.services.v1.production_service import production_service


class TestDuplicateProductionHandling:

    @pytest.mark.asyncio
    @patch("app.services.v1.production_service.production_repository.find_existing_entry")
    @patch("app.services.v1.production_service.worker_repository.get_worker_by_id")
    async def test_duplicate_single_worker_raises_400(
        self,
        mock_get_worker,
        mock_find_existing,
        sample_admin_user,
    ):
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
    @patch("app.services.v1.production_service.production_repository.find_existing_entry")
    @patch("app.services.v1.production_service.worker_repository.get_worker_by_id")
    async def test_duplicate_group_worker_raises_400(
        self,
        mock_get_worker,
        mock_find_existing,
        sample_admin_user,
    ):
        mock_w1 = MagicMock(status=WorkerStatus.ACTIVE, name="Worker 1")
        mock_w2 = MagicMock(status=WorkerStatus.ACTIVE, name="Worker 2")
        mock_get_worker.side_effect = [mock_w1, mock_w2]

        # Return existing record when checking worker 2
        mock_find_existing.side_effect = [None, MagicMock()]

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

        with pytest.raises(HTTPException) as exc:
            await production_service._build_production_model(
                payload=payload,
                production_date=datetime.now(timezone.utc),
                current_user=sample_admin_user,
            )

        assert exc.value.status_code == 400
        assert "already exists for worker 'Worker 2'" in exc.value.detail
