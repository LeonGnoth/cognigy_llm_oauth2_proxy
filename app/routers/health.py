from fastapi import APIRouter, Request

router = APIRouter(tags=["health"])


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.get("/readiness")
async def readiness(request: Request):
    client = request.app.state.http_client
    if client.is_closed:
        return {"status": "not ready", "reason": "http client closed"}
    return {"status": "ready"}
