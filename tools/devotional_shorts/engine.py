"""Manifest-driven, no-stock chariot short renderer. No publishing side effects."""
import argparse, json, math, re, subprocess, unicodedata, wave
from pathlib import Path
from fractions import Fraction
import numpy as np
from PIL import Image, ImageDraw, ImageFont
F=48000
def run(*cmd): subprocess.run(cmd,check=True)
def ff(*args): run('ffmpeg','-nostdin','-y','-v','error',*map(str,args))
def readwav(p, effects='anull'):
    raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p),'-af',effects,'-ac','1','-ar',str(F),'-f','f32le','pipe:1'])
    if len(raw)<F//4: raise ValueError(f'Empty take: {p}')
    return np.frombuffer(raw,dtype='float32')
def place(buf,y,start):
    loc=round(start*F)
    if loc<0 or loc+len(y)>len(buf): raise ValueError('Audio overruns scene')
    n=min(len(y)//4,round(.035*F)); y=y.copy()
    y[:n]*=np.linspace(0,1,n); y[-n:]*=np.linspace(1,0,n)
    buf[loc:loc+len(y)]+=y
def bed(seconds,separate=False):
    out=np.zeros((int(seconds*F),2),dtype='f4')
    rng=np.random.default_rng(92)
    def add(at,q,pan):
        i=round(at*F); q=q[:len(out)-i]
        out[i:i+len(q)] += q[:,None]*np.sqrt([.5-.35*pan,.5+.35*pan])
    for at in np.arange(0,seconds,1.44):
        t=np.arange(int(4.4*F))/F; k=round(at/1.44)%4
        f=116.54*[1.5,1,1,.5][k]
        s=sum(v*np.sin(2*np.pi*f*j*t+.22*np.sin(2*np.pi*1.25*t)/j)*np.exp(-t*(.46+.1*j)) for j,v in enumerate([1,.52,.26,.12,.09,.036],1))
        add(at,.028*s*(1-np.exp(-90*t)),[-.42,.26,-.22,.25][k])
    tan=out.copy();out[:]=0
    ratios=[1,9/8,6/5,1,3/2,6/5,9/8,1,6/5,9/8,1,1]
    for j,at in enumerate(np.arange(2,seconds-1,6)):
        t=np.arange(int(3.8*F))/F; f=233.08*ratios[j%len(ratios)]
        p=2*np.pi*f*t+.28*np.sin(2*np.pi*4.4*t)*np.minimum(t/.8,1)-.6*np.exp(-t/.15)
        air=np.convolve(rng.normal(0,1,len(t)),np.ones(21)/21,'same')
        s=np.sin(p)+.19*np.sin(2*p+.2)+.06*np.sin(3*p)+.15*air
        add(at,(.038 if at<5 or at>seconds-9 else .021)*s*np.sin(np.pi*t/3.8)**1.65,.38*(-1)**j)
    for dt,v in ((.08,.13),(.17,.08),(.29,.04)):
        i=int(dt*F);out[i:]+=v*out[:-i,::-1]
    t=np.arange(len(out))/F
    out*= (np.minimum(t/1.1,1)*np.clip((seconds-t)/3.8,0,1))[:,None]
    tan*= (np.minimum(t/1.1,1)*np.clip((seconds-t)/3.8,0,1))[:,None]
    return (tan,out) if separate else tan+out
def render_shot(shot,out,W,H,fps,index):
    still=Image.open(shot['board']).convert('RGB')
    sw,sh=still.size
    if 'panel' in shot:
        k=shot['panel']; cell=sw//2,sh//2
        x=(k%2)*cell[0];y=(k//2)*cell[1]; pad=3
        still=still.crop((x+pad,y+pad,x+cell[0]-pad,y+cell[1]-pad))
    sw,sh=still.size; keep=min(sw,round(sh*9/16)); left=round((sw-keep)*shot.get('crop',.5))
    still=still.crop((left,0,left+keep,sh))
    w,h=still.size; src=np.asarray(still,dtype=np.float32);Y,X=np.mgrid[:h,:w].astype(np.float32)
    focus=shot.get('focus',[.5,.5]);u=X/w;v=Y/h
    cx,cy,sx,sy=shot['motion']; mask=np.exp(-(((u-cx)/sx)**2+((v-cy)/sy)**2)).astype('f4')
    rng=np.random.default_rng(301+index); particles=rng.uniform(0,1,(24,5))
    eff=shot['effect']; n=round((shot['to']-shot['from'])*fps)
    sar=Fraction(9*H,16*W)
    cmd=['ffmpeg','-nostdin','-y','-v','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{w}x{h}','-framerate',str(fps),'-i','pipe:0','-an','-vf',f'scale={W}:{H}:flags=lanczos,setsar={sar}:max=5000,format=yuv420p','-c:v','libx264','-threads','4','-preset','veryfast','-crf','18',str(out)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for i in range(n):
            t=i/fps; z=i/max(1,n-1); z=z*z*(3-2*z)
            a,b=shot['camera'];scale=a+(b-a)*z
            offx=(X-focus[0]*w)/scale+focus[0]*w;offy=(Y-focus[1]*h)/scale+focus[1]*h
            if eff=='flag':
                q=np.clip((u-.26)*2.5,0,1)*mask
                offy+=q*(11.5*np.sin(u*16-t*4.5)+4*np.sin(u*34-t*6.1));offx+=q*4*np.sin(u*10-t*3.9)
            elif eff=='flame':
                offx+=mask*(7*np.sin(t*10+v*8)+2.7*np.sin(t*17.3));offy+=mask*6*np.sin(t*8+u*7)
            elif eff=='namaste':
                lift=np.clip((t-.45)/max(.8,(shot['to']-shot['from'])*.68),0,1)
                lift=lift*lift*(3-2*lift)
                for mx,side in [(cx-.105,-1),(cx+.105,1)]:
                    weight=np.exp(-(((u-mx)/.091)**2+((v-cy)/.15)**2))
                    offx+=side*17*lift*weight
                    offy+=6*lift*weight
            elif eff=='bow':
                bow=(1-min(1,max(0,(t-.55)/3.2)))
                bow=bow*bow*(3-2*bow)
                offy+=mask*(23*bow+.9*np.sin(t*1.1));offx+=mask*7*bow
            elif eff=='gesture':
                # Gentle movement in the hand area; avoid deforming faces.
                offx+=mask*2.8*np.sin(t*.74+.25);offy+=mask*(4.8*np.sin(t*.67)+1.1*np.sin(t*1.2))
            else:
                offx+=mask*2.8*np.sin(t*1.56+v*19);offy+=mask*2.8*np.sin(t*1.3+u*16)
            for feature in shot.get('facial_features',[]):
                fx,fy,sfx,sfy=feature['mask']
                gaze=np.exp(-(((u-fx)/sfx)**2+((v-fy)/sfy)**2))
                if feature['type']=='blink':
                    amount=sum(math.exp(-((t-k)/.095)**2) for k in feature.get('centers',[1.75,4.3]))
                    offy+=(v-fy)*h*1.2*gaze*min(1,amount)
                elif feature['type']=='nod':
                    offy+=5.3*math.sin(t*1.04+.3)*gaze
            x=np.clip(offx,0,w-1.001);y=np.clip(offy,0,h-1.001)
            xi=x.astype('i4');yi=y.astype('i4');dx=(x-xi)[...,None];dy=(y-yi)[...,None]
            arr=(1-dy)*((1-dx)*src[yi,xi]+dx*src[yi,xi+1])+dy*((1-dx)*src[yi+1,xi]+dx*src[yi+1,xi+1])
            if eff=='flame':
                warm=np.exp(-(((u-cx)/.31)**2+((v-cy)/.31)**2))
                arr+=warm[...,None]*(.56+.44*np.sin(t*8.9))*np.array([11.,4.,1.])
                arr*=min(1,(n-1-i)/max(1,1.75*fps))
            frame=Image.fromarray(np.clip(arr,0,255).astype('u1'))
            d=ImageDraw.Draw(frame,'RGBA')
            for px,py,dep,size,l in particles:
                px=(px+t*(.009+.016*dep))%1;py=(py-t*(.010+.019*dep))%1
                if py>.76: continue
                strength=(.55+.45*math.sin(t*1.1+l*9))*31
                rad=.65+size*1.15
                d.ellipse((px*w-rad,py*h-rad,px*w+rad,py*h+rad),fill=(255,208,143,round(strength)))
            p.stdin.write(frame.tobytes())
        p.stdin.close()
        if p.wait(): raise RuntimeError('Shot encoding failed')
