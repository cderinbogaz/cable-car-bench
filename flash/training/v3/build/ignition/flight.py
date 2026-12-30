exec(open('sparky.py').read())
rig=bot();root,body,hd,whip,eyes,leg,arm,boost=rig
for g,t,flame in boost:
 o=flame.parent
 ring((0,0,.392),.166,.022,chrome,o)
 cyl((0,0,.399),.29,.012,ink,o)
 for i in range(10):
  u=i*tau/10;box((.093*sin(u),.093*cos(u),.412),(.017,.084,.017),steel,.006,o,(.1,.22,-u+.28))
 cyl((0,0,.42),.094,.046,orange,o,w=.018)
for sign in [-1,1]:
 door=axis((0,sign*37,4.1),rot=(0,0,pi if sign<0 else 0))
 box(Z,(9,.25,9),steel,.05,door)
 for j in range(8):ring((0,-.2,0),3.67-j*.35,.067,led if j%3==0 else iron,door,front)
 cyl((0,-.27,0),2,.1,ice,door,front)
mark((0,.565,.075),'R H   /   0 1',.159,ink,hd.children[0],(pi/2,0,pi))
# GPU hall
box((0,0,-.17),(20,92,.3),iron)
box((0,0,8.64),(20,92,.3),iron)
for j in range(-11,12):
 y=j*3.2
 for i in [-1,1]:
  base=axis((i*3.81,y,0),rot=(0,0,-i*pi/2))
  box((0,.98,4.15),(3.12,2.03,8.28),ink,.091,base)
  for k in [-1,1]:
   box((k*1.498,-.068,4.15),(.069,.178,8.24),steel,.023,base)
   box((k*1.39,-.109,4.15),(.028,.026,7.73),blue,.007,base)
  for l in range(11):
   z=.587+l*.704
   box((0,-.081,z),(2.69,.184,.636),iron,.037,base)
   box((0,-.184,z),(2.58,.031,.49),ink,.005,base)
   for k in range(4):box((-.32,-.212,z+(k-1.5)*.108),(1.78,.034,.039),steel,0,base)
   box((1.10,-.215,z),(.15,.035,.354),steel,.009,base)
   for k in range(3):box((.647+.127*k,-.217,z+.06),(.067,.046,.06),r.choice([face,fire,steel]),.007,base)
  box((0,-.15,8.07),(2.67,.11,.29),chrome,.026,base)
  box((0,-.214,8.07),(2.13,.025,.053),ice,0,base)
  box((0,-.011,.179),(2.93,.19,.141),steel,.012,base)
  box((i*2.97,y,.01),(.11,3.014,.02),led)
  box((i*2.81,y,8.4),(.142,3.17,.044),lamp)
  if j%2==0:
   light((i*3.35,y,3.92),(0,y,3.93),310,warm if i<0 else cool,2.6)
  # vertical status bars propagate behind the pilot
  line=box((1.37,-.202,4.06),(.11,.048,7.41),lamp,.016,base)
  t=377-j*6
  size(line,t-2,(1,1,.001));size(line,t+2,(1,1,1));size(line,t+5,(.64,1,1))
 box((0,y,8.24),(4.72,.245,.091),ice,.026)
 for k in range(3):
  box(((k-1)*1.84,y,.001),(1.804,3.15,.046),steel,.013)
 if j%2==0:light((0,y,8.04),(0,y,3),510,(.57,.79,1),3)
for x in [-1.95,-1.67,1.67,1.95]:rod((x,-38,7.86),(x,38,7.86),.164,steel)
for f in range(336,436):
 t=(f-336)/99
 y=22-50*t
 x=1.07*sin(t*3.8*pi-.88);z=3.59+1.03*cos(t*4*pi+.31)
 move(root,f,(x,y,z));turn(root,f,(1.12+.14*sin(t*4*pi),-.35*sin(3.8*t*pi),.19*cos(t*3.8*pi)))
 arms(rig,f,[(25+13*sin(t*9),-28,23+13*cos(t*11),0),(33,-22,10+12*sin(t*10),0)])
 legs(rig,f,[(-29+18*sin(10*t),54,-44),(-16-18*sin(10*t),30,-48)])
 look(rig,f,-54,12*cos(3.8*t*pi),-8*sin(t*10),1-.92*max(0,1-abs(f-348)/3),23,0,9*sin(f*.38))
 jets(rig,f,1,1.74+.21*cos(f*1.42))
 if f<=371:shot(f,(x*.3+.3,y-8.9+2.8*ease((f-336)/36),3.7+.7*cos(t*4*pi)),(x*.69,y-.4,z+.37),1.96,30,roll=.16*sin(t*4*pi))
 elif f<410:shot(f,(x*.48-.68,y+6.54,4.53+.42*cos(t*4*pi)),(x*.53,y-1,z+.32),2,30,roll=.22*cos(t*5*pi))
 else:
  progress=ease((f-410)/25)
  shot(f,(x*.31+1.6,y-8+progress*6.1,z+.41),(x,y-1.05,z+.51),1.6,33,roll=-.33*progress)
for i in [-1,1]:point((i*1.21,.55,-.75),54,cool,.48,root)
light((0,-2.76,3.28),(0,0,.67),290,(1,.82,.55),3,root)
save('Fleet',336,435,[337,350,369,376,395,410,423,434])
