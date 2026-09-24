import os
from unittest.mock import MagicMock

import pytest
from app.models.user import User
from app.schemas.index import Status, UserRole
from beanie import Document, PydanticObjectId
from beanie.odm.fields import ExpressionField
from httpx import ASGITransport, AsyncClient

os.environ.setdefault("DB_URI", "mongodb://localhost:27017")
os.environ.setdefault("DEV_MONGODB_NAME", "test_db")
os.environ.setdefault("PROD_MONGODB_NAME", "test_db")
os.environ.setdefault("FIRST_ADMIN_NAME", "Test Admin")
os.environ.setdefault("FIRST_ADMIN_EMAIL", "admin@example.com")
os.environ.setdefault("FIRST_ADMIN_PASSWORD", "testpassword123")
os.environ.setdefault("JWT_SECRET", "test-secret-key-12345")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("CORS_ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173")

from app.main import app as fastapi_app


def _init_model_fields(cls):
    """Attaches Beanie ExpressionField descriptors to Document class attributes for unit tests."""
    if hasattr(cls, "model_fields"):
        for field_name, field_info in cls.model_fields.items():
            target = field_info.alias or field_name
            setattr(cls, field_name, ExpressionField(target))


@pytest.fixture(autouse=True)
def mock_beanie_settings(monkeypatch):
    """Mocks Beanie Document settings and binds field descriptors without calling init_beanie()."""
    mock_settings = MagicMock()
    mock_settings.name = "test_collection"
    mock_settings.use_cache = False
    mock_settings.get_collection.return_value = MagicMock()
    monkeypatch.setattr("beanie.Document.get_settings", classmethod(lambda cls: mock_settings))

    def get_all_subclasses(c):
        subclasses = set(c.__subclasses__())
        return subclasses.union(*(get_all_subclasses(s) for s in subclasses))

    for doc_cls in get_all_subclasses(Document):
        _init_model_fields(doc_cls)


@pytest.fixture
def app():
    return fastapi_app


@pytest.fixture
def mock_object_id() -> str:
    return str(PydanticObjectId())


@pytest.fixture
def sample_admin_user(mock_object_id):
    user = MagicMock(spec=User)
    user.id = PydanticObjectId(mock_object_id)
    user.name = "Admin User"
    user.email = "admin@example.com"
    user.password_hash = "mock_hashed_password"
    user.role = UserRole.ADMIN
    user.status = Status.ACTIVE
    return user


@pytest.fixture
def mock_admin_user(sample_admin_user):
    return sample_admin_user


@pytest.fixture
def sample_operator_user(mock_object_id):
    user = MagicMock(spec=User)
    user.id = PydanticObjectId(mock_object_id)
    user.user_public_id = "usr_operator12345"
    user.name = "Operator User"
    user.email = "operator@example.com"
    user.password_hash = "mock_hashed_password"
    user.role = UserRole.OPERATOR
    user.status = Status.ACTIVE
    user.department_ids = [PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99")]
    return user


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=fastapi_app), base_url="http://test"
    ) as ac:
        yield ac