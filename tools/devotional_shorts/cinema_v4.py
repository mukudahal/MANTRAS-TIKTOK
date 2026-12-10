"""Assemble reviewed V4 video shots; intentionally no image renderer or publisher."""
import argparse, json, subprocess, tempfile
from fractions import Fraction
from pathlib import Path
from audio_v4 import checksum, ff, measure, mix

KINDS={"recorded_footage","generated_video","rigged_3d"}
FPS={24,30}
CHECKS={"temporal_motion","identity_continuity","no_image_warp",
        "physical_motion","framing","rights","speech_sync_or_offscreen"}

def file_at(root,name):
    p=(root/name).resolve(strict=True)
    if not p.is_relative_to(root) or not p.is_file():
        raise ValueError("Inputs must be regular files inside their manifest directory")
    return p

def probe(path):
    s=subprocess.check_output(["ffprobe","-v","error","-count_frames","-select_streams","v:0",
      "-show_entries","stream=width,height,avg_frame_rate,r_frame_rate,nb_read_frames",
      "-of","json",str(path)],text=True)
    rows=json.loads(s)["streams"]
    if len(rows)!=1: raise ValueError("Shot must contain precisely one video stream")
    return rows[0]

def shot_gate(root,shot,fps,dimensions,seen):
    if shot["source_kind"] not in KINDS or type(shot.get("reviewer")) is not str or not shot["reviewer"].strip():
        raise ValueError("Need reviewed native moving footage; still-derived motion is rejected")
    if any(shot.get("review",{}).get(k) is not True for k in CHECKS):
        raise ValueError(f"Shot {shot['id']} has not passed visual and rights review")
    p=file_at(root,shot["clip"])
    h=checksum(p)
    if p.suffix.lower() not in {".mp4",".mov",".mkv"} or h!=shot["sha256"] or h in seen:
        raise ValueError("Unverified or duplicate video shot")
    stream=probe(p);w,h_px=stream["width"],stream["height"]
    required=(shot["to"]-shot["from"])*fps
    if (w*16!=h_px*9 or w<dimensions[0] or h_px<dimensions[1] or
        Fraction(stream["avg_frame_rate"])!=fps or Fraction(stream["r_frame_rate"])!=fps or
        int(stream["nb_read_frames"])!=required):
        raise ValueError(f"{shot['id']} is not native, exact-duration vertical {fps}fps footage")
    # Supplemental technical check; cannot establish review claims such as acting.
    audit=ff("-i",p,"-an","-vf","freezedetect=n=-58dB:d=0.45","-f","null","-").stderr
    if "freeze_start:" in audit: raise ValueError("Sustained frozen footage detected")
    seen.add(h)
    return p

def validate(root,plan,lock,width,height):
    fps=plan["fps"]
    if type(fps) is not int or fps not in FPS: raise ValueError("Use native 24 or 30 fps")
    if not plan["shots"]: raise ValueError("Missing footage")
    expected=lock.get("shot_bounds")
    if expected is not None and [0]+[s["to"] for s in plan["shots"]]!=expected:
        raise ValueError("Shots do not match the approved picture timeline")
    t=0; seen=set(); out=[]
    for i,s in enumerate(plan["shots"],1):
        if s["id"]!=i or s["from"]!=t or type(s["to"]) is not int or s["to"]<=t:
            raise ValueError("Shots must be ordered and have gapless boundaries")
        out.append(shot_gate(root,s,fps,(width,height),seen));t=s["to"]
    if t!=lock["duration"]: raise ValueError("Visual runtime differs from locked audio")
    return out

def render(manifest,assets,out,lock,final=False,recovered_master=False):
    if final and recovered_master:
        raise ValueError('Recovered audio mode is review-only; use original locked sources for final')
    root=manifest.resolve().parent
    plan=json.loads(manifest.read_text())
    width,height=(1080,1920) if final else (540,960)
    if final and plan.get("final_approved") is not True:
        raise ValueError("Review approval is required for final render")
    media=validate(root,plan,lock,width,height)
    font=subprocess.check_output(["fc-match","-f","%{family}|%{style}","Noto Sans Devanagari:style=Bold"],text=True)
    if "Noto Sans Devanagari" not in font.split("|")[0] or "Bold" not in font.split("|")[-1]:
        raise ValueError("Install Noto Sans Devanagari Bold; no silent subtitle fallback")
    target=out/("Gita-12-9-V4-FINAL.mp4" if final else "Gita-12-9-V4-CINEMATIC-PREVIEW.mp4")
    if target.exists(): raise ValueError("Will not overwrite an existing review")
    if recovered_master:
        from recovered_audio import recover
        receipt = recover(assets,out,lock)
        (out/'audio_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    else:
        mix(assets,out,lock)
    # FFmpeg filter paths are generated under a temporary directory. Captions
    # are the checksum-locked V3 phrase timeline, with no generated text.
    with tempfile.TemporaryDirectory(prefix="cinema-v4-") as temp:
        p=Path(temp); parts=[]
        for i,src in enumerate(media):
            part=p/f"shot-{i}.mp4";parts.append(part)
            ff("-i",src,"-map","0:v:0","-an","-vf",f"scale={width}:{height}:flags=lanczos,setsar=1",
               "-pix_fmt","yuv420p","-c:v","libx264","-crf",15,"-preset","fast",part)
        lst=p/"shots.txt";lst.write_text("".join(f"file '{part.name}'\n" for part in parts))
        if recovered_master:
            from recovered_audio import review_ass
            caps=p/"speech.ass"
            review_ass(out/"V4.srt",caps,lock["duration"])
        else:
            caps=p/"speech.ass";caps.write_bytes((assets/"source.ass").read_bytes())
        ff("-f","concat","-safe",1,"-i",lst,"-i",out/"V4-soundtrack.wav",
           "-map","0:v:0","-map","1:a:0","-vf",f"ass={caps}",
           "-c:v","libx264","-preset","fast","-crf",18 if final else 21,
           "-c:a","aac","-ar",48000,"-b:a","192k","-movflags","+faststart",p/"candidate.mp4")
        candidate=p/"candidate.mp4"; info=probe(candidate)
        if int(info["nb_read_frames"])!=lock["duration"]*plan["fps"] or Fraction(info["avg_frame_rate"])!=plan["fps"]:
            raise ValueError("Render changed duration or frame rate")
        ff("-xerror","-i",candidate,"-f","null","-")
        audio=measure(candidate)
        if float(audio["input_tp"])> -1 or not -16<=float(audio["input_i"])<=-14:
            raise ValueError("Encoded audio failed mastering guard")
        (out/"render_receipt.json").write_text(json.dumps(
            {"review_still_required":True,"fps":plan["fps"],"frames":info["nb_read_frames"],
             "width":width,"height":height,"sha256":checksum(candidate),
             "recovered_master":recovered_master,"publication_approved":False},indent=2)+"\n")
        with candidate.open("rb") as src, target.open("xb") as dst:
            import shutil
            shutil.copyfileobj(src,dst)
    return target

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for a in ("manifest","assets","out","lock"):p.add_argument(a,type=Path)
    p.add_argument("--final",action="store_true")
    p.add_argument("--recovered-master",action="store_true",help="Reuse exact archived V4 soundtrack and locked captions for review only")
    a=p.parse_args()
    print(render(a.manifest,a.assets,a.out,json.loads(a.lock.read_text()),final=a.final,recovered_master=a.recovered_master))
