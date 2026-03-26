import asyncio
import json
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from cache import TTLCache
from session import SessionStore
from agent import run_agent
from client import check_node_health

app = FastAPI(title="FlyAI Voice Service")

cache = TTLCache()
sessions = SessionStore()

STATIC_DIR = Path(__file__).parent.parent / "web-console" / "dist"


def log(level, msg, **kwargs):
    entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "level": level, "service": "python-api", "msg": msg}
    entry.update(kwargs)
    print(json.dumps(entry, ensure_ascii=False))


async def cleanup_task():
    while True:
        await asyncio.sleep(60)
        cache.cleanup_expired()
        sessions.cleanup_expired()


@app.on_event("startup")
async def startup():
    asyncio.create_task(cleanup_task())
    if STATIC_DIR.exists():
        app.mount("/console", StaticFiles(directory=str(STATIC_DIR), html=True), name="console")
        log("info", f"Serving web console from {STATIC_DIR}")


@app.get("/health")
async def health():
    node_health = await check_node_health()
    node_ok = node_health.get("status") == "ok"
    return {
        "status": "ok" if node_ok else "degraded",
        "node_service": node_health.get("status", "down"),
        "cache_size": cache.size,
        "session_count": sessions.size,
    }


@app.post("/v1/voice-query")
async def voice_query(request: Request):
    start_time = time.time()
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4())[:8])

    body = await request.json()
    text = body.get("text", "").strip()
    session_id = body.get("session_id", "")

    if not text:
        return JSONResponse(status_code=400, content={
            "error": "invalid_request", "message": "缺少 text 字段"
        })

    # Session context for multi-turn
    context = sessions.get(session_id) if session_id else None

    # Cache check
    cache_key = f"agent:{text}"
    cached = cache.get(cache_key)
    if cached:
        latency = time.time() - start_time
        log("info", "cache hit", request_id=request_id, query=text, latency_ms=int(latency * 1000))
        return {
            "type": "agent",
            "data": cached.get("data"),
            "summary": cached.get("summary", ""),
            "raw": cached,
            "meta": {
                "cached": True, "latency_ms": int(latency * 1000),
                "request_id": request_id, "tool_calls": cached.get("tool_calls", []),
            },
        }

    # Run LLM Agent
    result = await run_agent(text, session_context=context, request_id=request_id)

    # Cache successful results
    if result.get("success"):
        cache.set(cache_key, result)

    # Update session
    if session_id:
        sessions.update(session_id, {
            "query": text,
            "summary": result.get("summary", ""),
            "tool_calls": result.get("tool_calls", []),
        })

    latency = time.time() - start_time
    tool_count = len(result.get("tool_calls", []))
    log("info", "agent query completed",
        request_id=request_id, query=text,
        tool_calls=tool_count, success=result.get("success", False),
        latency_ms=int(latency * 1000))

    if not result.get("success") and not result.get("summary"):
        return JSONResponse(status_code=502, content={
            "error": "agent_failed", "message": "查询失败，请稍后重试"
        })

    return {
        "type": "agent",
        "data": result.get("data"),
        "summary": result.get("summary", ""),
        "raw": result,
        "meta": {
            "cached": False, "latency_ms": int(latency * 1000),
            "request_id": request_id,
            "tool_calls": result.get("tool_calls", []),
            "timing": result.get("timing", {}),
        },
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
