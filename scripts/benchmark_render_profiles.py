"""Run measured profile comparison and recovery check; no production promotion."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image
from src.render_chunks import digest, identity, frame_chunks, resume, valid_frame, write_checkpoint

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"output/held-render-performance"
RENDER=ROOT/"scripts/blender_render_frames.py"
BLEND=ROOT/"output/held-blender-rig/rig-test.blend"
BLENDER=Path((ROOT/"output/blender-cache/blender-path.txt").read_text().strip())


def run_profile(profile, frames):
    folder=OUT/profile
    settings={"profile":profile,"width":1080,"height":1920,"fps":30,
              "blender_binary_sha256":digest(BLENDER)}
    key=identity(BLEND,RENDER,settings)
    data,missing=resume(folder,key,frames)
    timings=[]
    started=time.monotonic()
    if missing:
        cfg=folder/"request.json"
        cfg.write_text(json.dumps({"profile":profile,"directory":str(folder),"frames":missing}))
        cmd=[str(BLENDER),"-b",str(BLEND),"--python-exit-code","1","--python",str(RENDER),"--",str(cfg)]
        env=os.environ.copy()
        if profile=="eevee":
            cmd=["xvfb-run","-a",*cmd]
            env["LIBGL_ALWAYS_SOFTWARE"]="1"
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=300,env=env)
        (folder/"render.log").write_text(p.stdout+"\n"+p.stderr)
        if p.returncode:
            raise RuntimeError(f"{profile} Blender exit {p.returncode}")
        for line in p.stdout.splitlines():
            if line.startswith("BENCHMARK_FRAME "):
                timings.append(json.loads(line.split(" ",1)[1]))
        if sorted(t["frame"] for t in timings)!=sorted(missing):
            raise ValueError("Missing measured frame timings")
        for frame in missing:
            path=folder/f"frame-{frame:04d}.png"
            sha=digest(path)
            if not valid_frame(path,sha):
                raise ValueError("Invalid rendered PNG")
            data["frames"][str(frame)]=sha
            write_checkpoint(folder/"checkpoint.json",data)
    return {"profile":profile,"rendered":len(missing),"reused":len(frames)-len(missing),
            "wall_seconds":time.monotonic()-started,"frames":timings}


def compare(profile,frames):
    vals=[]
    for f in frames:
        def pixels(name):
            return np.asarray(Image.open(OUT/name/f"frame-{f:04d}.png").convert("RGB"),dtype=np.float32)
        vals.append(float(np.abs(pixels("cycles_baseline")-pixels(profile)).mean()))
    return vals


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    frames=frame_chunks(29,30,2)[0]
    rows=[]
    for profile in ("cycles_baseline","cycles_persistent","eevee"):
        try:
            result=run_profile(profile,frames)
            result["pixel_mae_vs_cycles_baseline"]=compare(profile,frames)
            rows.append(result)
        except (RuntimeError,subprocess.TimeoutExpired,ValueError,OSError) as exc:
            if profile!="eevee":
                raise
            rows.append({"profile":profile,"status":"unavailable","reason":str(exc)[:300]})
    reused=run_profile("cycles_persistent",frames)
    if reused["rendered"]!=0 or reused["reused"]!=2:
        raise ValueError("Resume did not reuse valid frames")
    # Deliberate corruption must invalidate just this frame, not the whole shot.
    (OUT/"cycles_persistent"/"frame-0030.png").write_bytes(b"corruption fixture")
    repaired=run_profile("cycles_persistent",frames)
    if repaired["rendered"]!=1 or repaired["reused"]!=1:
        raise ValueError("Recovery failed")
    report={"status":"HELD_ENGINEERING_ONLY","resolution":[1080,1920],"fps":30,
            "profiles":rows,"resume":reused,"corruption_repair":repaired,
            "visual_style_approved":False,"publication_approved":False}
    (OUT/"performance-report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))


if __name__=="__main__":
    main()
