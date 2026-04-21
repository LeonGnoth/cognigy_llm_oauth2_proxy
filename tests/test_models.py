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
async def test_missing_metadata_returns_422(client, auth_headers):
    body = {
        "model": "gpt-4.1",
        "messages": [{"role": "user", "content": "Hello"}],
    }
    resp = await client.post("/v1/chat/completions", json=body, headers=auth_headers)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_missing_messages_returns_422(client, auth_headers):
    body = {
        "model": "gpt-4.1",
        "metadata": VALID_BODY["metadata"],
    }
    resp = await client.post("/v1/chat/completions", json=body, headers=auth_headers)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_empty_messages_returns_422(client, auth_headers):
    body = {**VALID_BODY, "messages": []}
    resp = await client.post("/v1/chat/completions", json=body, headers=auth_headers)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_invalid_role_returns_422(client, auth_headers):
    body = {
        **VALID_BODY,
        "messages": [{"role": "invalid_role", "content": "Hello"}],
    }
    resp = await client.post("/v1/chat/completions", json=body, headers=auth_headers)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_temperature_out_of_range_returns_422(client, auth_headers):
    body = {**VALID_BODY, "temperature": 3.0}
    resp = await client.post("/v1/chat/completions", json=body, headers=auth_headers)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_negative_max_tokens_returns_422(client, auth_headers):
    body = {**VALID_BODY, "max_completion_tokens": -1}
    resp = await client.post("/v1/chat/completions", json=body, headers=auth_headers)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_zero_max_tokens_returns_422(client, auth_headers):
    body = {**VALID_BODY, "max_completion_tokens": 0}
    resp = await client.post("/v1/chat/completions", json=body, headers=auth_headers)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_extra_fields_accepted(client, mock_upstream, auth_headers):
    import httpx

    mock_upstream.add_response(
        httpx.Response(200, text='{}', headers={"content-type": "application/json"})
    )
    body = {**VALID_BODY, "extra_field": "should be accepted"}
    resp = await client.post("/v1/chat/completions", json=body, headers=auth_headers)
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_missing_metadata_field_returns_422(client, auth_headers):
    body = {
        **VALID_BODY,
        "metadata": {
            "user_email": "test@example.com",
            # missing user_gid, integrator, conv_id, session_id
        },
    }
    resp = await client.post("/v1/chat/completions", json=body, headers=auth_headers)
    assert resp.status_code == 422
