"""Hindsight memory layer for BagLoop.

All agent memory lives in one Hindsight bank. Three operations are used:
  retain  - store what happened on a pickup or a sale
  recall  - fetch the past cases relevant to this week's decision
  reflect - ask memory a standing question and get a reasoned answer
"""

import os

BANK_ID = os.getenv("HINDSIGHT_BANK_ID", "bagloop")


def _text_of(item):
    """Hindsight results may come back as objects or dicts."""
    if isinstance(item, dict):
        return item.get("text") or item.get("content") or str(item)
    return getattr(item, "text", None) or getattr(item, "content", None) or str(item)


class Memory:
    def __init__(self):
        self.client = None
        self.status = "off"
        base_url = os.getenv("HINDSIGHT_BASE_URL", "http://localhost:8888")
        api_key = os.getenv("HINDSIGHT_API_KEY") or None
        try:
            from hindsight_client import Hindsight

            self.client = Hindsight(base_url=base_url, api_key=api_key, timeout=60.0)
            self.status = "connected"
        except Exception as exc:  # no client, bad URL, no network
            self.status = f"unavailable: {exc}"

    @property
    def available(self) -> bool:
        return self.client is not None

    def ensure_bank(self) -> str:
        """Create the bank. Safe to call again; an existing bank is not an error."""
        if not self.available:
            return self.status
        try:
            self.client.create_bank(
                bank_id=BANK_ID,
                name="BagLoop operations",
                mission=(
                    "Remember every paper-bag pickup and every sale to a shop, so that "
                    "future collection routes and buyer matches are based on what has "
                    "actually worked before."
                ),
                disposition={"skepticism": 4, "literalism": 4, "empathy": 2},
            )
            return "bank created"
        except Exception as exc:
            return f"bank already there or not created: {exc}"

    def retain(self, content: str, context: str | None = None, metadata: dict | None = None) -> bool:
        if not self.available:
            return False
        try:
            self.client.retain(
                bank_id=BANK_ID,
                content=content,
                context=context,
                metadata=metadata or {},
            )
            return True
        except Exception as exc:
            print(f"[memory] retain failed: {exc}")
            return False

    def recall(self, query: str, budget: str = "mid") -> list[str]:
        """Return the text of relevant memories. An empty list is a valid answer."""
        if not self.available:
            return []
        try:
            results = self.client.recall(bank_id=BANK_ID, query=query, budget=budget)
            items = getattr(results, "results", None) or getattr(results, "memories", None) or results
            if isinstance(items, dict):
                items = items.get("results") or items.get("memories") or []
            return [_text_of(i) for i in items][:12]
        except Exception as exc:
            print(f"[memory] recall failed: {exc}")
            return []

    def reflect(self, query: str, budget: str = "mid") -> str:
        if not self.available:
            return ""
        try:
            answer = self.client.reflect(bank_id=BANK_ID, query=query, budget=budget)
            return _text_of(answer)
        except Exception as exc:
            print(f"[memory] reflect failed: {exc}")
            return ""
