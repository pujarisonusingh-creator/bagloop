# BagLoop

**A hyperlocal packaging recovery platform powered by AI memory.**

An AI agent that learns which apartment societies give reusable paper bags, and which neighbourhood shops will buy them. Built for [HackwithHyderabad 4.0](https://hackwithhyderabad.com).

---

## Table of Contents

- [The Problem](#the-problem)
- [The Solution](#the-solution)
- [How It Works](#how-it-works)
- [Technology Stack](#technology-stack)
- [Architecture](#architecture)
- [Hindsight Memory Integration](#hindsight-memory-integration)
- [The Five Hidden Patterns](#the-five-hidden-patterns)
- [Features](#features)
- [Setup and Installation](#setup-and-installation)
- [Environment Variables](#environment-variables)
- [Running Locally](#running-locally)
- [Deployment](#deployment)
- [API Reference](#api-reference)
- [Security](#security)
- [Project Structure](#project-structure)
- [Development History](#development-history)
- [Business Model](#business-model)
- [Roadmap](#roadmap)
- [Honest Limits](#honest-limits)
- [License](#license)

---

## The Problem

Quick-commerce deliveries put a paper bag into a home almost every day. The groceries get used, the bags pile up in a drawer, and eventually they are thrown out or sold as scrap for under a rupee each. Meanwhile the bakery and the vegetable shop on the same street keep buying new paper bags.

The bags are worth **three to four times more resold** than scrapped. The hard part is not collecting them. It is knowing **which society's bags are clean enough to resell, and which shop will actually accept them.** Get that wrong and the trip costs more than it earns.

That knowledge only exists in the head of whoever has been doing the rounds for months. BagLoop puts it in persistent AI memory.

## The Solution

BagLoop is a hyperlocal packaging recovery business that connects:
- **Apartment societies** that have unused paper bags from deliveries
- **Neighbourhood shops** that need affordable packaging

The AI agent learns from every pickup and every sale:
- Which societies give clean, reusable bags
- Which collection days produce better results
- Which shops accept particular bag types and sizes
- Which buyers pay better prices
- Which trips are profitable
- Which selling strategies have worked

## How It Works

Every week the agent has three pickup slots and four societies waiting. It recommends where to collect, which bags to offer which shop, and what the week should earn. A person approves, does the round, and records what happened. That outcome goes back into memory and changes the next week's plan.

### The Memory Comparison

The same model and the same prompt run **twice**. The only difference between the two answers is whether recalled memories from Hindsight are present in the context.

| Mode | What happens | Result |
|------|-------------|--------|
| **Memory OFF** | No history, no context | Sends the van to the society with the most bags. Offers every shop a mixed lot. |
| **Memory ON** | Hindsight recalls 26 past experiences | Skips the high-volume low-yield society, goes to Sunrise on Sunday, sends plain bags to the bakery and medium bags to the boutique. |

The screen shows both answers side by side, and lists the memories the second one used.

## Technology Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| Backend | **Python 3.13 + FastAPI** | Async, fast, automatic API docs, Pydantic validation |
| AI Memory | **Hindsight** (Vectorize) | Persistent memory bank with retain/recall/reflect operations |
| AI Inference | **Groq API** | Fast inference on `openai/gpt-oss-120b` model |
| Frontend | **Vanilla HTML/CSS/JS** | Zero build step, instant loading, no framework overhead |
| Charts | **Chart.js 4.4** | Lightweight, responsive data visualisation |
| Fonts | **Inter** (Google Fonts) | Professional, highly readable UI typography |
| Deployment | **Render** (free tier) | Auto-deploy from GitHub, environment variables, HTTPS |

### Why These Choices

- **No React/Vue/Next.js**: A single HTML file loads in under 200ms. For a hackathon demo with seven pages, a framework adds build complexity and load time for no benefit.
- **No database yet**: The current version uses Hindsight as the memory layer and hardcoded seed data. SQLite is planned for Stage 3 to store structured business records.
- **Groq over OpenAI**: Groq's inference speed (tokens per second) makes the side-by-side comparison feel instant. The model (`openai/gpt-oss-120b`) is free-tier compatible.
- **Hindsight over vector DBs**: Hindsight is not a vector database. It is a memory system that consolidates, reasons about, and returns relevant past experiences. It understands what happened, not just what is similar.

## Architecture

```
Browser (SPA)
  |
  |  fetch /api/*
  v
FastAPI (app.py)
  |
  +-- agent.py ---- Groq API (LLM inference)
  |
  +-- memory.py --- Hindsight API (retain / recall / reflect)
  |
  +-- seed_data.py  (societies, shops, 26 past records)
  |
  +-- static/       (index.html - SPA with hash routing)
```

**Request flow for "Plan this week":**
1. Frontend sends `GET /api/plan?memory=off` and `GET /api/plan?memory=on` in parallel
2. `agent.py` builds the situation prompt from seed_data (societies, shops, week info)
3. For memory=on: `memory.py` runs four recall queries against Hindsight
4. Both prompts go to Groq with the same system message and temperature
5. Results return side by side with the list of memories used

## Hindsight Memory Integration

Memory is not a feature here. Without it the agent has no way to tell a good society from a bad one, because nothing in the week's input says which bags come back greasy.

### Three Operations

| Operation | Where Used | What It Does |
|-----------|-----------|-------------|
| **retain** | `seed.py`, `POST /api/outcome` | Stores each pickup (bags collected, how many passed inspection, why) and each sale (what was offered, accepted/refused, price paid) |
| **recall** | `agent.py` before every plan | Four queries: yield by society, refused bags and why, prices paid, trip costs |
| **reflect** | `GET /api/ask?q=...` | Ask memory a standing question, e.g. "which society is not worth a trip?" |

### Memory Bank Configuration

One bank, `bagloop`, created with:
- **Mission**: Remember every paper-bag pickup and every sale so future routes and buyer matches are based on what has actually worked before.
- **Disposition**: Skepticism 4, Literalism 4, Empathy 2 (a business analyst, not a cheerleader).

## The Five Hidden Patterns

`seed_data.py` holds 26 records of invented operating history. Five patterns are planted in those records and appear **nowhere in any prompt or rule**. The agent can only reach them through Hindsight recall:

| # | Pattern | How the Agent Discovers It |
|---|---------|---------------------------|
| 1 | Green Valley Apartments has the most bags and the **worst yield** because food delivery orders leave them greasy | Recalls inspection records showing ~29% pass rate |
| 2 | Sunrise Residency has the **best yield** (82%), and **Sunday pickups** bring about a third more bags | Recalls Sunday vs weekday pickup comparisons |
| 3 | Sharma Bakery **refuses any bag printed with a delivery-app logo** | Recalls three rejection records with the owner's reasoning |
| 4 | Krishna Boutique pays the **most (Rs 4)** but takes **medium bags only** | Recalls sales where small/large bags were returned |
| 5 | Lakshmi Vegetables **accepts anything** but pays the **least (Rs 2)** so it is for leftovers | Recalls that it is the fallback buyer, not the first choice |

These patterns are never hardcoded into prompts, frontend text, or agent rules. The only path to them is through recalled memory.

## Features

### Working Now
- Dashboard with KPI cards, weekly performance chart, activity feed
- Sidebar navigation with 7 sections (SPA with hash routing)
- AI Planner with memory OFF vs ON side-by-side comparison
- Hindsight Memory Centre (Ask with reflect, Search with recall)
- Record outcomes that go into Hindsight and change future plans
- Societies and buyers data tables
- Toast notifications on all actions
- Loading states and error handling
- Mobile-responsive sidebar with hamburger menu
- Connection status indicator (green/red dot)
- Production security (CORS, rate limiting, secure headers, input validation)

### Planned (Stages 3-10)
- SQLite database for structured business records
- Full CRUD for societies and buyers
- Collection recording with quantities and rejection tracking
- Inventory management with batch tracking and quality grades
- Sales recording with inventory validation
- Expense tracking and profit calculation
- AI plan approval workflow
- Reports with Chart.js visualisations
- CSV export
- Dark mode toggle
- PDF report generation

## Setup and Installation

### Prerequisites
- Python 3.11 or higher
- A Hindsight API key ([ui.hindsight.vectorize.io](https://ui.hindsight.vectorize.io))
- A Groq API key ([console.groq.com](https://console.groq.com))

### Install

```bash
git clone https://github.com/pujarisonusingh-creator/bagloop.git
cd bagloop
pip install -r requirements.txt
cp .env.example .env
```

## Environment Variables

Edit `.env` with your keys:

```env
HINDSIGHT_BASE_URL=https://api.hindsight.ai
HINDSIGHT_API_KEY=your-hindsight-key-here
HINDSIGHT_BANK_ID=bagloop
GROQ_API_KEY=your-groq-key-here
```

| Variable | Required | Description |
|----------|----------|-------------|
| `HINDSIGHT_BASE_URL` | Yes | The base URL from your Hindsight Connect page |
| `HINDSIGHT_API_KEY` | Yes | Your Hindsight API key |
| `HINDSIGHT_BANK_ID` | No | Defaults to `bagloop` |
| `GROQ_API_KEY` | Yes | Your Groq API key |
| `GROQ_MODEL` | No | Defaults to `openai/gpt-oss-120b` |
| `ALLOWED_ORIGINS` | No | Comma-separated CORS origins. Defaults to localhost only |
| `RATE_LIMIT` | No | Requests per minute per IP. Defaults to `30` |

## Running Locally

```bash
# Load seed data into Hindsight (run once, waits 60 seconds)
python seed.py

# Start the server
uvicorn app:app --reload

# Open in browser
# http://127.0.0.1:8000
```

### Verify It Works
1. The status dot (bottom-left sidebar) should be **green** ("Hindsight connected")
2. Navigate to **AI Planner** and press "Plan this week"
3. Both panels should fill. The right panel (Memory ON) should show different choices
4. Click "Memories used" to see which past experiences influenced the plan

## Deployment

### Render (recommended)

1. Push to GitHub
2. Go to [render.com](https://render.com) > New > Web Service
3. Connect `pujarisonusingh-creator/bagloop`
4. Settings:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app:app --host 0.0.0.0 --port $PORT`
5. Add environment variables: `HINDSIGHT_BASE_URL`, `HINDSIGHT_API_KEY`, `GROQ_API_KEY`
6. Deploy

The `Procfile` and `runtime.txt` are included for Render auto-detection.

### Docker (alternative)

```bash
docker build -t bagloop .
docker run -p 8000:8000 --env-file .env bagloop
```

### Any Platform

BagLoop is a standard Python ASGI app. It runs anywhere that supports:
- Python 3.11+
- `uvicorn` as the ASGI server
- Environment variables for secrets

## API Reference

All endpoints return JSON.

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Serves the SPA frontend |
| `GET` | `/api/status` | Returns memory connection status and model name |
| `GET` | `/api/plan?memory=on\|off` | Generate a weekly plan with or without memory |
| `POST` | `/api/outcome` | Store an outcome in Hindsight. Body: `{"text": "..."}` |
| `GET` | `/api/ask?q=...` | Ask Hindsight a question using reflect |
| `GET` | `/api/health` | Health check endpoint for monitoring |

### Example: Generate a Plan

```bash
curl http://localhost:8000/api/plan?memory=on
```

```json
{
  "memory_used": true,
  "memory_count": 12,
  "memories": ["Pickup on 13 October...", "..."],
  "plan": "PICKUPS\n- Sunrise Residency: go - ..."
}
```

### Example: Record an Outcome

```bash
curl -X POST http://localhost:8000/api/outcome \
  -H "Content-Type: application/json" \
  -d '{"text": "Sale on 21 Dec: offered Sharma Bakery 60 printed bags, all refused."}'
```

```json
{
  "retained": true,
  "memory": "connected"
}
```

## Security

### Implemented Protections

| Protection | Implementation | Purpose |
|-----------|---------------|---------|
| **CORS** | Configurable allowed origins | Prevents cross-site request forgery from unknown domains |
| **Rate limiting** | 30 req/min per IP (configurable) | Prevents API abuse and runaway costs on Groq/Hindsight |
| **Secure headers** | X-Content-Type-Options, X-Frame-Options, CSP, Referrer-Policy | Prevents clickjacking, MIME sniffing, XSS |
| **Input validation** | Pydantic models with length limits | Prevents injection and oversized payloads |
| **Request size limit** | 16 KB max body | Prevents memory exhaustion from large payloads |
| **No secrets in frontend** | All API keys server-side only | Keys never sent to browser |
| **Health endpoint** | `/api/health` for uptime monitoring | No sensitive data exposed |
| **Error sanitisation** | Internal errors return generic messages | Stack traces never leak to clients |
| **HTTPS enforcement** | Render provides TLS by default | All traffic encrypted in production |
| **.env excluded** | In .gitignore, never committed | Secrets stay local |

### Security Headers Sent

```
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Referrer-Policy: strict-origin-when-cross-origin
Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline' cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' fonts.googleapis.com; font-src fonts.gstatic.com; connect-src 'self'
```

## Project Structure

```
bagloop/
  app.py           FastAPI server with security middleware
  agent.py         Builds prompt, calls Groq, returns plan
  memory.py        Hindsight wrapper: retain, recall, reflect
  seed_data.py     4 societies, 4 shops, 26 invented history records
  seed.py          Loads seed data into Hindsight (run once)
  static/
    index.html     SPA frontend: dashboard, planner, memory centre
  requirements.txt Python dependencies
  Procfile         Render deployment command
  runtime.txt      Python version for Render
  .env.example     Template for environment variables
  .gitignore       Excludes .env, pycache, venv, db files
  README.md        This file
```

## Development History

### Timeline

| Date | Commit | What Changed |
|------|--------|-------------|
| 17 Dec 2026 | `ad79104` | **Initial commit.** Core agent with Hindsight memory, Groq inference, seed data with 5 hidden patterns, single-page frontend with memory OFF/ON comparison. All 26 seed records loaded. Basic card layout. |
| 17 Dec 2026 | `2804869` | **Stage 2: SPA dashboard.** Added sidebar navigation with 7 sections. Hash-based routing. Dashboard with 8 KPI cards and Chart.js weekly performance chart. Societies and buyers data tables. Memory Centre with Ask (reflect) and Search (recall). Toast notifications. Mobile-responsive layout. Empty states for future sections. |
| 17 Dec 2026 | *(this commit)* | **Security + polish.** Production security middleware (CORS, rate limiting, secure headers, CSP, input validation). Health check endpoint. Comprehensive README. Updated .gitignore. Render deployment files. |

### Decisions and Why

| Decision | Why | Alternative Considered |
|----------|-----|----------------------|
| Single HTML file for frontend | Zero build step, instant deploy, no node_modules. For 7 pages with hash routing this is simpler than React. | React SPA: adds 200+ MB node_modules, build tooling, and 15s build time for the same result. |
| Hindsight over Pinecone/Weaviate | Hindsight is a memory system, not a vector DB. It consolidates and reasons about experiences. The five hidden patterns prove this: they emerge from recall, not from similarity search. | Pinecone: would need manual chunking, embedding, and retrieval logic. No consolidation. |
| Groq over OpenAI | Speed. Groq returns in 1-3 seconds. OpenAI takes 8-15 seconds. For a side-by-side comparison demo, speed matters. | OpenAI: slower, more expensive, but more models available. |
| No authentication yet | This is a single-operator tool. The operator is the only user. Auth adds complexity before there is a second user. | JWT auth: planned for multi-user support in future. |
| SQLite over Postgres | Zero setup. File-based. Perfect for single-server deployment. Can migrate to Postgres later if needed. | Postgres: needed only when multiple servers share one database. |

### What Failed and How We Fixed It

| Problem | Root Cause | Fix |
|---------|-----------|-----|
| `pip install` failed | Ran from parent directory, not inside `bagloop/` | `cd bagloop` first |
| `.env.example` not found | Same directory issue | Fixed path |
| `ModuleNotFoundError: dotenv` | `pip install` was cancelled before finishing | Ran `pip install -r requirements.txt` again |
| Hindsight 401 errors | `.env` still had placeholder keys | Replaced with real API keys from Hindsight dashboard |
| Groq signup blocked | Groq returned `signup_blocked` error | Got access through alternate method |
| Old UI showing after update | Browser cache / uvicorn server stopped | Restarted uvicorn, hard refresh |

## Business Model

### Unit Economics (estimated, not confirmed)

| Item | Value |
|------|-------|
| Scrap price per bag | ~Rs 0.80 (Rs 20/kg at ~40g/bag) |
| Resale price per bag | Rs 2 to Rs 4 depending on buyer |
| Trip cost (transport + sorting) | ~Rs 1,300 |
| Break-even per trip | ~430 resellable bags at Rs 3/bag |
| Best yield society | Sunrise Residency: 82% resellable |
| Worst yield society | Green Valley: 29% resellable |
| Best paying buyer | Krishna Boutique: Rs 4/bag (medium only) |
| Fallback buyer | Lakshmi Vegetables: Rs 2/bag (anything) |

### Why Memory Is the Business

Without memory, the agent sends the van to the society with the most bags (Green Valley, 510 bags). But only 29% are resellable: ~148 bags, earning ~Rs 444. That does not cover the Rs 1,300 trip cost.

With memory, the agent goes to Sunrise Residency on Sunday (430 bags, 82% yield: ~353 bags, earning ~Rs 1,059 to Rs 1,412). That covers the trip and leaves profit.

**Memory is not a feature. It is the entire margin.**

## Roadmap

### Next 6 Months
- [ ] SQLite database for structured business records
- [ ] Full CRUD operations for societies and buyers
- [ ] Collection recording with inspection workflow
- [ ] Inventory management with batch tracking
- [ ] Sales recording with inventory validation
- [ ] Expense tracking and profit/loss calculation
- [ ] CSV and PDF report export
- [ ] Dark mode

### Next 1-2 Years
- [ ] Multi-city expansion (Hyderabad, Bangalore, Pune)
- [ ] Mobile app for collectors (PWA)
- [ ] Route optimisation using Google Maps API
- [ ] WhatsApp integration for society coordinators
- [ ] Buyer marketplace for shops to request bags
- [ ] QR code tracking per batch
- [ ] Multi-user support with role-based access
- [ ] Real-time inventory dashboard

### Next 3-5 Years
- [ ] Partnership with quick-commerce companies (Blinkit, Zepto, Swiggy Instamart) for bag-return incentives
- [ ] Carbon credit tracking for reused packaging
- [ ] Franchise model for other cities
- [ ] Integration with municipal waste management systems
- [ ] Biodegradable bag certification partnerships
- [ ] B2B API for large retailers to source reused packaging
- [ ] Machine learning model for bag quality prediction from photos

## Honest Limits

- All societies, shops, bag counts, prices and records are **invented for this hackathon**. No real society or shop has agreed to anything.
- Scrap kraft paper prices come from public trade listings. The Rs 3 to Rs 4 resale price is an **estimate** and has not been confirmed with shops.
- The margin is thin. On our own figures a trip needs roughly Rs 1,300 of sales to break even, which is why choosing the right society is the whole business.
- Food shops may refuse used bags on hygiene grounds. That is a real risk to the model and is not solved here.
- The five hidden patterns are planted in synthetic data. In a real operation, the patterns would emerge naturally from actual pickups and sales.

## License

MIT License. See [LICENSE](LICENSE) for details.

---

Built for **HackwithHyderabad 4.0** | Memory by [Hindsight](https://github.com/vectorize-io/hindsight) (Vectorize) | Inference on [Groq](https://groq.com)
