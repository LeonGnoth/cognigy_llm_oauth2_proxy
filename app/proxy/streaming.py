from __future__ import annotations

import logging
from typing import Union

import httpx
from fastapi import Response
from starlette.responses import StreamingResponse

logger = logging.getLogger(__name__)

FORWARD_HEADERS = {"content-type", "x-request-id"}


def _filter_upstream_headers(upstream_headers: httpx.Headers) -> dict[str, str]:
    return {
        k: v for k, v in upstream_headers.items() if k.lower() in FORWARD_HEADERS
    }


async def proxy_request(
    client: httpx.AsyncClient,
    target_url: str,
    body: bytes,
    headers: dict[str, str],
    stream: bool,
) -> Union[Response, StreamingResponse]:
    try:
        req = client.build_request("POST", target_url, content=body, headers=headers)
        resp = await client.send(req, stream=stream)
    except httpx.ConnectError:
        logger.exception("Failed to connect to upstream")
        return Response(
            content='{"error": {"message": "Failed to connect to upstream", "type": "proxy_error"}}',
            status_code=502,
            media_type="application/json",
        )
    except (httpx.ConnectTimeout, httpx.ReadTimeout):
        logger.exception("Upstream request timed out")
        return Response(
            content='{"error": {"message": "Upstream request timed out", "type": "proxy_error"}}',
            status_code=504,
            media_type="application/json",
        )

    if not stream:
        content = await resp.aread()
        return Response(
            content=content,
            status_code=resp.status_code,
            headers=_filter_upstream_headers(resp.headers),
            media_type=resp.headers.get("content-type", "application/json"),
        )

    upstream_headers = _filter_upstream_headers(resp.headers)

    async def _stream_body():
        try:
            async for chunk in resp.aiter_bytes():
                yield chunk
        finally:
            await resp.aclose()

    return StreamingResponse(
        _stream_body(),
        status_code=resp.status_code,
        headers=upstream_headers,
        media_type="text/event-stream",
    )
