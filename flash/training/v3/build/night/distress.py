exec(open('port.py').read());exec(open('rescue.py').read())
quay()
g=axis((0,0,-.031),name='K07 Point')
op=diver(g,0,True)
stance(op)
body,head,nvg,arms,legs=op
p=axis((-1.63,2.2,-.03),name='K12 Medic')
wing=diver(p,1)
stance(wing)
for node in [g,p,*[o for d in (op,wing) for limb in d[4] for o in limb], *[o for limb in wing[3] for o in limb if o],wing[0]]:
 move(node,138,node.location);turn(node,138,node.rotation_euler)
for f in range(1,139,2):
 t=f/30
 move(body,f,(0,.006*sin(t*4),1.032+.007*cos(t*5)))
 turn(body,f,(.11+.024*sin(t*5),-.034*cos(t*3),-.11+.42*ease((f-48)/65)))
 turn(head,f,(-.077-.28*ease((f-10)/27)+.062*sin(t*5),.077*cos(t*4),-.6+.89*ease((f-1)/43)-.57*ease((f-60)/33)+.45*ease((f-100)/32)))
 turn(nvg,f,(-.11-.25*ease((f-13)/21),0,0))
 sh,el,ha,_=arms[0];lift=ease((f-2)/21)-ease((f-48)/20)
 turn(sh,f,(-.21-.68*lift,.15+.43*lift,.031))
 turn(el,f,(-.94-1.43*lift,-.14+.07*lift,0))
 turn(ha,f,(1.08+2.2*lift,0,.11))
 sh,el,ha,_=arms[1];lift=ease((f-52)/35)
 ang=-.12-2.04*lift+.057*sin(t*4)
 turn(sh,f,(ang,-.39-.15*lift,.14))
 turn(el,f,(-1.33+.69*lift,-.12,0))
 turn(ha,f,(-ang+1.31-.71*lift,-.21-.04*cos(t*6),0))
 turn(p,f,(0,0,-.42+.92*ease(f/91)));turn(wing[1],f,(-.19+.14*cos(t*4),0,.68*sin(t*1.56)))
for f in range(1,139,3):
 key(arms[1][3].data,'energy',f,21+r.random()*14)
light((.66,.41,2.7),(0,0,1.53),95,cold,.59)
light((-1,-1.,2.4),(0,0,1.63),43,cold,.51)
light((-1,.13,1.56),(0,0,1.34),35,scarlet,.34)
point((-.23,-.38,1.36),1.45,(.25,.63,.52),.09)
# unit runs across the same quay in the simulated extraction test
run(op,g,429,86,(0,4,-.021),3.5)
run(wing,p,429,86,(-1.08,5.48,-.021),3.53)
for f in [429,513]:key(arms[1][3].data,'energy',f,12)
for f in range(1,139):
 if f<=54:
  u=(f-1)/53;pos=V((-.64+.86*u,-1.215-.26*u,1.57-.22*u));aim=V((.01,-.129,1.655-.063*u));lens=63-f*.088;roll=-.074+.123*u;focus=(pos-aim).length-.099;stop=6.5
 elif f<=98:
  u=(f-55)/43;pos=V((-1.13+1.9*u,-3.94+.21*u,.42-.11*u));aim=V((.01,-.09,1.187+.081*u));lens=44;roll=-.067+.09*u;focus=None;stop=3
 else:
  u=(f-99)/39;pos=V((1.15+1.01*u,1.61+1.24*u,1.16-.31*u));aim=V((.156,-.31,1.887+.75*u));lens=42;roll=.07-.04*u;focus=None;stop=3.7
 pos.z-=.053;aim.z-=.053
 pos+=V((.006*cos(f*.58),.002*sin(f*.37),.004*sin(f*.6)))
 shot(f,pos,aim,stop,lens,focus,roll)
for f in range(429,514):
 i=f-429;Y=4-3.5*i/30;a=tau*i/21
 if i<40:
  pos=V((.72+.35*i/40,Y-1.48-i*.011,.27+.05*sin(2*a)));aim=V((.04,Y,.431+.44*i/40));lens=40
 else:
  pos=V((-1.01+.046*(i-40),Y-3.15+.017*(i-40),1.41+.14*cos(a)));aim=V((0,Y-.18,1.164+.116*(i-40)/44));lens=47
 shot(f,pos,aim,2.8,lens,None,-.038+.067*sin(a))
for a in b.data.actions:
 for fc in a.layers[0].strips[0].channelbag(a.slots[0]).fcurves:
  for pt in fc.keyframe_points:pt.interpolation='LINEAR'
def extract():
 from bpy_extras.object_utils import world_to_camera_view
 import json
 locations={}
 for f in [*range(1,139),*range(429,514)]:
  s.frame_set(f)
  v=world_to_camera_view(s,c,arms[1][3].matrix_world.translation)
  locations[f]=[float(v.x),float(1-v.y),float(v.z)]
 open('flare.json','w').write(json.dumps(locations))
extract()
save('Distress',1,513,[9,40,78,112,138,441,502])
