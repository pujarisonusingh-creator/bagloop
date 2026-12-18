"""BagLoop web app with production security and SQLite CRUD."""

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

load_dotenv()

from agent import plan  # noqa: E402
from memory import Memory  # noqa: E402
import database as db  # noqa: E402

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
    allow_methods=["GET", "POST", "PUT", "DELETE"],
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


# --- Init DB on startup ---
@app.on_event("startup")
def startup():
    db.init_db()
    db.seed_demo_data()


mem = Memory()


# --- Static ---
@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "memory": mem.status}


@app.get("/api/status")
def status():
    return {"memory": mem.status, "model": os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")}


# --- Dashboard ---
@app.get("/api/dashboard")
def dashboard():
    stats = db.get_dashboard_stats()
    activities = db.get_activities(10)
    chart = db.get_weekly_chart_data()
    best_society = db.get_best_society()
    best_buyer = db.get_best_buyer()
    expense_breakdown = db.get_expense_breakdown()
    revenue_by_buyer = db.get_revenue_by_buyer()
    return {
        "stats": stats,
        "activities": activities,
        "chart": chart,
        "best_society": best_society,
        "best_buyer": best_buyer,
        "expense_breakdown": expense_breakdown,
        "revenue_by_buyer": revenue_by_buyer,
    }


# --- Societies CRUD ---
@app.get("/api/societies")
def list_societies():
    return db.get_societies()


class SocietyIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    flats: int = Field(0, ge=0)
    bags_waiting: int = Field(0, ge=0)
    area: str = ""
    contact: str = ""
    notes: str = ""

@app.post("/api/societies")
def create_society(s: SocietyIn):
    try:
        sid = db.add_society(s.name, s.flats, s.bags_waiting, s.area, s.contact, s.notes)
        return {"id": sid, "ok": True}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=400)

@app.put("/api/societies/{sid}")
def edit_society(sid: int, s: SocietyIn):
    db.update_society(sid, name=s.name, flats=s.flats, bags_waiting=s.bags_waiting, area=s.area, contact=s.contact, notes=s.notes)
    mem.retain(
        content=f"Society updated: {s.name}, {s.flats} flats, {s.bags_waiting} bags waiting, area {s.area or 'unknown'}.",
        context="Society information updated by operator.",
        metadata={"source": "society_update", "society": s.name},
    )
    return {"ok": True}

@app.delete("/api/societies/{sid}")
def remove_society(sid: int):
    db.delete_society(sid)
    return {"ok": True}


# --- Buyers CRUD ---
@app.get("/api/buyers")
def list_buyers():
    return db.get_buyers()


class BuyerIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    wants: str = ""
    price_per_bag: float = Field(0, ge=0)
    location: str = ""
    contact: str = ""
    notes: str = ""

@app.post("/api/buyers")
def create_buyer(b: BuyerIn):
    try:
        bid = db.add_buyer(b.name, b.wants, b.price_per_bag, b.location, b.contact, b.notes)
        mem.retain(
            content=f"New buyer registered: {b.name} at {b.location or 'unknown location'}. Wants {b.wants or 'any bags'}, pays Rs {b.price_per_bag}/bag. Notes: {b.notes or 'none'}.",
            context="Buyer registration recorded by operator.",
            metadata={"source": "buyer", "buyer": b.name},
        )
        return {"id": bid, "ok": True}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=400)

@app.put("/api/buyers/{bid}")
def edit_buyer(bid: int, b: BuyerIn):
    db.update_buyer(bid, name=b.name, wants=b.wants, price_per_bag=b.price_per_bag, location=b.location, contact=b.contact, notes=b.notes)
    mem.retain(
        content=f"Buyer updated: {b.name} at {b.location or 'unknown'}. Wants {b.wants or 'any bags'}, pays Rs {b.price_per_bag}/bag.",
        context="Buyer information updated by operator.",
        metadata={"source": "buyer_update", "buyer": b.name},
    )
    return {"ok": True}

@app.delete("/api/buyers/{bid}")
def remove_buyer(bid: int):
    db.delete_buyer(bid)
    return {"ok": True}


# --- Pickups ---
@app.get("/api/pickups")
def list_pickups(society_id: Optional[int] = None):
    return db.get_pickups(society_id)


class PickupIn(BaseModel):
    society_id: int
    pickup_date: str
    bags_collected: int = Field(..., ge=0)
    bags_reusable: int = Field(..., ge=0)
    bags_rejected: int = Field(0, ge=0)
    rejection_reason: str = ""
    transport_cost: float = 600
    sorting_cost: float = 700
    bag_type: str = "plain"
    bag_size: str = "mixed"
    quality: str = "good"
    notes: str = ""

@app.post("/api/pickups")
def create_pickup(p: PickupIn):
    pid = db.add_pickup(
        p.society_id, p.pickup_date, p.bags_collected, p.bags_reusable,
        p.bags_rejected, p.rejection_reason, p.transport_cost, p.sorting_cost,
        p.notes, p.bag_type, p.bag_size, p.quality,
    )
    societies = db.get_societies()
    sname = next((s["name"] for s in societies if s["id"] == p.society_id), "Unknown")
    yield_pct = round(p.bags_reusable / p.bags_collected * 100) if p.bags_collected > 0 else 0
    day = p.pickup_date
    mem.retain(
        content=f"Pickup from {sname} on {day}: collected {p.bags_collected}, reusable {p.bags_reusable} ({yield_pct}% yield), rejected {p.bags_rejected}. Reason: {p.rejection_reason or 'none'}. Bag type: {p.bag_type}, size: {p.bag_size}. Transport cost Rs {p.transport_cost}, sorting Rs {p.sorting_cost}.",
        context="Collection result recorded by operator.",
        metadata={"source": "pickup", "society": sname, "date": day},
    )
    return {"id": pid, "ok": True}


