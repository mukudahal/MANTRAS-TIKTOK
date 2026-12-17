import asyncio, json, pathlib, ssl, edge_tts, edge_tts.communicate
bundle=pathlib.Path('/etc/ssl/certs/ca-certificates.crt')
if bundle.is_file():edge_tts.communicate.SSL_CTX=ssl.create_default_context(cafile=str(bundle))
async def go():
 d=json.load(open('script.json'))
 text=' '.join(s['spoken'] for s in d)
 voice=edge_tts.Communicate(text,'ne-NP-SagarNeural',rate='-12%',pitch='-18Hz',boundary='WordBoundary',connect_timeout=35,receive_timeout=35)
 words=[]
 with open('nepali.mp3.part','wb') as f:
  async for chunk in voice.stream():
   if chunk['type']=='audio': f.write(chunk['data'])
   elif chunk['type']=='WordBoundary': words.append(chunk)
 if len(words)<35 or pathlib.Path('nepali.mp3.part').stat().st_size<70000: raise RuntimeError((len(words),'incomplete narration output'))
 pathlib.Path('nepali.mp3.part').replace('nepali.mp3')
 pathlib.Path('word-boundaries.json').write_text(json.dumps(words,ensure_ascii=False,indent=2))
 print(len(words),words[-1],flush=True)
asyncio.run(asyncio.wait_for(go(),60))
