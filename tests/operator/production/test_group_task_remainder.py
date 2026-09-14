from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from app.schemas.index import WorkerStatus
from app.schemas.v1.production import (
    ProductionBatchCreateRequest,
    ProductionItemCreate,
    ProductionWorkerInput,
)
from app.services.v1.admin.production_service import ProductionService
from beanie import PydanticObjectId


@pytest.mark.asyncio
async def test_group_task_remainder_split():
    service = ProductionService()
    
    mock_user = MagicMock()
    mock_user.id = PydanticObjectId()
    mock_user.role = "ADMIN"
    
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
                departmentId=dept_id,
                articleId=article_id,
                operationId=op_id,
                isGroupTask=True,
                totalGroupQuantity=Decimal(100),
                splitMode="equal",
                workers=[
                    ProductionWorkerInput(workerId=w1_id),
                    ProductionWorkerInput(workerId=w2_id),
                    ProductionWorkerInput(workerId=w3_id),
                ]
            )
        ]
    )
    
    with patch("app.services.v1.admin.production_service.worker_repository.get_workers_by_ids", new_callable=AsyncMock) as mock_get_workers, \
         patch("app.services.v1.admin.production_service.department_repository.get_departments_by_ids", new_callable=AsyncMock) as mock_get_depts, \
         patch("app.services.v1.admin.production_service.article_repository.get_articles_by_ids", new_callable=AsyncMock) as mock_get_articles, \
         patch("app.services.v1.admin.production_service.operation_repository.get_operations_by_ids", new_callable=AsyncMock) as mock_get_ops, \
         patch("app.services.v1.admin.production_service.production_repository.get_existing_entries_for_workers_on_date", new_callable=AsyncMock) as mock_existing, \
         patch("app.services.v1.admin.production_service.production_repository.create_entries_batch", new_callable=AsyncMock) as mock_create_batch, \
         patch("app.services.v1.admin.production_service.rate_repository.get_effective_rate_on_date", new_callable=AsyncMock) as mock_rate:
        
        # Mocks
        mock_w1 = MagicMock(id=w1_id, status=WorkerStatus.ACTIVE)
        mock_w2 = MagicMock(id=w2_id, status=WorkerStatus.ACTIVE)
        mock_w3 = MagicMock(id=w3_id, status=WorkerStatus.ACTIVE)
        mock_get_workers.return_value = [mock_w1, mock_w2, mock_w3]
        
        mock_get_depts.return_value = [MagicMock(id=dept_id)]
        mock_get_articles.return_value = [MagicMock(id=article_id)]
        mock_get_ops.return_value = [MagicMock(id=op_id)]
        mock_existing.return_value = []
        
        mock_rate_obj = MagicMock()
        mock_rate_obj.id = PydanticObjectId()
        mock_rate_obj.amount = Decimal("10.00")
        mock_rate.return_value = mock_rate_obj
        
        mock_create_batch.side_effect = lambda x: x
        
        # Execute
        batch_res, _ = await service.create_batch_entries(payload, mock_user)
        
        # Verify
        print(f"DEBUG ERRORS: {batch_res.errors}")
        assert len(batch_res.created_entries) == 1
        entry = batch_res.created_entries[0]
        
        # 100 / 3 = 33.3333, 33.3333, 33.3334
        assert entry.workers[0].quantity == Decimal("33.3333")
        assert entry.workers[1].quantity == Decimal("33.3333")
        assert entry.workers[2].quantity == Decimal("33.3334")
        
        # Total should exactly match original total
        total = sum([w.quantity for w in entry.workers])
        assert total == Decimal(100)
