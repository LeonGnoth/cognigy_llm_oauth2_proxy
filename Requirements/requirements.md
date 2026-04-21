# Epic: [ACP-2 Compliance] Transparent Auth-Bridge Proxy for Holmes GPT

## Context & Architecture
This proxy bridges Cognigy and an Azure-hosted Holmes GPT endpoint. 
- **Inbound:** Cognigy sends an OpenAI-compatible request with an `X-API-KEY`.
- **Transformation:** The proxy validates the key, fetches an OAuth2.0 token via Azure Managed Identity, and swaps the headers.
- **Payload:** Cognigy already sends the "Golden Sample" structure (including the metadata block), so the proxy acts as a transparent pass-through.
- **Streaming:** Real-time SSE streaming is mandatory.
- **Status Code Transparency:** The proxy must pass through upstream status codes (from Holmes GPT) 1:1. It only issues its own status codes if the failure occurs within the proxy itself.

---

## Issue 1: [Backend] FastAPI Core, Local Docker & Transparent Streaming

**Description:**
Initialize the FastAPI service to accept the Holmes-compatible JSON structure and stream it directly to the target endpoint.

**Technical Requirements:**
- **Framework:** FastAPI with `uvicorn`.
- **Client:** Use `httpx.AsyncClient` (managed as a lifespan singleton) for non-blocking outbound requests.
- **Streaming:** Implement `StreamingResponse` to pipe SSE chunks from the target LLM back to Cognigy without buffering.
- **Status Mapping:** - **Pass-through:** If Holmes GPT returns a response, return the exact status code (e.g., 400, 429, 500) and body to Cognigy.
    - **Proxy Error:** Return appropriate codes if the proxy itself fails (e.g., 500 if the connection to the target times out).
- **Docker Setup:** - `Dockerfile` using a Python-slim base image.
    - `docker-compose.yml` for local development.
    - `.env` support for `TARGET_LLM_ENDPOINT` and `LOCAL_API_KEY`.
- **Proxy Endpoint:** The endpoint is available under defined and static URL and uses the same URL structure as Open AI endpoints (fully open AI compatible), so that Cognigy uses the base URL adds the specific "chat" related URL parts. This is absoluty MANDATORY because this URL creation cannot be changed on Cognigy end.

**Acceptance Criteria:**
- The service starts via `docker-compose up`.
- Upstream status codes (e.g., 429 for rate limits) are returned 1:1 to the client.
- A request to the Docker-hosted endpoint is successfully proxied to the target.
- The developer can toggle between local mock-auth and real Azure auth via environment flags.
- The Time-to-First-Token (TTFT) overhead introduced by the proxy is <50ms.
- Streaming remains stable for long-form completions.

---

## Issue 2: [Security] Dual-Authentication Bridge & Identity Management

**Description:**
Implement the inbound API-Key validation and the outbound OAuth2.0 token swap.

**Technical Requirements:**
- **Inbound Auth:** Validate the `X-API-KEY` header against a value stored in environment variables.
- **Outbound Auth:** Integrate `Azure.Identity` (`DefaultAzureCredential`) to fetch tokens for the Holmes GPT resource scope.
- **Token Caching:** Implement an in-memory cache to reuse Bearer tokens until expiration (minimizing Entra ID latency).
- **Error Handling:** - Return `401 Unauthorized` if the inbound API-key is invalid.
    - Return `500 Internal Server Error` (or a more specific auth error) if the Entra ID token fetch fails.
- Transformation: Replace the incoming API-Key header with the Authorization: Bearer <Token> header for the outbound request.

**Acceptance Criteria:**
- Missing or invalid API keys result in a 401 issued by the Proxy.
- Outbound requests are authorized via Azure Entra ID using Managed Identity.

---

## Issue 3: Schema Validation

**Description:**
Prepare the deployment manifests for AKS and implement a Pydantic validation layer for the incoming "Golden Sample" payload.

**Technical Requirements:**
- **Schema Validation:** Use Pydantic to validate the incoming request. 
    - If validation fails, return `422 Unprocessable Entity`.

**Target JSON Schema (The Golden Sample):**
```json
{
  "model": "gpt-4.1",
  "messages": [
    { "role": "system", "content": "..." },
    { "role": "user", "content": "..." }
  ],
  "metadata": {
    "user_email": "str",
    "user_gid": "str",
    "integrator": "str",
    "conv_id": "str",
    "session_id": "str"
  },
  "temperature": 0.3,
  "max_completion_tokens": 1000
}