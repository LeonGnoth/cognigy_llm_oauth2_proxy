import logging

from fastapi import APIRouter, Depends, Request

from app.auth.inbound import validate_api_key
from app.config import get_settings
from app.models.chat import ChatCompletionRequest
from app.proxy.streaming import proxy_request

logger = logging.getLogger(__name__)

router = APIRouter(tags=["chat"])


@router.post("/chat/completions")
async def chat_completions(
    request: Request,
    body: ChatCompletionRequest,
    api_key: str = Depends(validate_api_key),
):
    settings = get_settings()
    raw_body = await request.body()

    token = await request.app.state.token_provider.get_token()
    target_url = f"{settings.target_llm_endpoint.rstrip('/')}/chat/completions"
    if settings.target_api_version:
        target_url = f"{target_url}?api-version={settings.target_api_version}"

    logger.info("Proxying to: %s (stream=%s, model=%s)", target_url, body.stream, body.model)

    upstream_headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
    }

    return await proxy_request(
        client=request.app.state.http_client,
        target_url=target_url,
        body=raw_body,
        headers=upstream_headers,
        stream=body.stream,
    )