# --- Inventory ---
@app.get("/api/inventory")
def list_inventory():
    return {"batches": db.get_inventory(), "stats": db.get_inventory_stats()}


# --- Sales ---
@app.get("/api/sales")
def list_sales():
    return db.get_sales()


class BatchItem(BaseModel):
    batch_id: int
    quantity: int = Field(..., ge=1)
    price_per_bag: float = Field(0, ge=0)

class SaleIn(BaseModel):
    buyer_id: int
    sale_date: str
    total_bags: int = Field(..., ge=1)
    total_amount: float = Field(..., ge=0)
    payment_status: str = "pending"
    notes: str = ""
    batch_items: list[BatchItem] = []

@app.get("/api/inventory/available")
def available_batches():
    return db.get_available_batches()

@app.post("/api/sales")
def create_sale(s: SaleIn):
    items = [{"batch_id": i.batch_id, "quantity": i.quantity, "price_per_bag": i.price_per_bag} for i in s.batch_items] if s.batch_items else None
    try:
        sid = db.add_sale(s.buyer_id, s.sale_date, s.total_bags, s.total_amount, s.notes, s.payment_status, items)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    buyers = db.get_buyers()
    bname = next((b["name"] for b in buyers if b["id"] == s.buyer_id), "Unknown")
    mem.retain(
        content=f"Sale to {bname} on {s.sale_date}: {s.total_bags} bags for Rs {s.total_amount}. Payment: {s.payment_status}. Notes: {s.notes or 'none'}.",
        context="Sale result recorded by operator.",
        metadata={"source": "sale", "buyer": bname, "date": s.sale_date},
    )
    return {"id": sid, "ok": True}

@app.put("/api/sales/{sale_id}/payment")
def update_payment(sale_id: int, status: str = "paid"):
    db.update_payment_status(sale_id, status)
    return {"ok": True}


# --- Expenses ---
@app.get("/api/expenses")
def list_expenses():
    return db.get_expenses()


class ExpenseIn(BaseModel):
    category: str = Field(..., min_length=2, max_length=100)
    amount: float = Field(..., ge=0)
    description: str = ""
    expense_date: str = ""

@app.post("/api/expenses")
def create_expense(e: ExpenseIn):
    db.add_expense(e.category, e.amount, e.description, e.expense_date)
    mem.retain(
        content=f"Expense recorded: {e.category} Rs {e.amount} on {e.expense_date}. Description: {e.description or 'none'}.",
        context="Business expense recorded by operator.",
        metadata={"source": "expense", "category": e.category, "date": e.expense_date},
    )
    return {"ok": True}


# --- Activities ---
@app.get("/api/activities")
def list_activities():
    return db.get_activities(50)


# --- Demo data management ---
@app.delete("/api/demo-data")
def clear_demo():
    db.delete_demo_data()
    return {"ok": True, "message": "Demo data cleared. You can now enter real business data."}


# --- AI Planner ---
@app.get("/api/plan")
def get_plan(memory: str = "on"):
    return JSONResponse(plan(use_memory=(memory == "on"), mem=mem))


class Outcome(BaseModel):
    text: str = Field(..., min_length=5, max_length=2000)

@app.post("/api/outcome")
def record_outcome(outcome: Outcome):
    ok = mem.retain(
        content=outcome.text,
        context="Outcome recorded by the BagLoop operator after a pickup or a sale.",
        metadata={"source": "operator"},
    )
    return {"retained": ok, "memory": mem.status}


@app.get("/api/ask")
def ask(q: str = ""):
    if not q or len(q) > 500:
        return {"question": q, "answer": "[Please provide a question under 500 characters.]"}
    return {"question": q, "answer": mem.reflect(q) or "[No answer from memory.]"}


@app.get("/api/memory/status")
def memory_status():
    return {
        "status": mem.status,
        "available": mem.available,
        "bank_id": os.getenv("HINDSIGHT_BANK_ID", "bagloop"),
        "base_url": os.getenv("HINDSIGHT_BASE_URL", ""),
    }


@app.get("/api/memory/recall")
def memory_recall(q: str = ""):
    if not q or len(q) > 500:
        return {"query": q, "results": []}
    results = mem.recall(q)
    return {"query": q, "results": results, "count": len(results)}


# --- Plan Approval ---
class PlanApproval(BaseModel):
    plan_json: str = Field(..., min_length=2, max_length=10000)
    notes: str = ""

@app.post("/api/plans/approve")
def approve_plan(p: PlanApproval):
    pid = db.approve_plan(p.plan_json, p.notes)
    mem.retain(
        content=f"Plan #{pid} approved by operator. Notes: {p.notes or 'none'}. Plan summary: {p.plan_json[:500]}",
        context="Weekly plan approved by human operator.",
        metadata={"source": "plan_approval", "plan_id": pid},
    )
    return {"id": pid, "ok": True}

@app.get("/api/plans/approved")
def get_approved():
    return db.get_approved_plans()


# --- Expense Breakdown ---
@app.get("/api/expenses/breakdown")
def expense_breakdown():
    return db.get_expense_breakdown()


# --- Revenue by Buyer ---
@app.get("/api/revenue/buyers")
def revenue_by_buyer():
    return db.get_revenue_by_buyer()
