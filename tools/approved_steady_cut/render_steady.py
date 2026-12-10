"""Offline Gita 12.9 steady edition. Never substitute assets or publish media."""
import argparse
import json
import os
import shutil
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.signal import stft, istft, butter, sosfiltfilt
from audio_v4 import RATE, STEMS, checksum, ff, pcm, waveout, measure, remove_bansuri_bounces

LOCK=Path(__file__).with_name("approved_steady.lock.json")

def rms(x):
    return np.sqrt(np.mean(np.abs(x)**2))

def dereverb(x, mix=.68):
    n=1024; hop=384; delay=4; taps=14
    _,_,y=stft(x,RATE,nperseg=n,noverlap=n-hop)
    output=y.copy()
    start=delay+taps-1
    if y.shape[1]<=start+taps: return x.copy()
    ix=np.arange(start,y.shape[1])[:,None]-delay-np.arange(taps)[None,:]
    for j in range(0,len(y),24):
        b=y[j:j+24,:]; z=b[:,start:]; a=b[:,ix]
        power=np.abs(z)**2
        for _ in range(3):
            weight=1/np.maximum(power,.025*np.mean(np.abs(z)**2,axis=-1,keepdims=True)+1e-11)
            aw=a.conj()*weight[:,:,None]
            cov=np.einsum("bmk,bml->bkl",aw,a,optimize=True)
            rhs=np.einsum("bmk,bm->bk",aw,z,optimize=True)
            ridge=np.maximum(.012*cov.trace(axis1=-1,axis2=-2).real/taps,1e-8)
            g=np.linalg.solve(cov+ridge[:,None,None]*np.eye(taps)[None],rhs[:,:,None])[:,:,0]
            pred=np.einsum("bmk,bk->bm",a,g)
            power=np.abs(z-pred)**2
        fraction=np.minimum(1,.75*np.abs(z)/(np.abs(pred)+1e-8))
        output[j:j+24,start:]=z-mix*pred*fraction
    _,s=istft(output,RATE,nperseg=n,noverlap=n-hop)
    s=s[:len(x)]
    low=sosfiltfilt(butter(2,72,fs=RATE,btype="highpass",output="sos"),s)
    hollow=sosfiltfilt(butter(2,[240,570],fs=RATE,btype="bandpass",output="sos"),low)
    out=low-.19*hollow
    if not np.isfinite(out).all() or rms(out)<.45*rms(x):
        raise ValueError("Unsafe restoration")
    return out*np.clip(rms(x)/max(rms(out),1e-8),.6,1.65)

def verify(path,expected):
    if checksum(path)!=expected:
        raise ValueError("Changed approved input: "+path.name)

def verify_assets(assets,d):
    for key,folder in (("sha256","audio"),("art_sha256","art")):
        for f,h in d[key].items():
            verify(assets/folder/f,h)

