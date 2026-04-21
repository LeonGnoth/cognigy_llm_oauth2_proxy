# Configuration

All settings are controlled via environment variables. The proxy reads them from `local_credentials.env` (primary) and `.env` (fallback). System environment variables override values from env files.

## Environment Variables

### Proxy Core

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `TARGET_LLM_ENDPOINT` | Yes | `http://localhost:11434` | Base URL of the Holmes GPT endpoint. The proxy appends `/chat/completions`. |
| `TARGET_API_VERSION` | No | (empty) | Appended as `?api-version=<value>` query parameter. Example: `2025-01-01-preview` |
| `LOCAL_API_KEY` | Yes | `dev-api-key-change-me` | API key that Cognigy sends in the `X-API-KEY` header. |

### Authentication

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `AZURE_AUTH_ENABLED` | Yes | `false` | `true` = Azure OAuth2.0, `false` = mock mode |
| `MOCK_UPSTREAM_API_KEY` | In mock mode | (empty) | Static API key for upstream. Only active when `AZURE_AUTH_ENABLED=false`. Sent as `Authorization: Bearer <key>`. |
| `AZURE_RESOURCE_SCOPE` | In Azure mode | (empty) | Token scope for Azure Entra ID. Example: `https://cognitiveservices.azure.com/.default` |
| `AZURE_TENANT_ID` | In Azure mode | — | Azure AD Tenant ID (read by `DefaultAzureCredential`) |
| `AZURE_CLIENT_ID` | In Azure mode | — | App Registration Client ID (read by `DefaultAzureCredential`) |
| `AZURE_CLIENT_SECRET` | In Azure mode | — | App Registration Secret (read by `DefaultAzureCredential`) |

### Operations

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `LOG_LEVEL` | No | `INFO` | Python log level: `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `REQUEST_TIMEOUT_CONNECT` | No | `5.0` | TCP connection timeout to upstream (seconds) |
| `REQUEST_TIMEOUT_READ` | No | `120.0` | Read timeout for upstream responses (seconds). Set high for long-form completions. |

## Auth Modes in Detail

### Mock Mode (`AZURE_AUTH_ENABLED=false`)

For local development and testing. The `MOCK_UPSTREAM_API_KEY` is sent directly as the bearer token to upstream.

```
AZURE_AUTH_ENABLED=false
MOCK_UPSTREAM_API_KEY=sk-abc123...
TARGET_LLM_ENDPOINT=https://convaidemo-model.openai.azure.com/openai/deployments/gpt-4.1
```

Result: `Authorization: Bearer sk-abc123...` in the upstream request.

**Security**: The mock key is used **exclusively** when `AZURE_AUTH_ENABLED=false`. In Azure mode it is ignored and a warning is logged.

### Azure Mode (`AZURE_AUTH_ENABLED=true`)

For production. `DefaultAzureCredential` automatically acquires an OAuth2.0 token:

- **On AKS**: Workload Identity Federation (no secret needed)
- **Locally**: Client Credentials Flow with `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`

```
AZURE_AUTH_ENABLED=true
AZURE_RESOURCE_SCOPE=https://cognitiveservices.azure.com/.default
AZURE_TENANT_ID=12345678-...
AZURE_CLIENT_ID=abcdefgh-...
AZURE_CLIENT_SECRET=secret123...
```

Result: `Authorization: Bearer <azure-oauth-token>` in the upstream request.

**Token Caching**: Tokens are cached in-memory and renewed 60 seconds before expiration. An `asyncio.Lock` prevents concurrent token refreshes.

## URL Construction

The proxy constructs the upstream URL from two parts:

```
{TARGET_LLM_ENDPOINT}/chat/completions[?api-version={TARGET_API_VERSION}]
```

### Examples

| TARGET_LLM_ENDPOINT | TARGET_API_VERSION | Resulting URL |
|----------------------|--------------------|---------------|
| `https://host.com/openai/deployments/gpt-4.1` | `2025-01-01-preview` | `https://host.com/openai/deployments/gpt-4.1/chat/completions?api-version=2025-01-01-preview` |
| `https://host.com/v1` | (empty) | `https://host.com/v1/chat/completions` |
| `https://host.com/openai/deployments/gpt-4.1/v1` | `2025-01-01-preview` | `https://host.com/openai/deployments/gpt-4.1/v1/chat/completions?api-version=2025-01-01-preview` |

## Env File Priority

1. System environment variables (highest priority)
2. `local_credentials.env`
3. `.env` (lowest priority)

Unknown variables in env files are ignored (`extra="ignore"`).

## Docker Compose

```yaml
services:
  proxy:
    build: .
    ports:
      - "8100:8000"      # Host:Container
    env_file: local_credentials.env
    restart: unless-stopped
```

Port 8100 is configured since port 8000 is frequently occupied by other services.
