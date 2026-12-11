"""Held Gayatri video: actual registered audio, free TTS and native 3D mesh animation."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import time
from urllib.request import Request, urlopen
import wave
import numpy as np
from PIL import ImageFont
from .audio_qc import check as audio_check
from .media_qc import inspect
from .mesh_scene import render
from .scripture_text_qc import check as scripture_check

ROOT=Path(__file__).resolve().parents[1]
RATE=48000
CHANT_URL="https://upload.wikimedia.org/wikipedia/commons/1/11/Gayatri_mantra.ogg"


def command(args, timeout=180):
    subprocess.run(args,check=True,timeout=timeout)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch_chant(path, expected):
    for attempt in range(3):
        try:
            req=Request(CHANT_URL,headers={"User-Agent":"MantrasTikTokReview/1.0 (scripture audio QA)"})
            with urlopen(req,timeout=30) as response:
                data=response.read(2000001)
            if len(data)!=988195 or hashlib.sha256(data).hexdigest()!=expected:
                raise ValueError("Registered chant checksum/size mismatch")
            path.write_bytes(data)
            return
        except (OSError,TimeoutError,ValueError) as exc:
            print("chant download attempt",attempt+1,type(exc).__name__,flush=True)
            if attempt==2:
                raise
            time.sleep(2**attempt)


def sentences(text):
    rows=[x.strip() for x in re.split(r"(?<=[।!?])\s+",text) if x.strip()]
    if not rows:
        raise ValueError("Missing source narration")
    return rows


def wrap_text(text):
    font=ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",47)
    if " । " in text and text.endswith("॥"):
        first,second=text.split(" । ",1)
        lines=[first+" ।",second]
    else:
        lines,current=[],""
        for word in text.split():
            value=(current+" "+word).strip()
            if current and font.getlength(value)>980:
                lines.append(current)
                current=word
            else:
                current=value
        if current:
            lines.append(current)
    if not lines or len(lines)>3 or any(font.getlength(x)>980 for x in lines):
        raise ValueError("Caption exceeds safe reading area")
    if " ".join(lines)!=" ".join(text.split()):
        raise ValueError("Caption text changed")
    return lines


def source_gain(x,lossy=False):
    if not len(x) or not np.isfinite(x).all():
        raise ValueError("Missing or invalid source audio")
    peak=float(np.max(np.abs(x)))
    fraction=float(np.mean(np.abs(x)>=.999))
    # Repeated near-full-scale samples suggest hard clipping, unlike a
    # sparse overshoot in a floating-point reconstruction of lossy audio.
    flat=bool(np.any((np.abs(x[:-1])>=.999)&(x[:-1]==x[1:])))
    metrics={"source_peak":peak,"near_full_scale_fraction":fraction,"flat_top_detected":flat}
    if peak<.01 or flat or (not lossy and peak>=.999) or peak>1.25 or fraction>.005:
        raise ValueError("Source audio failed clipping/silence inspection: "+json.dumps(metrics))
    return min(1.,.85/peak),metrics


def normalize(source,dest):
    # Inspect native decoded samples before downmixing or resampling. Lossy
    # Vorbis reconstruction can produce isolated peaks above full scale even
    # when the original input was not digitally clipped. Retain the original
    # hash, attenuate float samples before mastering, and never claim this
    # engineering correction proves the recording's original quality.
    raw=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(source),
                                 "-map","0:a:0","-f","f32le","-"],timeout=90)
    x=np.frombuffer(raw,dtype="<f4")
    gain, metrics=source_gain(x,source.suffix.lower()==".ogg")
    print(json.dumps({"source":source.name,**metrics,"gain":gain}),flush=True)
    command(["ffmpeg","-nostdin","-v","error","-n","-i",str(source),
             "-af",f"volume={gain:.8f}:precision=float,loudnorm=I=-16:TP=-2:LRA=11","-ar",str(RATE),"-ac","1",
             "-c:a","pcm_s16le",str(dest)])
    with wave.open(str(dest),"rb") as f:
        frames=f.getnframes()
        if f.getframerate()!=RATE or f.getnchannels()!=1 or f.getsampwidth()!=2:
            raise ValueError("Unexpected mastered audio format")
        pcm=f.readframes(frames)
    audio_check(dest,frames/RATE)
    return pcm


def combine(parts,path):
    data=b"".join(parts)
    samples=len(data)//2
    frames=math.ceil(samples/1600)
    data+=bytes((frames*1600-samples)*2)
    with wave.open(str(path),"wb") as f:
        f.setparams((1,2,RATE,0,"NONE","not compressed"))
        f.writeframes(data)
    return frames


def material(content_id):
    if content_id=="rigveda_3_62_10":
        return json.loads((ROOT/"data/gayatri_rebuild_plan.json").read_text())
    rows=json.loads((ROOT/"data/scripture_catalog.json").read_text())["entries"]
    row=next((x for x in rows if x["id"]==content_id),None)
    if not row or row["verification_status"]!="verified" or row["doctrinal_review"]!="not_required":
        raise ValueError("Verse is not admitted by SOURCES.md")
    return {**row,"nepali_narration":row["nepali_explanation"]}


def synthesize(text, destination, rate):
    # eSpeak has no dedicated Sanskrit voice. Read the exact Devanagari with
    # its Nepali voice; disclose this as synthetic reading, not Vedic chant.
    command(["espeak-ng","-v","ne","-s",str(rate),"-a","70","-w",str(destination),text],timeout=60)


def visual_check(path):
    result=subprocess.run(["ffmpeg","-nostdin","-hide_banner","-i",str(path),"-an",
                           "-vf","blackframe=amount=98:threshold=32","-f","null","-"],
                          capture_output=True,text=True,check=True,timeout=300)
    if re.search(r"pblack:\d+",result.stderr):
        raise ValueError("Black frame detected")
    # Measure motion in the actual decoded upper scene, excluding captions.
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-an",
        "-vf","crop=1080:1500:0:0,fps=2,scale=108:150,format=gray",
        "-f","rawvideo","-pix_fmt","gray","-"],timeout=300)
    frames=np.frombuffer(raw,dtype=np.uint8).reshape(-1,150,108).astype(np.float32)
    if len(frames)<2 or float(np.mean(np.abs(np.diff(frames,axis=0))))<.1:
        raise ValueError("Decoded scene lacks motion")
    return {"black_frames":0,"scene_motion":float(np.mean(np.abs(np.diff(frames,axis=0))))}


def run(out, content_id="rigveda_3_62_10"):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    scripture=scripture_check()
    plan=material(content_id)
    source=json.loads((ROOT/"data/audio_sources.json").read_text())["sources"]["gayatri_commons"]
    texts=[plan["sanskrit"]]+sentences(plan["nepali_narration"])
    is_gayatri=content_id=="rigveda_3_62_10"
    if is_gayatri:
        if source["scripture_id"]!=plan["id"] or source["license"]!="CC0-1.0":
            raise ValueError("Chant provenance changed")
        chant=out/"chant.ogg"
        fetch_chant(chant,source["sha256"])
    # Select speech rate before rendering. No repeated text, truncation or padding.
    for rate in (135,110,90,75):
        inputs=[chant] if is_gayatri else []
        for i,text in enumerate(texts[1:] if is_gayatri else texts,1):
            dest=out/f"speech-{i}.wav"
            synthesize(text,dest,rate)
            inputs.append(dest)
        lengths=[]
        for src in inputs:
            lengths.append(float(subprocess.check_output(["ffprobe","-v","error","-show_entries",
                "format=duration","-of","default=nw=1:nk=1",str(src)],text=True)))
        if 25<=sum(lengths)<=59.9:
            break
    else:
        raise ValueError("Source speech cannot fit 25–60 seconds")
    parts,captions,records,elapsed=[],[],[],0
    for i,(src,text) in enumerate(zip(inputs,texts,strict=True)):
        dest=out/f"master-{i}.wav"
        pcm=normalize(src,dest)
        parts.append(pcm)
        elapsed+=len(pcm)//2
        captions.append((math.ceil(elapsed/1600),wrap_text(text)))
        records.append({"text":text,"sha256":sha(dest),"seconds":len(pcm)/2/RATE,
                        "language":"sa" if i==0 else "ne"})
    soundtrack=out/"soundtrack.wav"
    frames=combine(parts,soundtrack)
    if not 750<=frames<=1800:
        raise ValueError("Narration outside morning duration")
    captions[-1]=(frames,captions[-1][1])
    audio_check(soundtrack,frames/30)
    visual=out/"visual.mp4"
    started=time.monotonic()
    render(visual,frames,captions=captions,sage=True)
    candidate=out/"pilot.mp4"
    command(["ffmpeg","-nostdin","-v","error","-n","-i",str(visual),"-i",str(soundtrack),
             "-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","160k",
             "-movflags","+faststart",str(candidate)],timeout=300)
    media=inspect(candidate,"pilot_morning",frames/30)
    audio=audio_check(candidate,frames/30)
    visual_metrics=visual_check(candidate)
    # Bind the exact text to the rendered cue list, not a self-reported boolean.
    for record,(_,lines),expected in zip(records,captions,texts,strict=True):
        if record["text"]!=expected or " ".join(lines)!=" ".join(expected.split()):
            raise ValueError("Rendered captions differ from source")
        record["caption_lines"]=lines
    report={"status":"TECHNICAL_GATES_PASSED","content_id":content_id,
            "sha256":sha(candidate),"source_audio":source["source"] if is_gayatri else "eSpeak-NG ne",
            "chant_sha256":sha(chant) if is_gayatri else None,
            "narrator":"eSpeak-NG Nepali voice; synthetic Devanagari reading for Gita",
            "scripture":scripture,"audio":audio,"media":media,"visual":visual_metrics,
            "segments":records,"render_seconds":time.monotonic()-started,
            "captions_verified_against_input":True,"genuine_3d_mesh_motion":True,
            "pronunciation_validated":False,"release_approved":False,"buffer_uploaded":False}
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False))
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--content-id",default="rigveda_3_62_10")
    a=p.parse_args()
    run(a.out,a.content_id)
