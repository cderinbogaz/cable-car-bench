import bpy as b, math, random, sys, os
from mathutils import Vector as V
from math import sin,cos,pi,radians,tan
random.seed(74)
R=random.uniform; C=random.choice; I=random.randint
b.ops.wm.read_factory_settings(use_empty=True)
S=b.context.scene
S.unit_settings.system='METRIC'
p=b.context.preferences.addons['cycles'].preferences
p.compute_device_type='METAL';p.refresh_devices()
for d in p.devices:d.use=d.type=='METAL'
assert any(d.use for d in p.devices)
D=S.render; D.engine='CYCLES';D.resolution_x=1280;D.resolution_y=720;D.resolution_percentage=100;D.fps=30
D.use_motion_blur=True;D.motion_blur_shutter=.5
cy=S.cycles;cy.device='GPU';cy.samples=256;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.01;cy.adaptive_min_samples=16;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.max_bounces=12
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=0;S.view_settings.gamma=1
S.frame_end=307;D.image_settings.file_format='PNG';D.image_settings.color_mode='RGB'
def obj(n,data=None):
 o=b.data.objects.new(n,data);S.collection.objects.link(o);return o
cam=obj('Camera',b.data.cameras.new('Flight'));S.camera=cam
cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36;cam.data.clip_end=2200
root=obj('TramRoot')
for f in range(1,308):
 t=(f-1)/306
 cam.location=(.2,-2+64*t,16-7.4*t)
 cam.rotation_euler=(V((1,40+64*t,6-8*t))-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.lens=10.125/tan(radians(52-8*t)/2)
 root.location=(1.06,35+43*t,0)
 for a,k in ((cam,'location'),(cam,'rotation_euler'),(cam.data,'lens'),(root,'location')):a.keyframe_insert(k,frame=f)
W=b.data.worlds.new('Pacific daylight');S.world=W;W.use_nodes=True
N=W.node_tree.nodes;L=W.node_tree.links.new
sky=N.new('ShaderNodeTexSky');sky.sky_type='MULTIPLE_SCATTERING';sky.sun_disc=False;sky.sun_elevation=radians(49);sky.sun_rotation=radians(133)
bg=N.get('Background');bg.inputs[1].default_value=.375;L(sky.outputs[0],bg.inputs[0])
sun=obj('December light',b.data.lights.new('Sun','SUN'));sun.rotation_euler=V((.72,.68,-1.15)).to_track_quat('-Z','Y').to_euler();sun.data.energy=4.65;sun.data.angle=.022;sun.data.color=(1,.88,.73)
def rgb(h):return tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))
def mat(n,h,r=.6,m=0,noise=0,amt=.24,bump=0,glow=0):
 a=b.data.materials.new(n);a.use_nodes=True;T=a.node_tree;new=T.nodes.new;link=T.links.new;q=T.nodes.get('Principled BSDF');c=rgb(h);a.diffuse_color=(*c,1)
 def setv(k,v):q.inputs[k].default_value=v
 setv('Base Color',(*c,1));setv('Roughness',r);setv('Metallic',m)
 if glow:setv('Emission Color',(*c,1));setv('Emission Strength',glow)
 if noise:
  tc=new('ShaderNodeTexCoord');x=new('ShaderNodeTexNoise');link(tc.outputs['Object'],x.inputs[0]);x.inputs['Scale'].default_value=noise;x.inputs['Detail'].default_value=6;x.inputs['Roughness'].default_value=.68
  ramp=new('ShaderNodeValToRGB');e=ramp.color_ramp.elements
  for j,z in enumerate(e):z.position=.24+.52*j;z.color=(*(v*(1+(2*j-1)*amt) for v in c),1)
  link(x.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],q.inputs[0])
  mp=new('ShaderNodeMapRange');mp.inputs[3].default_value=r*.65;mp.inputs[4].default_value=min(1,r*1.33);link(x.outputs[0],mp.inputs[0]);link(mp.outputs[0],q.inputs['Roughness'])
  if bump:
   y=new('ShaderNodeTexNoise');link(tc.outputs['Object'],y.inputs[0]);y.inputs['Scale'].default_value=65
   u=new('ShaderNodeBump');u.inputs['Strength'].default_value=.44;u.inputs['Distance'].default_value=bump;link(y.outputs[0],u.inputs['Height']);link(u.outputs[0],q.inputs['Normal'])
 return a
