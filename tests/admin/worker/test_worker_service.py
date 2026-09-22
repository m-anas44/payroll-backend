from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from app.models.worker import Worker
from app.schemas.index import Gender, PoliceVerificationStatus, WorkerStatus
from app.schemas.v1.worker import (
    WorkerBatchCreateRequest,
    WorkerCreateRequest,
    WorkerUpdateRequest,
)
from app.services.v1.admin.worker_service import worker_service
from bson import ObjectId
from fastapi import HTTPException


class TestWorkerServiceUnit:
    """Comprehensive unit tests for WorkerService business logic and exception handling."""

    # -------------------------------------------------------------------------
    # _get_worker_model
    # -------------------------------------------------------------------------
    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.worker_repository.get_worker_by_identifier")
    async def test_get_worker_model_found(self, mock_get_by_id, sample_worker_document):
        mock_get_by_id.return_value = sample_worker_document
        res = await worker_service._get_worker_model("wor_test123")
        assert res == sample_worker_document

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.worker_repository.get_worker_by_identifier")
    async def test_get_worker_model_not_found_raises_404(self, mock_get_by_id):
        mock_get_by_id.return_value = None
        with pytest.raises(HTTPException) as exc:
            await worker_service._get_worker_model("wor_unknown")
        assert exc.value.status_code == 404
        assert "not found" in exc.value.detail.lower()

    # -------------------------------------------------------------------------
    # create_worker
    # -------------------------------------------------------------------------
    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.worker_repository.get_worker_by_cnic")
    async def test_create_worker_duplicate_cnic_raises_409(
        self, mock_get_cnic, valid_worker_payload, sample_worker_document
    ):
        mock_get_cnic.return_value = sample_worker_document
        req = WorkerCreateRequest(**valid_worker_payload)

        with pytest.raises(HTTPException) as exc:
            await worker_service.create_worker(req)

        assert exc.value.status_code == 409
        assert "already exists" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.worker_repository.get_worker_by_cnic")
    @patch("app.services.v1.admin.worker_service.department_repository.get_department_by_public_id")
    async def test_create_worker_nonexistent_department_raises_404(
        self, mock_get_dept, mock_get_cnic, valid_worker_payload
    ):
        mock_get_cnic.return_value = None
        mock_get_dept.return_value = None
        req = WorkerCreateRequest(**valid_worker_payload)

        with pytest.raises(HTTPException) as exc:
            await worker_service.create_worker(req)

        assert exc.value.status_code == 404
        assert "does not exist" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.worker_repository.create_worker")
    @patch("app.services.v1.admin.worker_service.department_repository.get_department_by_public_id")
    @patch("app.services.v1.admin.worker_service.worker_repository.get_worker_by_cnic")
    async def test_create_worker_success(
        self,
        mock_get_cnic,
        mock_get_dept,
        mock_repo_create,
        valid_worker_payload,
        sample_department_document,
        sample_worker_document,
    ):
        mock_get_cnic.return_value = None
        mock_get_dept.return_value = sample_department_document
        mock_repo_create.return_value = sample_worker_document

        req = WorkerCreateRequest(**valid_worker_payload)
        res = await worker_service.create_worker(req)

        assert res.worker_public_id == sample_worker_document.worker_public_id
        assert res.name == sample_worker_document.name
        assert res.department_public_id == sample_department_document.department_public_id
        assert res.department_name == sample_department_document.name
        assert res.formatted_cnic == "35202-1234567-1"
        mock_repo_create.assert_awaited_once()

    # -------------------------------------------------------------------------
    # create_workers_batch
    # -------------------------------------------------------------------------
    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.department_repository.get_departments_by_public_ids")
    @patch("app.services.v1.admin.worker_service.Worker.find")
    @patch("app.services.v1.admin.worker_service.Worker.insert_many")
    async def test_create_workers_batch_unit_success(
        self,
        mock_insert_many,
        mock_find,
        mock_get_depts,
        valid_worker_payload,
        sample_department_document,
    ):
        mock_find_query = MagicMock()
        mock_find_query.to_list = AsyncMock(return_value=[])
        mock_find.return_value = mock_find_query
        mock_get_depts.return_value = [sample_department_document]
        mock_insert_many.return_value = None

        payload = WorkerBatchCreateRequest(workers=[valid_worker_payload])
        res = await worker_service.create_workers_batch(payload)

        assert res.total_submitted == 1
        assert res.total_created == 1
        assert res.total_skipped == 0
        assert len(res.skipped_records) == 0
        mock_insert_many.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.department_repository.get_departments_by_public_ids")
    @patch("app.services.v1.admin.worker_service.Worker.find")
    @patch("app.services.v1.admin.worker_service.Worker.insert_many")
    async def test_create_workers_batch_skips_department_not_found(
        self, mock_insert_many, mock_find, mock_get_depts, valid_worker_payload
    ):
        mock_find_query = MagicMock()
        mock_find_query.to_list = AsyncMock(return_value=[])
        mock_find.return_value = mock_find_query
        # Dept lookup returns empty -> department doesn't exist
        mock_get_depts.return_value = []
        mock_insert_many.return_value = None

        payload = WorkerBatchCreateRequest(workers=[valid_worker_payload])
        res = await worker_service.create_workers_batch(payload)

        assert res.total_submitted == 1
        assert res.total_created == 0
        assert res.total_skipped == 1
        assert len(res.skipped_records) == 1
        assert "does not exist" in res.skipped_records[0].reason
        mock_insert_many.assert_not_called()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.department_repository.get_departments_by_public_ids")
    @patch("app.services.v1.admin.worker_service.Worker.find")
    @patch("app.services.v1.admin.worker_service.Worker.insert_many")
    async def test_create_workers_batch_skips_existing_db_and_intra_duplicate(
        self,
        mock_insert_many,
        mock_find,
        mock_get_depts,
        valid_worker_payload,
        sample_worker_document,
        sample_department_document,
    ):
        sample_worker_document.cnic = "3520212345671"
        mock_find_query = MagicMock()
        mock_find_query.to_list = AsyncMock(return_value=[sample_worker_document])
        mock_find.return_value = mock_find_query
        mock_get_depts.return_value = [sample_department_document]
        mock_insert_many.return_value = None

        item1 = dict(valid_worker_payload)  # exists in DB
        item2 = dict(valid_worker_payload, cnic="35202-9999999-9")  # fresh CNIC
        item3 = dict(valid_worker_payload, cnic="35202-9999999-9")  # duplicate of item2

        payload = WorkerBatchCreateRequest(workers=[item1, item2, item3])
        res = await worker_service.create_workers_batch(payload)

        assert res.total_submitted == 3
        assert res.total_created == 1
        assert res.total_skipped == 2
        assert any("already registered" in r.reason for r in res.skipped_records)
        assert any("Duplicate ID/CNIC" in r.reason for r in res.skipped_records)
        mock_insert_many.assert_awaited_once()

    # -------------------------------------------------------------------------
    # get_workers
    # -------------------------------------------------------------------------
    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.department_repository.get_department_by_public_id")
    async def test_get_workers_nonexistent_department_returns_empty(self, mock_get_dept):
        mock_get_dept.return_value = None
        res = await worker_service.get_workers(department_public_id="dep_nonexistent")

        assert res.total == 0
        assert len(res.items) == 0
        assert res.page == 1

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.department_repository.get_departments_by_ids")
    @patch("app.services.v1.admin.worker_service.worker_repository.count_workers")
    @patch("app.services.v1.admin.worker_service.worker_repository.get_workers")
    @patch("app.services.v1.admin.worker_service.department_repository.get_department_by_public_id")
    async def test_get_workers_filtered_by_department_success(
        self,
        mock_get_dept_by_pub_id,
        mock_repo_get_workers,
        mock_repo_count,
        mock_get_depts_by_ids,
        sample_worker_document,
        sample_department_document,
    ):
        mock_get_dept_by_pub_id.return_value = sample_department_document
        mock_repo_get_workers.return_value = [sample_worker_document]
        mock_repo_count.return_value = 1
        mock_get_depts_by_ids.return_value = [sample_department_document]

        res = await worker_service.get_workers(
            department_public_id="dep_test12345678901234567",
            status_filter=WorkerStatus.ACTIVE,
            police_verification=PoliceVerificationStatus.NO,
            search="Ali",
            page=1,
            limit=10,
        )

        assert res.total == 1
        assert len(res.items) == 1
        assert res.items[0].department_public_id == sample_department_document.department_public_id
        assert res.items[0].department_name == sample_department_document.name

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.department_repository.get_departments_by_ids")
    @patch("app.services.v1.admin.worker_service.worker_repository.count_workers")
    @patch("app.services.v1.admin.worker_service.worker_repository.get_workers")
    async def test_get_workers_pagination_limits(
        self,
        mock_repo_get_workers,
        mock_repo_count,
        mock_get_depts_by_ids,
        sample_worker_document,
        sample_department_document,
    ):
        mock_repo_get_workers.return_value = [sample_worker_document]
        mock_repo_count.return_value = 1
        mock_get_depts_by_ids.return_value = [sample_department_document]

        # Verify page < 1 clamps to 1, limit > 100 clamps to 100
        res = await worker_service.get_workers(page=0, limit=200)

        assert res.page == 1
        assert res.limit == 100
        mock_repo_get_workers.assert_awaited_once_with(
            status=None,
            department_id=None,
            police_verification=None,
            search=None,
            skip=0,
            limit=100,
        )

    # -------------------------------------------------------------------------
    # get_worker_by_id
    # -------------------------------------------------------------------------
    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.worker_service.WorkerService._get_worker_model")
    async def test_get_worker_by_id_success(
        self,
        mock_get_worker_model,
        mock_get_dept_by_id,
        sample_worker_document,
        sample_department_document,
    ):
        mock_get_worker_model.return_value = sample_worker_document
        mock_get_dept_by_id.return_value = sample_department_document

        res = await worker_service.get_worker_by_id("wor_test12345678901234567")

        assert res.worker_public_id == sample_worker_document.worker_public_id
        assert res.department_public_id == sample_department_document.department_public_id
        assert res.department_name == sample_department_document.name

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.worker_service.WorkerService._get_worker_model")
    async def test_get_worker_by_id_department_none_fallback(
        self,
        mock_get_worker_model,
        mock_get_dept_by_id,
        sample_worker_document,
    ):
        mock_get_worker_model.return_value = sample_worker_document
        mock_get_dept_by_id.return_value = None

        res = await worker_service.get_worker_by_id("wor_test12345678901234567")

        assert res.worker_public_id == sample_worker_document.worker_public_id
        assert res.department_public_id == ""
        assert res.department_name is None

    # -------------------------------------------------------------------------
    # update_worker
    # -------------------------------------------------------------------------
    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.WorkerService._get_worker_model")
    async def test_update_worker_invalid_domestic_cnic_length_raises_400(
        self, mock_get_worker_model, sample_worker_document
    ):
        # Existing worker is foreign with passport ID, switching to domestic without providing 13-digit CNIC
        sample_worker_document.is_foreign = True
        sample_worker_document.cnic = "P1234567"
        mock_get_worker_model.return_value = sample_worker_document

        payload = WorkerUpdateRequest(isForeign=False)

        with pytest.raises(HTTPException) as exc:
            await worker_service.update_worker("wor_test123", payload)

        assert exc.value.status_code == 400
        assert "must be exactly 13 digits" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.WorkerService._get_worker_model")
    async def test_update_worker_invalid_foreign_id_regex_raises_400(
        self, mock_get_worker_model
    ):
        mock_worker = MagicMock()
        mock_worker.cnic = "123"
        mock_worker.is_foreign = False
        mock_get_worker_model.return_value = mock_worker

        payload = WorkerUpdateRequest(isForeign=True)

        with pytest.raises(HTTPException) as exc:
            await worker_service.update_worker("wor_test123", payload)

        assert exc.value.status_code == 400
        assert "5 to 30 alphanumeric characters" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.worker_repository.get_worker_by_cnic")
    @patch("app.services.v1.admin.worker_service.WorkerService._get_worker_model")
    async def test_update_worker_duplicate_cnic_raises_409(
        self, mock_get_worker_model, mock_get_cnic, sample_worker_document
    ):
        mock_get_worker_model.return_value = sample_worker_document

        other_worker = Worker(
            worker_public_id="wor_other999",
            name="Other Worker",
            cnic="3520299999999",
            date_of_joining=date(2024, 1, 1),
            department_id=sample_worker_document.department_id,
        )
        mock_get_cnic.return_value = other_worker

        payload = WorkerUpdateRequest(cnic="35202-9999999-9")
        with pytest.raises(HTTPException) as exc:
            await worker_service.update_worker("wor_test123", payload)

        assert exc.value.status_code == 409
        assert "already exists" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.worker_service.worker_repository.update_worker")
    @patch("app.services.v1.admin.worker_service.worker_repository.get_worker_by_cnic")
    @patch("app.services.v1.admin.worker_service.WorkerService._get_worker_model")
    async def test_update_worker_same_cnic_does_not_conflict(
        self,
        mock_get_worker_model,
        mock_get_cnic,
        mock_update_worker,
        mock_get_dept_by_id,
        sample_worker_document,
        sample_department_document,
    ):
        mock_get_worker_model.return_value = sample_worker_document
        mock_get_cnic.return_value = sample_worker_document  # Same worker returned
        mock_update_worker.return_value = sample_worker_document
        mock_get_dept_by_id.return_value = sample_department_document

        payload = WorkerUpdateRequest(cnic="35202-1234567-1")
        res = await worker_service.update_worker("wor_test123", payload)

        assert res.worker_public_id == sample_worker_document.worker_public_id

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.department_repository.get_department_by_public_id")
    @patch("app.services.v1.admin.worker_service.WorkerService._get_worker_model")
    async def test_update_worker_nonexistent_department_raises_404(
        self, mock_get_worker_model, mock_get_dept_by_pub_id, sample_worker_document
    ):
        mock_get_worker_model.return_value = sample_worker_document
        mock_get_dept_by_pub_id.return_value = None

        payload = WorkerUpdateRequest(departmentPublicId="dep_nonexistent")
        with pytest.raises(HTTPException) as exc:
            await worker_service.update_worker("wor_test123", payload)

        assert exc.value.status_code == 404
        assert "does not exist" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.worker_service.worker_repository.update_worker")
    @patch("app.services.v1.admin.worker_service.department_repository.get_department_by_public_id")
    @patch("app.services.v1.admin.worker_service.WorkerService._get_worker_model")
    async def test_update_worker_all_fields_success(
        self,
        mock_get_worker_model,
        mock_get_dept_by_pub_id,
        mock_update_worker,
        mock_get_dept_by_id,
        sample_worker_document,
        sample_department_document,
    ):
        mock_get_worker_model.return_value = sample_worker_document
        new_dept = MagicMock()
        new_dept.id = ObjectId("60c72b2f9b1d8b2a3c8e4f99")
        new_dept.department_public_id = "dep_new123"
        new_dept.name = "New Dept"
        mock_get_dept_by_pub_id.return_value = new_dept
        mock_get_dept_by_id.return_value = new_dept
        mock_update_worker.side_effect = lambda w: w

        payload = WorkerUpdateRequest(
            name="Updated Name",
            dateOfJoining=date(2024, 2, 1),
            dateOfBirth=date(1995, 5, 5),
            fatherHusbandName="Updated Father",
            departmentPublicId="dep_new123",
            skill="Senior Electrician",
            contactNumber="+923001112233",
            gender=Gender.MALE,
            address="New Address",
            policeVerification=PoliceVerificationStatus.YES,
            status=WorkerStatus.INACTIVE,
        )

        res = await worker_service.update_worker("wor_test123", payload)

        assert res.name == "Updated Name"
        assert res.department_public_id == "dep_new123"
        assert res.department_name == "New Dept"
        assert res.skill == "Senior Electrician"
        assert res.police_verification == PoliceVerificationStatus.YES
        assert res.status == WorkerStatus.INACTIVE
        mock_update_worker.assert_awaited_once()

    # -------------------------------------------------------------------------
    # delete_worker
    # -------------------------------------------------------------------------
    @pytest.mark.asyncio
    @patch("app.services.v1.admin.worker_service.worker_repository.delete_worker")
    @patch("app.services.v1.admin.worker_service.WorkerService._get_worker_model")
    async def test_delete_worker_success(
        self, mock_get_worker_model, mock_delete_worker, sample_worker_document
    ):
        mock_get_worker_model.return_value = sample_worker_document
        mock_delete_worker.return_value = None

        res = await worker_service.delete_worker("wor_test123")

        assert "deleted successfully" in res["message"]
        assert sample_worker_document.name in res["message"]
        mock_delete_worker.assert_awaited_once_with(sample_worker_document)