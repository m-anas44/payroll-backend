from fastapi import HTTPException, status

from app.core.security import (
    verify_password,
    create_access_token,
)
from app.repository.v1.auth_repository import auth_repository
from app.schemas.v1.auth import (
    LoginRequest,
    LoginResponse,
    UserSummary,
)
from app.schemas.index import Status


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

        # Generate JWT token
        access_token = create_access_token(
            user_id=str(user.id),
            role=user.role.value,
        )

        user_summary = UserSummary(
            id=str(user.id),
            name=user.name,
            email=user.email,
            role=user.role,
            status=user.status,
        )

        return LoginResponse(
            accessToken=access_token,
            user=user_summary,
        )


auth_service = AuthService()