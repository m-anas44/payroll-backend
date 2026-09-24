import time
from unittest.mock import MagicMock
from fastapi import HTTPException, Request, Response
import pytest

from app.core.rate_limiter import RateLimiter, get_client_ip


class TestRateLimiter:
    """Unit tests for the sliding window RateLimiter."""

    def test_get_client_ip_forwarded_for(self):
        req = MagicMock(spec=Request)
        req.headers = {"X-Forwarded-For": "203.0.113.195, 70.41.3.18"}
        assert get_client_ip(req) == "203.0.113.195"

    def test_get_client_ip_real_ip(self):
        req = MagicMock(spec=Request)
        req.headers = {"X-Real-IP": "198.51.100.1"}
        assert get_client_ip(req) == "198.51.100.1"

    def test_get_client_ip_fallback(self):
        req = MagicMock(spec=Request)
        req.headers = {}
        req.client.host = "192.168.1.50"
        assert get_client_ip(req) == "192.168.1.50"

    @pytest.mark.asyncio
    async def test_rate_limiter_allows_under_limit(self, monkeypatch):
        monkeypatch.setattr("app.core.rate_limiter.settings.RATE_LIMIT_ENABLED", True)
        limiter = RateLimiter(requests=3, window_seconds=60)

        req = MagicMock(spec=Request)
        req.headers = {}
        req.client.host = "10.0.0.1"
        req.method = "POST"
        req.url.path = "/api/auth/login"

        resp = Response()

        # 3 calls should pass
        for _ in range(3):
            await limiter(req, resp)

        assert resp.headers["X-RateLimit-Limit"] == "3"
        assert resp.headers["X-RateLimit-Remaining"] == "0"

    @pytest.mark.asyncio
    async def test_rate_limiter_blocks_over_limit(self, monkeypatch):
        monkeypatch.setattr("app.core.rate_limiter.settings.RATE_LIMIT_ENABLED", True)
        limiter = RateLimiter(requests=2, window_seconds=60)

        req = MagicMock(spec=Request)
        req.headers = {}
        req.client.host = "10.0.0.2"
        req.method = "POST"
        req.url.path = "/api/auth/login"

        resp = Response()

        await limiter(req, resp)
        await limiter(req, resp)

        with pytest.raises(HTTPException) as exc_info:
            await limiter(req, resp)

        assert exc_info.value.status_code == 429
        assert "Retry-After" in exc_info.value.headers
        assert exc_info.value.headers["X-RateLimit-Remaining"] == "0"

    @pytest.mark.asyncio
    async def test_rate_limiter_disabled(self, monkeypatch):
        monkeypatch.setattr("app.core.rate_limiter.settings.RATE_LIMIT_ENABLED", False)
        limiter = RateLimiter(requests=1, window_seconds=60)

        req = MagicMock(spec=Request)
        req.headers = {}
        req.client.host = "10.0.0.3"
        resp = Response()

        # Should never raise when disabled
        for _ in range(5):
            await limiter(req, resp)

    @pytest.mark.asyncio
    async def test_rate_limiter_dynamic_callable_requests(self, monkeypatch):
        monkeypatch.setattr("app.core.rate_limiter.settings.RATE_LIMIT_ENABLED", True)
        dynamic_limit = 5
        limiter = RateLimiter(requests=lambda: dynamic_limit, window_seconds=60)

        assert limiter.requests == 5
        dynamic_limit = 20
        assert limiter.requests == 20

    @pytest.mark.asyncio
    async def test_preconfigured_default_api_rate_limiter_reads_from_settings(self, monkeypatch):
        from app.core.rate_limiter import default_api_rate_limiter

        monkeypatch.setattr("app.core.rate_limiter.settings.DEFAULT_RATE_LIMIT_PER_MINUTE", 42)
        assert default_api_rate_limiter.requests == 42

