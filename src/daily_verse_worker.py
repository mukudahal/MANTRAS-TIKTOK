"""Daily verse worker; use the existing renderer and the durable Buffer ledger."""
import argparse
from datetime import datetime, timedelta, timezone
import json
import hashlib
import os
from pathlib import Path
import subprocess
import time
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
EASTERN=ZoneInfo("America/New_York")


def select(used, entries):
    return next((x["id"] for x in entries if x["verification_status"]=="verified"
        and x["doctrinal_review"]=="not_required" and x["id"] not in used),None)


def slot(now, occupied):
    local=now.astimezone(EASTERN)
    for day in range(4):
        for hour in (7,20):
            due=(local+timedelta(days=day)).replace(hour=hour,minute=0,second=0,microsecond=0)
            if due>local+timedelta(hours=1) and due.astimezone(timezone.utc).isoformat() not in occupied:
                return due
    raise ValueError("No vacant approved future slot")


def generate(root, ident, renderer):
    for attempt in range(1,4):
        dest=root/f"attempt-{attempt}"
        try:
            renderer(dest,ident)
            return dest
        except (OSError,subprocess.SubprocessError) as exc:
            print("recoverable generation failure",attempt,type(exc).__name__,flush=True)
            if attempt==3:
                raise
            time.sleep(2**attempt)
    raise AssertionError("unreachable")


def run(root, ledger_path):
    from .buffer_draft_batch import GitLedger, INITIAL, query, deliver, verify_post, validate_report
    from .buffer_preflight import verify_channel, EXPECTED_CHANNEL_ID
    from .buffer_queue_watchdog import list_posts, windows, tiktok_receipt, parse_time
    from .buffer_direct_upload_plan import scheduled_input
    from .pilot_video import run as render
    policy=json.loads((ROOT/"data/production_style_v2.json").read_text())["release"]
    # User authorization is conditional. Do not change these flags until the
    # initial four draft IDs and pre-release acceptance have been verified.
    if policy.get("enabled") is not True or policy.get("owner_authorized_auto_publish") is not True:
        print("Daily publication held pending verified release")
        return
    ledger=GitLedger(ledger_path)
    if not all(i in ledger.rows and ledger.rows[i]["state"] in {"draft","scheduled","sent"} for i in INITIAL):
        raise ValueError("Initial four verified posts missing")
    if any(r["state"] not in {"draft","scheduled","sent"} for r in ledger.rows.values()):
        raise ValueError("Unresolved write intent; never retry blindly")
    history=json.loads((ROOT/"data/publication_history.json").read_text())
    if not history or not policy.get("history_reconciled"):
        raise ValueError("Previous account history is not reconciled")
    used={r["mantra_id"] for r in history}
    key=os.environ.get("BUFFER_API_KEY","")
    channel=verify_channel(key,EXPECTED_CHANNEL_ID)
    if channel["queue_paused"]:
        raise ValueError("Buffer queue paused")
    now=datetime.now(timezone.utc)
    past,future=windows(now)
    posts=list_posts(key,past[0][0] if past else now-timedelta(days=1),future[-1][0])
    occupied={datetime.fromisoformat(p["dueAt"].replace("Z","+00:00")).astimezone(timezone.utc).isoformat()
              for p in posts if p["status"] in {"scheduled","sending","sent"}}
    # Verify existing rows by their exact ID before making any new write.
    for ident,row in ledger.rows.items():
        post=query(key,"query P($id: PostId!){post(input:{id:$id}){id channelId status text dueAt sentAt externalLink assets{id}}}",
                   {"id":row["post_id"]})["post"]
        if post["channelId"]!=EXPECTED_CHANNEL_ID or [a["id"] for a in post["assets"]]!=[row["asset_id"]]:
            raise ValueError("Ledger asset or destination mismatch")
        if hashlib.sha256(post["text"].encode()).hexdigest()!=row.get("caption_sha256"):
            raise ValueError("Ledger caption changed")
        if row["state"]=="draft" and post["status"]!="draft":
            raise ValueError("Draft changed outside worker")
        if row["state"] in {"scheduled","sent"}:
            if post["status"] not in {"scheduled","sending","sent"} or parse_time(post["dueAt"])!=parse_time(row["due_at"]):
                raise ValueError("Scheduled post changed outside worker")
            if post["status"]=="sent" and row["state"]!="sent":
                receipt=tiktok_receipt(post,now)
                if receipt is None:
                    raise ValueError("Sent status lacks verified TikTok receipt")
                ledger.save(ident,{**row,"state":"sent","tiktok_receipt":receipt})
    due=slot(now,occupied)
    ident=next((i for i in INITIAL if i not in used and ledger.rows[i]["state"]=="draft"),None)
    if ident is None:
        entries=json.loads((ROOT/"data/scripture_catalog.json").read_text())["entries"]
        ident=select(used|set(ledger.rows),entries)
        if ident is None:
            raise ValueError("No unused verified verse remains")
        dest=generate(root,ident,render)
        media=dest/"pilot.mp4"
        report=json.loads((dest/"report.json").read_text())
        digest,caption=validate_report(report,media,ident)
        deliver(ledger,key,ident,digest,media,caption)
    row=dict(ledger.rows[ident])
    # Schedule the existing draft, never create a second post for that verse.
    post=query(key,"query P($id: PostId!){post(input:{id:$id}){id channelId status text assets{id}}}",
               {"id":row["post_id"]})["post"]
    verify_post(key,row["post_id"],row["asset_id"],post["text"])
    params=scheduled_input(EXPECTED_CHANNEL_ID,row["asset_id"],post["text"],due,now)
    row.update(state="schedule_intent",due_at=params["dueAt"])
    ledger.save(ident,dict(row))
    payload={"id":row["post_id"],"mode":"customScheduled","dueAt":row["due_at"],
             "saveToDraft":False,"schedulingType":"automatic"}
    result=query(key,"mutation S($input:EditPostInput!){editPost(input:$input){__typename ... on PostActionSuccess{post{id status}} ... on MutationError{message}}}",{"input":payload})["editPost"]
    if result.get("__typename")!="PostActionSuccess":
        raise ValueError("Schedule mutation uncertain; reconcile")
    check=query(key,"query P($id:PostId!){post(input:{id:$id}){id channelId status dueAt schedulingType assets{id}}}",
                {"id":row["post_id"]})["post"]
    if (check["id"]!=row["post_id"] or check["channelId"]!=EXPECTED_CHANNEL_ID
        or check["status"]!="scheduled" or check["schedulingType"]!="automatic"
        or datetime.fromisoformat(check["dueAt"].replace("Z","+00:00"))!=due
        or [a["id"] for a in check["assets"]]!=[row["asset_id"]]):
        raise ValueError("Scheduled post not independently verified")
    row["state"]="scheduled"
    row["due_at"]=check["dueAt"]
    ledger.save(ident,row)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--ledger",type=Path,required=True)
    a=p.parse_args()
    run(a.out,a.ledger)
