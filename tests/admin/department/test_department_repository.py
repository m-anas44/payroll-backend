from unittest.mock import AsyncMock, patch

import pytest

from app.models.department import Department
from app.repository.v1.department_repository import department_repository
from app.schemas.index import Status


class TestDepartmentRepositoryUnit:

    @patch("app.models.department.Department.find")
    @patch("app.models.department.Department.find_all")
    def test_build_filter_query_empty_returns_find_all(
        self, mock_find_all, mock_find
    ):
        department_repository._build_filter_query(status=None, search=None)
        mock_find_all.assert_called_once()
        mock_find.assert_not_called()

    @patch.object(Department, "status", create=True)
    @patch("app.models.department.Department.find")
    def test_build_filter_query_with_status_calls_find(self, mock_find, mock_status):
        department_repository._build_filter_query(status=Status.ACTIVE, search=None)
        mock_find.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_department_executes_insert(
        self, sample_department_model
    ):
        # Use AsyncMock for awaited document methods
        sample_department_model.insert = AsyncMock()

        await department_repository.create_department(sample_department_model)
        sample_department_model.insert.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.department.Department.find_one", new_callable=AsyncMock)
    async def test_get_department_by_public_id_calls_find_one(
        self, mock_find_one, sample_department_model
    ):
        mock_find_one.return_value = sample_department_model
        result = await department_repository.get_department_by_public_id("dep_test123")
        assert result == sample_department_model
        mock_find_one.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.department.Department.find_one", new_callable=AsyncMock)
    async def test_get_department_by_identifier_found_by_public_id(
        self, mock_find_one, sample_department_model
    ):
        mock_find_one.return_value = sample_department_model
        result = await department_repository.get_department_by_identifier("dep_test123")
        assert result == sample_department_model
        mock_find_one.assert_called_once()