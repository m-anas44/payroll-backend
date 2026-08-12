import pytest
from unittest.mock import patch
from beanie import PydanticObjectId

from app.repository.v1.department_repository import department_repository


class TestDepartmentRepositoryUnit:
    """Unit tests for DepartmentRepository MongoDB/Beanie operations."""

    @pytest.mark.asyncio
    @patch("app.models.department.Department.get")
    async def test_get_department_by_id_queries_beanie(self, mock_get, sample_department_document):
        mock_get.return_value = sample_department_document

        dept_id = PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99")
        result = await department_repository.get_department_by_id(dept_id)

        assert result.name == "Cutting Department"
        mock_get.assert_called_once_with(dept_id)

    @pytest.mark.asyncio
    @patch("app.models.department.Department.find_one")
    async def test_get_department_by_name_queries_beanie(self, mock_find_one, sample_department_document):
        mock_find_one.return_value = sample_department_document

        result = await department_repository.get_department_by_name("Cutting Department")

        assert result.code == "CUT-01"