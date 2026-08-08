from fastapi import HTTPException, status

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.models.user import User
from app.repository.v1.auth_repository import auth_repository
from app.schemas.v1.auth import (
    RegisterRequest,
    RegisterResponse,
    LoginRequest,
    LoginResponse,
    UserSummary,
)
from app.schemas.index import UserRole, Status


class AuthService:

    async def register(self, payload: RegisterRequest) -> RegisterResponse:
        normalized_email = payload.email.lower()

        # Check if email exists
        existing_user = await auth_repository.get_user_by_email(normalized_email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email address is already registered.",
            )

        # Enforce security rule: Public registration cannot create ADMIN users
        role = payload.role if payload.role != UserRole.ADMIN else UserRole.OPERATOR

        # Hash password using Argon2
        hashed_pw = hash_password(payload.password)

        # Create user document
        user = User(
            name=payload.name,
            email=normalized_email,
            password_hash=hashed_pw,
            role=role,
            status=Status.ACTIVE,
            department_ids=payload.department_ids,
        )

        saved_user = await auth_repository.create_user(user)

        return RegisterResponse(
            _id=str(saved_user.id),
            name=saved_user.name,
            email=saved_user.email,
            role=saved_user.role,
            status=saved_user.status,
            departmentIds=[str(dept_id) for dept_id in saved_user.department_ids],
            createdAt=saved_user.created_at,
        )

    async def login(self, payload: LoginRequest) -> LoginResponse:
        normalized_email = payload.email.lower()

        # Find user by email
        user = await auth_repository.get_user_by_email(normalized_email)

        # Generic authentication error to prevent email enumeration
        invalid_credentials_exc = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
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
            subject=str(user.id),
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
            tokenType="bearer",
            user=user_summary,
        )


auth_service = AuthService()