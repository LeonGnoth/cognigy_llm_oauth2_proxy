from __future__ import annotations

import asyncio
import logging
import time
from typing import Optional, Protocol

logger = logging.getLogger(__name__)


class TokenProvider(Protocol):
    async def get_token(self) -> str: ...


class AzureTokenCache:
    """Thread-safe token cache for Azure DefaultAzureCredential."""

    def __init__(self, credential, scope: str):
        self._credential = credential
        self._scope = scope
        self._token = None
        self._lock = asyncio.Lock()

    async def get_token(self) -> str:
        async with self._lock:
            now = time.time()
            if self._token is None or self._token.expires_on - now < 60:
                logger.info("Refreshing Azure token for scope: %s", self._scope)
                try:
                    self._token = await asyncio.to_thread(
                        self._credential.get_token, self._scope
                    )
                except Exception:
                    logger.exception("Failed to fetch Azure token")
                    raise
            return self._token.token
