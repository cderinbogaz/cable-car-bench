from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess as sp,json
from concurrent.futures import ThreadPoolExecutor
F=Path('output/masters');F.mkdir(parents=True,exist_ok=True)
dirs={name:Path('output')/name for name in ('astra','vanilla','v2','v3')}
titles={'astra':'GPT-6.3 Astra','vanilla':'GLM-5.3 Flash   /   Vanilla','v2':'GLM-5.3 Flash   /   Fine-tuned v2','v3':'GLM-5.3 Flash   /   Fine-tuned v3'}
colors=dict(astra='#7fe6c0',vanilla='#8ddaff',v2='#ffbf8d',v3='#c6aeff')
def font(n):return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',n)
def run(name,models):
 inputs=[]; filters=[];h=800*((len(models)+1)//2);w=2560
 board=Image.new('RGB',(w,h),'#101721');d=ImageDraw.Draw(board)
 for i,m in enumerate(models):
  x=i%2*1280;y=i//2*800
  d.rectangle((x+28,y+18,x+34,y+62),fill=colors[m])
  d.text((x+54,y+40),titles[m],font=font(33),anchor='lm',fill='white')
  d.text((x+1246,y+40),'Codex   /   Medium' if m=='astra' else 'OpenCode   /   Extra high',font=font(23),anchor='rm',fill=colors[m])
  inputs+=['-framerate','30','-start_number','1','-i',str(dirs[m]/'%04d.png')]
  filters.append(f'[{i}:v]format=yuv420p[v{i}]')
 assert len(models) in [2,4]
 board.save(F/(name+'-labels.png'))
 for frame in [1,145,229,307]:
  view=board.copy()
  for i,m in enumerate(models):
   with Image.open(dirs[m]/f'{frame:04}.png') as im:view.paste(im,(i%2*1280,i//2*800+80))
  if name=='All' or frame==229:view.save(F/f'{name}-{frame}.jpg',quality=97,subsampling=0)
 inputs+=['-i',str(F/(name+'-labels.png'))]
 prev=f'[{len(models)}:v]'
 for i in range(len(models)):
  filters.append(f'{prev}[v{i}]overlay={i%2*1280}:{i//2*800+80}:shortest=1[o{i}]')
  prev=f'[o{i}]'
 inputs[-2:-2]=['-loop','1','-framerate','30']
 out=F/(name+'.mp4')
 sp.run(['ffmpeg','-nostdin','-y','-v','error',*inputs,'-filter_complex',';'.join(filters),'-map',prev,'-frames:v','307','-c:v','libx264','-threads','6','-crf','15','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',out],check=True)
 check(out,w,h)
def check(out,w,h):
 v=json.loads(sp.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',out]))['streams'][0]
 assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_read_frames']))==(w,h,'30/1',307)
 print(out,307,flush=True)
if __name__=='__main__':
 for m,x in dirs.items():
  for i in range(1,308):
   with Image.open(x/f'{i:04}.png') as im:assert im.size==(1280,720)
 with ThreadPoolExecutor(2) as pool:
  jobs=[pool.submit(run,m+'-vs-v3',[m,'v3']) for m in ('vanilla','astra','v2')]
  jobs.append(pool.submit(run,'All',['astra','vanilla','v2','v3']))
  for j in jobs:j.result()
 sp.run(['ffmpeg','-y','-v','error','-framerate','30','-start_number','1','-i','output/v3/%04d.png','-frames:v','307','-c:v','libx264','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart','output/masters/v3.mp4'],check=True)
 check('output/masters/v3.mp4',1280,720)
