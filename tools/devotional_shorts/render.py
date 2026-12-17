import argparse,json,re
from pathlib import Path
from dialogue import inputs,captions
from engine import render_shot,ff

def main():
 p=argparse.ArgumentParser()
 p.add_argument('manifest');p.add_argument('--out',default='review')
 p.add_argument('--mode',choices=['draft','final'],default='draft')
 p.add_argument('--audio-only',action='store_true')
 a=p.parse_args();m=Path(a.manifest).resolve();d=json.loads(m.read_text());o=Path(a.out).resolve();o.mkdir(exist_ok=True,parents=True)
 if Path.cwd()!=m.parent:raise ValueError('Run from the episode asset directory')
 if not re.fullmatch('[A-Za-z0-9_-]+',d['slug']):raise ValueError('Invalid output slug')
 if not d['shots'] or len({s['id'] for s in d['shots']})!=len(d['shots']):raise ValueError('Invalid shot list')
 for x,y in zip([0]+[s['to'] for s in d['shots'][:-1]],d['shots'],strict=True):
  if y['from']!=x or y['to']<=x:raise ValueError('Shot gap or overlap')
 rows,segs,qa=inputs(d,o);captions(d,rows,o)
 for row in segs:
  matches=[x['id'] for x in d['shots'] if x['from']<row['end'] and x['to']>row['start']]
  row['shots']=matches;row['motion']=[{'id':s['id'],'character_or_environment':s['label'],'method':s['effect'],'camera_path':s['camera']} for s in d['shots'] if s['id'] in matches]
 (o/'timeline.json').write_text(json.dumps(dict(speech=segs,shots=d['shots'],qa=qa),ensure_ascii=False,indent=2))
 if a.audio_only:return
 w,h,fps=(480,854,10) if a.mode=='draft' else (2160,3840,30)
 files=[]
 for i,shot in enumerate(d['shots']):
  f=o/f'shot-{i+1:02d}.mp4';render_shot(shot,f,w,h,fps,i)
  print(f"Rendered {shot['id']}: {shot['label']}",flush=True);files.append(f"file '{f.name}'")
 (o/'scenes.txt').write_text('\n'.join(files)+'\n')
 ff('-f','concat','-safe',0,'-i',o/'scenes.txt','-i',o/'mix.wav','-vf',f'ass={o}/captions.ass','-map','0:v:0','-map','1:a:0','-t',d['shots'][-1]['to'],'-c:v','libx264','-threads',4,'-preset','fast','-crf',23 if a.mode=='draft' else 17,'-c:a','aac','-b:a','160k','-movflags','+faststart',o/(d['slug']+'-'+a.mode.upper()+'.mp4'))
if __name__=='__main__':main()
