exec(open('studio.py').read())
def bolt(p,par,rot=front,d=.052):
 o=cyl(p,d,d*.36,chrome,par,rot,.003,8)
 cyl((0,0,d*.19),.49*d,d*.04,ink,o,Z,0,6)
def stripe(par,x,y,z,w=1):
 for k in range(4):box((x+(k-1.5)*.063*w,y,z),(.035*w,.008,.105*w),ink,.001,par,(0,.38,0))
def taper(p,d,depth,par,a,k=.8):
 return cyl(p,d,depth,a,par,Z,.008,48,k)
def nozzle(par,scale=1):
 o=axis(Z,par);o.scale=(scale,)*3
 for z,d,h,a in [(.25,.35,.29,iron),(.13,.44,.068,chrome),(.0,.46,.196,orange),(-.092,.485,.05,ink),(-.153,.42,.08,gold),(-.19,.39,.04,chrome),(-.25,.35,.105,steel),(-.315,.39,.033,ink)]:
  cyl((0,0,z),d,h,a,o,w=.011)
 for i in range(12):
  u=tau*i/12
  box((.218*sin(u),.218*cos(u),.006),(.046,.038,.126),iron,.009,o,(0,0,-u))
 for z in [-.22,-.254,-.288]:ring((0,0,z),.18,.009,chrome,o)
 cyl((0,0,-.346),.32,.05,lamp,o)
 flame=axis((0,0,-.353),o)
 for j,(rad,h,a) in enumerate([(.24,.48,led),(.151,.7,ice),(.081,1.15,blue)]):
  cyl((0,0,-h/2),rad,h,a,flame,Z,0,24,3.0).scale=(.32,.32,1)
 return flame
