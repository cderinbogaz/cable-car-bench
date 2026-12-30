"""Duck Shift, a miniature seaport made of painted timber, brass and soft vinyl."""
exec(open('rig.py').read())
import json
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
s.view_settings.exposure=-.44
s.cycles.max_bounces=4;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=3
s.cycles.sample_clamp_indirect=3.0
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.53,.79,1.12,.72)
s.world.node_tree.nodes.get('Background').inputs[1].default_value=.69
def color(name,h,metal=0,rough=.36,emit=0,bump=0):
 return mat(name,tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4)),metal,rough,emit,bump)
sunny=color('Egg yolk vinyl','ffb804',.02,.295,0,.055)
bodymat=color('Honeycomb','ffbd07',.04,.307,0,.062)
wing=color('Lemon flight feathers','ffcb17',.02,.32,0,.043)
beak=color('Persimmon','ff5608',.036,.26)
lower=color('Mandarin','ec3709',.01,.34)
navy=color('Midnight blue','112846',.12,.32,0,.09)
cap=color('Sailor cotton','fff5d3',.025,.45,0,.15)
pupil=color('Button eye','160f17',.16,.12)
eyeshine=mat('Specular dot',(1,.96,.91),0,.11,1.7)
pink=color('Blush','ff733a')
rubber=color('Tyre wall','15222a',.1,.61)
brass=color('Marine brass','f9b540',.63,.24)
frost=color('Porcelain','fffcda',.15,.34)
rescue=color('Tangerine','fb4217',.18,.31)
jade=color('Blue spruce','01818a',.31,.3)
denim=color('Indigo enamel','175074',.22,.34)
pine=color('Stained oak','944529',.02,.51,0,.1)
foam=color('Sea foam','b8fcf5',.06,.27,.22)
def roundmesh(name,rings,a,par):
 v=[];faces=[];N=64
 for i,(z,x,dx,dy) in enumerate(rings):
  for j in range(N):
   t=tau*j/N
   v.append((x+dx*cos(t),dy*sin(t),z))
   if i:
    u=(i-1)*N+j;w=(i-1)*N+(j+1)%N;faces.append((u,w,w+N,u+N))
 faces.extend([tuple(range(N-1,-1,-1)),tuple(range(len(v)-N,len(v)))])
 d=mesh(name,v,faces,a)
 for f in d.polygons:f.use_smooth=True
 o=add(d,Z,par)
 mod=o.modifiers.new('Moulded transitions','SUBSURF');mod.levels=1;mod.render_levels=2
 return o
def duck():
 root=axis(name='Captain • buoyancy')
 roundmesh('Puffed vinyl body',[(-.36,-.08,.83,.58),(-.2,-.11,1.53,.99),(.13,-.16,1.88,1.38),(.62,-.15,2,1.47),(1.05,-.14,1.90,1.36),(1.33,-.05,1.67,1.11),(1.55,.27,1.04,.85),(1.7,.53,.69,.58),(1.78,.63,.26,.22)],bodymat,root)
 orb((-1.56,0,1.0),(1.63,1.3,.84),sunny,root,(0,.6,0),40)
 head=axis((.621,0,2.19),root,name='Captain • gaze')
 orb(Z,(2.56,2.57,2.45),sunny,head,n=64)
 # A curled smile, top and bottom bill, nostrils and tiny blush ovals
 for i in [-1,1]:
  orb((.739,i*1.015,.115),(.362,.32,.412),pupil,head,n=40)
  orb((.844,i*1.132,.195),.096,eyeshine,head)
  orb((.879,i*1.096,.063),.044,eyeshine,head)
  orb((.557,i*1.13,-.186),(.333,.054,.149),pink,head,(0,.15,-i*.465))
  orb((1.427,i*.229,-.075),(.138,.071,.053),lower,head,(.24*i,0,0))
 orb((1.34,0,-.465),(1.16,1.435,.445),lower,head,(0,.07,0),48)
 orb((1.345,0,-.321),(1.27,1.5,.178),ink,head,n=48)
 roundmesh('Scoop bill',[(-.379,1.39,.53,.602),(-.308,1.434,.609,.79),(-.205,1.432,.644,.834),(-.151,1.31,.48,.632),(-.04,1.19,.42,.462),(.06,1.026,.227,.377)],beak,head)
 for i in [-1,1]:
  arm=axis((.55,i*1.187,.79),root,name='Flipper')
  orb((-.82,0,.15),(2.05,.599,1.08),wing,arm,(0,.16,0),40)
  for j in range(3):
   x=-1.09+.10*j;z=.45-j*.259
   orb((x,i*.155,z),(1.25-j*.087,.32,.375),wing,arm,(0,.205-.067*j,0),32)
  for k,angle in [(1,0),(90,0),(122,.12),(143,-.64),(162,-.11),(175,.09),(320,0),(521,.16),(603,0),(652,.18),(682,-.18),(699,-.55),(710,-.2),(735,.05),(810,-.16)]:
   turn(arm,k,(0,-angle,0))
 hat=axis((-.26,.032,1.087),head,(-.11,-.24,.10),name='Skipper cap')
 cyl(Z,1.53,.334,navy,hat,w=.067,n=64)
 cyl((0,0,.031),1.548,.049,brass,hat,n=64)
 orb((.455,0,-.089),(1.36,1.53,.144),navy,hat,(0,.071,0),48)
 roundmesh('Crown',[(.093,0,.71,.711),(.19,0,.81,.793),(.423,0,.972,.891),(.539,0,.944,.823),(.61,0,.77,.74),(.67,0,.33,.33),(.687,0,.022,.022)],cap,hat)
 ring((0,0,.446),.891,.024,navy,hat).scale.x=1.064
 cyl((.866,0,.317),.54,.104,navy,hat,side,w=.021,n=48)
 ring((.919,0,.317),.244,.018,brass,hat,side)
 ring((.93,0,.438),.044,.017,brass,hat,side)
 rod((.93,0,.398),(.93,0,.174),.034,brass,hat)
 rod((.93,-.083,.34),(.93,.083,.34),.03,brass,hat)
 wire([(.93,.134*sin(a),.311-.134*cos(a)) for a in [j*.138 for j in range(-10,11)]],.019,brass,hat)
 return root,head
