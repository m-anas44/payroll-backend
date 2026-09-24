import pytest


class TestMainRootEndpointIntegration:
    """Integration tests for root endpoint and base observability middleware."""

    @pytest.mark.asyncio
    async def test_root_endpoint_returns_welcome_message(self, client):
        response = await client.get("/")

        assert response.status_code == 200
        res_json = response.json()
        assert "Welcome to the Payroll API Service" in res_json["message"]
        assert res_json["status"] == 200

    @pytest.mark.asyncio
    async def test_observability_middleware_adds_request_headers(self, client):
        response = await client.get("/")

        assert response.status_code == 200
        assert "x-request-id" in response.headers
        assert "x-process-time" in response.headers
        assert len(response.headers["x-request-id"]) > 0
        assert response.headers["x-process-time"].endswith("ms")