def bot(jets=True):
 root=axis(name='PIP • waist')
 body=axis(Z,root,name='Spine')
 box((0,.02,.293),(.86,.61,.71),orange,.165,body)
 box((0,.018,.01),(.74,.565,.21),ink,.081,body)
 for i in [-1,1]:
  box((i*.29,-.29,.33),(.095,.067,.553),iron,.026,body)
  box((i*.29,-.329,.408),(.112,.022,.107),gold,.007,body)
  box((i*.29,-.342,.41),(.07,.012,.066),ink,.006,body)
 for i in range(4):
  box(((i-1.5)*.076,-.306,.113),(.047,.039,.068),[chrome,steel,steel,led][i],.008,body)
 box((0,-.307,.35),(.398,.062,.256),ink,.031,body)
 mark((0,-.342,.353),'R H    /    0 1',.085,chalk,body)
 for j in range(3):cyl((0,0,.655+j*.041),.48-.055*(j%2),.047,iron if j!=1 else gold,body,w=.011)
 head=axis((0,0,.68),body,name='Spring gimbal')
 h=axis((0,0,.489),head)
 box((0,.032,.04),(1.425,1.048,1.023),orange,.298,h)
 box((0,.005,.006),(1.453,.826,.95),ink,.265,h)
 box((0,-.124,.014),(1.482,.873,.993),enamel,.255,h)
 box((0,-.224,.034),(1.42,.82,.916),orange,.223,h)
 box((0,-.304,.04),(1.343,.732,.864),ink,.22,h)
 box((0,-.367,.045),(1.27,.664,.79),glass,.195,h)
 # service panel, perimeter vents and engraving
 for i in [-1,1]:
  box((i*.495,-.674,-.123),(.079,.042,.052),iron,.01,h)
  for k in range(3):box((i*(.366+.043*k),-.703,-.163),(.026,.009,.048),fire if k==1 else orange,.003,h,(0,.21,0))
  box((i*.623,-.597,.021),(.105,.092,.348),orange,.035,h)
  for k in range(3):box((i*.617,-.651,.076-.062*k),(.058,.02,.027),ink,.006,h)
 box((0,-.635,.413),(.427,.08,.089),ink,.018,h)
 for k in range(3):cyl((.084*(k-1),-.68,.413),.049,.023,blue if k==0 else chrome,h,front)
 box((0,-.021,.522),(.69,.593,.079),orange,.039,h)
 box((0,-.02,.566),(.4,.376,.02),iron,.009,h)
 for j in range(6):box((0,j*.057-.158,.579),(.322,.028,.012),steel,.006,h)
 for i in [-1,1]:
  for j in [-1,1]:
   bolt((i*.307,j*.182,.566),h,Z,.043)
   bolt((i*.541,-.684,j*.268+.037),h,front,.046)
  box((i*.25,-.576,-.35),(.15,.035,.043),steel,.012,h)
  for x,d,a,dep in [(.7,.61,ink,.109),(.768,.54,chrome,.054),(.809,.488,orange,.069),(.85,.34,iron,.053),(.881,.255,chrome,.031),(.903,.21,ink,.021),(.915,.143,blue,.012)]:
   cyl((i*x,-.026,0),d,dep,a,h,side,.009,48)
  for j in range(6):
   u=j*pi/3
   bolt((.852*i,-.026+.203*cos(u),.203*sin(u)),h,side,.032)
  wire([(i*.75,.22,.01),(i*.72,.39,-.047),(i*.69,.45,-.13),(i*.61,.51,-.25),(i*.43,.53,-.28)],.029,ink,h)
 for i in range(5):box(((i-2)*.057,-.608,-.343),(.029,.044,.054),ink,.006,h)
 for i in range(6):box((-.086+i*.036,-.702,-.195),(.018,.009,.018),blue,.003,h)
 # sprung telemetry whip
 whip=axis((-.484,.09,.462),h)
 cyl(Z,.155,.142,steel,whip,w=.011)
 for i in range(5):cyl((0,0,.066+i*.027),.123-i*.009,.018,ink,whip,w=.004)
 rod((0,0,.16),(0,0,.437),.032,chrome,whip)
 orb((0,0,.449),.121,fire,whip)
 eyes=[]
 for i in [-1,1]:
  socket=axis((i*.22,-.712,.071),h,name='Expression')
  box(Z,(.132,.076,.268),face,.039,socket)
  box((0,-.001,.078),(.131,.078,.079),face,.035,socket)
  eyes.append(socket)
 # life support
 pack=axis((0,.367,.403),body)
 box(Z,(.875,.45,.867),iron,.113,pack)
 for i in range(6):box((0,.228,-.24+.096*i),(.619,.033,.039),steel,.01,pack)
 for i in [-1,1]:
  cyl((i*.374,.24,-.072),.18,.67,orange,pack,w=.073)
  for j in [-1,1]:cyl((i*.374,.24,-.07+j*.171),.2,.071,ink,pack)
 leg=[];arm=[];boost=[]
 for i in [-1,1]:
  top=axis((i*.219,0,0),root)
  orb((0,0,-.02),.229,steel,top)
  cyl((0,0,-.168),.205,.274,iron,top,w=.02)
  knee=axis((0,0,-.295),top)
  cyl(Z,.21,.265,chrome,knee,side,.013)
  cyl((i*.145,0,0),.15,.042,ink,knee,side)
  cyl((0,0,-.132),.23,.233,enamel,knee,w=.026)
  box((0,-.096,-.126),(.205,.081,.158),orange,.032,knee)
  boot=axis((0,0,-.271),knee)
  box((0,-.055,-.016),(.377,.548,.244),iron,.073,boot)
  box((0,-.086,-.093),(.394,.58,.083),ink,.03,boot)
  box((0,-.238,.008),(.375,.269,.146),orange,.056,boot)
  for k in range(5):box((0,-.295+k*.106,-.136),(.338,.051,.026),ink,.007,boot)
  stripe(boot,0,-.374,.014,.61)
  leg.append((top,knee,boot))
  upper=axis((i*.488,0,.509),body,name='Shoulder')
  orb(Z,.305,ink,upper)
  cyl((i*.04,0,0),.37,.18,enamel,upper,side,.039)
  bolt((i*.138,0,0),upper,side,.136)
  cyl((0,0,-.229),.178,.296,chrome,upper,w=.023)
  for j in range(3):ring((0,0,-.189-j*.032),.09,.016,ink,upper)
  elbow=axis((0,0,-.385),upper)
  cyl(Z,.21,.26,steel,elbow,side,.013)
  cyl((i*.117,0,0),.136,.059,gold,elbow,side)
  cyl((0,0,-.211),.302,.325,orange,elbow,w=.048)
  cyl((0,0,-.326),.314,.052,ink,elbow)
  cyl((0,0,-.375),.228,.067,chrome,elbow)
  stripe(elbow,0,-.151,-.21,.79)
  hand=axis((0,0,-.435),elbow)
  box(Z,(.253,.317,.183),steel,.047,hand)
  for j in [-1,1]:
   box((0,j*.124,-.096),(.225,.114,.211),ink,.037,hand,(j*.16,0,0))
   box((0,j*.116,-.19),(.231,.106,.109),enamel,.035,hand,(-j*.45,0,0))
  arm.append((upper,elbow,hand))
  if jets:
   g=axis((i*.288,.185,.05),pack,name='Jet hinge')
   box((i*.45,0,0),(.918,.17,.168),steel,.045,g)
   cyl((i*.448,0,.007),.239,.214,orange,g,front,.018)
   bolt((i*.448,-.119,.007),g,front,.114)
   turbine=axis((i*.925,0,0),g)
   plume=nozzle(turbine,1.17);boost.append((g,turbine,plume))
 return root,body,head,whip,eyes,leg,arm,boost
def look(rig,f,pitch=0,yaw=0,roll=0,blink=1,expression=0,aim=0,whip=0):
 root,body,hd,w,eyes,*_=rig
 turn(hd,f,(R(pitch),R(roll),R(yaw)));turn(w,f,(R(whip),R(-13+whip*.55),0))
 for i,e in zip([-1,1],eyes):
  move(e,f,(i*.22+aim,-.712,.071));size(e,f,(1.12 if blink<.6 else 1,1,blink));turn(e,f,(0,R(expression*i),0))
def arms(rig,f,angles):
 for i,(u,e,h),(p,k,out,twist) in zip([-1,1],rig[6],angles):
  turn(u,f,(R(p),R(-out*i),0));turn(e,f,(R(k),0,0));turn(h,f,(R(twist),0,0))
def legs(rig,f,angles):
 for i,(thigh,knee,boot),(p,k,ankle) in zip([-1,1],rig[5],angles):
  turn(thigh,f,(R(p),0,0));turn(knee,f,(R(k),0,0));turn(boot,f,(R(ankle),0,i*.052))
def jets(rig,f,spread,burn):
 for i,(g,t,flame) in zip([-1,1],rig[7]):
  turn(g,f,(0,R(i*(86-86*spread)),0));turn(t,f,(0,R(-i*(86-86*spread)),0))
  size(g,f,.6+.4*spread);size(flame,f,(.001,.001,.001) if burn==0 else (1,1,burn))
