from unittest.mock import AsyncMock, MagicMock, patch

from app.models.department import Department
from app.repository.v1.department_repository import department_repository
from app.schemas.index import Status
from beanie import PydanticObjectId
import pytest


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

    @pytest.mark.asyncio
    @patch("app.models.department.Department.get", new_callable=AsyncMock)
    @patch("app.models.department.Department.find_one", new_callable=AsyncMock)
    async def test_get_department_by_identifier_bson_fallback(
        self, mock_find_one, mock_get, sample_department_model
    ):
        mock_find_one.return_value = None
        mock_get.return_value = sample_department_model

        result = await department_repository.get_department_by_identifier("60c72b2f9b1d8b2a3c8e4f99")
        assert result == sample_department_model
        mock_get.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.models.department.Department.find_one", new_callable=AsyncMock)
    async def test_get_department_by_code(self, mock_find_one, sample_department_model):
        mock_find_one.return_value = sample_department_model
        result = await department_repository.get_department_by_code("ENG-01")
        assert result == sample_department_model

    @pytest.mark.asyncio
    @patch("app.models.department.Department.find_one", new_callable=AsyncMock)
    async def test_get_department_by_name(self, mock_find_one, sample_department_model):
        mock_find_one.return_value = sample_department_model
        result = await department_repository.get_department_by_name("Engineering")
        assert result == sample_department_model

    @pytest.mark.asyncio
    async def test_get_departments_by_public_ids_empty(self):
        result = await department_repository.get_departments_by_public_ids([])
        assert result == []

    @pytest.mark.asyncio
    async def test_get_departments_by_identifiers_empty(self):
        result = await department_repository.get_departments_by_identifiers([])
        assert result == []

    @pytest.mark.asyncio
    async def test_delete_department(self, sample_department_model):
        sample_department_model.delete = AsyncMock()
        await department_repository.delete_department(sample_department_model)
        sample_department_model.delete.assert_called_once()