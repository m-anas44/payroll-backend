from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from beanie import PydanticObjectId

from app.models.payroll import Payroll
from app.models.payroll_item import PayrollItem
from app.repository.v1.payroll_repository import PayrollRepository
from app.schemas.index import PayrollStatus


class TestPayrollRepositoryUnit:
    @pytest.fixture
    def repo(self):
        return PayrollRepository()

    @pytest.mark.asyncio
    @patch("app.models.payroll.Payroll.find_one", new_callable=AsyncMock)
    async def test_get_payroll_by_year_month(self, mock_find_one, repo, sample_payroll_document):
        mock_find_one.return_value = sample_payroll_document
        result = await repo.get_payroll_by_year_month(2026, 1)
        assert result == sample_payroll_document
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.payroll.Payroll.get", new_callable=AsyncMock)
    async def test_get_payroll_by_id(self, mock_get, repo, sample_payroll_document):
        mock_get.return_value = sample_payroll_document
        result = await repo.get_payroll_by_id(sample_payroll_document.id)
        assert result == sample_payroll_document
        mock_get.assert_called_once_with(sample_payroll_document.id)

    @pytest.mark.asyncio
    @patch("app.models.payroll.Payroll.find_one", new_callable=AsyncMock)
    async def test_get_payroll_by_identifier_public_id(self, mock_find_one, repo, sample_payroll_document):
        mock_find_one.return_value = sample_payroll_document
        result = await repo.get_payroll_by_identifier("prl_test12345")
        assert result == sample_payroll_document
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.payroll.Payroll.get", new_callable=AsyncMock)
    @patch("app.models.payroll.Payroll.find_one", new_callable=AsyncMock)
    async def test_get_payroll_by_identifier_bson_fallback(self, mock_find_one, mock_get, repo, sample_payroll_document):
        mock_find_one.return_value = None
        mock_get.return_value = sample_payroll_document
        raw_id = "60c72b2f9b1d8b2a3c8e4fa1"
        result = await repo.get_payroll_by_identifier(raw_id)
        assert result == sample_payroll_document
        mock_get.assert_called_once_with(PydanticObjectId(raw_id))

    @pytest.mark.asyncio
    @patch("app.models.payroll.Payroll.find")
    async def test_get_payrolls_with_filters(self, mock_find, repo, sample_payroll_document):
        mock_query = MagicMock()
        mock_query.skip.return_value = mock_query
        mock_query.limit.return_value = mock_query
        mock_query.sort.return_value = mock_query
        mock_query.to_list = AsyncMock(return_value=[sample_payroll_document])
        mock_find.return_value = mock_query

        results = await repo.get_payrolls(year=2026, month=1, status=PayrollStatus.DRAFT, skip=0, limit=10)
        assert results == [sample_payroll_document]
        mock_find.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.payroll.Payroll.find_all")
    async def test_count_payrolls_no_filters(self, mock_find_all, repo):
        mock_query = MagicMock()
        mock_query.count = AsyncMock(return_value=5)
        mock_find_all.return_value = mock_query

        count = await repo.count_payrolls()
        assert count == 5
        mock_find_all.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.payroll.Payroll.find")
    async def test_count_payrolls_with_filters(self, mock_find, repo):
        mock_query = MagicMock()
        mock_query.count = AsyncMock(return_value=2)
        mock_find.return_value = mock_query

        count = await repo.count_payrolls(year=2026, month=1)
        assert count == 2
        mock_find.assert_called_once()

    @pytest.mark.asyncio
    @patch.object(Payroll, "insert", new_callable=AsyncMock)
    async def test_create_payroll(self, mock_insert, repo, sample_payroll_document):
        mock_insert.return_value = sample_payroll_document
        result = await repo.create_payroll(sample_payroll_document)
        assert result == sample_payroll_document
        mock_insert.assert_called_once()

    @pytest.mark.asyncio
    @patch.object(Payroll, "save", new_callable=AsyncMock)
    async def test_update_payroll(self, mock_save, repo, sample_payroll_document):
        mock_save.return_value = sample_payroll_document
        result = await repo.update_payroll(sample_payroll_document)
        assert result == sample_payroll_document
        mock_save.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.payroll_item.PayrollItem.find")
    async def test_get_payroll_items(self, mock_find, repo, sample_payroll_item_document):
        mock_query = MagicMock()
        mock_query.to_list = AsyncMock(return_value=[sample_payroll_item_document])
        mock_find.return_value = mock_query

        results = await repo.get_payroll_items(sample_payroll_item_document.payroll_id)
        assert results == [sample_payroll_item_document]

    @pytest.mark.asyncio
    @patch("app.models.payroll_item.PayrollItem.find_one", new_callable=AsyncMock)
    async def test_get_payroll_item_by_worker(self, mock_find_one, repo, sample_payroll_item_document):
        mock_find_one.return_value = sample_payroll_item_document
        result = await repo.get_payroll_item_by_worker(
            sample_payroll_item_document.payroll_id,
            sample_payroll_item_document.worker_id,
        )
        assert result == sample_payroll_item_document

    @pytest.mark.asyncio
    @patch.object(PayrollItem, "save", new_callable=AsyncMock)
    @patch.object(PayrollItem, "insert", new_callable=AsyncMock)
    async def test_save_payroll_item_insert_and_update(self, mock_insert, mock_save, repo, sample_payroll_item_document):
        mock_save.return_value = sample_payroll_item_document
        res1 = await repo.save_payroll_item(sample_payroll_item_document)
        assert res1 == sample_payroll_item_document
        mock_save.assert_called_once()

        new_item = PayrollItem(
            payroll_id=sample_payroll_item_document.payroll_id,
            worker_id=sample_payroll_item_document.worker_id,
            department_id=sample_payroll_item_document.department_id,
        )
        new_item.id = None
        mock_insert.return_value = new_item
        res2 = await repo.save_payroll_item(new_item)
        assert res2 == new_item
        mock_insert.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.payroll_item.PayrollItem.find_one", new_callable=AsyncMock)
    async def test_get_payroll_item_by_identifier_public_id(self, mock_find_one, repo, sample_payroll_item_document):
        mock_find_one.return_value = sample_payroll_item_document
        result = await repo.get_payroll_item_by_identifier("pri_test12345")
        assert result == sample_payroll_item_document

    @pytest.mark.asyncio
    @patch("app.models.payroll_item.PayrollItem.get", new_callable=AsyncMock)
    @patch("app.models.payroll_item.PayrollItem.find_one", new_callable=AsyncMock)
    async def test_get_payroll_item_by_identifier_bson_fallback(self, mock_find_one, mock_get, repo, sample_payroll_item_document):
        mock_find_one.return_value = None
        mock_get.return_value = sample_payroll_item_document
        raw_id = "60c72b2f9b1d8b2a3c8e4fb1"
        result = await repo.get_payroll_item_by_identifier(raw_id)
        assert result == sample_payroll_item_document
        mock_get.assert_called_once_with(PydanticObjectId(raw_id))

    @pytest.mark.asyncio
    @patch("app.models.payroll_item.PayrollItem.find")
    async def test_delete_payroll_items_by_payroll(self, mock_find, repo):
        mock_query = MagicMock()
        mock_query.delete = AsyncMock()
        mock_find.return_value = mock_query

        p_id = PydanticObjectId()
        await repo.delete_payroll_items_by_payroll(p_id)
        mock_query.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_increment_payroll_totals(self, repo, sample_payroll_document):
        with patch.object(repo, "get_payroll_by_id", AsyncMock(return_value=sample_payroll_document)), \
             patch.object(repo, "update_payroll", AsyncMock()) as mock_update:
            await repo.increment_payroll_totals(
                payroll_id=sample_payroll_document.id,
                gross_delta=Decimal("500.00"),
                deduction_delta=Decimal("100.00"),
                net_delta=Decimal("400.00"),
            )
            mock_update.assert_called_once()
            assert sample_payroll_document.total_gross_amount == Decimal("18500.00")
            assert sample_payroll_document.total_deduction == Decimal("2600.00")
            assert sample_payroll_document.total_net_amount == Decimal("15900.00")
