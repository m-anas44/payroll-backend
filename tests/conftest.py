import pytest
from beanie import PydanticObjectId
from fastapi import FastAPI
from httpx import AsyncClient, ASGITransport

from app.router.v1.auth.auth_router import router as auth_router
from app.router.v1.admin.department_router import router as admin_department_router


@pytest.fixture
def sample_object_id():
    """Reusable valid MongoDB PydanticObjectId hex string."""
    return "60c72b2f9b1d8b2a3c8e4f99"


@pytest.fixture
def app():
    """FastAPI test application instance with versioned routers registered."""
    fastapi_app = FastAPI()
    fastapi_app.include_router(auth_router, prefix="/api/v1")
    fastapi_app.include_router(admin_department_router, prefix="/api/v1")
    return fastapi_app


@pytest.fixture
async def client(app):
    """Global Async HTTP client for route integration testing."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver"
    ) as ac:
        yield ac
    app.dependency_overrides.clear()