from unittest.mock import MagicMock

import pytest
from beanie import PydanticObjectId

from app.core.utils import get_current_time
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
    dept.department_public_id = "dep_test12345678901234567"
    dept.name = "Engineering"
    dept.code = "ENG-01"
    dept.description = "Software Engineering Department"
    dept.status = Status.ACTIVE
    dept.created_at = get_current_time()
    dept.updated_at = get_current_time()
    return dept