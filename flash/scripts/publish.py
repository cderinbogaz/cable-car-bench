"""Add the training story to silent, synchronized 30 fps benchmark masters."""
from pathlib import Path
import subprocess as sp, json, sys, re
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]
IN,OUT=map(Path,sys.argv[1:3])
OUT.mkdir(exist_ok=True,parents=True)
work=OUT/'work';work.mkdir(exist_ok=True)
logo=Image.open(ROOT/'flash/assets/fireworks.png').convert('RGBA')
def font(size,bold=False,mono=False):
    family='Menlo.ttc' if mono else ('Supplemental/Arial Bold.ttf' if bold else 'Supplemental/Arial.ttf')
    return ImageFont.truetype('/System/Library/Fonts/'+family,size)
def run(*args):
    sp.run(['ffmpeg','-nostdin','-v','error','-y',*args],check=True)
def probe(file):
    v=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',file]))['streams'][0]
    assert v['avg_frame_rate']=='30/1'
    return v['width'],v['height'],int(v['nb_frames'])
def mark(img,x,y,width):
    art=logo.resize((width,width//8),Image.Resampling.LANCZOS)
    img.paste(art,(x,y),art)
def code():
    im=Image.new('RGB',(1280,1350),'#152334');d=ImageDraw.Draw(im)
    lines=(ROOT/'scenes/astra/build.py').read_text().splitlines()
    for i,line in enumerate(lines[17:50]):
        d.text((42,30+42*i),f'{i+18:02}',font=font(24,mono=True),fill='#7c99b7')
        x=110
        for chunk in re.split(r'(\b(?:for|in|def|return|if|else|import|range)\b|\b[0-9.]+\b|\x27[^\x27]+\x27)',line):
            color='#c4a2ff' if chunk in ('for','in','def','return','if','else','import','range') else '#ffbf92' if re.fullmatch('[0-9.]+',chunk) else '#8ae8c7' if chunk.startswith("'") else '#f0f5fc'
            d.text((x,30+42*i),chunk,font=font(26,mono=True),fill=color)
            x+=d.textlength(chunk,font=font(26,mono=True))
    im.save(work/'code.png')
def plate(w,h,v,j):
    b=Image.new('RGB',(w,h),'#0c1420');d=ImageDraw.Draw(b)
    k=w/2560
    mid=h//2
    def t(x,y,text,sz,color='white',bold=False):
        face=font(round(sz*k),bold)
        assert d.textlength(text,font=face)<1150*k,text
        d.text((round(x*k),mid+round(y*k)),text,font=face,fill=color,anchor='lm')
    accent='#a9e7d6'
    cards=[
      ('01    /    TRAINING DATA','From Blender to Flash',('We turned Astra’s Python code from','six projects into 24 training examples.') if v==3 else ('We turned Astra’s cable-car project','into 20 training examples.'),'ASTRA    /    SOURCE SCENE'),
      ('02    /    FINE-TUNING','Teaching GLM-5.3 Flash',('We trained a rank-16 LoRA adapter',f'for one epoch in {12 if v==3 else 10} steps on Fireworks.'),'ASTRA    /    BLENDER PYTHON'),
      ('03    /    REPLAY','One prompt, same path',('Flash rebuilt a scene it saw in training.','Compare the windows, trees and tram.'),f'FLASH    /    FINE-TUNED V{v}')]
    tag,title,body,caption=cards[j]
    t(72,-303,tag,36,accent,True)
    t(72,-137,title,90,'#ffffff',True)
    for idx,line in enumerate(body):t(72,-23+idx*67,line,52,'#d4dfed')
    mark(b,round(72*k),mid+round(235*k),round(360*k))
    t(500,261,'CABLE CAR BENCH',32,'#94abbe',True)
    t(1330,347,caption,28,'#abbfd7',True)
    d.rectangle((0,h-round(9*k),round(w*(j+1)/3),h),fill=accent)
    b.save(work/f'p{w}-{h}-{v}-{j}.png')
def film(name,v):
    src=IN/(name+'.mp4')
    w,h,n=probe(src)
    assert n==307
    k=w/2560;footer=round(96*k);H=h+footer
    stamp=Image.new('RGB',(w,footer),'#0c1420');d=ImageDraw.Draw(stamp)
    d.text((round(40*k),footer//2),'Fine-tuned on',font=font(round(33*k)),anchor='lm',fill='#cbdbea')
    mark(stamp,round(276*k),round(27*k),round(328*k))
    d.text((w-round(44*k),footer//2),'Rendered with RunnerHut    /    Blender Cycles    •    30 fps',font=font(round(31*k),True),anchor='rm',fill='#b6d5dc')
    stamp.save(work/f'credit{w}.png')
    intro=work/f'intro-{w}-{H}-{v}.mp4'
    enc=['-c:v','libx264','-threads','8','-preset','fast','-pix_fmt','yuv420p','-crf','16','-video_track_timescale','15360']
    if not intro.exists():
        args=[];filters=[]
        for j in range(3):
            plate(w,H,v,j)
            args+=['-loop','1','-framerate','30','-i',work/f'p{w}-{H}-{v}-{j}.png']
            args+=(['-loop','1','-framerate','30','-i',work/'code.png'] if j==1 else ['-ss','2','-i',IN/('astra.mp4' if j==0 else f'raw-v{v}.mp4')])
            crop="crop=1280:720:0:'n*3'," if j==1 else ''
            filters += [f'[{j*2+1}:v]{crop}scale={round(1152*k)}:{round(648*k)},setsar=1[im{j}]',
             f'[{j*2}:v][im{j}]overlay={round(1330*k)}:{H//2-round(352*k)},trim=end_frame=135,setpts=PTS-STARTPTS[t{j}]']
        filters+=['[t0][t1][t2]concat=n=3:v=1:a=0[v]']
        run(*args,'-filter_complex',';'.join(filters),'-map','[v]','-frames:v','405',*enc,intro)
        assert probe(intro)==(w,H,405)
    body=work/(name+'.mp4')
    run('-i',src,'-i',work/f'credit{w}.png','-filter_complex',f'[0:v]pad={w}:{H}:0:0[a];[a][1:v]overlay=0:{h}[v]','-map','[v]',*enc,body)
    manifest=work/(name+'.txt')
    manifest.write_text(f"file '{intro.name}'\nfile '{body.name}'\n")
    final=OUT/(name+'.mp4')
    run('-f','concat','-safe','0','-i',manifest,'-c','copy','-movflags','+faststart',final)
    assert probe(final)==(w,H,712)
    print(name,final.stat().st_size,flush=True)
code()
for item in sys.argv[3:]:film(item,2 if item in ['vanilla-vs-v2','v2-closeups'] else 3)
