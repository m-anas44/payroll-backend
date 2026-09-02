from fastapi import HTTPException, status
from beanie import PydanticObjectId

from app.core.security import (
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
)
from app.repository.v1.auth_repository import auth_repository
from app.schemas.v1.auth import (
    LoginRequest,
    LoginResponse,
    RefreshResponse,
    UserSummary,
)
from app.schemas.index import Status
from app.models.user import User


class AuthService:

    async def login(self, payload: LoginRequest) -> LoginResponse:
        normalized_email = payload.email.lower()
        role = payload.role

        # Find user by email
        user = await auth_repository.get_user_by_email(normalized_email, role)

        # Generic authentication error to prevent email enumeration
        invalid_credentials_exc = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

        if not user:
            raise invalid_credentials_exc

        # Verify password using Argon2
        if not verify_password(payload.password, user.password_hash):
            raise invalid_credentials_exc

        # Check account status
        if user.status != Status.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is inactive. Please contact system administrator.",
            )

        user_id_str = str(user.id)
        role_str = user.role.value

        # Generate access + refresh tokens
        access_token = create_access_token(user_id=user_id_str, role=role_str)
        refresh_token = create_refresh_token(user_id=user_id_str, role=role_str)

        user_summary = UserSummary(
            id=user_id_str,
            name=user.name,
            email=user.email,
            role=user.role,
            status=user.status,
        )

        return LoginResponse(
            accessToken=access_token,
            refreshToken=refresh_token,
            user=user_summary,
        )

    async def refresh(self, refresh_token: str) -> RefreshResponse:
        """Validate a refresh token and return a new access token."""
        payload = decode_refresh_token(refresh_token)
        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
            )

        user_id_str = payload.get("user_id")
        if not user_id_str or not PydanticObjectId.is_valid(user_id_str):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token payload.",
            )

        user = await User.get(PydanticObjectId(user_id_str))
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found.",
            )

        if user.status != Status.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is inactive.",
            )

        new_access_token = create_access_token(
            user_id=str(user.id),
            role=user.role.value,
        )

        return RefreshResponse(accessToken=new_access_token)


auth_service = AuthService()