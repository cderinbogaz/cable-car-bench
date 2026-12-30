exec(open('common.py').read())
def rod(p,q,d,a,par):
 v=V(q)-V(p);o=obj('disc',(V(p)+V(q))/2,(d,d,v.length),a,parent=par);o.rotation_euler=v.to_track_quat('Z','Y').to_euler();return o
def lander(x,assemble=False):
 craft=axis((x,0,0));upper=axis((0,0,0),craft);legs=axis((0,0,0),craft)
 def cyl(z,d,h,a,p=upper):return obj('disc',(0,0,z),(d,d,h),a,.025,parent=p)
 cyl(1.18,1.7,.52,shell);cyl(1.4,1.76,.14,orange);cyl(.87,1.66,.15,black,craft)
 cyl(.685,1.29,.24,gold,craft);cyl(.55,.86,.13,steel,craft);cyl(.447,.97,.08,black,craft)
 cyl(.4,.74,.031,amber,craft)
 for j in range(16):
  u=pi*j/8
  box((.85*sin(u),.85*cos(u),1.11),(.177,.045,.13),steel if j%4 else blue,.012,(0,0,-u),upper)
 for i in [-1,1]:
  for j in [-1,1]:
   p=(i*.54,j*.51,1.02);q=(i*1.02,j*.87,.12)
   rod(p,q,.105,orange,legs);rod((i*.41,j*.36,.64),q,.05,steel,legs)
   obj('disc',(q[0],q[1],.065),(.39,.39,.12),black,.02,parent=legs)
   obj('4',p,(.24,)*3,gold,parent=legs)
 pilot,head=robot((0,-.04,1.48),.77);pilot.parent=upper
 for f,z in [(436,.42),(476,0),(510,-.23),(607,.35),(640,-.19),(677,.04),(725,-.37),(780,.1)]:key(head,'rotation_euler',f,(.03,.075,z))
 for sign in [-1,1]:
  rod((sign*.66,.41,1.4),(sign*.87,.44,2.32),.05,steel,upper)
  obj('4',(sign*.87,.44,2.32),(.12,)*3,amber,parent=upper)
 if assemble:
  for o,k in [(upper,1.75),(legs,-1.21)]:
   for f,d in [(436,k),(455,k*.52),(465,-k*.04),(469,0)]:key(o,'location',f,(0,0,d))
  key(craft,'rotation_euler',436,(0,0,-1.5));key(craft,'rotation_euler',477,(0,0,.39));key(craft,'rotation_euler',527,(0,0,1.15))
 plume=axis((0,0,.39),craft)
 for rad,l,a in [(.31,.79,amber),(.19,1.28,ice),(.08,1.6,blue)]:
  obj('4',(0,0,-.43*l),(rad*2,rad*2,l),a,parent=plume)
 return craft,plume
lab,jet=lander(0,True)
for f,z,k in [(436,2,.001),(475,2,.001),(476,2,1.3),(491,1.18,.4),(502,.2,.135),(509,.05,.01),(525,.8,.55)]:
 key(lab,'location',f,(0,0,z));key(jet,'scale',f,(1,1,k))
box((0,0,-.14),(25,25,.23),black)
for j in range(-10,11):
 for k in [-1,1]:
  box((j if k==1 else 0,j if k==-1 else 0,0),(.009 if k==1 else 24,.009 if k==-1 else 24,.008),blue)
for j in range(24):
 a=j*pi/12
 if cos(a)<-.05:continue
 box((4*sin(a),4*cos(a),3),(.028,.028,8),blue if j%3 else amber,0,(0,0,-a))
light((-3,-2,7),(0,0,2),700,cool,4);light((4,1,4),(0,0,2),880,warm,3);light((1,-4,3),(0,0,2),200,(1,.81,.52),3)
shot(436,(0,-10,5.4),(0,0,3.5));shot(475,(3,-8.2,4),(0,0,3.23))
shot(476,(3,-6,1),(0,0,2.36));shot(510,(4.6,-6,.78),(0,0,1.21));shot(525,(4.7,-6.1,.8),(0,0,2))
# basalt surface and circular impact basins
ox=90
rock=mat((.24,.235,.26),.17);n=rock.node_tree
noise=n.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=390;noise.inputs['Detail'].default_value=6
bump=n.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.61;bump.inputs['Distance'].default_value=.084
n.links.new(noise.outputs[0],bump.inputs['Height']);n.links.new(bump.outputs[0],n.nodes.get('Principled BSDF').inputs['Normal'])
craters=[(r.uniform(-19,19),r.uniform(2,26),r.uniform(.6,4)) for i in range(19)]
def height(x,y):
 h=.23*sin(x*1.23+y*.45)+.35*sin(y*1.63+x*.45)+.086*sin(y*6+x*2)+.063*cos(9*x-y*2)
 for a,b_,rad in craters:
  d=m.hypot(x-a,y-b_)/rad
  if d<1.4:h+=rad*(.23*m.exp(-((d-1)*6)**2)-.29*max(0,1-d*d))
 return (h+.13*r.random()+max(0,y-14)*.28*(1+sin(x*.64+y*.3)))*min(1,max(0,(m.hypot(x,y)-2.1)*.61))
