"""Audio-only repair for the owner's exact locked Gita 12.9 edition.

Use private assets locally; do not put source media in this public repository.
The original cut is 68s/24fps. This is a preservation profile, not an
exception for future production videos or a claim of genuine character motion.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
from scipy import signal as sig
from scipy.io import wavfile
from render_steady import verify_assets, LOCK

RATE = 48000
LENGTH = 68 * RATE
PINNED_VERSE = "अथ चित्तं समाधातुं न शक्नोषि मयि स्थिरम्।अभ्यासयोगेन ततो मामिच्छाप्तुं धनञ्जय।।12.9।।"
SOURCE = "https://github.com/gita/gita/blob/c6fce39595445768876ddbb8d1268a9c935e1d2b/data/verse.json"


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=300)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verse(s):
    return re.sub(r"[\s।॥0-9.]+", "", s)


def check_captions(path):
    rows = path.read_text().strip().split("\n\n")
    text = [" ".join(row.splitlines()[2:]) for row in rows]
    if verse("".join(text[:2])) != verse(PINNED_VERSE):
        raise ValueError("Original Sanskrit captions do not match pinned source")


def fade(x, ms=20):
    k = int(RATE * ms / 1000)
    if len(x) < 2*k:
        raise ValueError("Voice too short for safe fades")
    shape = (k,) + (1,) * (x.ndim - 1)
    x[:k] *= np.linspace(0, 1, k).reshape(shape)
    x[-k:] *= np.linspace(1, 0, k).reshape(shape)
    return x


def echo(x):
    """Long-lag correlation proxy; NOT a proof of acoustic RT60."""
    z = sig.resample_poly(x, 1, 6)
    z -= z.mean()
    c = sig.correlate(z, z, mode="full", method="fft")[len(z)-1:]
    if c[0] <= 0:
        raise ValueError("Silent voice input")
    return float(np.max(np.abs(c[640:2400] / c[0])))


def wpe(x, mix):
    n, hop, delay, taps = 1024, 384, 4, 14
    _, _, y = sig.stft(x, RATE, nperseg=n, noverlap=n-hop)
    out = y.copy()
    start = delay+taps-1
    ix = np.arange(start, y.shape[1])[:, None]-delay-np.arange(taps)[None, :]
    for j in range(0, len(y), 24):
        b = y[j:j+24]
        z, a = b[:, start:], b[:, ix]
        power = np.abs(z)**2
        for _ in range(3):
            wt = 1/np.maximum(power, .025*np.mean(np.abs(z)**2, axis=-1, keepdims=True)+1e-11)
            aw = a.conj()*wt[:, :, None]
            cov = np.einsum("bmk,bml->bkl", aw, a, optimize=True)
            rhs = np.einsum("bmk,bm->bk", aw, z, optimize=True)
            ridge = np.maximum(.012*cov.trace(axis1=-1, axis2=-2).real/taps, 1e-8)
            g = np.linalg.solve(cov+ridge[:, None, None]*np.eye(taps), rhs[:, :, None])[:, :, 0]
            pred = np.einsum("bmk,bk->bm", a, g, optimize=True)
            power = np.abs(z-pred)**2
        out[j:j+24, start:] = z-mix*pred*np.minimum(1, .75*np.abs(z)/(np.abs(pred)+1e-8))
    _, v = sig.istft(out, RATE, nperseg=n, noverlap=n-hop)
    return v[:len(x)]


def read(path):
    rate, x = wavfile.read(path)
    if rate != RATE:
        raise ValueError("Unexpected stem rate")
    return x.astype(np.float64)/32768 if x.dtype == np.int16 else x.astype(np.float64)


def choose_voice(x, temp, name):
    raw, filtered = temp/(name+"-raw.wav"), temp/(name+"-filter.wav")
    wavfile.write(raw, RATE, x.astype(np.float32))
    run("ffmpeg", "-v", "error", "-i", str(raw), "-af",
        "highpass=f=80,afftdn=nr=5:nf=-50,agate=threshold=0.006:ratio=1.6:attack=5:release=100:range=0.35",
        "-c:a", "pcm_f32le", str(filtered))
    y = read(filtered)
    lag = int(np.argmax(sig.correlate(y, x, method="fft"))-(len(x)-1))
    if abs(lag) > RATE*.05:
        raise ValueError("Excess filter delay")
    y = np.pad(y[lag:], (0, lag)) if lag > 0 else np.pad(y, (-lag, 0))[:len(x)]
    base = .55*x+.45*y
    options = []
    for strength in (0, .68, .9):
        q = wpe(base, strength) if strength else base.copy()
        q *= np.sqrt(np.mean(x*x)/max(np.mean(q*q), 1e-12))
        correlation = float(np.corrcoef(x, q)[0, 1])
        if correlation > .85:
            options.append((echo(q), correlation, strength, q))
    if not options:
        raise ValueError("No waveform-preserving repair")
    metric, correlation, strength, q = min(options, key=lambda z:z[0])
    if metric >= echo(x):
        raise ValueError("No measured echo-proxy improvement")
    nz = np.flatnonzero(np.abs(x)>1e-5)
    lo, hi = int(nz[0]), int(nz[-1])+1
    q[:lo], q[hi:] = 0, 0
    q[lo:hi] = fade(q[lo:hi])
    return q, lo, hi, {"source_echo_proxy":echo(x), "restored_echo_proxy":metric,
                       "waveform_correlation":correlation, "strength":strength}


def loud(path):
    s = run("ffmpeg", "-hide_banner", "-i", str(path), "-vn",
            "-af", "ebur128=peak=true", "-f", "null", "-").stderr
    return (float(re.findall(r"I:\s*(-?\d+(?:\.\d+)?) LUFS",s)[-1]),
            float(re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?) dBFS",s)[-1]))


def video_hash(path):
    return run("ffmpeg","-v","error","-i",str(path),"-map","0:v","-c","copy",
               "-f","hash","-hash","sha256","-").stdout.strip()


def cut_jump(x, seconds):
    d = np.abs(np.diff(x, axis=0))
    k = round(seconds*RATE)
    return float(np.max(d[k-480:k+480]))


def decoded_audio(path):
    b = subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-map","0:a",
        "-f","f32le","-ac","2","-ar",str(RATE),"-"], timeout=300)
    return np.frombuffer(b,dtype="<f4").reshape(-1,2)


def repair(original, assets, output):
    if output.exists():
        raise FileExistsError("Never overwrite a cut")
    lock = json.loads(LOCK.read_text())
    if sha(original) != lock["approved_sha256"]:
        raise ValueError("Original cut is not owner-approved")
    verify_assets(assets, lock)
    a = assets/"audio"
    check_captions(a/"approved.srt")
    sa, ne, combined = [read(a/(n+".wav")) for n in ("Sanskrit","Nepali","Narration")]
    if not np.array_equal(sa+ne,combined):
        raise ValueError("Unexpected combined narration")
    report = {"source":SOURCE,"segments":{}}
    with tempfile.TemporaryDirectory() as tmp:
        temp=Path(tmp)
        voice=np.zeros(LENGTH)
        active=np.zeros(LENGTH,dtype=bool)
        for name,x,start,end in (("Sanskrit",sa,4,21),("Nepali",ne,22,56)):
            i,j=start*RATE,end*RATE
            q,lo,hi,m=choose_voice(x[i:j],temp,name)
            voice[i:j]=q
            active[i+lo:i+hi]=True
            report["segments"][name]=m
        t=np.arange(LENGTH)/RATE
        duck=np.ones(LENGTH)
        for cue in json.loads((a/"timeline.json").read_text())["speech"]:
            start,end=cue["start"],cue["end"]
            duck=np.minimum(duck,1-.46*np.clip(np.minimum((t-start+.25)/.25,(end+.25-t)/.25),0,1))
        music=(read(a/"Bansuri.wav")+.92*read(a/"Tanpura.wav"))*duck[:,None]
        v=np.repeat(voice[:,None]*.707,2,axis=1)
        music*=np.sqrt(np.mean(v[active]**2))/np.sqrt(np.mean(music[active]**2))*10**(-12/20)
        mix=fade(v+music+.32*read(a/"Ambience.wav")[:,None])
        premix,master,candidate=temp/"premix.wav",temp/"master.wav",temp/"candidate.mp4"
        wavfile.write(premix,RATE,mix.astype(np.float32))
        f="loudnorm=I=-14:TP=-2:LRA=11"
        s=run("ffmpeg","-hide_banner","-i",str(premix),"-af",f+":print_format=json","-f","null","-").stderr
        d=json.loads(s[s.rfind("{"):s.rfind("}")+1])
        f+=":"+":".join("measured_"+k+"="+d["input_"+k] for k in ("i","tp","lra","thresh"))+":offset="+d["target_offset"]+":linear=true"
        run("ffmpeg","-v","error","-i",str(premix),"-af",f,"-ar","48000","-c:a","pcm_s24le",str(master))
        run("ffmpeg","-v","error","-i",str(original),"-i",str(master),"-map","0:v:0","-map","1:a:0",
            "-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000","-t","68","-movflags","+faststart",str(candidate))
        if video_hash(candidate)!=video_hash(original):
            raise ValueError("Encoded visuals changed")
        probe=json.loads(run("ffprobe","-v","error","-show_format","-show_streams","-of","json",str(candidate)).stdout)
        v,audio=probe["streams"]
        if (v["codec_name"],v["width"],v["height"],audio["codec_name"],audio["sample_rate"])!=("h264",1080,1920,"aac","48000") or abs(float(probe["format"]["duration"])-68)>.05:
            raise ValueError("Locked preservation profile changed")
        run("ffmpeg","-v","error","-xerror","-i",str(candidate),"-f","null","-")
        lufs,tp=loud(candidate)
        y=decoded_audio(candidate)
        before=decoded_audio(original)
        if not -15<=lufs<=-13 or tp>=-1.5 or np.max(np.abs(y))>=.999:
            raise ValueError("Audio mastering gate failed")
        if cut_jump(y,20.62)>=cut_jump(before,20.62):
            raise ValueError("Transition discontinuity not improved")
        silence=run("ffmpeg","-hide_banner","-i",str(candidate),"-vn","-af","silencedetect=n=-40dB:d=2","-f","null","-").stderr
        black=run("ffmpeg","-hide_banner","-i",str(candidate),"-an","-vf","blackframe=amount=98:threshold=32","-f","null","-").stderr
        if "silence_duration:" in silence or "pblack:" in black:
            raise ValueError("Silence or black frame gate failed")
        report.update(lufs=lufs,true_peak=tp,video_hash=video_hash(candidate),
                      sha256=sha(candidate),duration=float(probe["format"]["duration"]),
                      before_cut_jump=cut_jump(before,20.62),after_cut_jump=cut_jump(y,20.62))
        # Exclusive local write; original remains intact. No publishing side effects.
        with output.open("xb") as f:
            f.write(candidate.read_bytes())
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("original","assets","output"):
        p.add_argument(name,type=Path)
    args=p.parse_args()
    print(json.dumps(repair(args.original,args.assets,args.output),indent=2))
