from unittest.mock import AsyncMock, MagicMock, patch
from beanie import PydanticObjectId
import pytest
from fastapi import HTTPException

from app.models.article import Article
from app.models.department import Department
from app.models.operation import Operation
from app.schemas.index import Status
from app.schemas.v1.operation import OperationCreateRequest, OperationUpdateRequest
from app.services.v1.admin.operation_service import operation_service


class TestOperationServiceUnit:
    """Unit tests for OperationService business logic and exception handling."""

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.department_repository.get_department_by_identifier")
    async def test_create_operation_department_not_found_raises_404(
        self, mock_get_dept, valid_operation_payload
    ):
        mock_get_dept.return_value = None
        req = OperationCreateRequest(**valid_operation_payload)

        with pytest.raises(HTTPException) as exc:
            await operation_service.create_operation(req)

        assert exc.value.status_code == 404
        assert "Department not found." in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.operation_service.department_repository.get_department_by_identifier")
    async def test_create_operation_article_not_found_raises_404(
        self, mock_get_dept, mock_get_art, valid_operation_payload
    ):
        mock_dept = MagicMock()
        mock_dept.id = PydanticObjectId()
        mock_get_dept.return_value = mock_dept
        mock_get_art.return_value = None
        req = OperationCreateRequest(**valid_operation_payload)

        with pytest.raises(HTTPException) as exc:
            await operation_service.create_operation(req)

        assert exc.value.status_code == 404
        assert "Article not found." in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_name_and_article")
    @patch("app.services.v1.admin.operation_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.operation_service.department_repository.get_department_by_identifier")
    async def test_create_operation_duplicate_name_for_article_raises_409(
        self, mock_get_dept, mock_get_art, mock_get_name_art, valid_operation_payload, sample_operation_document
    ):
        mock_dept = MagicMock()
        mock_dept.id = PydanticObjectId()
        mock_get_dept.return_value = mock_dept
        mock_art = MagicMock()
        mock_art.id = PydanticObjectId()
        mock_art.article_number = "ART-001"
        mock_get_art.return_value = mock_art
        mock_get_name_art.return_value = sample_operation_document
        req = OperationCreateRequest(**valid_operation_payload)

        with pytest.raises(HTTPException) as exc:
            await operation_service.create_operation(req)

        assert exc.value.status_code == 409
        assert "already exists for article" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_code_and_article")
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_name_and_article")
    @patch("app.services.v1.admin.operation_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.operation_service.department_repository.get_department_by_identifier")
    async def test_create_operation_duplicate_code_for_article_raises_409(
        self, mock_get_dept, mock_get_art, mock_get_name_art, mock_get_code_art, valid_operation_payload, sample_operation_document
    ):
        mock_dept = MagicMock()
        mock_dept.id = PydanticObjectId()
        mock_get_dept.return_value = mock_dept
        mock_art = MagicMock()
        mock_art.id = PydanticObjectId()
        mock_art.article_number = "ART-001"
        mock_get_art.return_value = mock_art
        mock_get_name_art.return_value = None
        mock_get_code_art.return_value = sample_operation_document
        req = OperationCreateRequest(**valid_operation_payload)

        with pytest.raises(HTTPException) as exc:
            await operation_service.create_operation(req)

        assert exc.value.status_code == 409
        assert "already exists for article" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.operation_repository.create_operation")
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_code_and_article")
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_name_and_article")
    @patch("app.services.v1.admin.operation_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.operation_service.department_repository.get_department_by_identifier")
    async def test_create_operation_success(
        self, mock_get_dept, mock_get_art, mock_get_name_art, mock_get_code_art, mock_create_op, valid_operation_payload, sample_operation_document
    ):
        mock_dept = MagicMock()
        mock_dept.id = PydanticObjectId()
        mock_dept.department_public_id = "dep_001"
        mock_dept.name = "Assembly"

        mock_art = MagicMock()
        mock_art.id = PydanticObjectId()
        mock_art.article_public_id = "art_001"
        mock_art.article_number = "ART-001"

        mock_get_dept.return_value = mock_dept
        mock_get_art.return_value = mock_art
        mock_get_name_art.return_value = None
        mock_get_code_art.return_value = None
        mock_create_op.return_value = sample_operation_document

        req = OperationCreateRequest(**valid_operation_payload)
        res = await operation_service.create_operation(req)

        assert res.operation_public_id == sample_operation_document.operation_public_id
        assert res.name == sample_operation_document.name
        assert res.department_name == "Assembly"
        assert res.article_number == "ART-001"

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.article_repository.get_article_by_identifier")
    async def test_get_operations_nonexistent_article_returns_empty(self, mock_get_art):
        mock_get_art.return_value = None
        res = await operation_service.get_operations(article_identifier="art_nonexistent")
        assert res.total == 0
        assert len(res.items) == 0

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.department_repository.get_departments_by_ids")
    @patch("app.services.v1.admin.operation_service.operation_repository.count_operations")
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operations")
    @patch("app.services.v1.admin.operation_service.article_repository.get_article_by_identifier")
    async def test_get_operations_success(
        self, mock_get_art, mock_get_ops, mock_count_ops, mock_get_depts, sample_operation_document
    ):
        mock_art = MagicMock()
        mock_art.id = sample_operation_document.article_id
        mock_art.article_public_id = "art_001"
        mock_art.article_number = "ART-001"
        mock_get_art.return_value = mock_art

        mock_get_ops.return_value = [sample_operation_document]
        mock_count_ops.return_value = 1

        dept_mock = MagicMock()
        dept_mock.id = sample_operation_document.department_id
        dept_mock.department_public_id = "dep_001"
        dept_mock.name = "Assembly"
        mock_get_depts.return_value = [dept_mock]

        res = await operation_service.get_operations(article_identifier="art_001")
        assert res.total == 1
        assert len(res.items) == 1
        assert res.items[0].department_name == "Assembly"
        assert res.items[0].article_number == "ART-001"

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_identifier")
    async def test_get_operation_by_id_not_found_raises_404(self, mock_get_by_identifier):
        mock_get_by_identifier.return_value = None

        with pytest.raises(HTTPException) as exc:
            await operation_service.get_operation_by_id("op_nonexistent")

        assert exc.value.status_code == 404
        assert "not found" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.operation_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_identifier")
    async def test_get_operation_by_id_success(
        self, mock_get_by_identifier, mock_get_dept, mock_get_art, sample_operation_document
    ):
        mock_get_by_identifier.return_value = sample_operation_document
        dept_mock = MagicMock()
        dept_mock.department_public_id = "dep_001"
        dept_mock.name = "Assembly"
        mock_get_dept.return_value = dept_mock

        art_mock = MagicMock()
        art_mock.article_public_id = "art_001"
        art_mock.article_number = "ART-001"
        mock_get_art.return_value = art_mock

        res = await operation_service.get_operation_by_id("op_stitch_001")

        assert res.operation_public_id == "op_stitch_001"
        assert res.name == "Sleeve Stitching"
        assert res.department_name == "Assembly"
        assert not hasattr(res, "_id")

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.department_repository.get_department_by_identifier")
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_identifier")
    async def test_update_operation_department_not_found_raises_404(
        self, mock_get_by_id, mock_get_dept, sample_operation_document
    ):
        mock_get_by_id.return_value = sample_operation_document
        mock_get_dept.return_value = None

        payload = OperationUpdateRequest(department_public_id="dep_invalid")
        with pytest.raises(HTTPException) as exc:
            await operation_service.update_operation("op_stitch_001", payload)

        assert exc.value.status_code == 404
        assert "Department not found." in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_name_and_article")
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_identifier")
    async def test_update_operation_duplicate_name_raises_409(
        self, mock_get_by_id, mock_get_name_art, sample_operation_document
    ):
        mock_get_by_id.return_value = sample_operation_document
        another_op = MagicMock()
        another_op.id = PydanticObjectId()
        mock_get_name_art.return_value = another_op

        payload = OperationUpdateRequest(name="Collaring")
        with pytest.raises(HTTPException) as exc:
            await operation_service.update_operation("op_stitch_001", payload)

        assert exc.value.status_code == 409
        assert "already exists in this article" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_code_and_article")
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_identifier")
    async def test_update_operation_duplicate_code_raises_409(
        self, mock_get_by_id, mock_get_code_art, sample_operation_document
    ):
        mock_get_by_id.return_value = sample_operation_document
        another_op = MagicMock()
        another_op.id = PydanticObjectId()
        mock_get_code_art.return_value = another_op

        payload = OperationUpdateRequest(code="OP-EXISTING")
        with pytest.raises(HTTPException) as exc:
            await operation_service.update_operation("op_stitch_001", payload)

        assert exc.value.status_code == 409
        assert "already exists in this article" in exc.value.detail

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.article_repository.get_article_by_identifier")
    @patch("app.services.v1.admin.operation_service.department_repository.get_department_by_id")
    @patch("app.services.v1.admin.operation_service.operation_repository.update_operation")
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_identifier")
    async def test_update_operation_success(
        self, mock_get_by_id, mock_update, mock_get_dept, mock_get_art, sample_operation_document
    ):
        mock_get_by_id.return_value = sample_operation_document
        mock_update.return_value = sample_operation_document

        dept_mock = MagicMock()
        dept_mock.department_public_id = "dep_001"
        dept_mock.name = "Assembly"
        mock_get_dept.return_value = dept_mock

        art_mock = MagicMock()
        art_mock.article_public_id = "art_001"
        art_mock.article_number = "ART-001"
        mock_get_art.return_value = art_mock

        payload = OperationUpdateRequest(required_workers=3)
        res = await operation_service.update_operation("op_stitch_001", payload)

        assert res.operation_public_id == "op_stitch_001"
        mock_update.assert_called_once()

    @pytest.mark.asyncio
    @patch("app.services.v1.admin.operation_service.operation_repository.delete_operation")
    @patch("app.services.v1.admin.operation_service.rate_repository.delete_rates_by_operation")
    @patch("app.services.v1.admin.operation_service.operation_repository.get_operation_by_identifier")
    async def test_delete_operation_success(
        self, mock_get_by_id, mock_delete_rates, mock_delete_op, sample_operation_document
    ):
        mock_get_by_id.return_value = sample_operation_document
        mock_delete_rates.return_value = None
        mock_delete_op.return_value = None

        res = await operation_service.delete_operation("op_stitch_001")
        assert "deleted successfully" in res["message"]
        mock_delete_rates.assert_called_once_with(sample_operation_document.id)
        mock_delete_op.assert_called_once_with(sample_operation_document)