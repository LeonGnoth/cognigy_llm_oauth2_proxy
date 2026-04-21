import json

import httpx
import pytest

VALID_BODY = {
    "model": "gpt-4.1",
    "messages": [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Hello"},
    ],
    "metadata": {
        "user_email": "test@example.com",
        "user_gid": "gid-123",
        "integrator": "cognigy",
        "conv_id": "conv-456",
        "session_id": "sess-789",
    },
    "temperature": 0.3,
    "max_completion_tokens": 1000,
}


@pytest.mark.asyncio
async def test_non_streaming_proxy(client, mock_upstream, auth_headers):
    upstream_body = json.dumps({"choices": [{"message": {"content": "Hi!"}}]})
    mock_upstream.add_response(
        httpx.Response(200, text=upstream_body, headers={"content-type": "application/json"})
    )
    resp = await client.post("/v1/chat/completions", json=VALID_BODY, headers=auth_headers)

    assert resp.status_code == 200
    assert resp.json()["choices"][0]["message"]["content"] == "Hi!"


@pytest.mark.asyncio
async def test_status_code_passthrough_429(client, mock_upstream, auth_headers):
    mock_upstream.add_response(
        httpx.Response(429, text='{"error": "rate limited"}', headers={"content-type": "application/json"})
    )
    resp = await client.post("/v1/chat/completions", json=VALID_BODY, headers=auth_headers)

    assert resp.status_code == 429


@pytest.mark.asyncio
async def test_status_code_passthrough_500(client, mock_upstream, auth_headers):
    mock_upstream.add_response(
        httpx.Response(500, text='{"error": "internal"}', headers={"content-type": "application/json"})
    )
    resp = await client.post("/v1/chat/completions", json=VALID_BODY, headers=auth_headers)

    assert resp.status_code == 500


@pytest.mark.asyncio
async def test_streaming_proxy(client, mock_upstream, auth_headers):
    sse_data = 'data: {"choices":[{"delta":{"content":"Hi"}}]}\n\ndata: [DONE]\n\n'
    streaming_body = {**VALID_BODY, "stream": True}

    mock_upstream.add_response(
        httpx.Response(200, content=sse_data.encode(), headers={"content-type": "text/event-stream"})
    )
    resp = await client.post("/v1/chat/completions", json=streaming_body, headers=auth_headers)

    assert resp.status_code == 200
    assert "Hi" in resp.text
    assert "[DONE]" in resp.text


@pytest.mark.asyncio
async def test_root_path_also_works(client, mock_upstream, auth_headers):
    upstream_body = json.dumps({"choices": []})
    mock_upstream.add_response(
        httpx.Response(200, text=upstream_body, headers={"content-type": "application/json"})
    )
    resp = await client.post("/chat/completions", json=VALID_BODY, headers=auth_headers)

    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_upstream_gets_bearer_token(client, mock_upstream, auth_headers):
    mock_upstream.add_response(
        httpx.Response(200, text='{}', headers={"content-type": "application/json"})
    )
    await client.post("/v1/chat/completions", json=VALID_BODY, headers=auth_headers)

    assert len(mock_upstream.requests) == 1
    upstream_req = mock_upstream.requests[0]
    assert upstream_req.headers["authorization"] == "Bearer test-mock-upstream-key"
    assert "x-api-key" not in {k.lower() for k in upstream_req.headers.keys()}


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_readiness(client):
    resp = await client.get("/readiness")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ready"
