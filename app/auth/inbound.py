from __future__ import annotations

import hmac

from fastapi import Depends, Header, HTTPException

from app.config import Settings, get_settings


async def validate_api_key(
    x_api_key: str = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> str:
    if x_api_key is None:
        raise HTTPException(status_code=401, detail="Missing X-API-KEY header")

    if not hmac.compare_digest(x_api_key, settings.local_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key")

    return x_api_key
