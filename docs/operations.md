# Operations & Troubleshooting

## Local Development

### Prerequisites

- Docker and Docker Compose
- `local_credentials.env` with valid values

### Start

```bash
docker-compose up --build -d
```

### Stop

```bash
docker-compose down
```

### Logs

```bash
# Live stream
docker-compose logs -f proxy

# Last 100 lines
docker-compose logs --tail=100 proxy
```

### Restart After Code Changes

```bash
docker-compose up --build -d
```

## Verification

### Health Check

```bash
curl http://localhost:8100/health
# {"status":"ok"}
```

### Readiness Check

```bash
curl http://localhost:8100/readiness
# {"status":"ready"}
```

### Test Authentication

```bash
# Without key -> 401
curl -s http://localhost:8100/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"gpt-4.1","messages":[{"role":"user","content":"Hi"}],"metadata":{"user_email":"t@t.com","user_gid":"g","integrator":"c","conv_id":"c","session_id":"s"}}'

# With key -> Proxy forwards to upstream
curl -s http://localhost:8100/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "X-API-KEY: <your-LOCAL_API_KEY>" \
  -d '{"model":"gpt-4.1","messages":[{"role":"user","content":"Hi"}],"metadata":{"user_email":"t@t.com","user_gid":"g","integrator":"c","conv_id":"c","session_id":"s"}}'
```

### Test Schema Validation

```bash
# Missing metadata -> 422
curl -s http://localhost:8100/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "X-API-KEY: <your-LOCAL_API_KEY>" \
  -d '{"model":"gpt-4.1","messages":[{"role":"user","content":"Hi"}]}'
```

## Postman

### Collection Setup

1. Variable `base_url` = `http://localhost:8100`
2. Variable `api_key` = value from `LOCAL_API_KEY`

### Create Request

- **POST** `{{base_url}}/v1/chat/completions`
- Header: `X-API-KEY: {{api_key}}`
- Body: Golden Sample JSON (see API Reference)

### Streaming in Postman

- Set `"stream": true` in the body
- Response appears as SSE stream

## Tests

### Run

```bash
# All tests
pytest tests/ -v

# Auth tests only
pytest tests/test_auth_inbound.py -v

# Schema tests only
pytest tests/test_models.py -v
```

### Test Overview (20 Tests)

| File | Tests | Validates |
|------|-------|-----------|
| `test_chat.py` | 9 | Proxy, streaming, status codes, URL routing, bearer token |
| `test_auth_inbound.py` | 3 | Missing key, invalid key, valid key |
| `test_models.py` | 8 | Missing fields, invalid values, extra fields |

## Troubleshooting

### Container Does Not Start

```bash
docker-compose logs proxy
```

**"MOCK_UPSTREAM_API_KEY must be set when AZURE_AUTH_ENABLED=false"**
-> Set `MOCK_UPSTREAM_API_KEY` in `local_credentials.env`.

**"error: No module named 'app'"**
-> Rebuild Dockerfile: `docker-compose up --build -d`

### 401 With Correct Key

- Check: Is the client sending the key as `X-API-KEY` header (not `Authorization`)?
- Check: Does the value in `LOCAL_API_KEY` match exactly? (whitespace, line breaks)

### 502 Bad Gateway

- Upstream is unreachable
- Verify `TARGET_LLM_ENDPOINT`
- Check DNS resolution in container: `docker-compose exec proxy nslookup <host>`
- Check firewall/VPN

### 504 Gateway Timeout

- Upstream responds too slowly
- Increase `REQUEST_TIMEOUT_READ` (default: 120s)

### Streaming Breaks Off

- `REQUEST_TIMEOUT_READ` must be greater than the expected completion duration
- For very long responses, increase to 300s or more

### Wrong Upstream Endpoint

Check logs:
```
INFO app.routers.chat Proxying to: https://..../chat/completions?api-version=... (stream=False, model=gpt-4.1)
```

If the URL is incorrect: adjust `TARGET_LLM_ENDPOINT` and `TARGET_API_VERSION` in the env file.

## Kubernetes Deployment

### Readiness/Liveness Probes

```yaml
livenessProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 5
  periodSeconds: 10

readinessProbe:
  httpGet:
    path: /readiness
    port: 8000
  initialDelaySeconds: 5
  periodSeconds: 10
```

### Azure Workload Identity

On AKS with `AZURE_AUTH_ENABLED=true`:
- Pod service account must have Federated Identity Credential
- `AZURE_TENANT_ID`, `AZURE_CLIENT_ID` are automatically injected
- `AZURE_CLIENT_SECRET` is **not** needed (Workload Identity uses token exchange)

### Secrets as Kubernetes Secrets

```yaml
env:
  - name: LOCAL_API_KEY
    valueFrom:
      secretKeyRef:
        name: holmesgpt-proxy
        key: local-api-key
  - name: AZURE_RESOURCE_SCOPE
    value: "https://cognitiveservices.azure.com/.default"
  - name: AZURE_AUTH_ENABLED
    value: "true"
```
