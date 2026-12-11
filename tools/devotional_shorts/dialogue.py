"""Build a single narrated and captioned timeline, without silent fallbacks."""
import json, re, sys, subprocess, unicodedata, math
from pathlib import Path
import numpy as np
from PIL import ImageFont, features
from engine import F, readwav, ff, bed
from wave import open as waveopen

def word_list(text):
    return re.sub(r'[।॥,.!?…;:]', '', unicodedata.normalize('NFC',text)).split()

def align(segments,boundary):
    expected=[(s['id'],w) for s in segments for w in word_list(s['spoken'])]
    if [w for _,w in expected] != [t['text'] for t in boundary]:
        raise ValueError('Speaker boundary text differs from canonical script')
    rows=[];prev=-1
    for (sid,w),t in zip(expected,boundary,strict=True):
        a=t['offset']/1e7; b=a+t['duration']/1e7
        if not math.isfinite(b) or a<prev or b<=a: raise ValueError('Invalid word boundary')
        prev=a;rows.append([sid,w,a,b])
    return rows

def reduce_gaps(raw,rows,target=.42):
    edits=[]
    for l,r in zip(rows,rows[1:]):
        if r[2]-l[3] <= target+.06: continue
        i=round((l[3]+target/2)*F);j=round((r[2]-target/2)*F)
        if i>=0 and j<len(raw) and j>i and np.quantile(np.abs(raw[i:j]),.95)<.012:edits.append((i,j))
    parts=[];p=0
    for i,j in edits:parts.append(raw[p:i]);p=j
    parts.append(raw[p:])
    shifted=[[s,w,a-sum((j-i)/F for i,j in edits if j/F<=a),b-sum((j-i)/F for i,j in edits if j/F<=b)] for s,w,a,b in rows]
    return np.concatenate(parts),shifted,len(edits)

def save(path,s):
    ch=1 if s.ndim==1 else s.shape[1]
    if not np.isfinite(s).all() or abs(s).max()>1:raise ValueError('PCM clipping or nonfinite audio')
    with waveopen(str(path),'wb') as w:
        w.setparams((ch,2,F,0,'NONE','not compressed'));w.writeframes(np.rint(s*32767).astype('<i2').tobytes())

