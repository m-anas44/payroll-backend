from fastapi import APIRouter, status

from app.schemas.v1.auth import (
    LoginRequest,
    LoginResponse,
)
from app.services.v1.auth_service import auth_service

router = APIRouter()


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="User login and JWT generation",
)
async def login(payload: LoginRequest):
    return await auth_service.login(payload)