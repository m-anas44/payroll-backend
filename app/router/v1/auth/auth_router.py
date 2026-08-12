from fastapi import APIRouter, status, Depends

from app.schemas.v1.auth import (
    LoginRequest,
    LoginResponse,
)
from app.models.user import User
from app.services.v1.auth_service import auth_service
from app.core.security import get_current_user

router = APIRouter()


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="User login and JWT generation",
)
async def login(payload: LoginRequest):
    return await auth_service.login(payload)

@router.get("/me")
async def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user