def palette(s,**kw):return [mat(h,h,**kw) for h in s.split()]
black,iron,rubber,shade,white,linen,wood=palette('15171a 34383a 202125 181417 f4efe1 d7cbb3 76452b')
steel=mat('Polished rail','acada9',.23,.85,4);brass=mat('Brass','e5af53',.27,.76,5)
glass=mat('Coach glass','63818a',.09,.27);glass.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value=.78
windows=palette('263742 435968 253033 182127 35454b 576269',r=.18,m=.48)
red=mat('Oxblood enamel','801627',.31,.16,3,.13,.0006);cream=mat('Vanilla','ffdc94',.39,.06,4,.08)
gold=mat('Gold leaf','ffcb68',.3,.46,glow=.15)
lamp=mat('Lamp','ffd492',glow=4)
# Batch parts by assembly. Local axes can rotate around Z.
B={};A=0;O=(0,0,0);P=None
def axis(x=0,y=0,z=0,a=0):
 global A,O
 A=a;O=(x,y,z)
def tr(v):
 x,y,z=v;return (O[0]+x*cos(A)-y*sin(A),O[1]+y*cos(A)+x*sin(A),O[2]+z)
def mesh(m,vs,fs,bev=0):
 vv,ff,mm=B.setdefault(bev,([],[],[]));i=len(vv);vv.extend(map(tr,vs));ff.extend(tuple(i+j for j in face) for face in fs);mm.extend([m]*len(fs))
def flush(n):
 out=[]
 for bevel,(v,f,m) in B.items():
  data=b.data.meshes.new(n);data.from_pydata(v,[],f);ids={}
  for a in dict.fromkeys(m):ids[a]=len(ids);data.materials.append(a)
  data.polygons.foreach_set('material_index',[ids[a] for a in m]);data.update()
  o=obj(n,data);o.parent=P;out.append(o)
  if bevel:
   mod=o.modifiers.new('Edge radius','BEVEL');mod.width=bevel;mod.segments=3;mod.use_clamp_overlap=False;mod.harden_normals=True
 B.clear();return out
faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def box(m,x,y,z,w,l,h,bv=0):
 mesh(m,[(x+i*w*.5,y+j*l*.5,z+k*h*.5) for k in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],faces,bv)
def tube(m,a,d,r,n=8,r2=None):
 a=V(a);d=V(d);w=(d-a).normalized();u=w.orthogonal().normalized();v=w.cross(u)
 ring=[u*cos(2*pi*i/n)+v*sin(2*pi*i/n) for i in range(n)]
 mesh(m,[a+r*k for k in ring]+[d+(r if r2==None else r2)*k for k in ring],[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])
def label(s,m,x,y,z,h,rot=0):
 c=b.data.curves.new(s,'FONT');c.body=s;c.align_x='CENTER';c.align_y='CENTER';c.size=h;c.extrude=.002;c.materials.append(m);o=obj(s,c);o.location=tr((x,y,z));o.rotation_euler=(pi/2,0,A+rot);o.parent=P
P=root
# Powell single end car
for x in [-.5335,.5335]:
 for y in [-2.56,-1.43,1.43,2.56]:
  tube(steel,(x-.054,y,.333),(x+.054,y,.333),.327,32)
  tube(iron,(x-.07,y,.333),(x+.07,y,.333),.266,24)
  tube(black,(x-.14,y,.333),(x+.14,y,.333),.11,16)
  tube(iron,(-.64,y,.333),(.64,y,.333),.08)
 for y in [-2,2]:
  box(iron,x,y,.475,.24,1.72,.19,.03)
  for i in range(6):box(black,x,y,.51+i*.035,.33,.68,.023)
box(black,0,0,.58,1.58,7.7,.37,.05)
box(wood,0,0,.81,2.34,8.18,.18,.03)
box(red,0,-1.5,1.31,2.26,4.84,.9,.035)
box(wood,0,0,.91,2.22,8,.06)
for side in [-1,1]:
 x=side*1.13
 for y in [-1.65,2.48]:
  l=4.8 if y<0 else 3.08
  box(iron,x,y,.52,.36,l,.09,.02)
  for j in range(4):box(wood,x-.12+j*.08,y,.578,.067,l,.018)
 for z in [.96,1.63,1.71,2.88,3.03]:box(gold if z!=2.88 else red,x,-1.5,z,.055,4.88,.036,.008)
 box(cream,x,0,2.94,.135,8.18,.27,.018)
 box(wood,side*.77,-1.45,1.12,.44,4.6,.29,.05)
 for j in range(7):
  y=-3.91+j*.805
  box(cream,x,y,2.28,.125,.103,1.16,.012)
  if j<6:
   box(glass,x,y+.403,2.29,.024,.709,1.05)
   box(wood,x,y+.403,2.62,.067,.735,.04)
   box(brass,x,y+.403,1.76,.145,.74,.057,.01)
 for y in [1,2.47,3.95]:
  tube(brass,(x,y,.58),(x,y,2.99),.034,12)
  for z in [1,1.7,2.79]:tube(brass,(x,y,z),(x,y,z+.07),.05,12)
 for j in range(6):
  box(wood,side*(.29+j*.118),2.46,1.33,.107,2.92,.09,.017)
  box(wood,side*.22,2.46,1.37+j*.103,.08,2.92,.093,.014)
 label('SAN FRANCISCO',gold,side*1.166,-1.5,1.31,.285,side*pi/2)
