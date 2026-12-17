"""BagLoop web app with production security."""

import os
import time
from collections import defaultdict
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

load_dotenv()

from agent import plan  # noqa: E402
from memory import Memory  # noqa: E402

STATIC = Path(__file__).parent / "static"
RATE_LIMIT = int(os.getenv("RATE_LIMIT", "30"))
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000").split(",")

app = FastAPI(
    title="BagLoop",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    allow_credentials=False,
)

# --- Rate limiter (in-memory, per IP) ---
_hits: dict[str, list[float]] = defaultdict(list)

def _is_rate_limited(ip: str) -> bool:
    now = time.time()
    window = _hits[ip]
    window[:] = [t for t in window if now - t < 60]
    if len(window) >= RATE_LIMIT:
        return True
    window.append(now)
    return False

@app.middleware("http")
async def security_middleware(request: Request, call_next):
    ip = request.client.host if request.client else "unknown"
    if request.url.path.startswith("/api/") and _is_rate_limited(ip):
        return JSONResponse({"error": "Too many requests. Try again in a minute."}, status_code=429)

    try:
        response: Response = await call_next(request)
    except Exception:
        return JSONResponse({"error": "Internal server error."}, status_code=500)

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' fonts.googleapis.com; "
        "font-src fonts.gstatic.com; "
        "connect-src 'self'"
    )
    return response

mem = Memory()


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "memory": mem.status}


@app.get("/api/status")
def status():
    return {"memory": mem.status, "model": os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")}


@app.get("/api/plan")
def get_plan(memory: str = "on"):
    return JSONResponse(plan(use_memory=(memory == "on"), mem=mem))


class Outcome(BaseModel):
    text: str = Field(..., min_length=5, max_length=2000)


@app.post("/api/outcome")
def record_outcome(outcome: Outcome):
    """A person records what actually happened. It goes straight into memory."""
    ok = mem.retain(
        content=outcome.text,
        context="Outcome recorded by the BagLoop operator after a pickup or a sale.",
        metadata={"source": "operator"},
    )
    return {"retained": ok, "memory": mem.status}


@app.get("/api/ask")
def ask(q: str = ""):
    """Ask memory a question directly. Uses Hindsight reflect."""
    if not q or len(q) > 500:
        return {"question": q, "answer": "[Please provide a question under 500 characters.]"}
    return {"question": q, "answer": mem.reflect(q) or "[No answer from memory.]"}
