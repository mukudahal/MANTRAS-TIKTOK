"""Offline exact-letter comparison against independently retrieved approved editions."""
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]


def letters(s):
    # Ignore only spacing, danda marks and trailing edition verse numbering.
    s = re.sub(r"[।॥\s]*[0-9०-९]+(?:\.[0-9०-९]+)?[।॥\s]*$", "", s)
    return "".join(c for c in unicodedata.normalize("NFC", s)
                   if not c.isspace() and c not in "।॥")


def check(root=ROOT):
    root = Path(root)
    witness = json.loads((root / "data/source_text_witness.json").read_text())
    catalog = json.loads((root / "data/scripture_catalog.json").read_text())
    if witness["edition"] != catalog["sources"]["gita_gita"]["source_url"]:
        raise ValueError("Edition mismatch")
    for row in catalog["entries"]:
        ref = row["reference"]
        if row["source_id"] != "gita_gita" or ref not in witness["verses"]:
            raise ValueError("No independent witness for " + ref)
        original = witness["verses"][ref]
        if ref == "3.5":
            correction = witness["alternate"][ref]
            if original.count(correction["original"]) != 1:
                raise ValueError("Unexpected source variant")
            original = original.replace(correction["original"], correction["correct"], 1)
        if letters(original) != letters(row["sanskrit"]):
            raise ValueError("Source text mismatch: " + ref)
    plan = json.loads((root / "data/gayatri_rebuild_plan.json").read_text())
    registry = json.loads((root / "data/verified_mantras.json").read_text())
    verse = next(r for r in registry if r["id"] == "rigveda_3_62_10")
    if not letters(witness["gayatri"]["text"]) == letters(plan["sanskrit"]) == letters(verse["sanskrit"]):
        raise ValueError("Gayatri source mismatch")
    return {"gita_entries": len(catalog["entries"]), "gayatri": True}


if __name__ == "__main__":
    print(json.dumps(check()))