for y in [-3.91,.91,3.95]:
 for x in [-1.05,-.395,.395,1.05]:box(cream,x,y,2.27,.102,.14,1.18,.014)
 for x in [-.72,0,.72]:box(glass,x,y,2.3,.61,.036,1.09)
 box(cream,0,y,2.945,2.28,.16,.29,.024)
 for z in [1.76,2.61,2.83]:box(wood,0,y,z,2.25,.138,.054,.01)
 if y>3:box(red,0,y,1.34,2.26,.12,.82,.02)
for z in [.96,1.65,1.71]:box(gold,0,-3.937,z,2.24,.04,.029)
box(red,0,-4.042,2.902,2.15,.07,.276,.023);label('POWELL & HYDE',white,0,-4.084,2.893,.207)
label('27',gold,0,-3.952,1.315,.48)
for x in [-.87,.87]:
 for m,y,r in [(black,-4.015,.139),(brass,-4.058,.118),(lamp,-4.07,.087)]:tube(m,(x,-3.91,1.39),(x,y,1.39),r,24)
 tube(brass,(x,-4.13,.84),(x,-4.13,1.79),.026)
 for z in [.87,1.75]:tube(brass,(x,-4.13,z),(x,-3.88,z),.028)
for j in range(3):box(iron,0,-4.12,.27+j*.108,2.28,.135,.083,.02)
for x in [-.82,0,.82]:box(black,x,-4.055,.55,.09,.16,.62)
roof=mat('Canvas roof','b49b78',.69,0,4,.23,.006)
for z,w,l,m in [(3.105,2.58,8.55,red),(3.19,2.54,8.52,roof),(3.29,1.47,7.79,wood),(3.48,1.67,7.99,red),(3.55,1.65,7.98,roof)]:
 box(m,0,0,z,w,l,.11 if z!=3.29 else .23,.046)
for s in [-1,1]:
 for j in range(18):box(windows[0],s*.74,-3.57+.42*j,3.337,.021,.351,.135)
 box(brass,s*1.276,0,3.15,.03,8.38,.035)
for j in range(13):box(linen,0,-3.78+.63*j,3.607,1.55,.022,.012)
for y in [-3.2,2.9]:
 tube(brass,(0,y,3.61),(0,y,3.78),.19,24,.075);tube(brass,(0,y,3.78),(0,y,3.83),.055,16)
for side in [-1,1]:
 for j in range(10):
  y=-3.74+j*.83
  tube(brass,(side*1.19,y,3.235),(side*1.19,y,3.253),.023,8)
 for j in range(6):
  x=side*(.31+j*.136)
  box(wood,x,-3.927,1.315,.009,.014,.572)
 for y in [-1.72,1.72]:
  box(wood,side*.468,y,3.63,.337,.642,.047,.016)
  for j in range(9):box(iron,side*.468,y-.26+.064*j,3.66,.285,.031,.022,.006)
for y in [-3.2,2.9]:
 tube(wood,(0,y,3.606),(0,y,3.635),.247,32)
flush('27 | Powell & Hyde');P=None
asphalt=mat('Bitumen','555457',.83,0,1.1,.46,.026)
patch=palette('424247 5e5b59 494849',noise=2,bump=.022)
lane=mat('Faded oxide','934538',.84,0,.91,.46,.024)
tar=mat('Seal','39373a',.59,0,2)
cement=palette('aaa593 a89e91 b4aea6 a19b94',noise=1.6,bump=.014)
paint=mat('Thermoplastic','e6ddc5',.65,0,8,.48,.008);yellow=mat('Amber','ffba33')
box(asphalt,0,210,-.136,740,500,.26)
for y in [28,87,146,205,264,323]:
 for s in [-1,1]:
  for j in range(10):box(paint,s*9.2,y-5.4+j*1.2,.001,2.6,.45,.008)
  for j in range(12):box(paint,-7.15+j*1.3,y+7.51*s,.001,.5,2.55,.008)
  box(paint,s*5.5,y-s*9.54,0,3.97,.32,.01)
for a in [-1.94,1.06]:
 box(lane,a,184,-.022,2.986,416,.044)
 for dx in [-.5335,.5335,0]:
  x=a+dx
  box(tar,x,184,.001,.235,416,.003)
  if dx:
   box(steel,x,184,.003,.073,416,.006)
   box(black,x-math.copysign(.064,dx),184,.003,.044,416,.003)
  else:
   box(black,x,184,.003,.11,416,.004)
   for k in [-1,1]:box(iron,x+.042*k,184,.005,.042,416,.004)
 for y in range(0,180,3):
  for x in [-.095,.095]:tube(steel,(a+x,y,0),(a+x,y,.005),.017)
