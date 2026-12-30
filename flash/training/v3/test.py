from train import MODELS
from training.renderer import TrainOnWhat,get_renderer
from training.renderer.tokenizer import get_tokenizer
import json,sys
m=MODELS['glm-5p3-flash']
t=get_tokenizer(m['tokenizer'])
r=get_renderer(m['renderer'],t)
from loss import render
from pathlib import Path
import hashlib,ast
root=Path(__file__).parent
meta=json.loads((root/'manifest.json').read_text())
rows=list(map(json.loads,(root/'astra.jsonl').read_text().splitlines()))
hold=list(map(json.loads,(root.parent/'evaluation.jsonl').read_text().splitlines()))
assert len(meta)==len(rows)==24 and len(hold)==6
for i,(row,info) in enumerate(zip(rows,meta)):
 assert all(row['messages'][0]!=h['messages'][0] for h in hold)
 try:x,w=render(row,r)
 except Exception:
  print('failure',i,info);raise
 ids=x.to_ints()
 decoded=t.decode([v for v,b in zip(ids,w) if b>0])
 assert row.get('astra_bash',row['messages'][-1]['content']).strip() in decoded,(i,info)
 info.update(tokens=len(ids),weighted=int(sum(w)))
 print(i,len(ids),int(sum(w)))
(root/'stats.json').write_text(json.dumps(meta,indent=2))
print('total',sum(z['tokens'] for z in meta),sum(z['weighted'] for z in meta))
