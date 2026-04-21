import pytest

VALID_BODY = {
    "model": "gpt-4.1",
    "messages": [{"role": "user", "content": "Hello"}],
    "metadata": {
        "user_email": "test@example.com",
        "user_gid": "gid-123",
        "integrator": "cognigy",
        "conv_id": "conv-456",
        "session_id": "sess-789",
    },
}


@pytest.mark.asyncio
async def test_missing_api_key_returns_401(client, mock_upstream):
    resp = await client.post("/v1/chat/completions", json=VALID_BODY)
    assert resp.status_code == 401
    assert "Missing" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_invalid_api_key_returns_401(client, mock_upstream):
    resp = await client.post(
        "/v1/chat/completions",
        json=VALID_BODY,
        headers={"X-API-KEY": "wrong-key"},
    )
    assert resp.status_code == 401
    assert "Invalid" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_valid_api_key_proceeds(client, mock_upstream, auth_headers):
    import httpx

    mock_upstream.add_response(
        httpx.Response(200, text='{}', headers={"content-type": "application/json"})
    )
    resp = await client.post(
        "/v1/chat/completions",
        json=VALID_BODY,
        headers=auth_headers,
    )
    assert resp.status_code == 200