hero,head=duck()
# A fleet of detailed little harbor tugs, with wheelhouse glazing and individual bumpers.
def tug(x,y,col,num):
 p=axis((x,y,0),name='Launch '+num)
 roundmesh('Hull '+num,[(-.36,0,1.95,.69),(.21,0,2.65,1.14),(.825,0,2.78,1.195),(.93,0,2.8,1.215)],col,p)
 for z,a,q in [(.145,frost,.037),(.831,rubber,.125),(.955,brass,.026)]:
  wire([(2.73*cos(i*tau/80),1.177*sin(i*tau/80),z) for i in range(80)],q,a,p,True)
 orb((0,0,.9),(5.51,2.385,.25),pine,p,n=48)
 for i in [-1,1]:
  for j in range(5):
   x1=(j-2)*.784;y1=i*1.195*m.sqrt(1-(x1/2.76)**2)
   ring((x1,y1,.645),.299,.101,rubber,p,(pi/2,0,-.217*i*x1))
   rod((x1,y1,.92),(x1+.067,y1*.863,1.05),.045,frost,p)
  for x1 in [-1.856,1.68]:
   rod((x1,i*.69,1),(x1,i*.69,1.415),.056,frost,p)
   cyl((x1,i*.69,1.43),.151,.05,brass,p)
 box((.24,0,1.34),(2.63,1.753,.748),frost,.149,p)
 box((.49,0,2.021),(1.541,1.691,.991),navy,.096,p)
 for i in [-1,1]:
  for j in [-1,0,1]:
   box((.49+.49*j,.845*i,2.123),(.386,.05,.52),glass,.02,p)
   box((.49+.767*i,.535*j,2.123),(.05,.422,.52),glass,.02,p)
   box((.49+.49*j,.872*i,2.308),(.38,.03,.042),blue,.009,p)
  mark((.26,.886*i,1.338),'PORT   '+num,.299,navy,p,(pi/2,0,pi*(i>0)))
 for j in range(3):
  ring((1.282,(j-1)*.536,1.885),.072,.022,chrome,p,side)
 box((.466,0,2.551),(1.873,2,.153),col,.064,p)
 for i in [-1,1]:box((.59,.903*i,2.663),(.29,.138,.114),fire if i==-1 else face,.034,p)
 cyl((-.746,0,2.12),.59,1.455,rubber,p,w=.024)
 cyl((-.746,0,2.559),.609,.221,col,p)
 cyl((-.746,0,2.834),.672,.097,navy,p)
 cyl((.298,0,3.148),.081,1.182,brass,p)
 rod((.298,-.5,3.327),(.298,.5,3.327),.066,frost,p)
 orb((.298,0,3.765),.18,lamp,p)
 box((.45,0,2.947),(.09,1.026,.108),frost,.013,p)
 ring((-.623,-.907,1.325),.27,.086,rescue,p,front)
 for j in range(4):
  a=j*pi/2;orb((-.623+.27*cos(a),-.914,1.325+.27*sin(a)),.18,frost,p)
 return p
