exec(open('rig.py').read())
from math import atan2
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.032,.058,.087,1)
s.cycles.sample_clamp_indirect=2.4
s.cycles.diffuse_bounces=2
s.cycles.glossy_bounces=2
s.cycles.transparent_max_bounces=4
s.render.dither_intensity=1.4
s.view_settings.exposure=-.4
def paint(name,a,b_,sc=4,rough=.5,metal=.22,grit=.27):
 M=mat(name,a,metal,rough,0,grit)
 nt=M.node_tree;n=nt.nodes.new;l=nt.links.new;p=nt.nodes.get('Principled BSDF')
 tex=n('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=sc;tex.inputs['Detail'].default_value=7;tex.inputs['Roughness'].default_value=.68
 coord=n('ShaderNodeTexCoord');l(coord.outputs['Object'],tex.inputs[0])
 ramp=n('ShaderNodeValToRGB');col=ramp.color_ramp;col.elements[0].position=.385;col.elements[0].color=(*a,1);col.elements[1].position=.59;col.elements[1].color=(*b_,1)
 l(tex.outputs[0],ramp.inputs[0]);l(ramp.outputs[0],p.inputs['Base Color'])
 return M
def weave(mat1):
 n=mat1.node_tree;nodes=n.nodes;link=n.links.new
 no=nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=610;no.inputs['Detail'].default_value=1.8
 coords=nodes.new('ShaderNodeTexCoord');link(coords.outputs['Object'],no.inputs['Vector'])
 p=nodes.get('Principled BSDF');p.inputs['Sheen Weight'].default_value=.104
 bm=nodes.new('ShaderNodeBump');bm.inputs['Strength'].default_value=.37;bm.inputs['Distance'].default_value=.001
 link(no.outputs[0],bm.inputs['Height']);link(p.inputs['Normal'].links[0].from_socket,bm.inputs['Normal']);link(bm.outputs[0],p.inputs['Normal'])
night=paint('Saturated tar',(.008,.012,.016),(.055,.059,.06),2,.26,.54,.37)
slate=paint('Salt corrosion',(.014,.024,.035),(.094,.126,.135),2,.4,.63)
oxide=paint('Corroded red primer',(.032,.01,.008),(.21,.052,.031),2.5,.53,.49)
amber=paint('Hazard ochre',(.23,.08,.004),(.75,.44,.07),8,.41,.32)
satin=paint('Gunmetal',(.009,.011,.012),(.06,.065,.063),13,.28,.68)
carbon=paint('Cordura',(.006,.007,.008),(.034,.04,.042),25,.51,.08,.46)
web=paint('Nylon',(.011,.012,.014),(.053,.053,.041),44,.43,.28,.55)
khaki=paint('Multicam',(.018,.021,.016),(.152,.142,.093),16,.46,.1,.51)
olive=paint('Armour',(.025,.03,.027),(.094,.098,.064),24,.37,.3)
plate=paint('Stone',(.04,.055,.061),(.23,.25,.28),3,.64,.05)
reflect=mat('Retroreflective',(.44,.475,.42),.4,.29,.08)
dark=mat('Neoprene',(.006,.006,.006),.08,.54,bump=.37)
rub=mat('Elastomer',(.009,.01,.012),.08,.4,bump=.18)
blueglass=mat('Polarized',(.009,.029,.036),.55,.12)
goggle=mat('Sapphire anti-reflection',(.008,.069,.089),.6,.07,.46)
signal=mat('Emergency', (1,.012,.001),0,.2,19)
xenon=mat('Xenon',(.72,.93,1),.1,.19,12)
sodium=mat('Sodium',(1,.36,.073),0,.26,11)
gas=mat('Gas',(.19,1,.67),.2,.16,8)
scarlet=(1,.027,.002);cold=(.43,.74,1);white=(.86,.95,1)
for item in (carbon,khaki,web,olive):weave(item)
def loft(rows,a,par=None,n=32,w=.0,name='Shell',power=1):
 # z, centre x,y and half-width/depth, optional wrinkle amount
 v=[];f=[]
 for j,(z,x,y,rx,ry,*vv) in enumerate(rows):
  for i in range(n):
   u=i*tau/n;X=cos(u);Y=sin(u);X=m.copysign(abs(X)**power,X);Y=m.copysign(abs(Y)**power,Y)
   dist=vv[0] if vv else w
   a1=dist*(sin(3*u+j*.4)+.48*cos(11*u+j*1.13)+.39*sin(18*u-j))
   v.append((x+rx*X*(1+a1),y+ry*Y*(1+a1),z+dist*.041*sin(4*u+j*.78)))
   if j:
    k=j*n+i;k1=j*n+(i+1)%n;f.append((k-n,k1-n,k1,k))
 f.extend([tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
 d=mesh(name,v,f,a)
 for q in d.polygons:q.use_smooth=True
 return add(d,Z,par)
def strip(p,q,width,depth,a,par=None):
 v=V(q)-V(p)
 return box((V(p)+V(q))/2,(width,depth,v.length),a,.003,par,v.to_track_quat('Z','Y').to_euler())
def rivet(p,d,par=None,a=steel,rot=front):
 return cyl(p,d,.005,a,par,rot,.0007,8)
def link(p,q,radius,a,parent=None):
 x=rod(p,q,radius,a,parent);return x
def suit(p,q,radius,a,parent=None,heavy=False):
 # A sleeve along its bone. Gathered cloth at the joint.
 diff=V(q)-V(p);L=diff.length;g=axis(p,parent,diff.to_track_quat('Z','Y').to_euler())
 seq=[(-.10,.36),(-.07,.66),(.01,.87),(.11,.99),(.23,1.04),(.31,.975),(.37,1),(.43,.96),(.55,.94),(.62,.92),(.68,.99),(.71,.91),(.77,1),(.8,.93),(.86,.96),(.91,.91),(.95,.92),(.99,.76),(1.06,.5),(1.08,.23)]
 rows=[(u*L,0,0,radius*k,radius*k*1.04,.04 if heavy else .062) for u,k in seq]
 meshpart=loft(rows,a,g,30,name='Gathered ripstop')
 mod=meshpart.modifiers.new('Cloth','SUBSURF');mod.levels=1;mod.render_levels=1
 return g,L
def planet():
 # Overcast maritime night with a broken ceiling of low clouds.
 n=s.world.node_tree;addnode=n.nodes.new;link=n.links.new
 vec=addnode('ShaderNodeTexCoord');noise=addnode('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=2.9;noise.inputs['Detail'].default_value=8;noise.inputs['Roughness'].default_value=.67
 link(vec.outputs['Normal'],noise.inputs['Vector'])
 ramp=addnode('ShaderNodeValToRGB');col=ramp.color_ramp;col.elements[0].position=.331;col.elements[1].position=.676;col.elements[0].color=(.012,.025,.037,1);col.elements[1].color=(.262,.365,.44,1)
 link(noise.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],n.nodes.get('Background').inputs[0])
planet()
def container(p,a,theta=0,num='28',par=None):
 root=axis(p,par,(0,0,theta),'Intermodal 20 ft')
 box((0,0,1.29),(6.05,2.39,2.55),a,.036,root)
 for side1 in [-1,1]:
  for i in range(20):
   box((i*.286-2.72,side1*1.194,1.3),(.129,.081,2.26),a,.021,root)
  for j in [0.09,2.505]:
   box((0,side1*1.21,j),(6.06,.129,.137),a,.014,root)
  for dx in [-1,1]:
   box((3*dx,1.176*side1,1.29),(.154,.15,2.58),a,.014,root)
  if num:mark((1.57*side1,1.24*side1,1.53),num,.81,reflect,root,(pi/2,0,pi if side1>0 else 0))
  for x in [-.88,-.24,.24,.88]:
   cyl((3.073*side1,x,1.29),.041,2.38,satin,root,n=8)
   for z in [.36,1.06,2.31]:box((3.08*side1,x,z),(.078,.1,.062),steel,.006,root)
 return root
def crane(x,y,rot=0,h=1,par=None):
 root=axis((x,y,-2),par,(0,0,rot),'Quay crane');root.scale=(h,h,h)
 for i in [-1,1]:
  for j in [-1,1]:
   rod((i*3,j*3,0),(i*1.8,j*1.6,11),.43,slate,root,8)
   rod((i*3,j*3,1),(-i*1.8,j*1.6,10),.164,slate,root,8)
 box((0,0,10.5),(5,6,1.2),slate,.08,root)
 box((0,-2,11.5),(2.5,2,1.7),oxide,.08,root)
 box((.0,-3.04,11.65),(2.17,.08,.77),lamp,.01,root)
 for j in [-1,1]:
  for z in [12,13.24]:rod((-5,j*.9,z),(18,j*.9,z),.215,slate,root,8)
  for k in range(18):
   x=-5+k*1.26;rod((x,j*.9,12+1.24*(k%2)),(x+1.26,j*.9,13.24-1.24*(k%2)),.13,slate,root,7)
  rod((-3,j,12),(.2,j,18),.26,slate,root)
  rod((3,j,12),(.2,j,18),.26,slate,root)
  for x in [-5,11,17]:rod((x,j*.91,13),(.2,j,18),.052,iron,root,6)
  rod((12,j*.62,12),(12,j*.62,5),.053,iron,root)
 box((12,0,5),(.45,2.3,.41),amber,.03,root)
 for x,z in [(0,18.13),(18,13.33),(-5,13.4)]:orb((x,0,z),.23,signal,root)
 return root
def tower(x,y,h,par=None):
 M=axis((x,y,0),par)
 cyl((0,0,h*.5),.145,h,slate,M,k=.47)
 for z in [h*.9,h*.3]:cyl((0,0,z),.16,.15,steel,M)
 box((0,0,h),(1.64,.28,.77),slate,.04,M)
 for j in range(4):
  for k in [-1,1]:box((.406*j-.61,-.154,h+.17*k),(.35,.05,.295),xenon,.01,M,(R(-18),0,0))
 orb((0,0,h+.48),.14,signal,M)
 return M
def rainfield(count,par=None):
 # Near-lens rain is layered in the edit, in-world drops catch the light.
 v=[];f=[]
 for _ in range(count):
  x,y,z=r.uniform(-10,10),r.uniform(-10,10),r.uniform(-1,10)
  l=r.uniform(.026,.125);w=.001;ii=len(v)
  v.extend([(x,y,z),(x+w,y,z),(x+.15*l,y,z-l),(x+.15*l-w,y,z-l)])
  f.append(tuple(range(ii,ii+4)))
 o=add(mesh('Rain',v,f,steel),Z,par)
 for i in range(0,900,15):
  move(o,i,(r.uniform(-1,1),0,1.3));move(o,i+14,(r.uniform(-1,1),0,-1.3))
def quay():
 # Painted wet weathering, joints and puddles.
 dock=paint('Rainwater',(.01,.014,.017),(.058,.069,.081),1,.22,.53,.34)
 n=dock.node_tree; nodes=n.nodes; l=n.links.new
 bump=next(z for z in nodes if z.type=='BUMP');bump.inputs['Distance'].default_value=.0011
 noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1.12;noise.inputs['Detail'].default_value=6
 tex=nodes.new('ShaderNodeTexCoord');l(tex.outputs['Object'],noise.inputs[0])
 ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.444;ramp.color_ramp.elements[0].color=(.06,.06,.06,1);ramp.color_ramp.elements[1].position=.525;ramp.color_ramp.elements[1].color=(.37,.37,.37,1)
 l(noise.outputs[0],ramp.inputs[0]);l(ramp.outputs[0],nodes.get('Principled BSDF').inputs['Roughness'])
 box((0,0,-.21),(36,40,.41),dock,.023)
 for x in [-8,-4,0,4,8]:
  box((x+.32,0,-.002),(.009,38,.005),ink)
 for y in range(-16,17,4):box((0,y+.6,-.002),(35,.015,.004),ink)
 for x in [-2.72,2.72]:
  box((x,0,-.002),(.081,38,.006),amber,.002)
  for j in range(15):
   box((x*1.1,j*2.4-15,.002),(.211,.83,.008),reflect,.001)
 for j in range(135):
  x,y=r.uniform(-6,6),r.uniform(-8,6)
  ring((x,y,.002),r.uniform(.019,.113),.00088,slate,n=16)
 for u in range(34):
  t=u*tau/34
  box((3.82*sin(t),3.82*cos(t),.003),(.64,.108,.009),reflect,.002,rot=(0,0,-t))
 for x,y,h in [(-5,7,6),(7,6,4),(-12,14,10),(16,10,10),(2,17,6)]:tower(x,y,h)
 for j,(x,y,theta,h) in enumerate([(-15,18,.45,1),(13,18,2.4,1.2),(5,25,.18,.88),(-34,17,.2,1.65),(-15,-19,1,1.4),(12,-22,2,1.35)]):crane(x,y,theta,h)
 for j in range(45):
  x=r.uniform(-65,65);h=r.uniform(4,20);y=r.uniform(38,55)
  box((x,y,h*.5-2),(r.uniform(3,10),4,h),slate)
  for u in range(7):
   if r.random()<.66:box((x+u*.38-1,y-2.1,h-3.65),(.2,.1,.33),r.choice([lamp,ice,sodium]))
  if j%3==0:cyl((x,y,h),.35,9,slate);orb((x,y,h+4.6),.21,signal)
 for i in [-1,1]:
  for j in range(5):
   x=i*(5.81+r.uniform(-.39,.6));y=(j-2)*6.37
   for k in range(1+int(r.random()<.5)):
    container((x,y,k*2.64),r.choice([slate,night,oxide]),pi/2,str(r.randint(10,89)))
  for j in range(9):
   x=4.15*i;y=j*3.45-13
   cyl((x,y,.23),.19,.46,amber);cyl((x,y,.36),.195,.07,dark);cyl((x,y,.5),.146,.09,sodium)
   point((x,y,.63),12,warm,.09)
 light((0,3,13),(0,0,0),2050,(.38,.62,.86),9)
 light((-1,8,5),(0,0,0),1280,(.39,.73,1),3)
 light((5,4,3),(-1,0,1),560,(1,.31,.084),2.5)
 light((-5,-4,4),(0,0,1),580,(.29,.61,1),4)
