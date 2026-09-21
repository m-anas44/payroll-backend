from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from app.models.payroll_item import PayrollItem
from app.schemas.index import PayrollStatus
from app.schemas.v1.payroll import PayrollAdjustmentRequest
from app.services.v1.admin.payroll_service import payroll_service
from beanie import PydanticObjectId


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

        # Create multi-worker entry
        multi_entry = MagicMock()
        multi_entry.department_id = dept_id
        multi_entry.workers = [mock_w1_entry, mock_w2_entry]
        multi_entry.worker_id = None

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
            assert payroll.total_production == Decimal(2500)
            assert payroll.total_net_amount == Decimal(2500)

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

        mock_worker = MagicMock(id=worker_id, worker_public_id="wrk_test123", name="Nayab", cnic="35201-1234567-1")
        mock_get_worker_by_ident.return_value = mock_worker
        mock_get_worker_by_id.return_value = mock_worker
        mock_get_dept.return_value = MagicMock(department_public_id="dept_test123", name="Stitching")

        req = PayrollAdjustmentRequest(
            payrollPublicId="prl_test123",
            workerPublicId="wrk_test123",
            allowanceAmount=Decimal("2000.0"),  # Dearness allowance +2000
            advanceAmount=Decimal("1500.0"),   # Advance deduction -1500
            eobiAmount=Decimal("300.0"),       # EOBI deduction -300
        )

        resp = await payroll_service.update_payroll_adjustment(req)

        # Gross = 10000 + 2000 = 12000
        # Deduction = 1500 + 300 = 1800
        # Net = 12000 - 1800 = 10200
        assert resp.gross_amount == Decimal("12000.0")
        assert resp.deduction_amount == Decimal("1800.0")
        assert resp.net_amount == Decimal("10200.0")
        assert resp.payroll_item_public_id == "pri_test123"
        assert resp.payroll_public_id == "prl_test123"
        assert resp.worker_public_id == "wrk_test123"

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
        mock_get_entries.return_value = [entry]

        with patch("app.services.v1.admin.payroll_service.payroll_repository.save_payroll_item") as mock_save_item, \
             patch("app.services.v1.admin.payroll_service.payroll_repository.update_payroll"):

            payroll = await payroll_service.generate_monthly_payroll(year=2026, month=9)

            assert payroll == existing_payroll
            assert mock_save_item.call_count == 1
            assert payroll.total_workers == 1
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