t1=tug(-6.68,2.047,jade,'07');t2=tug(6.68,2.047,rescue,'08')
# Harbor water with two scales of wavelets
ocean=color('Kingfisher water','056876',.34,.167)
nt=ocean.node_tree
n=nt.nodes.new;link=nt.links.new
tc=n('ShaderNodeTexCoord');pr=nt.nodes.get('Principled BSDF')
no=n('ShaderNodeTexNoise');no.noise_dimensions='4D';no.inputs['Scale'].default_value=1.75;no.inputs['Detail'].default_value=3;no.inputs['Roughness'].default_value=.48
link(tc.outputs['Object'],no.inputs[0]);no.inputs['W'].default_value=0;no.inputs['W'].keyframe_insert('default_value',frame=1);no.inputs['W'].default_value=4.1;no.inputs['W'].keyframe_insert('default_value',frame=810)
bm=n('ShaderNodeBump');bm.inputs['Strength'].default_value= .46;bm.inputs['Distance'].default_value= .105
link(no.outputs[0],bm.inputs['Height']);link(bm.outputs[0],pr.inputs['Normal'])
box((0,-5,-.16),(320,230,.32),ocean)
# Carved plank quayside and the candy striped industrial district.
decks=[color('Dockboard'+str(i),h,.023,.51,0,.086) for i,h in enumerate(['bb7753','b06443','c5754d','d29363','c38356'])]
box((0,10,.08),(85,12.152,1.33),pine,.044)
for i in range(-78,79):
 x1=.476*i
 box((x1,6.74,.778),(.465,5.43,.23),r.choice(decks),.018)
 if abs(i)<27:
  for y in [4.235,9.102]:cyl((x1,y,.891),.056,.018,iron,w=0,n=10)
for i in range(-10,11):
 x=3.33*i
 cyl((x,4.069,.615),.368,1.565,pine,w=.025)
 for j in range(3):
  cyl((x,4.069,.925+.097*j),.393,.063,brass,w=.008)
 cyl((x,4.069,1.388),.404,.088,navy)
 ring((x+1.26,3.959,.448),.337,.099,rubber,None,front)
 if i%2==0:
  box((x,5,.96),(.68,.57,.11),navy,.035)
  cyl((x,5,1.195),.305,.501,navy,w=.021)
  cyl((x,5,1.43),.507,.123,brass,w=.042)
for j in range(2):
 for i in range(-21,22):
  if j:break
  box((i*1.12,8.72,.905),(.85,.117,.016),frost,.003)
for i in [-1,1]:
 cyl((i*3.41,5.34,2.24),.113,2.72,navy)
 cyl((i*3.41,5.34,3.331),.173,.411,brass)
 orb((i*3.41,5.34,3.76),.446,lamp)
 box((i*3.41,5.34,2.687),(1.172,.11,1.15),navy,.069)
 box((i*3.41,5.24,2.687),(.99,.078,.995),denim,.037)
 mark((i*3.41,5.158,2.684),'P',1.083,frost)
for x in [-12.4,-8.25,10.831]:
 for i in range(3):
  y=5.762+i*.931
  cyl((x,y,1.442),.82,1.107,jade if i else rescue,w=.03)
  for h in [.972,1.231,1.699,1.952]:cyl((x,y,h),.856,.048,frost)
box((0,16,.36),(124,13,1.12),iron)
for k in range(-18,19):
 x=k*4.489
 for j in range(r.randrange(1,4)):
  a=r.choice([jade,denim,navy,rescue,beak,cap])
  z=1.921+j*2.09
  box((x,12.813,z),(4.4,2,2.07),a,.051)
  for q in range(-9,10):box((x+q*.218,11.788,z),(.074,.089,1.904),a,.015)
  for h in [-1,1]:
   box((x+h*2.105,11.765,z),(.144,.138,2.01),brass,.018)
  if abs(k)<7:mark((x,11.698,z),'BAY   %02d'%(k+29),.491,navy if a==cap else frost)
