# API Reference

## POST /v1/chat/completions

Proxy endpoint for chat completions. Identical to `/chat/completions` (without `/v1` prefix).

### Request

**Headers**

| Header | Required | Description |
|--------|----------|-------------|
| `X-API-KEY` | Yes | API key for authentication |
| `Content-Type` | Yes | Must be `application/json` |

**Body (Golden Sample)**

```json
{
  "model": "gpt-4.1",
  "messages": [
    { "role": "system", "content": "You are a helpful assistant." },
    { "role": "user", "content": "Hello, how are you?" }
  ],
  "metadata": {
    "user_email": "john.doe@example.com",
    "user_gid": "gid-12345",
    "integrator": "cognigy",
    "conv_id": "conv-67890",
    "session_id": "sess-abcde"
  },
  "temperature": 0.3,
  "max_completion_tokens": 1000,
  "stream": false
}
```

**Fields**

| Field | Type | Required | Default | Constraints |
|-------|------|----------|---------|-------------|
| `model` | string | Yes | — | Any model name |
| `messages` | array | Yes | — | Min. 1 element |
| `messages[].role` | string | Yes | — | `system`, `user`, or `assistant` |
| `messages[].content` | string | Yes | — | Any text |
| `metadata` | object | Yes | — | All 5 sub-fields are required |
| `metadata.user_email` | string | Yes | — | |
| `metadata.user_gid` | string | Yes | — | |
| `metadata.integrator` | string | Yes | — | |
| `metadata.conv_id` | string | Yes | — | |
| `metadata.session_id` | string | Yes | — | |
| `temperature` | float | No | 0.3 | 0.0 – 2.0 |
| `max_completion_tokens` | int | No | 1000 | > 0 |
| `stream` | bool | No | false | true/false |

Additional fields are accepted and forwarded transparently to upstream (`extra="allow"`).

### Responses

**200 OK — Non-Streaming**

```json
{
  "choices": [
    {
      "message": {
        "role": "assistant",
        "content": "Hello! I'm doing well, thank you."
      }
    }
  ]
}
```

The response body is forwarded 1:1 from upstream.

**200 OK — Streaming (stream=true)**

```
data: {"choices":[{"delta":{"role":"assistant"},"index":0}]}

data: {"choices":[{"delta":{"content":"Hello"},"index":0}]}

data: {"choices":[{"delta":{"content":"!"},"index":0}]}

data: [DONE]

```

Content-Type: `text/event-stream`. SSE chunks are forwarded without buffering.

**401 Unauthorized — Proxy Error**

Missing or invalid API key.

```json
{ "detail": "Missing X-API-KEY header" }
```

```json
{ "detail": "Invalid API key" }
```

**422 Unprocessable Entity — Proxy Error**

Schema validation failed.

```json
{
  "detail": [
    {
      "type": "missing",
      "loc": ["body", "metadata"],
      "msg": "Field required"
    }
  ]
}
```

**4xx/5xx — Upstream Pass-Through**

Status codes from the Holmes GPT endpoint are forwarded 1:1:

| Code | Meaning |
|------|---------|
| 400 | Upstream: Bad Request |
| 429 | Upstream: Rate Limited |
| 500 | Upstream: Internal Server Error |

**502 Bad Gateway — Proxy Error**

Connection to upstream failed.

```json
{
  "error": {
    "message": "Failed to connect to upstream",
    "type": "proxy_error"
  }
}
```

**504 Gateway Timeout — Proxy Error**

Upstream did not respond in time.

```json
{
  "error": {
    "message": "Upstream request timed out",
    "type": "proxy_error"
  }
}
```

### Status Code Attribution

| Source | Codes | Description |
|--------|-------|-------------|
| Proxy | 401 | Inbound auth failed |
| Proxy | 422 | Schema validation failed |
| Proxy | 502 | Upstream unreachable |
| Proxy | 504 | Upstream timeout |
| Upstream | * | All other codes forwarded 1:1 |

---

## GET /health

Liveness probe. No authentication required.

### Response

```json
{ "status": "ok" }
```

---

## GET /readiness

Readiness probe. Checks whether the internal HTTP client is active.

### Response

**Ready:**
```json
{ "status": "ready" }
```

**Not Ready:**
```json
{ "status": "not ready", "reason": "http client closed" }
```
