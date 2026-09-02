from fastapi import APIRouter, status, Depends

from app.schemas.v1.auth import (
    LoginRequest,
    LoginResponse,
    RefreshRequest,
    RefreshResponse,
)
from app.models.user import User
from app.services.v1.auth_service import auth_service
from app.core.security import get_current_user

router = APIRouter()


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="User login — returns access token and refresh token",
)
async def login(payload: LoginRequest):
    return await auth_service.login(payload)


@router.post(
    "/refresh",
    response_model=RefreshResponse,
    status_code=status.HTTP_200_OK,
    summary="Exchange a valid refresh token for a new access token",
)
async def refresh_token(payload: RefreshRequest):
    return await auth_service.refresh(payload.refresh_token)


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    summary="Logout — client must clear cookies",
)
async def logout():
    """Stateless logout. The client is responsible for clearing access/refresh cookies."""
    return {"success": True}


@router.get("/me")
async def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user