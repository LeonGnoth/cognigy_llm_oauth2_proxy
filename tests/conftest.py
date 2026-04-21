from __future__ import annotations

from typing import List

import httpx
import pytest
from httpx import ASGITransport, AsyncClient

from app.auth.mock import MockTokenProvider
from app.config import Settings, get_settings
from app.main import app

TEST_API_KEY = "test-api-key"


def get_test_settings() -> Settings:
    return Settings(
        target_llm_endpoint="http://mock-upstream:8080",
        local_api_key=TEST_API_KEY,
        azure_auth_enabled=False,
        log_level="DEBUG",
    )


class MockUpstream:
    """Simple mock for upstream HTTP responses."""

    def __init__(self):
        self.responses: List[httpx.Response] = []
        self.requests: List[httpx.Request] = []

    def add_response(self, response: httpx.Response):
        self.responses.append(response)

    async def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.responses:
            return self.responses.pop(0)
        return httpx.Response(502, text="No mock configured")


@pytest.fixture
def override_settings():
    app.dependency_overrides[get_settings] = get_test_settings
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def mock_upstream():
    return MockUpstream()


@pytest.fixture
async def client(override_settings, mock_upstream):
    app.state.http_client = httpx.AsyncClient(
        transport=httpx.MockTransport(mock_upstream.handler),
        timeout=httpx.Timeout(connect=5.0, read=120.0, write=10.0, pool=5.0),
    )
    app.state.token_provider = MockTokenProvider("test-mock-upstream-key")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    await app.state.http_client.aclose()


@pytest.fixture
def auth_headers():
    return {"X-API-KEY": TEST_API_KEY}
