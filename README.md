# BagLoop

**An agent that learns which apartment societies give reusable paper bags, and which shops will buy them.**

Built for HackwithHyderabad 4.0 · Memory by [Hindsight](https://github.com/vectorize-io/hindsight) (Vectorize) · Inference on Groq

---

## The problem

Quick-commerce deliveries put a paper bag into a home almost every day. The groceries get used, the bags pile up in a
drawer, and eventually they are thrown out or sold as scrap for under a rupee each. Meanwhile the bakery and the
vegetable shop on the same street keep buying new paper bags.

The bags are worth three to four times more resold than scrapped. The hard part is not collecting them. It is knowing
**which society's bags are clean enough to resell, and which shop will actually accept them.** Get that wrong and the
trip costs more than it earns.

That knowledge only exists in the head of whoever has been doing the rounds for months. BagLoop puts it in Hindsight.

## What it does

Every week the agent has three pickup slots and four societies waiting. It recommends where to collect, which bags to
offer which shop, and what the week should earn. A person approves, does the round, and records what happened. That
outcome goes back into memory and changes the next week's plan.

## How BagLoop uses Hindsight

Memory is not a feature here. Without it the agent has no way to tell a good society from a bad one, because nothing
in the week's input says which bags come back greasy.

| Operation | Where | What it carries |
| --- | --- | --- |
| `retain` | `seed.py`, `POST /api/outcome` | Each pickup (bags collected, how many passed inspection, why) and each sale (what was offered, what was accepted or refused, the price paid) |
| `recall` | `agent.py` → `plan()` | Four queries before every plan: yield by society, which shops refused bags and why, prices paid, trip costs |
| `reflect` | `GET /api/ask?q=...` | Ask memory a standing question, e.g. "which society is not worth a trip?" |

One bank, `bagloop`, created with a mission statement and a skeptical disposition (`memory.py`).

### The patterns the agent is never told

`seed_data.py` holds 26 records of invented operating history. Five patterns are planted in those records and appear
**nowhere in any prompt or rule**. The agent can only reach them through recall:

1. Green Valley Apartments has the most bags and the worst yield, because food orders leave them greasy.
2. Sunrise Residency has the best yield, and Sunday pickups bring about a third more bags.
3. Sharma Bakery refuses any bag printed with a delivery-app logo.
4. Krishna Boutique pays the most, Rs 4, but takes medium bags only.
5. Lakshmi Vegetables accepts anything but pays the least, so it is for leftovers.

### Showing the difference

`GET /api/plan?memory=off` and `?memory=on` run the **same model with the same prompt**. The only difference is whether
recalled memories are in the context. Memory off sends the pickup van to the society with the most bags and offers
every shop a mixed lot. Memory on skips that society, goes to Sunrise on Sunday, sends plain bags to the bakery and
medium bags to the boutique.

The screen shows both answers side by side, and lists the memories the second one used.

## Running it

```bash
pip install -r requirements.txt
cp .env.example .env     # add your Hindsight and Groq keys
python seed.py           # loads the history, waits for consolidation, tests recall
uvicorn app:app --reload # open http://127.0.0.1:8000
```

`.env` needs `HINDSIGHT_BASE_URL`, `HINDSIGHT_API_KEY` and `GROQ_API_KEY`. Keys are read from the environment and
never committed.

## Edge cases handled

- **No Hindsight.** The client failing to start, or a bad URL, leaves the app running with memory reported as
  unavailable rather than crashing. The status light turns red.
- **Empty recall.** No memories for a query is a valid answer, not an error. The plan falls back to the memory-off
  answer and says so, so "no history" is never confused with "memory broke".
- **Hindsight result shapes.** `recall` results are read whether they come back as objects or dicts (`memory.py`).
- **Model errors.** A failed or timed-out Groq call is reported in the response instead of raising.
- **Background consolidation.** `seed.py` waits 60 seconds after loading and then tests recall, so the demo is not run
  against a bank that has not settled.

## Honest limits

- All societies, shops, bag counts, prices and records are **invented for this hackathon**. No real society or shop
  has agreed to anything.
- Scrap kraft paper prices come from public trade listings. The Rs 3 to Rs 4 resale price is an **estimate** and has
  not been confirmed with shops.
- The margin is thin. On our own figures a trip needs roughly Rs 1,300 of sales to break even, which is why choosing
  the right society is the whole business.
- Food shops may refuse used bags on hygiene grounds. That is a real risk to the model and is not solved here.

## Layout

```
memory.py      Hindsight wrapper: retain, recall, reflect, bank setup
seed_data.py   Societies, shops, and 26 records of invented history
agent.py       Builds the prompt, calls Groq, returns the plan
app.py         FastAPI: /api/plan, /api/outcome, /api/ask, /api/status
seed.py        Loads history into Hindsight, then tests recall
static/        One page, both plans side by side
```