for j in range(160):
 x=C([-1,1])*R(3.86,7);y=R(0,174);box(C(patch),x,y,-.005,R(.22,1.18),R(.3,3.8),.008)
 for k in range(5):
  xx=x+R(-.38,.38);yy=y+R(.18,.59);tube(tar,(x,y,-.005),(xx,yy,-.005),R(.007,.014),4);x,y=xx,yy
for y in range(-31,302,59):
 for s in [-1,1]:
  box(tar,s*13,y+29.5,.046,10.6,46,.2)
  for i in range(30):
   for j in range(3):box(C(cement),s*(8.44+1.46*j),y+7.27+i*1.533,.11,1.447,1.518,.111,.009)
   box(C(cement) if 3<i<26 else red,s*7.685,y+7.27+i*1.533,.082,.21,1.52,.176,.012)
  for i in range(15):
   box(paint,-.44+s*3.04,y+10.9+i*2.69,.001,.115,2.67,.005)
   box(yellow,-.44+s*.087,y+10.9+i*2.69,.003,.085,2.67,.005)
  for i in range(7):
   box(paint,s*5.84,y+11+i*6,.001,.08,.57,.006);box(paint,s*6.24,y+11+i*6,.001,.83,.085,.006)
  for i in range(3):
   x=s*4.6;yy=y+14+i*14
   tube(iron,(x,yy,-.01),(x,yy,.004),.352,32)
   for k in range(-4,5):box(black,x,yy+.059*k,.006,.45,.019,.005)
# Traffic wear along tracks and flaked paint
wear=random.Random(94)
dust=palette('804137 9a5043 753e37 a05b4b',noise=3,amt=.42,bump=.019)
for j in range(5100):
 x=wear.choice([-1.94,1.06])+wear.choice([-1,1])*wear.uniform(.7,1.48)
 y=wear.uniform(-4,145);w=wear.uniform(.004,.043);l=wear.uniform(.018,.36)
 mesh(wear.choice(dust),[(x-w,y,.0007),(x,y-l,.0007),(x+w,y+.034,.0007),(x+w*.73,y+l,.0007)],[(0,1,2,3)])
for a in [-1.94,1.06]:
 for j in range(58):
  y=3.1*j+wear.uniform(-.19,.19)
  for dx in [-.99,.99]:box(dust[2],a+dx,y,.0006,.629,.009,.001)
for y in [28,87,146]:
 for s in [-1,1]:
  for x in [s*4.38,s*5.13]:
   for j in range(3):box(paint,x,y-13*s-j*.21*s,.002,.32,.089,.004)
flush('Right of way')
# buildings. local positive X runs along each frontage, positive Y into lot
plaster=palette('e6b184 96baa9 c59578 e6cda5 70949b af7056 e1b875 b7967b a8ac8a 8c5142 d9ac98 829798',noise=1.3,amt=.18,bump=.009)
trim=palette('f8eddb e0d6bf cbc2ab f3e0ba 647372 585452',noise=3,amt=.105)
awn=palette('21483e 923125 232f3a b47534 324459')
roofs=palette('666260 827f77 99958a',noise=1,bump=.018)
decor=random.Random(93)
pane=mat('Architectural glazing','95b0ba',.112,.15)
pane.node_tree.nodes.get('Principled BSDF').inputs['Transmission Weight'].default_value=.87
def window(x,y,z,w,h,fr,deep):
 backing=C(windows)
 if deep:
  box(backing,x,y+.65,z,w,.06,h)
  for side in (-1,1):
   box(shade,x+w*.49*side,y+.295,z,.045,.69,h)
   box(wood,x,y+.29,z+side*h*.49,w,.69,.04)
  box(pane,x,y-.043,z,w-.065,.011,h-.054)
  if decor.random()<.56:
   for side in [-1,1]:
    for fold in range(decor.randint(2,5)):
     box(linen,x+side*(.44*w-fold*.078),y+.09+.032*(fold%2),z,.089,.053,h-.1)
  if decor.random()<.35:
   box(wood,x,y+.39,z-h*.36,w*.84,.31,.43)
   tube(iron,(x,y+.37,z-h*.29),(x,y+.37,z),.022)
   tube(cream,(x,y+.37,z-.17),(x,y+.37,z+.027),.16,10,.101)
 else:
  box(backing,x,y-.066,z,w-.092,.018,h-.09)
 if deep and R(0,1)<.68:
  box(C([linen,wood,trim[2],iron]),x,y+.052,z+h*.34,w-.115,.014,R(.13,.54))
 for s in [-1,1]:
  box(fr,x+s*w*.5,y-.102,z,.083,.22,h+.11)
  box(fr,x,y-.114,z+s*h*.5,w+.19,.243,.094)
 box(fr,x,y-.114,z+.095,w,.055,.052)
 if deep:
  box(fr,x,y-.108,z,.044,.052,h)
  box(fr,x,y-.167,z-h*.5-.084,w+.32,.34,.093)