def inputs(doc,out):
    dur=doc['shots'][-1]['to']
    sa=np.zeros(round(F*dur),'f4'); ne=np.zeros_like(sa); cues=[];segs=[]
    c=doc['chant']; original=readwav(c['file'],'highpass=f=58,lowpass=f=7900')
    last=0
    for j,q in enumerate(c['segments']):
        a,b=q['clip'];at=q['at']; x=original[round(a*F):round(b*F)]
        if a<last or len(x)<4*F or np.max(np.abs(x))<.04:raise ValueError('Repeated or incomplete chant segment')
        last=b; x=x*(.22/max(.08,float(np.quantile(np.abs(x),.99))))
        n=round(at*F);sa[n:n+len(x)]+=x
        cues.append((at,at+len(x)/F,q['spoken']));segs.append(dict(q,start=at,end=at+len(x)/F,language='sa'))
    n=doc['narration']; text=json.load(open(n['script']))
    rows=align(text,json.load(open(n['boundaries'])))
    raw=readwav(n['file'],'highpass=f=60,equalizer=f=190:t=q:w=.9:g=2.0,lowpass=f=7600')
    if rows[-1][3]>len(raw)/F+.08:raise ValueError('Missing mandatory Nepali audio')
    y,rows,edits=reduce_gaps(raw,rows,n.get('pause',.42))
    save(out/'pretempo.wav',y)
    tempo=float(n.get('tempo',1));at=float(n['start'])
    y=readwav(out/'pretempo.wav',f'rubberband=tempo={tempo}:pitch=1:formant=preserved')
    stop=(rows[-1][3]+.18)/tempo;y=y[:round(stop*F)]
    gain=.20/max(.06,float(np.quantile(np.abs(y),.99)))
    y=np.clip(y*gain,-.64,.64);idx=round(F*at)
    if idx+len(y)>round(n['max_end']*F) or np.max(np.abs(y))<.06:raise ValueError('Nepali track silent or longer than its scene window')
    ne[idx:idx+len(y)]=y
    for seg in text:
        hits=[(a/tempo+at,b/tempo+at,w) for k,w,a,b in rows if k==seg['id']]
        original_words=seg['spoken'].split()
        if len(hits)!=len(original_words):raise ValueError('Caption word count mismatch')
        k=0;parts=[]
        while k<len(hits):
            e=min(k+6,len(hits))
            if len(hits)-e in (1,2) and e-k>=4:e-=2
            cap=(hits[k][0],hits[e-1][1],' '.join(original_words[k:e]))
            cues.append(cap);parts.append(cap);k=e
        segs.append(dict(seg,original=seg['spoken'],captions=parts,start=hits[0][0],end=hits[-1][1]))
    start=rows[0][2]/tempo;end=rows[-1][3]/tempo
    data=y[round(start*F):round(end*F)]
    e=np.sqrt((data[:len(data)//960*960].reshape(-1,960)**2).mean(1))
    act=np.where(e>max(.0025,np.quantile(e,.85)*.034))[0]
    g=float((np.diff(act).max()-1)*.02) if len(act)>1 else float('inf')
    if g>.74:raise ValueError(f'Nepali voice activity gap {g:.2f}s exceeds threshold')
    for name,s in [('Sanskrit',sa),('Nepali',ne),('Narration',sa+ne)]:save(out/(name+'.wav'),s)
    tan,flute=bed(dur,separate=True)
    t=np.arange(len(sa))/F; rng=np.random.default_rng(191)
    ambient=np.interp(t,np.arange(math.ceil(dur*40)+1)/40,rng.normal(0,1,math.ceil(dur*40)+1))*.0018
    ambient*=np.minimum(t/2,1)*np.clip((dur-t)/2,0,1)
    save(out/'Bansuri.wav',flute);save(out/'Tanpura.wav',tan);save(out/'Ambience.wav',ambient)
    duck=np.ones(len(sa),'f4')
    for q in segs:
        a,b=q['start'],q['end']; env=np.clip(np.minimum((t-a+.28)/.28,(b+.33-t)/.33),0,1)
        duck=np.minimum(duck,1-(1-doc['music_under_voice'])*env)
    save(out/'premix.wav',(sa+ne)[:,None]*.707+(tan+flute)*duck[:,None]+ambient[:,None]*.5)
    proc=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',str(out/'premix.wav'),'-af','loudnorm=I=-16:TP=-1.6:LRA=15:print_format=json','-f','null','-'],capture_output=True,text=True,check=True)
    d=json.loads(re.findall(r'\{[^{}]+\}',proc.stderr)[-1])
    levels=':'.join(f'measured_{k}={d["input_"+k]}' for k in ('i','tp','lra','thresh'))
    ff('-i',out/'premix.wav','-af',f'loudnorm=I=-16:TP=-1.6:LRA=15:{levels}:offset={d["target_offset"]}:linear=true','-ar',F,out/'mix.wav')
    return sorted(cues),segs,{'nepali_words':len(rows),'longest_isolated_silence_seconds':round(g,2),'quiet_gaps_shortened':edits}

def captions(doc,rows,out):
    fs=doc['subtitle_size'];font=doc['font']
    f=ImageFont.truetype(subprocess.check_output(['fc-match','-f','%{file}',font+':style=Bold'],text=True).strip(),fs)
    if not features.check('raqm'):raise ValueError('Shaping required')
    def stamp(t, sep, n):
        x=round(t*10**n);q=x//10**n
        return f'{q//3600:02}:{q//60%60:02}:{q%60:02}{sep}{x%10**n:0{n}}'
    srt=[];ass=[]
    for i,(a,b,t) in enumerate(rows,1):
        if b<=a or (i>1 and a<rows[i-2][1]-.005):raise ValueError('Invalid caption ordering')
        srt.extend([str(i),stamp(a,',',3)+' --> '+stamp(b,',',3),t,''])
    intro=doc['shots'][0]['to']; close=doc['shots'][-1]['from']; end=doc['shots'][-1]['to']
    overlays=[(.42,intro-.20,doc['title'],580),(close+1.3,end-1.5,doc['source'],655),(close+4.5,end-1.5,doc['closing'],1375)]
    for a,b,t,y in [(a,b,t,round(1920*(1-doc['safe_bottom']))) for a,b,t in rows]+[line for line in overlays if line[1]>line[0] and line[2]]:
        ls=['']
        for word in t.split():
            line=(ls[-1]+' '+word).strip()
            if f.getlength(line)<=930:ls[-1]=line
            else:ls.append(word)
        if len(ls)>2:raise ValueError('Caption is longer than two safe lines')
        body=r'\N'.join(ls)
        tag=r'{\an2\pos(540,'+str(y)+r')\fad(100,90)}'
        ass.append(f'Dialogue: 0,{stamp(a,".",2)},{stamp(b,".",2)},Main,,0,0,0,,{tag}{body}')
    (out/(doc['slug']+'.srt')).write_text('\n'.join(srt)+'\n')
    format_='Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding'
    (out/'captions.ass').write_text(f'[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n\n[V4+ Styles]\n{format_}\nStyle: Main,{font},{fs},&H00E9F5FF,&H00FFFFFF,&H00110B14,&H50070609,-1,0,0,0,100,100,0,0,1,4.3,3.3,2,72,72,0,1\n\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n'+'\n'.join(ass)+'\n')