N=261
verts=[(ox+i*.16-20,j*.16-12,height(i*.16-20,j*.16-12)) for j in range(N) for i in range(N)]
mesh=b.data.meshes.new('Basalt');mesh.from_pydata(verts,[],[(i,i+1,i+1+N,i+N) for i in range(N*(N-1)) if i%N<N-1]);mesh.materials.append(rock);s.collection.objects.link(b.data.objects.new('Sea of dust',mesh))
for j in range(510):
 x=r.uniform(-12,12);y=r.uniform(-5,23)
 if m.hypot(x,y)<2:continue
 d=r.choice([.06,.1,.14,.23,.38,.54])
 obj('1',(ox+x,y,height(x,y)),(d,d*1.23,d*.88),rock,0,(x,y,0))
obj('disc',(ox,0,.061),(4.14,4.14,.122),steel,.04)
obj('disc',(ox,0,.136),(3.96,3.96,.041),black)
for j in range(48):
 a=j*pi/24
 box((ox+1.85*sin(a),1.85*cos(a),.17),(.18,.09,.03),amber if j%4 else ice,0,(0,0,-a))
for j in range(520):
 d=r.choice([.012,.019,.03,.04])
 obj('1',(ox+r.uniform(-36,36),r.uniform(34,55),r.uniform(0,42)),(d,)*3,r.choice([ice,dust]))
# distant blue planet
sea=mat((.013,.12,.31));n=sea.node_tree
noise=n.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=5;noise.inputs['Detail'].default_value=9;noise.inputs['Distortion'].default_value=.44
ramp=n.nodes.new('ShaderNodeValToRGB');cr=ramp.color_ramp;cr.elements[0].position=.3;cr.elements[0].color=(.003,.042,.14,1);cr.elements[1].position=.66;cr.elements[1].color=(1,.95,.78,1);cr.elements.new(.515).color=(.015,.19,.48,1)
n.links.new(noise.outputs[0],ramp.inputs[0]);n.links.new(ramp.outputs[0],n.nodes.get('Principled BSDF').inputs[0])
planet=(ox-6,25,12)
obj('5',planet,(13,)*3,sea)
light((ox-18,14,19),planet,14500,(.68,.86,1),5)
light((ox+5,0,9),(ox,0,0),1170,cool,6);light((ox-9,4,6),(ox,0,0),4900,(1,.71,.42),2)
light((ox-3,-6,4),(ox,0,1),450,(.65,.81,1),5)
ship,plume=lander(ox)
for f in range(526,781):
 t=max(0,min(1,(f-588)/79));z=.16+4.4*(1-t)**1.75
 key(ship,'location',f,(ox+.72*(1-t)**2,0,z));key(ship,'rotation_euler',f,(0,-.13*sin(t*pi),-.43*(1-t)))
 k=(1-t)**1.46*2.24*(1+.07*sin(f*2))
 key(plume,'scale',f,(1,1,max(.001,k)))
shot(526,(ox-8,1,6),(ox-6,12,1.1),5);shot(565,(ox-3,2,3),(ox-3,14,2),4)
shot(566,(ox+4,-11,5),(ox,0,5.6),3);shot(588,(ox+2,-10,4.2),(ox,0,5.5),3)
shot(589,(ox+2,-10,4.2),(ox,0,5.5),3);shot(630,(ox-.3,-9,2.52),(ox,0,3.0),3);shot(667,(ox-1.2,-8,.95),(ox,0,1.62),3)
shot(690,(ox-1.4,-8.2,1.1),(ox,0,1.7),3);shot(780,(ox-2,-11,1.9),(ox,0,1.97),3)
save('Landing',[448,488,607])
