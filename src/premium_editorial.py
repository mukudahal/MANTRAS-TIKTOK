"""Pure editorial selection for the two daily devotional slots.

Call with a reconciled, destination-aware ledger; selection is not a reservation.
Keep completed episodes in the ordered serial permanently.
"""
from __future__ import annotations

ACTIVE = frozenset({"reserved", "rendering", "rendered", "qa_pending", "queued",
                    "scheduled", "publishing", "awaiting_confirmation", "unknown_delivery"})
RETRY = frozenset({"failed", "render_failed", "qa_failed", "publish_failed", "retry_ready", "cancelled"})
VALID = ACTIVE | RETRY | {"sent"}


def select(slot, verses, serial, rows, *, used_verse_keys=()):
    if slot not in {"morning", "evening"}:
        raise ValueError("Unknown editorial slot")
    catalog = list(verses if slot == "morning" else serial)
    prefix = "verse_" if slot == "morning" else "story_"
    keys = [item["key"] for item in catalog]
    if len(keys) != len(set(keys)) or any(not k.startswith(prefix) for k in keys):
        raise ValueError("Invalid or duplicate catalog key")
    ledger = {}
    for row in rows:
        key = row["editorial_key"]
        if not key.startswith(prefix):
            continue
        if key in ledger or row["state"] not in VALID:
            raise ValueError("Editorial ledger requires reconciliation")
        ledger[key] = row["state"]
    if slot == "evening":
        if set(ledger) - set(keys):
            raise ValueError("Historical episode missing from catalog")
        for i, item in enumerate(catalog):
            state = ledger.get(item["key"])
            if state == "sent":
                continue
            if any(key in ledger for key in keys[i + 1:]):
                raise ValueError("Story episode out of sequence")
            return None if state in ACTIVE else item
        return None
    if any(state in ACTIVE for state in ledger.values()):
        return None
    used = set(used_verse_keys) | {key for key, state in ledger.items() if state == "sent"}
    for item in catalog:
        if item["key"] not in used and ledger.get(item["key"]) in RETRY:
            return item
    return next((item for item in catalog if item["key"] not in used), None)