def building(w,floors,near,idx):
 wall=C(plaster);fr=C(trim[:4]);dark=C(trim);cap=C(roofs);n=round(w/3.1);dx=w/n;H=4+3.18*floors;style=I(0,3);bay=C([True,True,False]);store=C(awn)
 box(wall,0,8.4,H/2,w-.04,15.2,H)
 def surround(x,y,z,full,height,opening,wh):
  for k in [-1,1]:
   box(wall,x+k*(full+opening)/4,y+.404,z,(full-opening)/2,.81,height)
   box(wall,x,y+.403,z+k*(height+wh)/4,opening,.81,(height-wh)/2)
 for k in [-1,1]:box(wall,k*(w/2-.054),.396,H/2,.095,.81,H)
 box(cap,0,8,H+.018,w-.08,15.99,.06)
 for s in [-1,1]:
  box(fr,s*(w/2-.12),8,H+.24,.21,16,.49)
  box(dark,s*(w/2-.17),-.092,H/2,.29,.25,H)
 for z,dep,h,m in [(.37,.3,.42,dark),(3.77,.44,.27,fr),(4.03,.28,.15,dark),(H-.46,.22,.18,fr),(H-.26,.49,.18,dark),(H,.77,.24,fr),(H+.26,.41,.36,wall),(H+.49,.52,.12,fr)]:box(m,0,-dep*.35,z,w,dep,h)
 for j in range(I(2,5)):
  x=R(-w*.33,w*.33);y=R(2,14)
  box(cement[1],x,y,H+.45,1.62,1.27,.87);tube(iron,(x,y,H+.87),(x,y,H+.94),.48,16)
 if near:
  for j in range(int(w/.34)):box(fr,-w*.5+.19+.34*j,-.26,H-.24,.14,.34,.27)
  if style==1:
   for j in range(floors):
    for k in range(5):box(wall,0,-.017,4+3.18*j+.089*k,w,.05,.026)
 for i in range(n):
  x=(i-(n-1)/2)*dx;ext=bay and i%2==0 and i<n-1
  surround(x,0,2,dx,4,dx-.45,3.06)
  window(x,0,1.92,dx-.45,2.86,dark,near)
  if near:
   box(store,x,-.47,3.18,dx-.19,1.08,.37)
   box(fr,x,-.99,3.01,dx-.18,.022,.045)
  for j in range(floors):
   z=5.53+3.18*j
   if ext:
    box(wall,x,.398,z+.06,dx,.81,3.18)
    surround(x,-.97,z+.06,2.24,3.18,1.61,2.16)
    box(wall,x,-.09,z+.06,2.24,.19,3.18)
    for dz in [-1.46,1.16,1.44]:box(fr,x,-.534,z+dz,2.38,1.16,.123)
    window(x,-.97,z,1.61,2.04,fr,near)
    for s in [-1,1]:
     box(C(windows),x+s*1.127,-.54,z,.047,.62,2)
     box(fr,x+s*1.107,-.95,z,.111,.148,2.91)
   else:
    surround(x,0,z+.06,dx,3.18,1.38 if style else 1.84,2.18)
    window(x,0,z,1.38 if style else 1.84,2.06,fr,near)
    if style in (2,3):box(dark,x,-.115,z+1.23,1.88,.29,.19)
 if near:
  label(C(['CAFE   LUNA','MARKET','PACIFIC','LAUNDRY','BOOKS','HOTEL','PHARMACY','BAKERY','HARDWARE']),white,0,-1.023,3.21,.29)
  if idx%3!=1:
   x=(n-1)*dx*.5
   for j in range(floors):
    z=4.36+3.18*j
    box(iron,x,-.724,z,2.62,1.28,.09)
    for k in range(14):box(iron,x-1.27+k*.195,-1.34,z+.48,.028,.034,.98)
    for h in [.32,.97]:box(iron,x,-1.34,z+h,2.66,.064,.054)
    for s in [-1,1]:box(iron,x+s*1.27,-.72,z+.97,.048,1.26,.048)
    if j:
     for y in [-.54,-1.09]:tube(iron,(x-1.18,y,z-3.18),(x+1.18,y,z),.055)
     for k in range(12):box(iron,x-1.17+.195*k,-.81,z-3.18+.265*k,.209,.61,.046)
 # side elevations
 for s in [-1,1]:
  for i in range(5):
   for j in range(floors):
    z=5.53+3.18*j;y=2+i*2.88
    box(C(windows),s*w*.5,y,z,.045,1.31,1.92);box(fr,s*w*.5,y,z-.99,.215,1.52,.12);box(fr,s*w*.5,y,z,.076,1.32,.061)
