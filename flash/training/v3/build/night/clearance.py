"""Port sandbox. A trace runs along the clear shipping lane to the extraction pad."""
exec(open('port.py').read())
base=mat('Blueprint',(.009,.012,.041),.5,.42)
hull=mat('Simulated steel',(.057,.089,.183),.53,.35)
trace=mat('Lidar',(.123,.302,.87),.22,.35,.8)
grid=mat('Bathymetry',(.055,.098,.305),.25,.47,.82)
violet=mat('Route',(.38,.117,1),.05,.32,13)
periwinkle=mat('Beacon',(.32,.26,1),.05,.36,4)
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.014,.016,.053,1)
box((0,0,-1.1),(180,180,2),base)
for n in range(-60,61,2):
 for a in range(2):
  box((n*a,n*(1-a),-.09),(.024 if a else 142,142 if a else .024,.018),grid)
for x,y,w,l in [(0,12,80,16),(0,-7,29,22),(-22,-7,10,22),(24,-7,12,22),(0,42,88,44),(0,-37,79,28)]:
 box((x,y,.0),(w,l,.44),base,.06)
 wire([(x+i*w/2,y+j*l/2,.23) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],.042,trace,None,True)
 for i in range(1,int(l),2):box((x,y-l/2+i,.228),(w,.02,.01),grid)
 for i in range(1,int(w),2):box((x-w/2+i,y,.228),(.02,l,.01),grid)
for y in range(19,55,6):
 for x in range(-28,29,7):
  h=r.uniform(2,9)
  box((x,y,h/2),(6,5,h),hull,.09)
  for j in range(3):
   box((x-.9,y+j*1.3-1.4,h+.22),(2.9,1,.42),steel,.06)
   box((x,y+2*j-2,h+.016),(5.87,.05,.04),grid)
for x,y,a in [(-11,10,1.9),(11,11,.9),(-19,-6,-.5),(20,0,3.4),(9,-14,.3)]:
 crane(x,y,a,.77)
for x in [-21,-10,9,22]:
 for i,y in enumerate([-15,-11.6,-7.5,-4.4,-1.2,2.1,5.5]):
  if x==9 and y<-9:continue
  if x==-21 and -10<y<0:continue
  h=r.choice([1,1,2])
  for k in range(h):
   container((x,y,.22+k*2.6),hull,0,str(i+11))
  wire([(x+i1*3,y+j*1.21,.22+h*2.6) for i1,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],.04,trace,None,True)
  for k in range(10):box((x+k*.6-2.7,y,.22+h*2.6),(.16,2.28,.052),iron)
for x in [-6.2,5.1]:
 for y in range(-17,5,2):
  box((x,y,.24),(.105,1.28,.03),trace)
for x,y in [(-4,-12),(2,-6.5),(2,6)]:
 ring((x,y,.37),.48,.084,ice)
 point((x,y,1.15),208,(.4,.13,1),1)
for radius in [3.25,3.62,4.2]:ring((2,6,.32),radius,.082 if radius==3.25 else .034,led if radius!=3.62 else blue,n=128)
for i in range(32):
 u=tau*i/32
 box((2+3.92*cos(u),6+3.92*sin(u),.28),(.35 if i%4==0 else .13,.073,.1),led,0,None,(0,0,u))
mark((2,6,.35),'H',4.6,ice,None,Z)
point((2,6,2.7),510,(.11,.7,1),2)
# The original path clips a stack of containers. The agent routes around it.
denied=mat('Blocked corridor',(1,.035,.018),.16,.3,5)
for k in range(2):
 container((-1.64,-1.86,.22+2.6*k),hull,pi/2,'07')
wire([(-1.64+i*1.19,-1.86+j*3,5.45) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],.048,denied,None,True)
for i in (-1,1):rod((-1.64-.72*i,-2.68,5.49),(-1.64+.72*i,-1.04,5.49),.175,denied)
for j in range(7):
 a=-11.25+j*.923
 rod((-4+(a+12)/3,a,.33),(-4+(a+12)/3+.15,a+.45,.33),.107,denied)
point((-1.61,-1.86,6.6),210,scarlet,1)
route=[(-4,-21,.37),(-4,-12,.37),(2,-6.5,.37),(2,2.52,.37)]
head=axis(name='Active nav fix');orb(Z,.6,ice,head);point((0,0,.33),170,(.62,.26,1),.52,head)
for i,(a,z) in enumerate(zip(route,route[1:])):
 f=320+i*25
 o=wire([a,z],.126,violet)
 key(o.data,'bevel_factor_end',f,0);key(o.data,'bevel_factor_end',f+25,1)
 move(head,f,a);move(head,f+25,z)
for i in range(3):
 beacon=ring((2,6,.4),3.26,.045,periwinkle,n=128)
 move(beacon,386+i*6,(2,6,.4));move(beacon,426+i*6,(2,6,5))
light((-16,6,23),(0,3,0),19500,(.27,.48,1),18)
light((14,16,19),(2,6,0),17500,(.18,.42,1),11)
light((0,-13,12),(0,-3,0),6000,(.31,.17,1),10)
shot(316,(17,-31,15),(-2,-10,0),.85,33)
shot(394,(11,-24,35),(.1,0,0),1.5,32)
shot(428,(4,-7,14),(2,6,0),1.1,40)
# Fly a scale model through the simulation. Keep its rotor disc clear of the stack.
exec(open('airframe.py').read())
heli,hub,tail,beam=airframe()
heli.parent=head;heli.scale=(.279,)*3
for o in heli.children_recursive:
 if o.type=='LIGHT':o.data.energy*=.058
for o in [heli,*heli.children_recursive]:
 if o.type=='MESH' and o.data.materials and o.data.materials[0].name in ['Nonreflective epoxy','Faded paint']:
  o.data.materials[0]=mat('Simulated aircraft',(.41,.68,1),.38,.3,.55)
for f,k in [(316,2.21),(395,2.21),(409,1.78),(428,1.22)]:
 move(heli,f,(0,0,k))
for f,yaw,roll,pitch in [(316,180,0,.14),(337,178,0,.1),(350,133,-22,.08),(360,133,-6,.07),(375,180,19,.125),(386,180,0,.055),(400,185,0,-.14),(428,197,0,0)]:
 turn(heli,f,(pitch,R(roll),R(yaw)))
move(head,409,(2,6,.37))
for f in range(316,429):
 turn(hub,f,(0,0,.61*f));turn(tail,f,(1.099*f,0,0))
s.render.use_motion_blur=True;s.render.motion_blur_shutter=.32
save('Clearance',316,428,[])
