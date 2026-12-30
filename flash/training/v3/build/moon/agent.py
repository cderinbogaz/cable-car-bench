exec(open('common.py').read())
box((0,0,-.2),(26,14,.4),dark,.1)
box((0,0,.12),(9,5,.23),steel,.11)
box((0,2.31,3.04),(9,.24,5.7),black,.12)
box((0,2.18,3.05),(8.74,.04,5.43),dark)
for i in range(15):
 for j in range(5):
  x=(i-7)*.54;y=(j-1.5)*.54
  box((x,y,.3),(.5,.5,.14),black,.05)
  box((x,y,.373),(.073,.018,.005),white)
box((0,-1.76,.24),(3.1,1.06,.022),black,.01)
for i in range(14):
 for sign in [-1,1]:
  for j in range(r.randint(1,4)):
   box((sign*(2.2+j*.52),2.12,.66+i*.34),(.44,.05,.046),r.choice([steel,blue,steel,steel]))
before=set(s.objects)

label('CPU 100%',(0,2.1,4.16),.73,glow)
for j in range(20):
 box(((j-9.5)*.173,2.1,3.47),(.13,.05,.17),glow)
for o in set(s.objects)-before:
 key(o,'hide_render',1,True);key(o,'hide_render',148,True);key(o,'hide_render',149,False)
for o in [label('MOONFALL',(0,2.1,4.48),.55,ice),label('PROJECT    /    01',(0,2.1,3.83),.18,blue)]:
 key(o,'hide_render',1,False);key(o,'hide_render',148,False);key(o,'hide_render',149,True)
for j in range(100):
 obj('1',(r.uniform(-14,14),r.uniform(4,9),r.uniform(-1,12)),(.13,)*3,r.choice([dust,blue,white]))
root,head=robot((0,-.73,.46),1.34)
for f,z,y,x in [(1,.45,-.14,-.05),(43,-.16,.14,-.09),(88,0,.04,.03),(105,.24,-.2,-.09),(120,0,0,.04),(143,0,.04,-.15),(164,-.68,.05,.32),(196,-.88,.06,.22),(220,0,.12,-.26),(241,.05,-.1,-.05),(290,0,0,.05)]:
 key(head,'rotation_euler',f,(x,y,z))
light((-4,1,5),(0,0,1),930,cool,3);light((4,-1,4),(0,0,1),670,warm,3)
light((-2,-6,5),(0,0,1),285,(1,.9,.75),4)
light((0,1.9,3.8),(0,-1,1),240,warm,2)
shot(1,(1.57,-5.2,2.6),(0,-.9,1.85));shot(87,(-1.37,-7.55,2.14),(0,-.8,1.72))
shot(88,(-2,-9,3.7),(0,-.55,1.95));shot(148,(0,-7.9,2.35),(0,-.63,1.92))
shot(149,(2,-10.4,4),(0,.1,2.68));shot(189,(0,-8.4,4.4),(0,1,3.07))
shot(190,(-.82,-4.64,2.2),(0,-1.2,1.86));shot(228,(0,-4.23,2.4),(0,-1.2,1.91))
# Scale out from a single machine
for row in range(10):
 for col in range(-5,6):
  x=col*2.3;y=row*2.13
  base=axis((45+x,y,0))
  def tile(p,d,a,w=0):return box(p,d,a,w,parent=base)
  tile((0,0,0),(2.17,1.96,.5),black,.09)
  tile((0,0,.26),(2.08,1.87,.072),steel,.034)
  tile((0,0,.31),(1.92,1.69,.06),dark,.03)
  for k in range(5):tile((0,-.99,(k-2)*.073),(1.31,.02,.022),steel)
  tile((.87,-1,.02),(.1,.035,.1),blue)
  tile((0,-.81,.35),(1.74,.035,.017),amber if col==0 else blue)
  for j in [-1,1]:tile((j*.92,0,.35),(.02,1.62,.019),amber if col==0 else blue)
  if row or col:
   t=308+row*6+abs(col)*4
   for df,z in [(-12,-12),(0,-.38),(5,.065),(10,0)]:key(base,'location',t+df,(45+x,y,z))
  else:
   label('RUNNER HUT',(45,-1.01,0),.215,ice)
   for k in range(5):box((45,-1.005,(k-2)*.073),(1.34,.005,.025),black)
h,hd=robot((45,0,.44),.89)
for f,z,rot in [(229,.44,-.3),(263,.51,.31),(284,.44,0),(303,.44,0),(326,1.32,-.28),(387,1.52,.45),(435,1.61,0)]:
 key(h,'location',f,(45,0,z));key(hd,'rotation_euler',f,(-.02,.06,rot))
light((42,-3,5),(45,0,1),460,cool,4);light((47,2,3),(45,0,.5),680,warm,2);light((46,-3,2),(45,0,1),140,(1,.85,.61),2)
for j in range(3):light((42,4+j*7,7),(45,4+j*7,0),1150,cool,5)
shot(229,(43,-6,1.72),(45,0,1.04));shot(302,(46,-5.3,1.29),(45,0,1.13))
shot(303,(46,-5.3,1.29),(45,0,1.13));shot(337,(45,-7.5,5.8),(45,1,1.5),3);shot(396,(42,-9,13),(45,5,0),4);shot(435,(40,-7,17),(45,5,0),4)
save('Agent',[96,164])