for s in [-1,1]:
 for y in range(-31,245,59):
  widths=C([[12,17,17],[15,13,18],[11,12,10,13]])
  a=y+6.5
  for i,w in enumerate(widths):
   axis(s*11.92,a+w/2,0,-s*pi/2);building(w,I(2,5),a<145,i);a+=w
  flush('Frontage')
  for i in range(3):
   axis(s*(36+i*16),y+29.5)
   box(C(plaster),0,0,9,15.9,45,18)
   for j in range(5):
    for k in range(6):box(C(windows),-6+2.4*k,-22.52,2+j*3.31,1.42,.08,1.97)
  flush('Cross street')
axis()
# downtown with progressively cooler distant surfaces
for layer in range(4):
 haze=.13+layer*.11
 def dist(h):
  m=mat('Marine haze',h,.4,.18)
  t=m.node_tree;q=t.nodes.get('Principled BSDF');mix=t.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=haze
  em=t.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(.52,.72,.98,1)
  t.links.new(q.outputs[0],mix.inputs[1]);t.links.new(em.outputs[0],mix.inputs[2]);t.links.new(mix.outputs[0],t.nodes.get('Material Output').inputs[0])
  return m
 tw=list(map(dist,'d8d5cb 9eaaa9 8b8079 707d82 b9b5a9'.split()));gl=list(map(dist,'425868 364655 637784 688497'.split()))
 for i in range(-7,8):
  x=i*39+R(-6,6);y=365+layer*93+R(-18,19);w=R(19,36);h=R(29,66)+layer*R(9,35);m=C(tw);g=C(gl)
  if abs(i)<2 and layer<2:h*=.54
  if i==0:x+=26
  if i==-1:x-=12
  if abs(i)>1:h*=.68
  if i==0:h*=.54
  axis(x,y,0,C([0,.22,-.32]))
  box(g,0,0,h/2,w,31,h)
  step=C([2.6,3.5,3.9]);band=R(.45,1.65)
  for j in range(int(h/step)):box(m,0,0,j*step,w+.48,31.5,band)
  for j in range(11):
   box(m,(j/10-.5)*w,-15.68,h/2,C([.29,.59,1]),.5,h)
   box(m,-math.copysign(w/2,x),j*3-15,h/2,.44,.55,h)
  box(m,0,0,h,w+.5,31.6,2);box(m,0,0,h+3,w*.72,22,6)
  if i%3==0:tube(iron,(2,0,h),(2,0,h+15),.28)
 flush('Financial district')
axis(-33,455)
for j in range(48):
 w=30*(1-j/57)
 box(m,0,0,1.35*j,w,w,1.35)
 box(g,0,0,1.35*j+.48,w+.12,w+.12,.65)
tube(m,(0,0,64),(0,0,89),3.6,4,.12)
for x in [-6.7,6.7]:box(m,x,0,46,2.34,5,21)
axis()
# Distant residential hills above the street grid
far=random.Random(882)
box(asphalt,0,690,-.28,950,600,.49)
for x in (-1.94,1.06):
 box(lane,x,486,-.019,2.98,191,.037)
 for d in (-.5335,0,.5335):box(iron,x+d,486,.001,.12,191,.002)
for i in range(19):
 for sign in [-1,1]:
  y=271+i*16;h=far.uniform(8,21)
  box(far.choice(plaster),sign*22,y,h/2,20,15.93,h)
  for k in range(int(h/3)):
   for j in range(5):box(far.choice(windows),sign*11.95,y+j*2.74-5.48,1.77+3*k,.14,1.64,1.62)
hill=dist('516351')
homes=list(map(dist,['c5bbae','baab99','9da3a1','939486','ad9481']))
for i in range(-26,27):
 for j in range(17):
  x=i*5.85;y=584+10*j
  h=3+j*1.65+6*cos(x*.029+j*.16)+2*sin(x*.082+j*.31)+far.uniform(-1,1)
  box(hill,x,y,h/2-3,5.86,10.1,h+6)
  if far.random()<.76:
   H=far.uniform(5,11)
   box(far.choice(homes),x,y,h+H/2,5.72,8,H)
   for k in range(int(H/2.45)):
    for dx in [-1.67,0,1.67]:box(g,x+dx,y-4.07,h+H-1.45-k*2.45,1.03,.2,1.41)
  else:
   for k in range(5):
    tx=x+far.uniform(-2,2);ty=y+far.uniform(-3,3)
    tube(hill,(tx,ty,h),(tx,ty,h+far.uniform(5,11)),far.uniform(1,2.4),7,.36)
for i,x in enumerate([-78,-59,-38,-19,0,18,40,64]):
 y=far.uniform(759,808);h=far.uniform(45,78)
 box(far.choice(homes),x,y,h/2,16,18,h)
 for j in range(13):
  for k in range(6):box(g,x+k*2.5-6.25,y-9.04,h-j*3.28-1.7,1.72,.11,1.89)
