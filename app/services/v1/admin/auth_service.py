import asyncio
import time
from typing import Any

from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    verify_dummy_password,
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


class AuthService:
    def __init__(self):
        # Bounded locks: stores (asyncio.Lock, last_accessed_timestamp)
        self._user_locks: dict[str, tuple[asyncio.Lock, float]] = {}
        # Grace cache: stores jti -> (RefreshResponse, timestamp)
        self._grace_period_cache: dict[str, tuple[RefreshResponse, float]] = {}

    def _get_user_lock(self, user_id: str) -> asyncio.Lock:
        now = time.time()
        # Clean up idle locks older than 60 seconds to prevent unbounded memory growth
        if len(self._user_locks) > 200:
            stale_locks = [uid for uid, (_, last_seen) in self._user_locks.items() if now - last_seen > 60.0]
            for uid in stale_locks:
                self._user_locks.pop(uid, None)

        if user_id in self._user_locks:
            lock, _ = self._user_locks[user_id]
            self._user_locks[user_id] = (lock, now)
            return lock

        new_lock = asyncio.Lock()
        self._user_locks[user_id] = (new_lock, now)
        return new_lock

    def _cleanup_expired_grace_entries(self):
        now = time.time()
        expired_keys = [k for k, (_, ts) in self._grace_period_cache.items() if now - ts > 15.0]
        for k in expired_keys:
            self._grace_period_cache.pop(k, None)

    async def login(self, payload: LoginRequest) -> LoginResponse:
        user = await auth_repository.get_user_by_email(payload.email, payload.role)

        invalid_cred_exc = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

        # Timing attack defense: execute dummy Argon2 hash if user does not exist
        if not user:
            verify_dummy_password(payload.password)
            raise invalid_cred_exc

        if not verify_password(payload.password, user.password_hash):
            raise invalid_cred_exc

        if user.status != Status.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is inactive.",
            )

        assert user.id is not None
        user_id_str = str(user.id)
        role_str = user.role.value

        access_token = create_access_token(user_id=user_id_str, role=role_str)
        refresh_token, jti = create_refresh_token(user_id=user_id_str, role=role_str)

        # Record active refresh token JTI in database
        user.current_refresh_jti = jti
        await auth_repository.update_user(user)

        return LoginResponse(
            accessToken=access_token,
            refreshToken=refresh_token,
            user=UserSummary(
                userPublicId=user.user_public_id,
                id=user.user_public_id,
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

        if not user_id_str or not jti or not PydanticObjectId.is_valid(user_id_str):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Malformed token identity.",
            )

        # 1. Absorb parallel duplicate requests within the 15-second grace window
        self._cleanup_expired_grace_entries()
        if jti in self._grace_period_cache:
            cached_response, _ = self._grace_period_cache[jti]
            return cached_response

        # 2. Serialize concurrent refreshes for this user
        lock = self._get_user_lock(user_id_str)
        async with lock:
            if jti in self._grace_period_cache:
                cached_response, _ = self._grace_period_cache[jti]
                return cached_response

            user = await User.get(PydanticObjectId(user_id_str))
            if not user or user.status != Status.ACTIVE:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User session is no longer active.",
                )

            # 3. Replay Protection: Ensure presented JTI is currently the active one
            if user.current_refresh_jti != jti:
                # Potential token compromise: invalidate session immediately
                user.current_refresh_jti = None
                await auth_repository.update_user(user)
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Refresh token has been revoked or superseded.",
                )

            # 4. Issue rotated token pair
            new_access_token = create_access_token(user_id=user_id_str, role=user.role.value)
            new_refresh_token, new_jti = create_refresh_token(user_id=user_id_str, role=user.role.value)

            # Update database to the new JTI
            user.current_refresh_jti = new_jti
            await auth_repository.update_user(user)

            response = RefreshResponse(
                accessToken=new_access_token,
                refreshToken=new_refresh_token,
            )

            # Allow duplicate concurrent requests to succeed during the grace window
            self._grace_period_cache[jti] = (response, time.time())
            return response

    async def logout(self, user: User) -> None:
        """Invalidates active refresh tokens on the server."""
        user.current_refresh_jti = None
        await auth_repository.update_user(user)


auth_service = AuthService()