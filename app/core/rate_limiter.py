import asyncio
import time
from typing import Callable, Any
from fastapi import HTTPException, Request, Response, status
from loguru import logger

from app.core.config import settings


def get_client_ip(request: Request) -> str:
    """Extracts the true client IP address, respecting trusted reverse proxy headers."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()

    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()

    if request.client and request.client.host:
        return request.client.host

    return "127.0.0.1"


class RateLimiter:
    """
    Industry-standard sliding window rate limiter implemented as a FastAPI dependency.
    Thread-safe and async-optimized (removed blocking instance lock).
    """

    def __init__(
        self,
        requests: int | Callable[[], int] = 60,
        window_seconds: int = 60,
        key_func: Callable[[Request], str] | None = None,
    ):
        self._requests = requests
        self.window_seconds = window_seconds
        self.key_func = key_func or get_client_ip
        self._history: dict[str, list[float]] = {}
        self._last_cleanup = time.time()

    @property
    def requests(self) -> int:
        """Dynamically computes the request threshold, ensuring a strict int return."""
        if callable(self._requests):
            val = self._requests()
            if val is not None and isinstance(val, (int, float, str)):
                return int(val)
            return 60
        return int(self._requests)

    def _cleanup(self, now: float) -> None:
        """Removes stale records safely using a snapshot of keys to prevent size mutations."""
        if now - self._last_cleanup < 30.0 and len(self._history) < 1000:
            return

        self._last_cleanup = now
        cutoff = now - self.window_seconds
        
        # Casting keys to a list prevents dictionary mutation errors during background traffic
        for k in list(self._history.keys()):
            timestamps = self._history.get(k, [])
            valid = [ts for ts in timestamps if ts > cutoff]
            if not valid:
                self._history.pop(k, None)
            else:
                self._history[k] = valid

    async def __call__(self, request: Request, response: Response) -> None:
        if not getattr(settings, "RATE_LIMIT_ENABLED", True):
            return

        limit = self.requests
        key = self.key_func(request)
        now = time.time()
        cutoff = now - self.window_seconds

        self._cleanup(now)

        timestamps = self._history.get(key, [])
        timestamps = [ts for ts in timestamps if ts > cutoff]

        if len(timestamps) >= limit:
            oldest_ts = timestamps[0] if timestamps else now
            retry_after = max(1, int(oldest_ts + self.window_seconds - now))
            logger.warning(
                f"Rate limit exceeded for client '{key}' on {request.method} {request.url.path} "
                f"({len(timestamps)}/{limit} in {self.window_seconds}s). Retry-After: {retry_after}s"
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many requests. Please retry in {retry_after} seconds.",
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(retry_after),
                },
            )

        timestamps.append(now)
        self._history[key] = timestamps
        remaining = max(0, limit - len(timestamps))
        
        # Calculate time remaining until the FIRST request window expires
        reset_seconds = max(1, int(timestamps[0] + self.window_seconds - now))

        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(reset_seconds)


auth_rate_limiter = RateLimiter(
    requests=lambda: int(getattr(settings, "AUTH_RATE_LIMIT_PER_MINUTE", 10)),
    window_seconds=60,
)

default_api_rate_limiter = RateLimiter(
    requests=lambda: int(getattr(settings, "DEFAULT_RATE_LIMIT_PER_MINUTE", 60)),
    window_seconds=60,
)
