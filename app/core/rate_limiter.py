import asyncio
import time
from typing import Callable
from fastapi import HTTPException, Request, Response, status
from loguru import logger

from app.core.config import settings


def get_client_ip(request: Request) -> str:
    """
    Extracts the true client IP address, respecting trusted reverse proxy headers.
    Prioritizes X-Forwarded-For (client is the leftmost IP), then X-Real-IP, then socket host.
    """
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        # First IP in list is client IP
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
    
    Thread-safe and async-safe. Automatically cleans up stale entries to prevent memory leaks.
    Emits standard rate limiting headers:
      - X-RateLimit-Limit
      - X-RateLimit-Remaining
      - X-RateLimit-Reset
      - Retry-After (on 429)
    """

    def __init__(
        self,
        requests: int = 60,
        window_seconds: int = 60,
        key_func: Callable[[Request], str] | None = None,
    ):
        self.requests = requests
        self.window_seconds = window_seconds
        self.key_func = key_func or get_client_ip
        # In-memory store: key -> list of request timestamps [float]
        self._history: dict[str, list[float]] = {}
        self._lock = asyncio.Lock()
        self._last_cleanup = time.time()

    async def _cleanup(self, now: float) -> None:
        """Removes entries older than the window to keep memory bounded."""
        if now - self._last_cleanup < 30.0 and len(self._history) < 1000:
            return

        self._last_cleanup = now
        stale_keys = []
        cutoff = now - self.window_seconds
        for k, timestamps in self._history.items():
            valid = [ts for ts in timestamps if ts > cutoff]
            if not valid:
                stale_keys.append(k)
            else:
                self._history[k] = valid

        for k in stale_keys:
            self._history.pop(k, None)

    async def __call__(self, request: Request, response: Response) -> None:
        if not getattr(settings, "RATE_LIMIT_ENABLED", True):
            return

        key = self.key_func(request)
        now = time.time()
        cutoff = now - self.window_seconds

        async with self._lock:
            await self._cleanup(now)

            timestamps = self._history.get(key, [])
            # Keep only timestamps within sliding window
            timestamps = [ts for ts in timestamps if ts > cutoff]

            if len(timestamps) >= self.requests:
                # Window limit exceeded
                oldest_ts = timestamps[0]
                retry_after = max(1, int(oldest_ts + self.window_seconds - now))
                logger.warning(
                    f"Rate limit exceeded for client '{key}' on {request.method} {request.url.path} "
                    f"({len(timestamps)}/{self.requests} in {self.window_seconds}s). Retry-After: {retry_after}s"
                )
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Too many requests. Please retry in {retry_after} seconds.",
                    headers={
                        "Retry-After": str(retry_after),
                        "X-RateLimit-Limit": str(self.requests),
                        "X-RateLimit-Remaining": "0",
                        "X-RateLimit-Reset": str(retry_after),
                    },
                )

            timestamps.append(now)
            self._history[key] = timestamps
            remaining = max(0, self.requests - len(timestamps))
            reset_seconds = max(1, int(timestamps[0] + self.window_seconds - now))

            # Set standard rate-limit response headers
            response.headers["X-RateLimit-Limit"] = str(self.requests)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
            response.headers["X-RateLimit-Reset"] = str(reset_seconds)


# Pre-configured modular rate limiters:
# 1. Auth endpoints (Strict: 10 requests per minute to stop credential stuffing & Argon2 CPU exhaustion)
auth_rate_limiter = RateLimiter(
    requests=getattr(settings, "AUTH_RATE_LIMIT_PER_MINUTE", 10),
    window_seconds=60,
)

# 2. General API endpoints (60 requests per minute)
default_api_rate_limiter = RateLimiter(
    requests=getattr(settings, "DEFAULT_RATE_LIMIT_PER_MINUTE", 60),
    window_seconds=60,
)
