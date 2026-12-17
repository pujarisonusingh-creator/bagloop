"""Load BagLoop's operating history into Hindsight. Run this once before the demo."""

import time

from dotenv import load_dotenv

load_dotenv()

from memory import BANK_ID, Memory  # noqa: E402
from seed_data import PAST_RECORDS  # noqa: E402


def main():
    mem = Memory()
    print(f"Hindsight: {mem.status}")
    if not mem.available:
        print("No Hindsight client. Check HINDSIGHT_BASE_URL and HINDSIGHT_API_KEY in .env")
        return

    print(mem.ensure_bank())

    ok = 0
    for i, record in enumerate(PAST_RECORDS, 1):
        if mem.retain(record, context="BagLoop operating history", metadata={"source": "seed"}):
            ok += 1
        print(f"  {i}/{len(PAST_RECORDS)} retained")

    print(f"\n{ok} of {len(PAST_RECORDS)} records in bank '{BANK_ID}'.")
    print("Hindsight consolidates in the background. Waiting 60 seconds, then testing recall.")
    time.sleep(60)

    hits = mem.recall("which shops refused bags and why")
    print(f"\nRecall test returned {len(hits)} memories:")
    for h in hits[:3]:
        print(f"  - {h[:120]}")
    if not hits:
        print("  Nothing back yet. Wait another minute and run: python seed.py --test")


if __name__ == "__main__":
    import sys

    if "--test" in sys.argv:
        load_dotenv()
        m = Memory()
        for h in m.recall("which shops refused bags and why"):
            print(f"- {h[:150]}")
    else:
        main()