def rebuild(assets,o,d):
    verify_assets(assets,d)
    a=assets/"audio";v3=assets/"art"
    n=d["duration"]*RATE
    q={k:pcm(a/(k+".wav"),c,n)/32767. for k,c in STEMS.items()}
    timeline=json.loads((a/"timeline.json").read_text())
    sound=np.zeros(n)
    for name,lower,upper in (("Sanskrit",4,21),("Nepali",22,56)):
        before=q[name][lower*RATE:upper*RATE,0]
        out=dereverb(before)
        corr=float(np.corrcoef(out,before)[0,1])
        if not .78<=corr<1 or len(out)!=len(before):
            raise ValueError("Speech is altered too strongly")
        sound[lower*RATE:upper*RATE]+=out
    active=np.zeros(n,dtype=bool)
    t=np.arange(n)/RATE
    duck=np.ones(n)
    for cue in timeline["speech"]:
        start,end=cue["start"],cue["end"]
        active|=(t>=start)&(t<end)
        duck=np.minimum(duck,1-.46*np.clip(np.minimum((t-start+.24)/.24,(end+.5-t)/.5),0,1))
    inst=remove_bansuri_bounces(q["Bansuri"])+.92*q["Tanpura"]
    ratio=10**(-12/20)
    voice=np.repeat(sound[:,None]*.707,2,axis=1)
    base=inst*duck[:,None];music=base*(rms(voice[active])*ratio/max(rms(base[active]),1e-9))
    mix=voice+music+.32*q["Ambience"]
    gain=min(1,.88/max(np.max(np.abs(mix)),1e-6))
    waveout(o/"premix.wav",mix*gain)
    m=measure(o/"premix.wav")
    lev=":".join(f'measured_{k}={m["input_"+k]}' for k in ("i","tp","lra","thresh"))
    ff("-i",o/"premix.wav","-af",f'loudnorm=I=-15.5:TP=-1.6:LRA=13:{lev}:offset={m["target_offset"]}:linear=true',
       "-ar",RATE,"-c:a","pcm_s24le",o/"mix.wav")
    data=json.loads((v3/"episode.json").read_text())
    for i,s in enumerate(data["shots"]):
        with Image.open(v3/s["board"]) as orig:
            im=orig.convert("RGB")
        if "panel" in s:
            w,h=im.width//2,im.height//2;k=s["panel"];x=(k%2)*w;y=(k//2)*h
            im=im.crop((x+3,y+3,x+w-3,y+h-3))
        w,h=im.size; width=round(h*9/16); left=round((w-width)*s.get("crop",.5))
        if w<width:
            ht=round(w*16/9);im=im.crop((0,(h-ht)//2,w,(h+ht)//2))
        else:
            im=im.crop((left,0,left+width,h))
        im=im.resize((1080,1920),Image.Resampling.LANCZOS)
        im.save(o/f"shot-{i:02}.png")
        frames=(s["to"]-s["from"])*d["fps"]
        ff("-loop",1,"-framerate",d["fps"],"-i",o/f"shot-{i:02}.png","-frames:v",frames,
           "-an","-pix_fmt","yuv420p","-c:v","libx264","-threads",3,"-preset","veryfast","-crf",16,o/f"shot-{i:02}.mp4")
    l=o/"shots.txt";l.write_text("".join(f"file shot-{i:02}.mp4\n" for i in range(len(data["shots"]))))
    ass=o/"captions.ass";ass.write_bytes((a/"source.ass").read_bytes())
    video=o/"Gita-12-9-Steady-Edition.mp4"
    ff("-f","concat","-safe",1,"-i",l,"-i",o/"mix.wav","-map","0:v","-map","1:a",
       "-vf",f"ass={ass}","-c:v","libx264","-threads",4,"-preset","fast","-crf",19,
       "-c:a","aac","-b:a","160k","-ar",RATE,"-movflags","+faststart", video)
    ff("-xerror","-i",video,"-f","null","-")
    return video

def write_verified(source,dest,expected):
    verify(source,expected)
    with tempfile.TemporaryDirectory(prefix=".steady-",dir=dest.parent) as temp:
        scratch=Path(temp)/"verified.mp4"
        shutil.copyfile(source,scratch)
        verify(scratch,expected)
        os.link(scratch,dest)  # atomically publish this local file without overwrite

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--approved-mp4",type=Path,help="Copy the approved MP4 byte-for-byte")
    mode.add_argument("--assets",type=Path,help="Rebuild and reject any nonidentical result")
    arg=parser.parse_args()
    out=arg.output.absolute()
    if out.exists(): raise FileExistsError("Will not overwrite an existing cut")
    d=json.loads(LOCK.read_text())
    if arg.approved_mp4 is not None:
        write_verified(arg.approved_mp4,out,d["approved_sha256"])
    else:
        with tempfile.TemporaryDirectory(prefix="steady-rebuild-") as temp:
            candidate=rebuild(arg.assets,Path(temp),d)
            write_verified(candidate,out,d["approved_sha256"])
    print(f"Verified approved cut: {out}")

if __name__=="__main__":
    main()
