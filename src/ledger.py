"""Persistent, fail-closed no-repeat ledger. Git commit is required before any upload."""
import json
import os
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from .config import ROOT
from .mantra_registry import fingerprint

LEDGER_PATH = ROOT / "data" / "publication_history.json"
STATES = {"reserved", "rendered", "upload_initialized", "upload_in_progress",
          "processing", "published", "upload_failed", "render_failed", "review_required"}

def read(path=LEDGER_PATH):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Durable history file missing: {path}")
    records = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError("Invalid publication ledger")
    return records

def write(records, path=LEDGER_PATH):
    """Atomically replace the local ledger; remote Git push is separately required."""
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=dest.parent, delete=False, encoding="utf-8") as file:
        json.dump(records, file, ensure_ascii=False, indent=2)
        file.write("\n")
        temp = file.name
    os.replace(temp, dest)

def reserve(mantra, slot_key, path=LEDGER_PATH):
    records = read(path)
    if any(x["slot_key"] == slot_key for x in records):
        raise ValueError(f"That slot already exists; never render twice: {slot_key}")
    fp = fingerprint(mantra["sanskrit"])
    if any(x["mantra_id"] == mantra["id"] or x["fingerprint"] == fp for x in records):
        raise ValueError("Mantra was already used or reserved")
    record = {"slot_key": slot_key, "mantra_id": mantra["id"], "fingerprint": fp,
              "status": "reserved", "created_at": datetime.now(timezone.utc).isoformat()}
    records.append(record)
    write(records, path)
    return record

def transition(slot_key, status, *, publish_id=None, path=LEDGER_PATH):
    if status not in STATES:
        raise ValueError("Invalid state")
    records = read(path)
    candidates = [x for x in records if x["slot_key"] == slot_key]
    if len(candidates) != 1:
        raise ValueError("Exactly one existing slot is required")
    item = candidates[0]
    if item["status"] == "published":
        raise ValueError("Published records are immutable")
    item["status"] = status
    if publish_id:
        if item.get("publish_id") and item["publish_id"] != publish_id:
            raise ValueError("Never replace an existing TikTok publish ID")
        item["publish_id"] = publish_id
    item["updated_at"] = datetime.now(timezone.utc).isoformat()
    write(records, path)
    return item

def commit_or_abort(message):
    """Called after reservation and each critical status change on GitHub Actions.
    Never attempt TikTok init/upload if the ledger cannot be persisted remotely.
    """
    if os.getenv("GITHUB_ACTIONS") != "true":
        raise RuntimeError("Scheduled publication requires authenticated GitHub Actions")
    def run(*args):
        subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True)
    run("config", "user.name", "github-actions[bot]")
    run("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    run("add", "data/publication_history.json")
    run("commit", "-m", message)
    run("push", "origin", "HEAD:main")