flush('Beyond Russian Hill')
# parked automobiles, rounded horizontal sections
cars=palette('f1efe5 939899 434953 222932 72252a 22405b b3aba2 363737 2d5556 d4d5d2',r=.245,m=.51)
tail=mat('Tail lenses','be1311',.19,.34)
def car():
 m=C(cars)
 if 51<O[1]<82:
  m=cars[([0,4,7,2,9,1] if O[0]>0 else [5,8,0,3,7,1])[int((O[1]-51)/5.74)%6]]
 win=C(windows[:3]);suv=R(0,1)<.42;h=1.69 if suv else 1.422
 def shell(m,rows):
  vs=[];fs=[]
  for z,w,a,d in rows:
   for i in range(24):
    u=i*pi/12
    def curve(k):return math.copysign(abs(k)**.41,k)
    vs.append((w*curve(cos(u)),(a+d)/2+(d-a)*.5*curve(sin(u)),z))
  for j in range(len(rows)-1):
   for i in range(24):
    k=j*24+i;l=j*24+(i+1)%24;fs.append((k,l,l+24,k+24))
  mesh(m,vs,fs+[tuple(reversed(range(24))),tuple(range(len(vs)-24,len(vs)))])
 shell(m,[(.19,.801,-2.08,2.08),(.36,.92,-2.21,2.22),(.62,.94,-2.23,2.19),(.74,.926,-2.194,2.135),(.835,.89,-2.126,2.043),(.902,.85,-2.12,1.12)])
 a=-2.08 if suv else -1.69;d=-1.826 if suv else -.99
 shell(win,[(.857,.884,a,1.24),(h-.136,.747,d,.51),(h-.078,.726,d+.08,.424)])
 shell(m,[(h-.112,.75,d-.02,.504),(h-.026,.686,d+.063,.418),(h,.533,d+.2,.28)])
 for s in [-1,1]:
  for y in [-1.39,1.39]:
   def wheel(m,a,d,r):tube(m,(s*a,y,.326),(s*d,y,.326),r,24)
   wheel(rubber,.73,.977,.326);wheel(steel,.976,.984,.215);wheel(iron,.984,.989,.177);wheel(steel,.99,1,.067)
   for j in range(7):tube(steel,(s*.993,y,.326),(s*.993,y+.186*sin(j*.898),.326+.186*cos(j*.898)),.018)
  for y,yy in [(a+.29,d+.19),(-.48,-.48),(1,.38)]:tube(m,(s*.9,y,.87),(s*.752,yy,h-.073),.046)
  box(m,s*.955,.749,.95,.221,.165,.113,.049)
  for y in [-1.04,.14]:box(steel,s*.931,y,.763,.033,.19,.031)
  box(tail,s*.624,-2.147,.695,.477,.125,.164,.042)
  box(white,s*.526,-2.213,.681,.206,.02,.033)
  box(linen,s*.612,2.098,.68,.412,.145,.127,.041)
  box(steel,s*.627,2.172,.635,.343,.024,.025)
  tube(iron,(s*.937,-.487,.27),(s*.941,-.487,.82),.009)
  tube(steel,(s*.888,a+.3,.89),(s*.889,.943,.89),.014)
  tube(m,(s*.736,d+.09,h-.083),(s*.889,a+.39,.86),.061)
  tube(m,(s*.725,.332,h-.083),(s*.862,1.01,.86),.042)
  box(black,s*.929,-.46,.529,.024,.01,.43)
  box(iron,s*.631,-2.192,.354,.19,.08,.042)
 box(iron,0,2.16,.585,.818,.095,.245,.044)
 for j in range(5):box(steel,0,2.21,.491+.039*j,.788,.014,.015)
 for k in [-1,1]:box(black,0,2.227*k,.475,.381,.044,.196)
 for k in [-1,1]:box(linen,0,2.253*k,.475,.337,.014,.148)
 tube(steel,(0,-2.217,.722),(0,-2.234,.722),.046,12)
 box(iron,0,-2.214,.324,1.28,.034,.025)
 box(tail,0,d+.028,h-.091,.39,.096,.035)
 for s in [-1,1]:box(black,s*.927,-.04,.239,.038,2.12,.06)
 box(iron,0,2.203,.5,.85,.047,.245,.02)
 box(iron,0,-2.203,.339,1.59,.06,.061)
 if suv:
  for s in [-1,1]:box(iron,s*.54,-.68,h+.029,.053,1.966,.063)
for s in [-1,1]:
 for y in range(-31,204,59):
  for j in range(7):
   if R(0,1)<.21:continue
   axis(s*R(6.46,6.58),y+11+j*5.72+.89+R(-.23,.23),0,(pi if s<0 else 0)+R(-.025,.025));car()
  flush('Parked cars')
