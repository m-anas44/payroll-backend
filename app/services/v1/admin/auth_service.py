import asyncio
import time

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    verify_password,
)
from app.models.user import User
from app.repository.v1.auth_repository import auth_repository
from app.schemas.index import Status
from app.schemas.v1.auth import (
    LoginRequest,
    LoginResponse,
    RefreshResponse,
    UserSummary,
)
from beanie import PydanticObjectId
from fastapi import HTTPException, status


class AuthService:
    def __init__(self):
        self._user_locks: dict[str, asyncio.Lock] = {}
        self._grace_period_cache: dict[str, tuple[RefreshResponse, float]] = {}

    def _get_user_lock(self, user_id: str) -> asyncio.Lock:
        if user_id not in self._user_locks:
            self._user_locks[user_id] = asyncio.Lock()
        return self._user_locks[user_id]

    def _cleanup_expired_grace_entries(self):
        now = time.time()
        expired_keys = [k for k, (_, ts) in self._grace_period_cache.items() if now - ts > 15.0]
        for k in expired_keys:
            self._grace_period_cache.pop(k, None)

    async def login(self, payload: LoginRequest) -> LoginResponse:
        user = await auth_repository.get_user_by_email(payload.email.lower(), payload.role)

        invalid_cred_exc = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

        if not user or not verify_password(payload.password, user.password_hash):
            raise invalid_cred_exc

        if user.status != Status.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is inactive.",
            )

        user_id_str = str(user.id)
        role_str = user.role.value

        access_token = create_access_token(user_id=user_id_str, role=role_str)
        refresh_token, _ = create_refresh_token(user_id=user_id_str, role=role_str)

        return LoginResponse(
            accessToken=access_token,
            refreshToken=refresh_token,
            user=UserSummary(
                id=user_id_str,
                name=user.name,
                email=user.email,
                role=user.role,
                status=user.status,
            ),
        )

    async def refresh(self, refresh_token: str) -> RefreshResponse:
        payload = decode_refresh_token(refresh_token)
        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
            )

        user_id_str = payload.get("user_id")
        jti = payload.get("jti")

        if not user_id_str or not jti:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Malformed token identity.",
            )

        self._cleanup_expired_grace_entries()
        if jti in self._grace_period_cache:
            cached_response, _ = self._grace_period_cache[jti]
            return cached_response

        # 2. Serialize concurrent refreshes for the same user
        lock = self._get_user_lock(user_id_str)
        async with lock:
            # Re-check grace cache after acquiring lock (double-checked lock pattern)
            if jti in self._grace_period_cache:
                cached_response, _ = self._grace_period_cache[jti]
                return cached_response

            user = await User.get(PydanticObjectId(user_id_str))
            if not user or user.status != Status.ACTIVE:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User session is no longer active.",
                )

            # Issue rotated pair
            new_access_token = create_access_token(user_id=user_id_str, role=user.role.value)
            new_refresh_token, _ = create_refresh_token(user_id=user_id_str, role=user.role.value)

            response = RefreshResponse(
                accessToken=new_access_token,
                refreshToken=new_refresh_token,
            )

            # Cache the old token for 10 seconds to absorb parallel incoming network requests
            self._grace_period_cache[jti] = (response, time.time())
            return response


auth_service = AuthService()