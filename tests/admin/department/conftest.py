import pytest
from datetime import datetime, timezone
from unittest.mock import MagicMock
from beanie import PydanticObjectId

from app.models.department import Department
from app.schemas.index import Status


@pytest.fixture
def valid_department_payload() -> dict:
    return {
        "name": "Engineering",
        "code": "ENG-01",
        "description": "Software Engineering Department",
        "status": Status.ACTIVE.value,
    }


@pytest.fixture
def sample_department_model(mock_object_id) -> MagicMock:
    dept = MagicMock(spec=Department)
    dept.id = PydanticObjectId(mock_object_id)
    dept.name = "Engineering"
    dept.code = "ENG-01"
    dept.description = "Software Engineering Department"
    dept.status = Status.ACTIVE
    dept.created_at = datetime.now(timezone.utc)
    dept.updated_at = datetime.now(timezone.utc)
    return dept