axis()
# street fittings
for y in range(-31,245,59):
 for s in [-1,1]:
  for j in range(3):
   axis(s*8.15,y+8.42+21*j)
   tube(iron,(0,0,.16),(0,0,8.29),.128,12,.068)
   for z,r,h in [(.17,.226,.58),(.75,.164,.25),(6.7,.137,.11),(8.3,.124,.131)]:tube(iron,(0,0,z),(0,0,z+h),r,12)
   tube(iron,(0,0,7.97),(-s*1.12,0,8.63),.053)
   tube(iron,(-s*1.12,0,8.63),(-s*2.18,0,8.66),.053)
   box(iron,-s*2.23,0,8.595,.82,.364,.177,.075);box(white,-s*2.23,0,8.485,.6,.284,.053)
   if j!=1:
    box(awn[0],0,-.16,4.22,1.63,.066,.408);label(C(['Jackson','Pacific','Union','Clay','Green']),white,0,-.202,4.22,.265)
    box(iron,0,-.23,3.07,.439,.263,1.23,.057)
    for k in range(3):tube([tail,yellow,awn[0]][k],(0,-.37,3.45-.38*k),(0,-.41,3.45-.38*k),.14,16)
   if s==1:
    axis(0,y+8.42+21*j)
    for k in range(12):
     def wire(i):return (8.15*(i/6-1),0,6.47+.28*(i/6-1)**2)
     tube(iron,wire(k),wire(k+1),.014,5)
    for x in [-5.02,-4.46,4.19,4.75]:tube(black,(x,0,6.29),(x,0,6.53),.033)
  for j in range(6):
   axis(s*8.1,y+14+6*j);tube(steel,(0,0,.16),(0,0,1.27),.045);box(iron,0,0,1.35,.21,.167,.36,.05)
axis()
for x in [-5.02,-4.46,4.19,4.75]:tube(iron,(x,-24,6.32),(x,280,6.32),.017)
flush('Trolleybus line and street furniture')
# irregular crown prototypes with twig sprays and individually oriented leaves
bark=mat('Plane bark','554535',.88,0,3,.56,.042)
leaves=palette('385127 647733 78903a 435d24 889542 536b2a 33492b',r=.65)
for m in leaves:
 T=m.node_tree;q=T.nodes.get('Principled BSDF');u=T.nodes.new('ShaderNodeBsdfTranslucent');u.inputs[0].default_value=m.diffuse_color;v=T.nodes.new('ShaderNodeMixShader');v.inputs[0].default_value=.29
 for src,target in [(q,v.inputs[1]),(u,v.inputs[2]),(v,T.nodes.get('Material Output').inputs[0])]:T.links.new(src.outputs[0],target)
trees=[]
def randv():return V((R(-1,1),R(-1,1),R(-1,1)))
for variant in range(5):
 start=V((0,0,.15));mid=V((R(-.28,.28),R(-.23,.23),2.39))
 tube(bark,start,mid,.239,10,.153)
 for j in range(10):
  a=j*2.4;v=V((cos(a),sin(a),0));tip=mid+v*R(.54,2.48)+V((0,0,R(.92,4.42)));knee=mid.lerp(tip,.52)+randv()*.36
  tube(bark,mid,knee,.122,8,.087);tube(bark,knee,tip,.087,8,.049)
  for k in range(6):
   end=tip+randv()*1.07+V((0,0,.58));tube(bark,tip,end,.043,6,.012)
   for l in range(6):
    center=end+randv()*.643;tube(bark,end,center,.015,4,.005);m=C(leaves)
    for i in range(41):
     loc=center+randv()*.415;u=randv().normalized()*R(.074,.157);w=u.cross(randv()).normalized()*R(.041,.092)
     mesh(m if i%4 else C(leaves),[loc-u,loc+w,loc+u,loc-w],[(0,1,2,3)])
 trees.append(flush('London plane')[0])
for s in [-1,1]:
 for y in range(-31,210,59):
  for j in range(4):
   x=s*9.24;yy=y+12.6+j*10.73+R(-2.5,2.5);o=obj('Street tree',C(trees).data);o.location=(x,yy,0);o.rotation_euler.z=R(0,6.28);r=R(.73,1.09);o.scale=(r,r,R(.87,1.46))
   box(tar,x,yy,.168,1.48,1.52,.012)
for o in trees:b.data.objects.remove(o,do_unlink=True)
flush('Tree wells')
from bpy_extras.object_utils import world_to_camera_view
for f in [1,229,307]:
 S.frame_set(f);b.context.view_layer.update()
 pts=[o.matrix_world@V(v) for o in root.children for v in o.bound_box]
 proj=[world_to_camera_view(S,cam,v) for v in pts]
 def bounds(points):return [(round(min(q),4),round(max(q),4)) for q in zip(*points)]
 print('FRAME',f,'bounds',bounds(pts),'projected',bounds(proj),'lens',cam.data.lens,flush=True)
S.frame_set(229)
D.filepath='//frames/'
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('scene.blend'))
if '--preview' in sys.argv:
 D.filepath=os.path.abspath('preview.png');b.ops.render.render(write_still=True)
