# Architecture

## Context

### Problem

Cognigy communicates exclusively with LLM endpoints via API key (`X-API-KEY` header). The target system Holmes GPT runs on Azure and requires OAuth2.0 authentication via Azure Managed Identity. This incompatibility cannot be resolved on either the Cognigy or Holmes GPT side.

### Solution

A transparent reverse proxy that:
1. Accepts inbound requests from Cognigy (OpenAI-compatible)
2. Transforms authentication (API key -> OAuth2.0 bearer token)
3. Forwards the payload unchanged
4. Passes through SSE streaming and status codes 1:1

## System Overview

```
┌──────────┐         ┌──────────────────┐         ┌────────────┐
│          │  HTTPS   │                  │  HTTPS   │            │
│  Cognigy │────────>│  Auth-Bridge     │────────>│ Holmes GPT │
│          │         │  Proxy           │         │ (Azure)    │
│          │<────────│                  │<────────│            │
│          │  SSE    │  Port 8100       │  SSE    │            │
└──────────┘         └──────────────────┘         └────────────┘
                            │
                     ┌──────┴──────┐
                     │ Azure       │
                     │ Entra ID    │
                     │ (Token)     │
                     └─────────────┘
```

## Request Flow

```
1. Cognigy -> POST /v1/chat/completions
   Headers: X-API-KEY: <key>, Content-Type: application/json
   Body: Golden Sample JSON

2. Proxy: Inbound Auth
   - X-API-KEY present? No -> 401
   - X-API-KEY valid (hmac.compare_digest)? No -> 401

3. Proxy: Schema Validation
   - Pydantic validation of body -> On failure: 422

4. Proxy: Outbound Auth
   - Azure mode: Token from cache or DefaultAzureCredential.get_token()
   - Mock mode: Use MOCK_UPSTREAM_API_KEY

5. Proxy: Header Transformation
   - Remove X-API-KEY header
   - Add Authorization: Bearer <token>

6. Proxy: Upstream Request
   - httpx.AsyncClient.send(request, stream=True/False)
   - URL: TARGET_LLM_ENDPOINT/chat/completions[?api-version=...]

7. Proxy: Response
   - Streaming: StreamingResponse with aiter_bytes() -> SSE chunks
   - Non-streaming: Response with aread() -> JSON body
   - Upstream status code forwarded 1:1
   - Proxy-specific errors: 502 (Connection Error), 504 (Timeout)
```

## Component Architecture

### app/main.py — Application Lifecycle

- FastAPI app with `asynccontextmanager` lifespan
- Creates `httpx.AsyncClient` as singleton (HTTP/2, connection pooling)
- Initializes token provider based on mode (Azure/Mock)
- Mounts router on `/v1` and `/` (OpenAI compatibility)

### app/auth/ — Dual Authentication

**Inbound (inbound.py)**
- FastAPI dependency `validate_api_key`
- Reads `X-API-KEY` from header
- Comparison via `hmac.compare_digest` (timing-attack safe)
- Settings via dependency injection (testable)

**Outbound (outbound.py)**
- `AzureTokenCache` with `asyncio.Lock` for thread safety
- `asyncio.to_thread()` for synchronous Azure SDK call
- Pre-expiry refresh: Token renewed 60 seconds before expiration
- Prevents thundering herd on concurrent requests

**Mock (mock.py)**
- `MockTokenProvider` for local development
- Takes `MOCK_UPSTREAM_API_KEY` as static token
- Validates at startup that the key is set
- Never used in Azure mode (guard in main.py)

### app/proxy/streaming.py — Transparent Proxy

- `client.build_request()` + `client.send(req, stream=True)`: Status code available immediately, body consumed lazily
- `aiter_bytes()` instead of `aiter_lines()`: Preserves original SSE framing
- `try/finally` with `resp.aclose()`: Clean cleanup on client disconnect
- Error handling: `ConnectError` -> 502, `ConnectTimeout`/`ReadTimeout` -> 504

### app/models/chat.py — Schema Validation

- Pydantic v2 models with `extra="allow"` for forward compatibility
- Strict validation of required fields (metadata, messages, model)
- `Literal["system", "user", "assistant"]` for message roles
- Constraints: `temperature` (0-2), `max_completion_tokens` (>0), `messages` (min 1)

### app/config.py — Configuration

- `pydantic-settings` with env file support
- Loads `local_credentials.env` (primary) and `.env` (fallback)
- `extra="ignore"` tolerates unknown environment variables
- `lru_cache` for singleton settings

## Technical Decisions

### D1: httpx instead of aiohttp

**Decision**: `httpx.AsyncClient` as HTTP client.

**Rationale**:
- Native HTTP/2 support (better performance to Azure)
- `client.send(req, stream=True)` allows access to status code before body consumption
- Consistent API for sync and async
- Simple mocking via `MockTransport` in tests

### D2: aiter_bytes() instead of aiter_lines()

**Decision**: Raw byte streaming instead of line-by-line parsing.

**Rationale**:
- Preserves original SSE framing (data:, empty lines, chunking)
- No risk of splitting multi-byte characters
- Minimal overhead since no string conversion needed

### D3: hmac.compare_digest for API key comparison

**Decision**: Timing-safe string comparison instead of `==`.

**Rationale**:
- `==` is vulnerable to timing attacks (comparison aborts at first difference)
- `hmac.compare_digest` has constant runtime regardless of difference position
- Standard practice for secret comparisons

### D4: asyncio.to_thread for Azure SDK

**Decision**: Azure `DefaultAzureCredential.get_token()` runs in a thread.

**Rationale**:
- The Azure Identity SDK is synchronous and would block the event loop
- `asyncio.to_thread()` delegates the call to the thread pool
- `asyncio.Lock` prevents concurrent token refreshes (thundering herd)

### D5: Token provider as lifespan singleton

**Decision**: Token provider is created once at startup and stored in `app.state`.

**Rationale**:
- Azure credentials are initialized once (connection to Entra ID)
- Token cache lives for the entire runtime
- No per-request overhead for credential setup

### D6: Dual mount on /v1 and /

**Decision**: Chat router is mounted both with `/v1` prefix and without.

**Rationale**:
- Cognigy sends to `{base_url}/chat/completions` — the base URL may or may not include `/v1`
- Dual mount makes both variants work
- No configuration needed on the Cognigy side

### D7: Raw body forwarding after validation

**Decision**: After Pydantic validation, `request.body()` (cached) is sent to upstream.

**Rationale**:
- Exact forwarding of the original payload (no serialization artifacts)
- Extra fields are preserved (Pydantic validates, but `extra="allow"`)
- `request.body()` caches the body automatically on second call

### D8: Configurable TARGET_LLM_ENDPOINT without hardcoded /v1

**Decision**: The proxy only appends `/chat/completions` to the endpoint — `/v1` is controlled via the environment variable.

**Rationale**:
- Azure OpenAI endpoints have a different URL scheme than standard OpenAI
- Maximum flexibility: `/v1` can be part of the endpoint or not
- A query parameter `api-version` is optionally appended