for x in [-23,-10.2,6,21,34,52]:
 for i in [-1,1]:
  rod((x+i*2.79,14,0),(x+i*.76,14,12),.597,rescue)
  for j in range(5):
   rod((x+i*(2.78-.423*j),14,2.4*j),(x-i*(2.36-.423*j),14,2.4*(j+1)),.116,rescue)
 box((x,14,12),(4,2.86,1.51),orange,.116)
 box((x-1,12.665,12.573),(1.53,1.476,1.94),navy,.065)
 box((x-1,11.923,12.941),(1.357,.046,.728),glass,.02)
 for j in [0,1]:
  rod((x-10,14,14+j),(x+3,14,14+j),.234,orange)
  rod((x,14,17.872),(x-9+j*12,14,15),.069,iron)
 for k in range(13):rod((x-10+k,14,14+k%2),(x-9+k,14,15-k%2),.131,orange)
 rod((x,14,12),(x,14,18),.26,navy)
 rod((x-8,14,14),(x-8,14,9),.052,iron)
 box((x-8,14,9),(.502,.462,.609),brass,.051)
for j in range(48):
 x=-90+3.7*j;y=r.uniform(28,47);z=r.uniform(6,24)
 box((x,y,z*.5),(r.uniform(3,7),5,z),r.choice([denim,iron,navy]),.105)
 for k in range(2,int(z)):
  box((x,y-2.53,k),(2.66,.1,.363),cap,.02)
for i in range(21):
 x=i*1.298-13
 z=6.3+1.29*(x/13)**2
 add(mesh('Regatta',[(x,7.63,z),(x+.924,7.63,z+.013*x),(x+.46,7.63,z-.995)],[(0,1,2)],[rescue,cap,jade,sunny][i%4]),Z)
wire([(1.30*i,7.63,6.30+1.29*(i/10)**2) for i in range(-12,13)],.03,navy)
# Lighting
keylight=light((-26,8,22),Z,4.03,(1,.691,.421),1,kind='SUN');keylight.data.angle=.134
light((1,-8,14),(0,0,1),2530,(1,.945,.836),10)
light((-4,5,9),Z,3047,(1,.76,.41),6)
light((6,-3,6),Z,917,(.67,.89,1),5)
for lt in b.data.lights:
 if lt.type=='AREA':
  lt.shape='DISK';lt.specular_factor=.38
# Individual arcs and islands of white froth trail the moving duck.
wake=axis(name='Displaced wake')
for sign in [-1,1]:
 for j in range(40):
  start=r.uniform(-.56,2.18);delta=r.uniform(.018,.33)
  amp=r.uniform(.88,1.31)
  def foamline(t):
   return (1.87-1.813*t,sign*(amp*(1.371*m.sqrt(max(.024,t+.457))+.083*sin(8*t+j))),.019+r.random()*.022)
  wire([foamline(start+delta*i/7) for i in range(8)],r.uniform(.006,.027),foam,wake)
 for j in range(82):
  v=r.uniform(.024,.175)
  orb((-r.uniform(1.221,4.56),sign*r.uniform(.14,1.99),.035),(v*1.7,v,v*.48),foam,wake,n=10)
def arc(t):
 return m.sin(pi*max(0,min(1,t)))
def pos(f):
 if f<210:
  t=(f-1)/139
  return (-13.7+16.34*min(1,t)-1.84*ease((f-140)/42),-3.8+5.69*ease((t-.17)/.8),.38*arc((t-.112)/.835))
 if f<500:
  t=ease((f-322)/94)
  return (-7.1+7.1*t,-3.2+5.15*ease(t),.802*arc(t))
 if f<572:
  t=(f-521)/51
  return (-12.23+5.8*t,-4.8+1.23*t,.13+.34*t)
 t=1-(1-min(1,max(0,(f-572)/97)))**1.56
 return (-7.12+7.12*t,-3.24+5.192*ease(t),.87*arc(t))
def pose(f):
 x,y,angle=pos(f)
 moment=arc((f-135)/28)
 move(hero,f,(x,y,.049+.078*sin(f*.114)+.479*moment))
 turn(hero,f,(.072*sin(f*.155),.034*sin(f*.091)-.455*moment,angle))
 turn(head,f,(.096*sin(f*.085)+moment*.23,.072*sin(f*.15),-.28-.315*sin(f*.055)-.29*ease((f-658)/37)))
 move(wake,f,(x,y,0));turn(wake,f,(0,0,angle))
 size(wake,f,1-.78*ease((f-631)/50))
 move(t1,f,(-6.68,2.048,.071*cos(.099*f)))
 turn(t1,f,(.021*cos(.079*f),.018*sin(.087*f),.021*sin(f*.04)))
 t=min(1,max(0,(f-133)/39)) if f<205 else 0
 move(t2,f,(6.68+3.293*t,2.04-.306*t,.064*sin(.105*f)+3.835*4*t*(1-t)))
 turn(t2,f,(.028*sin(.127*f)+.462*t,.028*cos(.097*f)+3.68*t,.31*t))
