"""Draft-only Buffer delivery, with durable Git ledger before each mutation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from urllib import request
from .buffer_delivery_transport import upload_video, _send, _asset_id, DeliveryUncertain
from .buffer_preflight import verify_channel, EXPECTED_CHANNEL_ID
from .devotional_caption import validate_caption

INITIAL=("rigveda_3_62_10","bhagavad_gita_2_13","bhagavad_gita_2_14","bhagavad_gita_2_20")
FIELDS="id channelId status text assets { id }"
BRANCH="mantra-delivery-ledger"


def query(key, document, variables):
    req=request.Request("https://api.buffer.com",
        data=json.dumps({"query":document,"variables":variables}).encode(),
        headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
    data=_send(req)
    if data.get("errors") or not isinstance(data.get("data"),dict):
        raise DeliveryUncertain("Buffer GraphQL request rejected; reconcile before retry")
    return data["data"]


def verify_post(key, post_id, asset, caption, *, reader=query):
    post=reader(key,"query Verify($id: PostId!) { post(input: {id: $id}) { "+FIELDS+" } }",
                {"id":post_id}).get("post")
    if not isinstance(post,dict) or post.get("id")!=post_id or post.get("channelId")!=EXPECTED_CHANNEL_ID or post.get("status")!="draft" or post.get("text")!=caption or [a["id"] for a in post.get("assets",[])]!=[asset]:
        raise DeliveryUncertain("Draft verification mismatch")
    return post


def draft_input(asset, caption):
    return {"channelId":EXPECTED_CHANNEL_ID,"text":validate_caption(caption),
            "schedulingType":"automatic","mode":"addToQueue","saveToDraft":True,
            "needsApproval":False,"aiAssisted":True,"assets":[{"video":{"id":_asset_id(asset)}}],
            "metadata":{"tiktok":{"isAiGenerated":True}}}


def create_draft(key, asset, caption, *, writer=query):
    result=writer(key,"mutation Draft($input: CreatePostInput!) { createPost(input:$input) { __typename ... on PostActionSuccess { post { "+FIELDS+" } } ... on MutationError { message } } }",
                  {"input":draft_input(asset,caption)}).get("createPost")
    if not isinstance(result,dict) or result.get("__typename")!="PostActionSuccess":
        raise DeliveryUncertain("Draft creation unconfirmed")
    post=result.get("post",{})
    if post.get("status")!="draft" or post.get("channelId")!=EXPECTED_CHANNEL_ID:
        raise DeliveryUncertain("Created post was not the intended draft")
    return _asset_id(post.get("id"))


def validate_report(report, video, ident):
    digest=hashlib.sha256(video.read_bytes()).hexdigest()
    m,a,v=report["media"],report["audio"],report["visual"]
    if (report["content_id"]!=ident or report["sha256"]!=digest
        or report["status"]!="TECHNICAL_GATES_PASSED"
        or (m["width"],m["height"])!=(1080,1920) or not 25<=m["duration"]<=60
        or m["decode_passed"] is not True or not a["true_peak_db"] < -1
        or not a["peak"] < .999 or not a["longest_silence_seconds"]<=2
        or v["black_frames"]!=0 or v["scene_motion"]<.1
        or report["captions_verified_against_input"] is not True
        or report["genuine_3d_mesh_motion"] is not True):
        raise ValueError("Candidate did not pass automatic approval")
    from .pilot_video import material, sentences
    row=material(ident)
    expected=[row["sanskrit"]]+sentences(row["nepali_narration"])
    if [s["text"] for s in report["segments"]]!=expected or any(
        " ".join(s["caption_lines"])!=" ".join(s["text"].split()) for s in report["segments"]):
        raise ValueError("Candidate caption source mismatch")
    return digest,validate_caption(row["nepali_narration"]+"\n"+row["reference"]+"\n\n#Sanskrit #NepaliBhakti #Mantra")


class GitLedger:
    """Only the named non-main branch is changed. Push failures abort before API writes."""
    def __init__(self, directory):
        self.directory=Path(directory)
        self.path=self.directory/"delivery.json"
        self.rows=json.loads(self.path.read_text()) if self.path.exists() else {}
    def save(self, ident, row):
        self.rows[ident]=row
        self.path.write_text(json.dumps(self.rows,sort_keys=True,indent=2)+"\n")
        for cmd in (["git","add","delivery.json"],["git","commit","-m","Record "+ident+" "+row["state"]],
                    ["git","push","origin","HEAD:refs/heads/"+BRANCH]):
            subprocess.run(cmd,cwd=self.directory,check=True,timeout=60)


def deliver(ledger, key, ident, digest, media, caption, *, uploader=upload_video, creator=create_draft, reader=verify_post):
    row=ledger.rows.get(ident)
    if row:
        if row["sha256"]!=digest:
            raise ValueError("Previously reserved identity has different bytes; reconcile")
        if row["state"]!="draft":
            raise DeliveryUncertain("Previous write intent unresolved; do not retry")
        reader(key,row["post_id"],row["asset_id"],caption)
        return row
    if any(r["sha256"]==digest for r in ledger.rows.values()):
        raise ValueError("Duplicate media")
    row={"sha256":digest,"state":"upload_intent","caption_sha256":hashlib.sha256(caption.encode()).hexdigest()}
    ledger.save(ident,dict(row))
    asset=uploader(key,media.read_bytes(),digest)
    row.update(state="create_intent",asset_id=asset)
    ledger.save(ident,dict(row))
    post=creator(key,asset,caption)
    row.update(state="verify_intent",post_id=post)
    ledger.save(ident,dict(row))
    reader(key,post,asset,caption)
    row["state"]="draft"
    ledger.save(ident,dict(row))
    return row


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--artifacts",type=Path,required=True)
    p.add_argument("--ledger",type=Path,required=True)
    a=p.parse_args()
    key=os.environ.get("BUFFER_API_KEY","")
    verify_channel(key,EXPECTED_CHANNEL_ID)
    ledger=GitLedger(a.ledger)
    # Validate every video before any upload. Keep earlier verified drafts intact.
    ready=[]
    for ident in INITIAL:
        folder=a.artifacts/("approved-"+ident)
        video=folder/"pilot.mp4"
        report=json.loads((folder/"report.json").read_text())
        digest,caption=validate_report(report,video,ident)
        ready.append((ident,digest,video,caption))
    for ident,digest,video,caption in ready:
        deliver(ledger,key,ident,digest,video,caption)
    print(json.dumps({k:{"state":v["state"],"post_id":v.get("post_id")} for k,v in ledger.rows.items()}))


if __name__=="__main__":
    main()
