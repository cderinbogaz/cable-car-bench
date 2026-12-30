exec(open('port.py').read());exec(open('rescue.py').read());exec(open('airframe.py').read())
quay()
for o in list(s.objects):
 if o.name.startswith('Quay crane'):
  o.location.y+=20 if o.location.y>0 else -21
  if o.location.x>6:o.location.x+=7
box((0,0,-2.8),(226,212,1.6),night)
box((0,0,-1.23),(36,40,2.039),plate)
for side1 in [-1,1]:
 for j in range(16):
  x=side1*(11+j*1.983)
  box((x,26,2.09),(1.8,2,8.16),slate)
  for k in range(5):
   if r.random()<.45:box((x-.37*k+.64,24.97,5.48),(.23,.12,.191),sodium)
  for z in [1.2,1.44,2.8]:rod((x,24.86,z),(x+side1*2.13,24.86,z),.21,steel,n=9)
for j in range(12):
 for i in range(6):
  box((i*3-8,21+j*1.14,.41),(.75,.115,.12),sodium if j%3==0 else iron)
for j in range(33):
 z=r.uniform(8,15);x=r.uniform(-37,34)
 for dx in range(7):
  if r.random()<.48:box((x+dx*.534,34,z),(.269,.07,.179),lamp)
 rod((x,34,-2),(x,34,z),.098,iron,n=6)
s.render.use_motion_blur=True
s.render.motion_blur_shutter=.31
for cut in [546,581,727,766]:
 for dt,sh in [(-1,.31),(0,.001),(1,.001),(2,.31)]:key(s.render,'motion_blur_shutter',cut+dt,sh)
craft,hub,tail,beam=airframe()
# Pose the two rescue technicians, then lift the pair up to the cargo door
lead=axis(name='K07');partner=axis(name='K12')
d=diver(lead,0,True);e=diver(partner,1)
stance(d);stance(e)
arm=d[3][1]
for f in [680,727]:
 move(lead,f,(-.17,-.15,-.032));turn(lead,f,(0,0,pi+.32));move(partner,f,(1.441,1.84,-.031));turn(partner,f,(0,0,pi-.71))
 turn(d[1],f,(-.42,.07,-.24))
 turn(arm[0],f,(-2.29,-.63,-.27));turn(arm[1],f,(-.61,.04,.16));turn(arm[2],f,(2.88,-.11,0))
 turn(e[1],f,(-.36,.09,-.05))
 for elem in (d,e):
  for lim in elem[4]:
   for obj in lim:turn(obj,f,obj.rotation_euler)
  for lim in elem[3]:
   for obj in lim[:3]:
    if obj not in arm:turn(obj,f,obj.rotation_euler)
# Winch clevis, carabiners, twin load tethers
cable=cyl(Z,.024,1,steel,n=14)
ropes=[cyl(Z,.023,1,web,n=12) for _ in range(4)]
hook=axis()
ring(Z,.072,.012,steel,hook,front)
box((0,0,.074),(.09,.08,.116),amber,.02,hook)
for o in [cable,*ropes,hook]:window(o,728,811)
def pole(o,f,p,q):
 v=q-p;move(o,f,(p+q)/2);turn(o,f,v.to_track_quat('Z','Y').to_euler());key(o,'scale',f,(1,1,v.length))
light((4,-6,12),(0,0,7),3900,(.54,.71,1),6)
light((-4,8,14),(0,0,8),5700,(1,.52,.24),6)
light((2,0,24),(0,1,8),13500,(.53,.76,1),11)
point((-1.8,-1.4,2.9),160,scarlet,.5)
from bpy_extras.object_utils import world_to_camera_view
import json
metadata={}
def screen(v):
 q=world_to_camera_view(s,c,v);return [q.x,1-q.y,q.z]