# A school of individually moving players shares one instanced model.
crew=b.data.collections.new('Player two')
def repeat(o,par=None):
 clone=o.copy();clone.animation_data_clear();clone.parent=par
 if o==hero:clone.location=Z;clone.rotation_euler=Z
 for mod in clone.modifiers:
  if mod.type=='SUBSURF':mod.render_levels=1
 crew.objects.link(clone)
 for child in o.children:repeat(child,clone)
repeat(hero)
players=[]
for i in range(10):
 for j in range(11):
  x=(j-5)*2.98+r.uniform(-.49,.39)
  y=-1.32-i*2.61+r.uniform(-.33,.31)
  o=axis(name='Multiplayer')
  o.instance_type='COLLECTION';o.instance_collection=crew
  v=r.uniform(.385,.611)
  k=706+i*1.5+r.uniform(-.99,2.9)
  for f in [706,707,715,725,737,750,764,778,794,810]:
   t=ease((f-k)/76)
   move(o,f,(x+1.62*sin(j*4+i+f*.043)*(1-t),y-14*(1-t),.04+.118*sin(f*.18+j+i*2.5)))
   turn(o,f,(.082*sin(f*.14+i),.145*cos(f*.126+j),1.57+.395*sin(i*4+j+f*.074)-2.644*ease((f-763)/43)))
   size(o,f,0 if f<=706 else v)
# Drops fly off the collision, then fall back to sea level.
for j in range(92):
 o=orb(Z,(.121,.104,.279),foam,n=10)
 f0=r.randint(131,145);x0=3.91+r.uniform(-.262,.426)
 v=r.uniform(5,10);dx=r.uniform(-2.68,4.1);dy=r.uniform(-3.2,.57)
 for f in [f0-1,*range(f0,f0+35,3),f0+35]:
  t=(f-f0)/23
  z=.255+v*t-8.25*t*t
  move(o,f,(x0+dx*t,1.95+dy*t,z));size(o,f,0 if t<0 or z<.01 or f>f0+33 else 1.08)
  turn(o,f,(t,dx*t,.34))
meta={}
def direct(f):
 pose(f)
 x,y,ang=pos(f)
 if f<=60:
  t=ease((f-1)/64)
  shot(f,(x+6.447+1.11*t,y-2.961-5.73*t,2.75+1.767*t),(x+.65-.16*t,y,2.08-.84*t),.57,40-1*t,5.568+5.34*t,-.044+.079*t)
 elif f<=113:
  t=(f-61)/52
  shot(f,(x+6.81+3.23*t,-15.714,14.7-3*t),(x+1.89,y+1,.394),.88,33.3,roll=.068*(1-t))
 elif f<=175:
  t=(f-114)/61
  shot(f,(3.84+2.11*t,-11.693-6.98*t,4.21+4.45*t),(2.36+5.62*t,1.42,1.7+1.74*t),.63,36-11*t,roll=.075*sin(5*t)+.063*arc((f-132)/11))
 elif f<=420:
  shot(f,(0,-2.18,34.9),(0,-1.61,0),1.4,37.55)
 elif f<572:
  t=(f-521)/50
  shot(f,(x+6.6-3.72*t,y-6.115-2.641*t,1.173+2.551*t),(x+.37,y,1.71),.571,32.6,7.731,.13-.203*t)
 elif f<=706:
  t=ease((f-572)/134)
  shot(f,(-.17+1.2*t,-8.1+4.04*t,29.69-9.41*t),(-.127,-.89+2.672*t,0),1.49,37.83,roll=-.048+.048*t)
 else:
  t=ease((f-707)/93)
  shot(f,(2.8-2.68*t,-8.445-23*t,6.61+17.885*t),(0,1.052-10.468*t,1),1.13,35.4-5.61*t,roll=.066*(1-t))
 s.frame_set(f);b.context.view_layer.update()
 def proj(p):
  pt=world_to_camera_view(s,c,V(p))
  return [round(1080*pt.x,2),round(1920*(1-pt.y),2)]
 meta[f]=dict(dock=[proj((xx,yy,.085)) for xx,yy in [(-3.2,.131),(3.2,.131),(3.2,3.77),(-3.2,3.77)]],center=proj((x,y,1.92)),head=proj((x+.68,y,3.71)),slot=proj((0,1.952,0)))
ranges=[(1,175),(321,419),(521,810)]
for lo,hi in ranges:
 for i in range(lo,hi+1):direct(i)
Path('tracking.json').write_text(json.dumps(meta))
save('DuckShift',1,810,[])
