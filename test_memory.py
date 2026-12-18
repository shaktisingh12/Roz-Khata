"""End-to-end Geniffy check for Digital Khata (needs a real GENIFFY_API_KEY).

    python test_memory.py

Writes a distinctive test order note to a throwaway customer space, waits
for Geniffy to learn from it (mem.sources.wait), confirms briefing() finds
it, then forget_space() cleans up. Exits 2 with instructions if no key.
"""
import os
import sys
import uuid
from datetime import date

from dotenv import load_dotenv

load_dotenv()

import memory  # noqa: E402


def main() -> int:
    if not os.environ.get("GENIFFY_API_KEY", "").strip():
        print(
            "GENIFFY_API_KEY is not set.\n"
            "Copy .env.example to .env and put a real key from the Geniffy app "
            "(API → Keys), then run again:\n"
            "  copy .env.example .env   (Windows)\n"
            "  python test_memory.py"
        )
        return 2

    shop_id = "testshop"
    customer_id = "testcustomer"
    token = f"ZXQ{uuid.uuid4().hex[:6].upper()}"
    note = (
        f"[{date.today().isoformat()}] Test order from Ramesh Das: "
        f"1 kg {token} atta, total 900, paid 450, khata balance 450 due."
    )

    print(f"Writing test note (token {token}) ...")
    source = memory.remember(shop_id, customer_id, note)
    if source is None:
        print("FAIL: remember() returned None -- check GENIFFY_API_KEY / see logs above.")
        return 1

    mem = memory.space_for(shop_id, customer_id)
    print(f"Waiting for Geniffy to learn from source {source.id} ...")
    learned = mem.sources.wait(source.id)
    print(f"Source status: {learned.status} (facts: {learned.facts})")

    briefing = memory.recall(shop_id, customer_id, cue=f"{token} atta order paid due")
    print("\n--- briefing(cue=...) ---")
    print(briefing)
    print("--------------------------")

    stored = memory.context(shop_id, customer_id)
    haystack = (briefing + "\n" + "\n".join(m.get("text", "") for m in stored)).lower()
    if token.lower() not in haystack:
        print(f"FAIL: token {token} not found in briefing/context after wait.")
        memory.forget(shop_id, customer_id)
        return 1

    print("PASS: briefing/context found the test order note.")
    print("Cleaning up with forget_space() ...")
    memory.forget(shop_id, customer_id)
    after = memory.context(shop_id, customer_id)
    print(f"After forget: {len(after)} memories (expected 0).")
    return 0 if not after else 1


if __name__ == "__main__":
    sys.exit(main())
