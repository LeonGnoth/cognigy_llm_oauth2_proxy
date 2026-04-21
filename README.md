# Holmes GPT Auth-Bridge Proxy

Transparent reverse proxy between Cognigy and an Azure-hosted Holmes GPT endpoint. The proxy validates inbound API keys, acquires Azure OAuth2.0 bearer tokens, and forwards requests with SSE streaming 1:1.

## Why This Proxy?

Cognigy only supports OpenAI-compatible endpoints with API key authentication. Holmes GPT, however, requires Azure Managed Identity (OAuth2.0). This proxy bridges the gap without requiring changes on the Cognigy installation.

## Quick Start

```bash
# 1. Configure credentials
cp local_credentials.env.example local_credentials.env
# -> Fill in values in local_credentials.env

# 2. Start container
docker-compose up --build -d

# 3. Verify
curl http://localhost:8100/health
# -> {"status":"ok"}
```

## Architecture

```
Cognigy                          Proxy                           Holmes GPT
  |                                |                                |
  |-- POST /v1/chat/completions ->|                                |
  |   X-API-KEY: <key>            |                                |
  |   Body: Golden Sample         |-- Validate API Key             |
  |                                |-- Validate Schema (Pydantic)  |
  |                                |-- Fetch/Cache Azure Token     |
  |                                |-- POST /chat/completions ---->|
  |                                |   Authorization: Bearer <tok> |
  |                                |                                |
  |                                |<-- SSE Stream + Status Code --|
  |<-- SSE Stream + Status Code --|                                |
```

## Features

- **Dual-Auth Bridge**: Inbound X-API-KEY -> Outbound Azure OAuth2.0 Bearer Token
- **Transparent Streaming**: SSE chunks without buffering via `aiter_bytes()`
- **Status Code Pass-Through**: Upstream codes (400, 429, 500) forwarded 1:1
- **Schema Validation**: Pydantic validation of the Golden Sample structure
- **Mock Mode**: Local testing without Azure connectivity
- **OpenAI-Compatible**: `/v1/chat/completions` and `/chat/completions`

## Configuration

All settings via environment variables in `local_credentials.env`:

| Variable | Required | Description |
|----------|----------|-------------|
| `TARGET_LLM_ENDPOINT` | Yes | Base URL of the Holmes GPT endpoint |
| `LOCAL_API_KEY` | Yes | Expected API key from Cognigy (X-API-KEY header) |
| `AZURE_AUTH_ENABLED` | Yes | `true` = Azure OAuth, `false` = mock mode |
| `MOCK_UPSTREAM_API_KEY` | In mock mode | API key for upstream (only when `AZURE_AUTH_ENABLED=false`) |
| `TARGET_API_VERSION` | No | Azure API version query parameter (e.g. `2025-01-01-preview`) |
| `AZURE_RESOURCE_SCOPE` | In Azure mode | Token scope (e.g. `https://cognitiveservices.azure.com/.default`) |
| `AZURE_TENANT_ID` | In Azure mode | Azure AD Tenant ID |
| `AZURE_CLIENT_ID` | In Azure mode | App Registration Client ID |
| `AZURE_CLIENT_SECRET` | In Azure mode | App Registration Secret |
| `LOG_LEVEL` | No | `DEBUG`, `INFO` (default), `WARNING`, `ERROR` |
| `REQUEST_TIMEOUT_CONNECT` | No | Connect timeout in seconds (default: 5) |
| `REQUEST_TIMEOUT_READ` | No | Read timeout in seconds (default: 120) |

## Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/v1/chat/completions` | X-API-KEY | Chat Completion Proxy (Cognigy uses this) |
| POST | `/chat/completions` | X-API-KEY | Alias without `/v1` prefix |
| GET | `/health` | None | Liveness probe |
| GET | `/readiness` | None | Readiness probe |

## Tests

```bash
# Install dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/ -v
```

## Project Structure

```
app/
├── main.py              # FastAPI app, lifespan, router mounting
├── config.py            # pydantic-settings configuration
├── routers/
│   ├── chat.py          # POST /v1/chat/completions
│   └── health.py        # GET /health, /readiness
├── models/
│   └── chat.py          # Pydantic Golden Sample models
├── auth/
│   ├── inbound.py       # X-API-KEY validation
│   ├── outbound.py      # Azure TokenCache
│   └── mock.py          # MockTokenProvider
└── proxy/
    └── streaming.py     # httpx streaming + SSE pass-through
tests/
├── conftest.py          # Test fixtures
├── test_chat.py         # Proxy tests (streaming, status codes)
├── test_auth_inbound.py # Auth tests (401, API key)
└── test_models.py       # Validation tests (422, schema)
docs/                    # Detailed documentation
```

## Further Documentation

- [Architecture](docs/architecture.md) — System architecture and decisions
- [API Reference](docs/api-reference.md) — Request/response formats
- [Configuration](docs/configuration.md) — All environment variables in detail
- [Operations](docs/operations.md) — Deployment, monitoring, troubleshooting
