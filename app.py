"""BagLoop web app: plan the week with memory off and with memory on."""

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

load_dotenv()

from agent import plan  # noqa: E402  (after load_dotenv so keys are present)
from memory import Memory  # noqa: E402

app = FastAPI(title="BagLoop")
mem = Memory()
STATIC = Path(__file__).parent / "static"


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/api/status")
def status():
    return {"memory": mem.status, "model": os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")}


@app.get("/api/plan")
def get_plan(memory: str = "on"):
    return JSONResponse(plan(use_memory=(memory == "on"), mem=mem))


class Outcome(BaseModel):
    text: str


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
def ask(q: str):
    """Ask memory a question directly. Uses Hindsight reflect."""
    return {"question": q, "answer": mem.reflect(q) or "[No answer from memory.]"}
