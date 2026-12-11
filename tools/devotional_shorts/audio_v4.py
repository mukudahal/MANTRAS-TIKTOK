"""Restore the original timed V3 stems without resynthesis, retiming, or vocal effects."""
import argparse, hashlib, json, re, subprocess, wave
from pathlib import Path
import numpy as np
from scipy.signal import lfilter

RATE=48000
STEMS={"Sanskrit":1,"Nepali":1,"Narration":1,"Bansuri":2,"Tanpura":2,"Ambience":1}
# These are the operations in V3 bed(), not inferred vocal reverb.
BOUNCES=((.08,.13),(.17,.08),(.29,.04))

def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def pcm(path,channels,size):
    with wave.open(str(path),"rb") as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth(),f.getnframes()) != (RATE,channels,2,size):
            raise ValueError(f"Bad PCM contract: {path.name}")
        a=np.frombuffer(f.readframes(size),dtype="<i2").astype(np.int32)
    return a.reshape(size,channels)

def waveout(path,a):
    if not np.isfinite(a).all() or np.max(np.abs(a))>=1:
        raise ValueError(f"Unsafe level: {path.name}")
    with wave.open(str(path),"wb") as w:
        w.setparams((a.shape[1],2,RATE,0,"NONE","not compressed"))
        w.writeframes(np.rint(a*32767).astype("<i2").tobytes())

def remove_bansuri_bounces(flute):
    t=np.arange(len(flute))/RATE; duration=len(flute)/RATE
    env=np.minimum(t/1.1,1)*np.clip((duration-t)/3.8,0,1)
    # Undo each delayed channel swap on the pre-fade signal. The
    # 1e-3 floor avoids magnifying PCM quantization in the silent edges.
    mid_side=(flute @ np.array([[.5,.5],[.5,-.5]]))/np.maximum(env[:,None],1e-3)
    for delay,wet in reversed(BOUNCES):
        n=round(delay*RATE)
        # scipy's direct-form lfilter is O(N * delay); each residue of
        # the delay is instead a tiny, independent first-order filter.
        for k,sign in enumerate((1,-1)):
            for offset in range(n):
                mid_side[offset::n,k]=lfilter([1.],[1.,wet*sign],mid_side[offset::n,k])
    return (mid_side @ np.array([[1,1],[1,-1]]))*env[:,None]

def ff(*args):
    return subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","info","-y",*map(str,args)],
                          check=True,capture_output=True,text=True)

def measure(path, target=-15.5):
    s=ff("-i",path,"-af",f"loudnorm=I={target}:TP=-1.5:LRA=13:print_format=json","-f","null","-").stderr
    return json.loads(re.findall(r"\{[^{}]+\}",s)[-1])

def mix(assets,out,lock):
    if type(lock["duration"]) is not int or not 1<=lock["duration"]<=180:
        raise ValueError("Invalid duration")
    duration=lock["duration"]; count=duration*RATE
    for f in [*(f"{name}.wav" for name in STEMS),"timeline.json","approved.srt","source.ass"]:
        if checksum(assets/f)!=lock["sha256"][f]:
            raise ValueError(f"Not the approved source: {f}")
    stems={k:pcm(assets/(k+".wav"),c,count) for k,c in STEMS.items()}
    sa,ne,source=(stems[n] for n in ("Sanskrit","Nepali","Narration"))
    if any(not np.any(a) for a in (sa,ne)) or np.any((sa!=0)&(ne!=0)):
        raise ValueError("Missing or overlapping narration")
    # Separately quantized files can differ by one integer sample.
    if np.max(np.abs(sa+ne-source))>1:
        raise ValueError("Voice stem mix is not the approved V3 performance")
    timeline=json.loads((assets/"timeline.json").read_text(encoding="utf-8"))
    if len(timeline["speech"])!=7 or sum(p["language"]=="sa" for p in timeline["speech"])!=2:
        raise ValueError("Unexpected approved speech sequence")
    t=np.arange(count)/RATE
    duck=np.ones(count)
    for p in timeline["speech"]:
        a,b=p["start"],p["end"]
        duck=np.minimum(duck,1-.8*np.clip(np.minimum((t-a+.18)/.18,(b+.40-t)/.40),0,1))
    out.mkdir(parents=True,exist_ok=True)
    # Preserve the exact combined voice bytes; no filtering unless the isolated
    # voice is shown to need it. The only demonstrated delay is in the flute.
    for label in ("Narration","Sanskrit","Nepali","Tanpura","Ambience"):
        (out/(label+".wav")).write_bytes((assets/(label+".wav")).read_bytes())
    dry_flute=remove_bansuri_bounces(stems["Bansuri"]/32767.)
    waveout(out/"Bansuri-dry.wav",dry_flute)
    soundtrack=source/32767.*.707+(dry_flute+stems["Tanpura"]/32767.)*duck[:,None]+stems["Ambience"]/32767.*.3
    p=out/"premix.wav"; waveout(p,soundtrack)
    m=measure(p); keys=("i","tp","lra","thresh")
    terms=":".join(f'measured_{k}={m["input_"+k]}' for k in keys)
    mixpath=out/"V4-soundtrack.wav"
    ff("-i",p,"-af",f'loudnorm=I=-15.5:TP=-1.5:LRA=13:{terms}:offset={m["target_offset"]}:linear=true',
       "-ar",RATE,"-c:a","pcm_s24le",mixpath)
    final=measure(mixpath)
    if not -16.0<=float(final["input_i"])<=-14.0 or float(final["input_tp"])> -1:
        raise ValueError(f"Master outside bounds: {final}")
    st=out/"V4.srt";st.write_bytes((assets/"approved.srt").read_bytes())
    report={"narration_checksum":checksum(out/"Narration.wav"),"duration":duration,
            "flute_change_rms":float(np.sqrt(np.mean((dry_flute-stems["Bansuri"]/32767.)**2))),
            "master_lufs":float(final["input_i"]),"master_dbtp":float(final["input_tp"])}
    (out/"audio_receipt.json").write_text(json.dumps(report,indent=2)+"\n")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("assets",type=Path);p.add_argument("out",type=Path);p.add_argument("lock",type=Path)
    a=p.parse_args()
    print(json.dumps(mix(a.assets,a.out,json.loads(a.lock.read_text())),indent=2))
