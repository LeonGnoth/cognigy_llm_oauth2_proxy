import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from app.auth.mock import MockTokenProvider
from app.config import get_settings
from app.routers import chat, health


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()

    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    app.state.http_client = httpx.AsyncClient(
        timeout=httpx.Timeout(
            connect=settings.request_timeout_connect,
            read=settings.request_timeout_read,
            write=10.0,
            pool=5.0,
        ),
        limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
        http2=True,
    )

    logger = logging.getLogger(__name__)

    if settings.azure_auth_enabled:
        if settings.mock_upstream_api_key:
            logger.warning(
                "MOCK_UPSTREAM_API_KEY is set but ignored — AZURE_AUTH_ENABLED=true uses OAuth"
            )
        from azure.identity import DefaultAzureCredential

        from app.auth.outbound import AzureTokenCache

        credential = DefaultAzureCredential()
        app.state.token_provider = AzureTokenCache(credential, settings.azure_resource_scope)
    else:
        logger.info("Running in MOCK mode — using MOCK_UPSTREAM_API_KEY for upstream auth")
        app.state.token_provider = MockTokenProvider(settings.mock_upstream_api_key)

    yield
    await app.state.http_client.aclose()


app = FastAPI(
    title="Holmes GPT Auth-Bridge Proxy",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(chat.router, prefix="/v1")
app.include_router(chat.router)