for f in [*range(514,616),*range(683,812)]:
 t=f/30
 if f<=546:
  u=(f-514)/32;origin=V((0,12-19*u,10.14+u*.5));rot=(.021,.14-.1*u,-.21)
  eye=origin+V((4.87+1.29*u,-3.21+6.4*u,1.26+.92*u));aim=origin+V((.73,-1+1.55*u,1.02));lens=51;roll=-.135+u*.208
 elif f<=581:
  u=(f-547)/34;origin=V((-3+4*u,13-23*u,12.25-1.92*u));rot=(.06,.28-.42*u,.26-.67*u)
  eye=origin+V((10.24+7.9*u,-17.38+5.43*u,-1.6-3.27*u));aim=origin+V((0,.76,-.23));lens=31;roll=.095-u*.13
 elif f<=615:
  u=(f-582)/33;origin=V((1-1*u,11-19*u,10-1.17*u));rot=(.015,-.25+.45*u,-.33+.47*u)
  eye=V((1.1,-13,4));aim=origin+V((0,-.41,-.56));lens=41-14*u;roll=.04-u*.09
 elif f<=727:
  u=(f-683)/44;origin=V((2.86-3.5*u,16.91-14.37*u,9.29-2.394*u));rot=(-.041,.24-.34*u,-.04-.24*u)
  eye=V((.145+.38*u,-2.09-2.3*u,1.143-.72*u));aim=eye+(origin-eye).normalized()*2.6+V((-.156,0,-.207-.384*u));lens=31;roll=.05-.084*u
 else:
  u=(f-728)/83;origin=V((-.49-1.36*u,2.013-4.62*u,6.57+4.31*u));rot=(-.015+.04*u,-.019-.09*u,-.281+u*.481)
  a=Matrix.Rotation(rot[2],3,'Z')@Matrix.Rotation(rot[1],3,'Y')@Matrix.Rotation(rot[0],3,'X')
  top=origin+a@V((1.78,-.432,.991))
  bottom=top+V((.33+.24*sin(t*5),.091+.15*cos(t*4),-5.39+2.52*ease(u)))
  move(hook,f,bottom);pole(cable,f,top,bottom)
  for i,(actor,crew) in enumerate([(lead,d),(partner,e)]):
   j=2*i-1
   location=bottom+V((.31*j,.13*j,-1.862+.066*j))
   move(actor,f,location);turn(actor,f,(.16+.051*sin(f*.081),.092*j,-.68*j+.12*cos(t*3)))
   turn(crew[1],f,(-.41+.26*ease(2*u),.06,.28*j+.16*sin(t*4)))
   for k,leg in enumerate(crew[4]):
    v=2*k-1
    turn(leg[0],f,(-.412+.37*v*j+.22*sin(f*.091),-.113*v,0))
    turn(leg[1],f,(.712+.16*cos(t*4),0,0))
    turn(leg[2],f,(.043,0,0))
   for k,(shoulder,fore,hand,_) in enumerate(crew[3]):
    v=2*k-1
    up=v==-j
    turn(shoulder,f,(-2.075 if up else -.09,v*(-.24 if up else -.34),.071*j))
    turn(fore,f,(-1.03 if up else -1.193,-.11*v,0))
    turn(hand,f,(2.93 if up else 1.37,-.23*v,0))
    pole(ropes[2*i+k],f,bottom,location+V((.13*v,-.158,1.226)))
  if f<=766:
   z=(f-728)/38
   eye=bottom+V((1.43-2.13*z,-3.038-.88*z,-1.99-.56*z));aim=bottom+V((-.051,0,-.622));lens=48;roll=-.115+z*.19
  else:
   z=(f-767)/44
   eye=origin+V((7.946+5.51*z,-12.031-5.6*z,1.633+2.97*z));aim=origin+V((.693,.712,-1.65));lens=34.65-1.65*z;roll=.097-z*.218
 move(craft,f,origin);turn(craft,f,rot)
 turn(hub,f,(0,0,.67*f));turn(tail,f,(1.191*f,0,0))
 turn(beam,f,(-.286+.196*sin(f*.121),.38*sin(f*.089),0))
 eye+=V((.019*sin(1.12*f),.012*sin(.62*f),.016*cos(.81*f)))
 shot(f,eye,aim,3.6,lens,None,roll+.004*cos(f*.87))
 s.frame_set(f)
 pos=beam.matrix_world.translation
 target=beam.matrix_world@V((0,0,-24))
 if target.z<0:target=pos.lerp(target,pos.z/(pos.z-target.z))
 metadata[f]={'beam':[screen(pos),screen(target)],'light':[screen(craft.matrix_world@V((j*.61,-3.65,-.28))) for j in [-1,1]],'flare':screen(arm[3].matrix_world.translation)}
open('rescue.json','w').write(json.dumps(metadata))
save('Extraction',514,811,[772,800,547,559,689,710,746])
