from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from beanie import PydanticObjectId
from fastapi import HTTPException

from app.models.payroll import Payroll
from app.models.payroll_item import PayrollItem
from app.schemas.index import PayrollItemStatus, PayrollStatus
from app.schemas.v1.payroll import (
    PayrollAdjustmentRequest,
    PayrollQueryParams,
    PayrollStatusUpdateRequest,
)
from app.services.v1.admin.payroll_service import payroll_service


class TestPayrollServiceLogic:

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_items")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_year_month")
    @patch("app.services.v1.admin.payroll_service.production_repository.get_entries")
    async def test_generate_monthly_payroll_aggregates_correctly(
        self,
        mock_get_entries,
        mock_get_payroll_by_year_month,
        mock_get_payroll_items,
    ):
        mock_get_payroll_by_year_month.return_value = None
        mock_get_payroll_items.return_value = []

        w1_id = PydanticObjectId()
        w2_id = PydanticObjectId()
        dept_id = PydanticObjectId()

        mock_w1_entry = MagicMock()
        mock_w1_entry.worker_id = w1_id
        mock_w1_entry.quantity = Decimal("100.0")
        mock_w1_entry.earned_amount = Decimal("1000.0")

        mock_w2_entry = MagicMock()
        mock_w2_entry.worker_id = w2_id
        mock_w2_entry.quantity = Decimal("150.0")
        mock_w2_entry.earned_amount = Decimal("1500.0")

        multi_entry = MagicMock()
        multi_entry.department_id = dept_id
        multi_entry.workers = [mock_w1_entry, mock_w2_entry]
        multi_entry.worker_id = None
        multi_entry.production_date = date(2026, 8, 10)

        mock_get_entries.return_value = [multi_entry]

        with patch("app.services.v1.admin.payroll_service.payroll_repository.create_payroll") as mock_create_p, \
             patch("app.services.v1.admin.payroll_service.payroll_repository.save_payroll_item") as mock_save_item, \
             patch("app.services.v1.admin.payroll_service.payroll_repository.update_payroll"):

            mock_p = MagicMock()
            mock_p.id = PydanticObjectId()
            mock_create_p.return_value = mock_p

            payroll = await payroll_service.generate_monthly_payroll(year=2026, month=8)

            assert mock_save_item.call_count == 2
            assert payroll.total_workers == 2
            assert payroll.total_production_quantity == Decimal("250.00")
            assert payroll.total_production == Decimal(2500)
            assert payroll.total_net_amount == Decimal(2500)

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_items")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_year_month")
    @patch("app.services.v1.admin.payroll_service.production_repository.get_entries")
    async def test_generate_monthly_payroll_reconciles_existing_draft(
        self,
        mock_get_entries,
        mock_get_payroll_by_year_month,
        mock_get_payroll_items,
    ):
        existing_payroll = MagicMock()
        existing_payroll.id = PydanticObjectId()
        existing_payroll.status = PayrollStatus.DRAFT
        mock_get_payroll_by_year_month.return_value = existing_payroll
        mock_get_payroll_items.return_value = []

        w_id = PydanticObjectId()
        dept_id = PydanticObjectId()
        mock_w_entry = MagicMock()
        mock_w_entry.worker_id = w_id
        mock_w_entry.quantity = Decimal("50.0")
        mock_w_entry.earned_amount = Decimal("500.0")

        entry = MagicMock()
        entry.department_id = dept_id
        entry.workers = [mock_w_entry]
        entry.worker_id = None
        entry.production_date = date(2026, 9, 12)
        mock_get_entries.return_value = [entry]

        with patch("app.services.v1.admin.payroll_service.payroll_repository.save_payroll_item") as mock_save_item, \
             patch("app.services.v1.admin.payroll_service.payroll_repository.update_payroll"):

            payroll = await payroll_service.generate_monthly_payroll(year=2026, month=9)

            assert payroll == existing_payroll
            assert mock_save_item.call_count == 1
            assert payroll.total_workers == 1
            assert payroll.total_production_quantity == Decimal("50.00")
            assert payroll.total_production == Decimal("500.00")

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_year_month")
    @patch("app.services.v1.admin.payroll_service.production_repository.get_entries")
    async def test_generate_monthly_payroll_skips_when_finalized(
        self,
        mock_get_entries,
        mock_get_payroll_by_year_month,
    ):
        locked_payroll = MagicMock()
        locked_payroll.status = PayrollStatus.FINALIZED
        mock_get_payroll_by_year_month.return_value = locked_payroll

        payroll = await payroll_service.generate_monthly_payroll(year=2026, month=9)

        assert payroll == locked_payroll
        mock_get_entries.assert_not_called()

    @pytest.mark.asyncio
    async def test_get_monthly_payrolls_invalid_month_format_raises_400(self):
        params = PayrollQueryParams(month="bad-month")
        with pytest.raises(HTTPException) as exc:
            await payroll_service.get_monthly_payrolls(params)
        assert exc.value.status_code == 400
        assert "Month parameter must be in YYYY-MM format" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payrolls")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.count_payrolls")
    async def test_get_monthly_payrolls_success(
        self, mock_count, mock_get_payrolls, sample_payroll_document, sample_payroll_summary_response
    ):
        mock_get_payrolls.return_value = [sample_payroll_document]
        mock_count.return_value = 1

        params = PayrollQueryParams(month="2026-01", page=1, limit=10)
        with patch.object(payroll_service, "_to_payroll_summary_response", AsyncMock()) as mock_summary:
            mock_summary.return_value = sample_payroll_summary_response
            result = await payroll_service.get_monthly_payrolls(params)
            assert result.total == 1
            assert len(result.items) == 1
            mock_get_payrolls.assert_called_once_with(year=2026, month=1, status=None, skip=0, limit=10)

    @pytest.mark.asyncio
    async def test_get_payroll_by_month_invalid_format_raises_400(self):
        with pytest.raises(HTTPException) as exc:
            await payroll_service.get_payroll_by_month("not-a-date")
        assert exc.value.status_code == 400
        assert "Month parameter must be in YYYY-MM format" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_year_month")
    async def test_get_payroll_by_month_existing_record(self, mock_find, sample_payroll_document):
        sample_payroll_document.status = PayrollStatus.FINALIZED
        mock_find.return_value = sample_payroll_document

        with patch.object(payroll_service, "_to_payroll_summary_response", AsyncMock()) as mock_summary:
            mock_summary.return_value = MagicMock(payroll_public_id="prl_test12345")
            result = await payroll_service.get_payroll_by_month("2026-01")
            assert result is not None
            mock_find.assert_called_once_with(year=2026, month=1)

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.payroll_service.worker_repository.get_worker_by_id")
    @patch("app.services.v1.admin.payroll_service.worker_repository.get_worker_by_identifier")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.update_payroll")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_items")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.save_payroll_item")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_item_by_worker")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_identifier")
    async def test_update_payroll_adjustment_applies_audited_formula(
        self,
        mock_get_p,
        mock_get_item_by_worker,
        mock_save_item,
        mock_get_items,
        mock_update_p,
        mock_get_worker_by_ident,
        mock_get_worker_by_id,
        mock_get_dept,
    ):
        payroll_id = PydanticObjectId()
        worker_id = PydanticObjectId()

        mock_p = MagicMock()
        mock_p.id = payroll_id
        mock_p.payroll_public_id = "prl_test123"
        mock_p.status = PayrollStatus.DRAFT
        mock_get_p.return_value = mock_p

        mock_item = PayrollItem(
            id=PydanticObjectId(),
            payroll_item_public_id="pri_test123",
            payroll_id=payroll_id,
            worker_id=worker_id,
            department_id=PydanticObjectId(),
            production_amount=Decimal("10000.00"),
            allowance_amount=Decimal("0.00"),
            advance_amount=Decimal("0.00"),
            eobi_amount=Decimal("0.00"),
            other_deductions=Decimal("0.00"),
            gross_amount=Decimal("10000.00"),
            deduction_amount=Decimal("0.00"),
            net_amount=Decimal("10000.00"),
        )
        mock_get_item_by_worker.return_value = mock_item
        mock_get_items.return_value = [mock_item]

        mock_worker = MagicMock()
        mock_worker.id = worker_id
        mock_worker.worker_public_id = "wrk_test123"
        mock_worker.name = "Nayab"
        mock_worker.cnic = "35201-1234567-1"
        mock_get_worker_by_ident.return_value = mock_worker
        mock_get_worker_by_id.return_value = mock_worker

        mock_dept = MagicMock()
        mock_dept.department_public_id = "dept_test123"
        mock_dept.name = "Stitching"
        mock_get_dept.return_value = mock_dept

        req = PayrollAdjustmentRequest(
            payrollPublicId="prl_test123",
            workerPublicId="wrk_test123",
            allowanceAmount=Decimal("2000.0"),
            advanceAmount=Decimal("1500.0"),
            eobiAmount=Decimal("300.0"),
        )

        resp = await payroll_service.update_payroll_adjustment(req)

        assert resp.gross_amount == Decimal("12000.0")
        assert resp.deduction_amount == Decimal("1800.0")
        assert resp.net_amount == Decimal("10200.0")
        assert resp.payroll_item_public_id == "pri_test123"
        assert resp.payroll_public_id == "prl_test123"
        assert resp.worker_public_id == "wrk_test123"

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_item_by_identifier")
    async def test_update_payroll_adjustment_item_not_found_raises_404(self, mock_get_item):
        mock_get_item.return_value = None
        req = PayrollAdjustmentRequest(
            payrollItemPublicId="pri_nonexistent",
            advanceAmount=Decimal("100.00"),
        )
        with pytest.raises(HTTPException) as exc:
            await payroll_service.update_payroll_adjustment(req)
        assert exc.value.status_code == 404
        assert "Payroll item not found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_identifier")
    async def test_update_payroll_adjustment_payroll_not_found_raises_404(self, mock_get_p):
        mock_get_p.return_value = None
        req = PayrollAdjustmentRequest(
            payrollPublicId="prl_nonexistent",
            workerPublicId="wrk_test",
        )
        with pytest.raises(HTTPException) as exc:
            await payroll_service.update_payroll_adjustment(req)
        assert exc.value.status_code == 404
        assert "Payroll record not found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.worker_repository.get_worker_by_identifier")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_identifier")
    async def test_update_payroll_adjustment_worker_not_found_raises_404(self, mock_get_p, mock_get_w):
        mock_get_p.return_value = MagicMock(id=PydanticObjectId())
        mock_get_w.return_value = None
        req = PayrollAdjustmentRequest(
            payrollPublicId="prl_test",
            workerPublicId="wrk_nonexistent",
        )
        with pytest.raises(HTTPException) as exc:
            await payroll_service.update_payroll_adjustment(req)
        assert exc.value.status_code == 404
        assert "Worker not found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_id")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_item_by_identifier")
    async def test_update_payroll_adjustment_locked_status_raises_400(self, mock_get_item, mock_get_p):
        mock_item = MagicMock(payroll_id=PydanticObjectId())
        mock_get_item.return_value = mock_item
        mock_p = MagicMock(status=PayrollStatus.FINALIZED)
        mock_get_p.return_value = mock_p

        req = PayrollAdjustmentRequest(
            payrollItemPublicId="pri_test",
            advanceAmount=Decimal("100.00"),
        )
        with pytest.raises(HTTPException) as exc:
            await payroll_service.update_payroll_adjustment(req)
        assert exc.value.status_code == 400
        assert "cannot be adjusted" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_id")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_item_by_identifier")
    async def test_update_payroll_adjustment_deductions_exceed_gross_raises_400(self, mock_get_item, mock_get_p):
        mock_p = MagicMock(status=PayrollStatus.DRAFT, id=PydanticObjectId())
        mock_get_p.return_value = mock_p

        mock_item = PayrollItem(
            payroll_id=mock_p.id,
            worker_id=PydanticObjectId(),
            department_id=PydanticObjectId(),
            production_amount=Decimal("1000.00"),
            gross_amount=Decimal("1000.00"),
            deduction_amount=Decimal("0.00"),
            net_amount=Decimal("1000.00"),
        )
        mock_get_item.return_value = mock_item

        req = PayrollAdjustmentRequest(
            payrollItemPublicId="pri_test",
            advanceAmount=Decimal("2000.00"),
        )
        with pytest.raises(HTTPException) as exc:
            await payroll_service.update_payroll_adjustment(req)
        assert exc.value.status_code == 400
        assert "Total deductions" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_identifier")
    async def test_update_payroll_status_not_found_raises_404(self, mock_get_p):
        mock_get_p.return_value = None
        req = PayrollStatusUpdateRequest(payrollPublicId="prl_nonexistent", status=PayrollStatus.FINALIZED)
        with pytest.raises(HTTPException) as exc:
            await payroll_service.update_payroll_status(req)
        assert exc.value.status_code == 404
        assert "Payroll record not found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_repository.update_payroll")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_identifier")
    async def test_update_payroll_status_success(self, mock_get_p, mock_update_p, sample_payroll_document):
        mock_get_p.return_value = sample_payroll_document
        mock_update_p.return_value = sample_payroll_document

        req = PayrollStatusUpdateRequest(payrollPublicId="prl_test12345", status=PayrollStatus.FINALIZED)
        with patch.object(payroll_service, "_to_payroll_summary_response", AsyncMock()) as mock_summary:
            mock_summary.return_value = MagicMock(status=PayrollStatus.FINALIZED)
            resp = await payroll_service.update_payroll_status(req)
            assert resp.status == PayrollStatus.FINALIZED
            mock_update_p.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_item_by_identifier")
    async def test_get_payroll_item_not_found_raises_404(self, mock_get_item):
        mock_get_item.return_value = None
        with pytest.raises(HTTPException) as exc:
            await payroll_service.get_payroll_item("pri_nonexistent")
        assert exc.value.status_code == 404
        assert "Payroll item not found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_id")
    @patch("app.services.v1.admin.payroll_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.payroll_service.worker_repository.get_worker_by_id")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_item_by_identifier")
    async def test_get_payroll_item_success(
        self, mock_get_item, mock_get_w, mock_get_dept, mock_get_p, sample_payroll_item_document, sample_payroll_document
    ):
        mock_get_item.return_value = sample_payroll_item_document
        mock_worker = MagicMock()
        mock_worker.worker_public_id = "wrk_test123"
        mock_worker.name = "Nayab Tariq"
        mock_worker.cnic = "35201-1234567-1"
        mock_get_w.return_value = mock_worker

        mock_dept = MagicMock()
        mock_dept.department_public_id = "dept_test123"
        mock_dept.name = "Stitching"
        mock_get_dept.return_value = mock_dept
        mock_get_p.return_value = sample_payroll_document

        result = await payroll_service.get_payroll_item("pri_test12345")
        assert result.payroll_item_public_id == "pri_test12345"
        assert result.worker_name == "Nayab Tariq"
        assert result.department_name == "Stitching"

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_year_month")
    async def test_get_labour_wise_report_empty_when_no_payroll(self, mock_get_p):
        mock_get_p.return_value = None
        result = await payroll_service.get_labour_wise_report(year=2026, month=1)
        assert result.items == []

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.department_repository.get_departments_by_ids")
    @patch("app.services.v1.admin.payroll_service.worker_repository.get_worker_by_id")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_items")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_year_month")
    async def test_get_labour_wise_report_with_items(
        self, mock_get_p, mock_get_items, mock_get_w, mock_get_dept, sample_payroll_document, sample_payroll_item_document
    ):
        mock_get_p.return_value = sample_payroll_document
        mock_get_items.return_value = [sample_payroll_item_document]

        mock_worker = MagicMock()
        mock_worker.id = sample_payroll_item_document.worker_id
        mock_worker.name = "Nayab Tariq"
        mock_worker.cnic = "35201-1234567-1"
        mock_worker.worker_code = "W001"
        mock_worker.worker_public_id = "wor_123"
        mock_get_w.return_value = mock_worker

        mock_dept = MagicMock()
        mock_dept.id = sample_payroll_item_document.department_id
        mock_dept.name = "Cutting"
        mock_dept.department_public_id = "dep_123"
        mock_get_dept.return_value = [mock_dept]

        res = await payroll_service.get_labour_wise_report(year=2026, month=1)
        assert len(res.items) == 1
        assert res.items[0].worker_name == "Nayab Tariq"
        assert res.items[0].department_name == "Cutting"

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.payroll_service.department_repository.get_departments_by_ids")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_items")
    @patch("app.services.v1.admin.payroll_service.payroll_repository.get_payroll_by_year_month")
    async def test_get_department_wise_report_with_items(
        self, mock_get_p, mock_get_items, mock_get_dept, sample_payroll_document, sample_payroll_item_document
    ):
        mock_get_p.return_value = sample_payroll_document
        mock_get_items.return_value = [sample_payroll_item_document]

        mock_dept = MagicMock()
        mock_dept.id = sample_payroll_item_document.department_id
        mock_dept.name = "Cutting"
        mock_dept.department_public_id = "dep_123"
        mock_get_dept.return_value = [mock_dept]

        res = await payroll_service.get_department_wise_report(year=2026, month=1)
        assert len(res.items) == 1
        assert res.items[0].department_name == "Cutting"

    @pytest.mark.asyncio
    async def test_auto_reconcile_for_production_catches_exception_safely(self):
        with patch.object(payroll_service, "generate_monthly_payroll", AsyncMock(side_effect=Exception("DB Error"))):
            await payroll_service.auto_reconcile_for_production(datetime(2026, 1, 15, tzinfo=timezone.utc))
