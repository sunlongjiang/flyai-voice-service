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
from intent import detect_intent, is_followup, rewrite_query
from client import call_node_service, check_node_health
from summarizer import summarize_results

app = FastAPI(title="FlyAI Voice Service")

cache = TTLCache()
sessions = SessionStore()

STATIC_DIR = Path(__file__).parent.parent / "web-console" / "dist"

# Structured logging
def log(level, msg, **kwargs):
    entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "level": level, "service": "python-api", "msg": msg}
    entry.update(kwargs)
    print(json.dumps(entry, ensure_ascii=False))


# Periodic cleanup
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

    # Check session context for follow-up
    context = sessions.get(session_id) if session_id else None
    original_text = text

    if context and is_followup(text, context):
        text = rewrite_query(text, context)
        log("info", "query rewritten", request_id=request_id, original=original_text, rewritten=text)

    # Intent detection
    intent, words = detect_intent(text)

    # Cache check
    cache_key = f"{intent}:{text}"
    cached = cache.get(cache_key)
    if cached:
        latency = time.time() - start_time
        log("info", "cache hit", request_id=request_id, query=text, intent=intent, latency_ms=int(latency * 1000))
        return {
            "type": intent,
            "data": cached.get("data"),
            "summary": cached.get("summary", ""),
            "raw": cached,
            "meta": {
                "intent": intent, "words": words, "cached": True,
                "latency_ms": int(latency * 1000), "request_id": request_id,
            },
        }

    # Execute search
    if intent == "combined":
        result = await _combined_search(text, request_id)
    else:
        endpoint = {
            "flight": "/api/flight",
            "hotel": "/api/hotel",
            "poi": "/api/poi",
        }.get(intent, "/api/search")
        result = await call_node_service(endpoint, {"query": text}, request_id)

    # Generate TTS summary
    summary = summarize_results(intent, result)

    # Cache successful results
    if result.get("success"):
        cache.set(cache_key, {**result, "summary": summary})

    # Update session
    if session_id:
        sessions.update(session_id, {
            "query": original_text,
            "intent": intent,
            "last_result": result,
        })

    latency = time.time() - start_time
    log("info", "query completed",
        request_id=request_id, query=text, intent=intent,
        success=result.get("success", False), cached=False,
        latency_ms=int(latency * 1000))

    if not result.get("success"):
        error = result.get("error", "unknown")
        message = result.get("message", "查询失败")
        status_map = {
            "service_unavailable": 502,
            "circuit_open": 502,
            "service_busy": 503,
            "timeout": 504,
        }
        status_code = status_map.get(error, 502)
        return JSONResponse(status_code=status_code, content={
            "error": error, "message": message
        })

    return {
        "type": intent,
        "data": result.get("data"),
        "summary": summary,
        "raw": result,
        "meta": {
            "intent": intent, "words": words, "cached": False,
            "latency_ms": int(latency * 1000), "request_id": request_id,
            "rewritten": text != original_text,
            "original_query": original_text if text != original_text else None,
        },
    }


async def _combined_search(query, request_id):
    tasks = [
        call_node_service("/api/flight", {"query": query}, request_id),
        call_node_service("/api/hotel", {"query": query}, request_id),
        call_node_service("/api/poi", {"query": query}, request_id),
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    labels = ["flight", "hotel", "poi"]

    combined_data = {}
    any_success = False
    for label, r in zip(labels, results):
        if isinstance(r, Exception):
            combined_data[label] = {"success": False, "error": "exception", "message": str(r)}
        else:
            combined_data[label] = r
            if r.get("success"):
                any_success = True

    return {
        "success": any_success,
        "data": combined_data,
        "combined": True,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
