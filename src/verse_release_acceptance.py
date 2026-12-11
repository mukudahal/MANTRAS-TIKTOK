"""Read-only Phase 11 pre-release acceptance; never mutates Buffer or release flags."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from .buffer_draft_batch import INITIAL, validate_report, query
from .buffer_preflight import verify_channel, EXPECTED_CHANNEL_ID

ROOT=Path(__file__).resolve().parents[1]


def verify_four(rows, artifacts, key, *, reader=query, validator=validate_report):
    if not set(INITIAL)<=set(rows):
        raise ValueError("Four initial ledger identities required")
    for field in ("sha256","post_id","asset_id"):
        if len({rows[i].get(field) for i in INITIAL})!=4 or any(not rows[i].get(field) for i in INITIAL):
            raise ValueError("Four distinct "+field+" values required")
    verified=[]
    for ident in INITIAL:
        row=rows[ident]
        if row["state"]!="draft":
            raise ValueError("Initial post is not in draft state")
        folder=artifacts/("approved-"+ident)
        digest,caption=validator(json.loads((folder/"report.json").read_text()),folder/"pilot.mp4",ident)
        if digest!=row["sha256"] or hashlib.sha256(caption.encode()).hexdigest()!=row["caption_sha256"]:
            raise ValueError("Ledger/media/caption identity mismatch")
        post=reader(key,"query P($id:PostId!){post(input:{id:$id}){id channelId status text assets{id} metadata{... on TiktokPostMetadata{isAiGenerated}}}}",
                    {"id":row["post_id"]})["post"]
        if (post["id"]!=row["post_id"] or post["channelId"]!=EXPECTED_CHANNEL_ID or post["status"]!="draft"
            or post["text"]!=caption or [a["id"] for a in post["assets"]]!=[row["asset_id"]]
            or post["metadata"]["isAiGenerated"] is not True):
            raise ValueError("Buffer draft does not match verified media and AI disclosure")
        verified.append({"content_id":ident,"sha256":digest,"post_id":post["id"]})
    return verified


def evaluate(verified, history, policy):
    blockers=[]
    if len(verified)!=4:
        blockers.append("Four verified drafts required")
    if not history or policy.get("history_reconciled") is not True:
        blockers.append("Historical content identity not fully reconciled; old Gayatri post exists")
    return {"technical_video_and_draft_checks_passed":len(verified)==4,
            "verified":verified,"pre_release_passed":not blockers,"blockers":blockers}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--artifacts",type=Path,required=True)
    p.add_argument("--ledger",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    key=os.environ.get("BUFFER_API_KEY","")
    verify_channel(key,EXPECTED_CHANNEL_ID)
    rows=json.loads(a.ledger.read_text())
    verified=verify_four(rows,a.artifacts,key)
    history=json.loads((ROOT/"data/publication_history.json").read_text())
    policy=json.loads((ROOT/"data/production_style_v2.json").read_text())["release"]
    result=evaluate(verified,history,policy)
    a.report.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
    if not result["pre_release_passed"]:
        raise SystemExit(1)


if __name__=="__main__":
    main()
