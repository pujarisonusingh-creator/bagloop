"""The BagLoop planning agent.

The same model and the same prompt run twice. The only difference between the
two answers is whether recalled memories are present.
"""

import os
import requests

from memory import Memory
from seed_data import SHOPS, SOCIETIES, THIS_WEEK

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

SYSTEM = """You plan the week for BagLoop, a small business in Hyderabad that collects
used paper bags from apartment societies and resells the good ones to local shops.
Bags too damaged to resell are sold as scrap paper.

You must answer in this exact shape, in plain text, no markdown headings:

PICKUPS
- <society>: <go or skip> - <one short reason>
(one line for every society listed)

SALES
- <shop>: <which bags to offer> - <one short reason>
(one line for every shop listed)

EXPECTED RESULT
<one sentence with a rough rupee figure>

Rules: there are only three pickup slots, so at least one society must be skipped.
Be specific and short. Never invent a record that you were not given."""


def _situation() -> str:
    societies = "\n".join(
        f"- {s['name']}: {s['flats']} flats, {s['bags_waiting']} bags waiting" for s in SOCIETIES
    )
    shops = "\n".join(f"- {s['name']}: asks for {s['wants']}" for s in SHOPS)
    return (
        f"Week of {THIS_WEEK['week_of']}. {THIS_WEEK['note']}\n\n"
        f"Societies waiting:\n{societies}\n\nShops that buy from us:\n{shops}"
    )


def _ask_model(prompt: str) -> str:
    key = os.getenv("GROQ_API_KEY")
    if not key:
        return "[No GROQ_API_KEY set, so the model was not called.]"
    try:
        resp = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": MODEL,
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as exc:
        return f"[The model could not be reached: {exc}]"


def plan(use_memory: bool, mem: Memory) -> dict:
    """Return this week's plan, with or without recalled memory."""
    situation = _situation()
    memories: list[str] = []

    if use_memory:
        queries = [
            "bag quality and resellable yield by society",
            "which shops refused bags and why",
            "prices paid per bag by each shop",
            "pickup trip costs and break-even",
        ]
        seen = set()
        for q in queries:
            for text in mem.recall(q):
                if text not in seen:
                    seen.add(text)
                    memories.append(text)

    if memories:
        history = "\n".join(f"- {m}" for m in memories)
        prompt = (
            f"{situation}\n\nWhat your memory returned about past pickups and sales:\n"
            f"{history}\n\nUse this history. Where it explains a choice, say so in the reason."
        )
    else:
        prompt = situation

    return {
        "memory_used": bool(memories),
        "memory_count": len(memories),
        "memories": memories,
        "plan": _ask_model(prompt),
    }
