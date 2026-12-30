exec(open('sparky.py').read())
foil=mat('Kapton',(.84,.38,.055),.88,.36)
n=foil.node_tree;noise=n.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=11;noise.inputs['Detail'].default_value=5
bump=n.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.63;bump.inputs['Distance'].default_value=.053
n.links.new(noise.outputs[0],bump.inputs['Height']);n.links.new(bump.outputs[0],n.nodes.get('Principled BSDF').inputs['Normal'])
craft=axis(name='Kestrel 01')
base=axis(Z,craft);pod=axis(Z,craft);engine=axis(Z,craft);pilot=bot(False)
# Upper cabin
pilot[0].parent=pod;pilot[0].scale=(.724,)*3;move(pilot[0],436,(0,-.082,1.94))
cyl((0,0,1.56),1.84,.658,enamel,pod,w=.119,n=12,k=.846)
cyl((0,0,1.867),1.59,.107,iron,pod,w=.026,n=48)
ring((0,0,1.906),.757,.048,orange,pod)
box((0,.45,2.11),(1.06,.315,1.34),iron,.141,pod)
for i in [-1,1]:
 box((i*.51,.405,2.15),(.128,.36,1.16),enamel,.053,pod)
 box((i*.614,-.143,1.962),(.214,.596,.245),steel,.069,pod)
 rod((i*.601,-.344,2.014),(i*.45,-.275,2.26),.058,ink,pod)
 orb((i*.45,-.275,2.26),.147,red,pod)
 cyl((i*.867,.152,1.86),.381,.972,chrome,pod,w=.178)
 for z in [1.55,1.72,1.86,2.02,2.13]:ring((i*.867,.152,z),.196,.016,ink,pod)
 box((i*.584,-.636,1.643),(.192,.12,.156),ink,.018,pod)
 cyl((i*.584,-.702,1.643),.122,.066,lamp,pod,front)
 rod((i*.818,.266,2.07),(i*1.11,.27,2.918),.045,chrome,pod)
 orb((i*1.11,.27,2.918),.088,fire,pod)
mark((0,-.854,1.597),'K E S T R E L',.141,ink,pod,(1.404,0,0))
# staging rings
for z,d,h,a in [(1.363,1.96,.122,orange),(1.263,2.032,.083,iron),(1.176,2.061,.062,chrome),(.945,2.14,.44,foil),(.727,2.195,.076,steel),(.65,1.92,.072,ink)]:
 cyl((0,0,z),d,h,a,base,w=.017,n=12)
for j in range(12):
 u=(j+.5)*tau/12;panel=axis(Z,base,(0,0,u))
 box((0,-1.043,.944),(.435,.091,.326),foil,.027,panel)
 box((0,-1.1,.944),(.236,.022,.103),iron,.006,panel)
 for i in [-1,1]:
  box((i*.24,-1.063,.963),(.042,.067,.471),chrome,.005,panel)
  bolt((i*.152,-1.101,1.019),panel,d=.042)
 for k in range(4):box(((k-1.5)*.045,-1.12,.951),(.022,.031,.052),led if j%3==0 else steel,.003,panel)
for j in range(4):
 u=pi/4+j*pi/2;hinge=axis((1.032*sin(u),-1.032*cos(u),1.068),base,(0,0,u))
 foot=axis(Z,hinge)
 cyl(Z,.246,.365,ink,hinge,side,w=.041)
 rod(Z,(0,-.802,-.977),.106,chrome,foot)
 rod((0,-.022,-.04),(0,-.414,-.48),.172,orange,foot)
 for i in [-1,1]:
  rod((i*.352,.122,-.31),(0,-.62,-.765),.052,steel,foot)
  rod((i*.31,.072,-.31),(i*.172,-.253,-.52),.085,enamel,foot)
  rod((i*.051,-.503,-.62),(i*.114,-.814,-.943),.043,gold,foot)
 cyl((0,-.802,-.946),.174,.221,steel,foot,side)
 cyl((0,-.802,-1.009),.478,.109,foil,foot,k=.58)
 ring((0,-.802,-1.04),.225,.024,ink,foot)
 animate(foot,[(436,(-.5,0,0)),(456,(-.5,0,0)),(470,(.066,0,0)),(474,Z),(498,Z),(503,(.17,0,0)),(510,Z),(658,Z),(664,(.145,0,0)),(673,Z)])
# regenerative cooling jacket and bell
for z,d,h,a,k in [(.654,1.16,.218,steel,1),(.525,.904,.146,chrome,1),(.417,.773,.097,gold,1),(.245,1.114,.294,iron,.608),(.113,1.147,.056,steel,1),(.097,.967,.045,lamp,1)]:
 cyl((0,0,z),d,h,a,engine,k=k)
for j in range(24):
 u=j*tau/24
 rod((.357*sin(u),.357*cos(u),.376),(.539*sin(u),.539*cos(u),.147),.026,gold,engine)
flame=axis((0,0,.071),engine)
for j,(a,d,h) in enumerate([(fire,.867,.618),(lamp,.681,1.3),(ice,.413,2.14)]):cyl((0,0,-h/2),d*.09,h,a,flame,w=0,k=11)
jet=point((0,0,-.09),268,warm,.72,engine)
for f in range(436,781):
 deploy=1-ease((f-437)/30)
 move(pod,f,(0,0,deploy*2.2-.078*m.exp(-((f-468)/2)**2)))
 move(engine,f,(0,0,-deploy*1.49))
 turn(base,f,(0,0,-pi*deploy));turn(pod,f,(0,0,.43*deploy))
 if f<=525:
  lab=1;z=3.1-1.79*ease((f-461)/17)-1.31*ease((f-481)/22)+2.2*ease((f-503)/22)
  x=0;y=0;yaw=-.72+.021*(f-436);tilt=.086*sin(f*.23)
  if f>500:tilt*=1-ease((f-500)/4)
  if f>=503:z+=.29*sin(ease((f-503)/9)*pi)
 else:
  lab=0;t=ease((f-552)/110);z=8*(1-t)+.009
  z+=.165*sin(ease((f-662)/10)*pi)
  x=-3.7*(1-t)+1.8*sin(t*tau)*(1-t);y=4.5*(1-t)
  tilt=.39*sin(t*tau*1.4)*(1-t);yaw=-.34*(1-t)+.08
 move(craft,f,(x+(50 if lab else 0),y,z));turn(craft,f,(0,tilt,yaw))
 burn=(ease((f-474)/4)*min(1,max(0,z/1.88)) if lab else min(1,max(0,(z-.025)/2.14)))*(.92+.115*sin(f*2))
 size(flame,f,(1,1,burn+.0001));key(jet.data,'energy',f,burn*94)
 look(pilot,f,7+4*sin(f*.12),18*sin(f*.092),9*sin(f*.167),1-.94*max([0]+[1-abs(f-k)/3 for k in [466,503,601,662,684,750]]),15 if f<666 else -4,0,15*sin(f*.16))
 arms(pilot,f,[(-41,-61,4,6),(-41,-61,4,6)])
# Test hangar with rotating calibration rings
for j in range(0):
 ring((50,0,.011+j*1.28),5.5,.041,steel)
 if j%2==0:ring((50,0,.1+j*1.28),5.49,.019,blue)
for j in range(18):
 u=tau*j/18
 if cos(u)>.35:continue
 box((50+5.51*sin(u),-5.51*cos(u),4),(.438,.33,9),iron,.03,None,(0,0,u))
 box((50+5.3*sin(u),-5.3*cos(u),4),(.043,.028,9),led if j%3 else fire,0,None,(0,0,u))
box((50,0,-.139),(16,16,.248),iron)
for j in range(7):ring((50,0,.003),.71*j+.43,.018,blue)
for j in range(48):
 a=tau*j/48;box((50+2.71*sin(a),-2.71*cos(a),0),(.076,.241,.031),lamp,.009,None,(0,0,a))
light((46,-2,6),(50,0,2),1200,cool,4);light((54,1,5),(50,0,3),1100,warm,3);light((51,-4,4),(50,0,2),270,(1,.87,.7),3)
camera(436,475,(46,-10,6.13),(53,-8.2,4.67),(50,0,4.72),(50,0,2.845),2,37,.053,-.01)
camera(476,503,(53.2,-6,.69),(47.88,-6.28,.712),(50,0,2.2),(50,0,1.38),1.6,32,-.03,.065)
camera(504,525,(47.88,-6.28,.712),(46,-6.7,1.82),(50,0,1.38),(50,0,2.03),1.6,32,.065,0)
rock=mat('Regolith',(.225,.23,.237),.12,.77,bump=.44)
craters=[(r.uniform(-24,24),r.uniform(-6,27),r.uniform(.62,4.7)) for i in range(16)]
def height(x,y):
 h=.24*sin(x*.83+y*.7)+.21*sin(y*1.63+x*.41)+.068*sin(y*5+x*2)+.053*cos(9*x-y*2)
 for a,b_,rad in craters:
  d=m.hypot(x-a,y-b_)/rad
  if d<1.4:h+=rad*(.23*m.exp(-((d-1)*6)**2)-.29*max(0,1-d*d))
 return (h+.078*r.random()+max(0,y-17)*.23*(1+sin(x*.64+y*.3)))*ease((m.hypot(x,y)-2.1)*.54)
N=207
verts=[(i*.24-24,j*.24-16,height(i*.24-24,j*.24-16)) for j in range(N) for i in range(N)]
data=mesh('Mare',verts,[(i,i+1,i+1+N,i+N) for i in range(N*(N-1)) if i%N<N-1],rock);add(data,Z)
for f in data.polygons:f.use_smooth=True
n=rock.node_tree;noise=n.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=95;noise.inputs['Detail'].default_value=9;noise.inputs['Roughness'].default_value=.77
ramp=n.nodes.new('ShaderNodeValToRGB');cr=ramp.color_ramp;cr.elements[0].position=.33;cr.elements[0].color=(.021,.024,.029,1);cr.elements[1].position=.694;cr.elements[1].color=(.37,.378,.39,1)
n.links.new(noise.outputs[0],ramp.inputs[0]);n.links.new(ramp.outputs[0],n.nodes.get('Principled BSDF').inputs[0])
for j in range(490):
 x=r.uniform(-12,12);y=r.uniform(-6,23)
 if m.hypot(x,y)<2:continue
 d=r.choice([.06,.1,.14,.23,.38,.54,.85])
 add(geo('rock',(d,d*1.23,d*.88),rock,0,2),(x,y,height(x,y)),None,(x,y,0))
for j in range(109):
 u=tau*j/109;d=r.choice([.014,.032,.046,.078,.095]);dust=add(geo('rock',(d,d*1.53,d*.88),rock,0,2),Z)
 t=r.randint(640,670);a=r.uniform(.61,1.12);dist=r.uniform(1,4.6)
 for k in range(6):
  q=k/5;radius=a+dist*q
  move(dust,t+k*6,(radius*sin(u),radius*cos(u),.54*sin(pi*q)-.15*q))
 window(dust,t,t+30)
for i in range(720):
 d=r.choice([.013,.023,.04,.056])
 orb((r.uniform(-33,33),r.uniform(38,49),r.uniform(0,39)),d,r.choice([ice,lamp,chalk]),n=6)
sea=mat('Ocean',(.013,.12,.31));n=sea.node_tree
noise=n.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=5;noise.inputs['Detail'].default_value=9;noise.inputs['Distortion'].default_value=.44
ramp=n.nodes.new('ShaderNodeValToRGB');cr=ramp.color_ramp;cr.elements[0].position=.3;cr.elements[0].color=(.003,.032,.14,1);cr.elements[1].position=.624;cr.elements[1].color=(1,.95,.78,1);cr.elements.new(.518).color=(.015,.184,.347,1)
n.links.new(noise.outputs[0],ramp.inputs[0]);n.links.new(ramp.outputs[0],n.nodes.get('Principled BSDF').inputs[0])
planet=(-10,33,15);orb(planet,19,sea,n=128)
light((-19,14,24),planet,19800,(.68,.86,1),5)
light((7,3,12),(0,0,0),2790,cool,5);light((-10,5,8),Z,5950,(1,.74,.42),1.6)
light((-3,-6,5),(0,0,1),650,(.65,.81,1),6)
light((-8,-7,15),(0,0,8),1660,(1,.84,.62),5)
camera(526,565,(-12,-7,6.8),(1,-5,1.26),(-6,8,2),(-4,14,9.38),4.8,28,-.21,.023)
camera(566,605,(-9,-6,11.57),(-1,-6.7,6.71),(-3.7,4.5,9.49),(-1.3,2.9,6.68),3.2,39,.24,-.115)
camera(606,640,(-1,-6.7,6.71),(1.52,-8.2,2.99),(-1.3,2.9,6.68),(-.31,.52,2.18),2.7,37,-.115,.046)
camera(641,667,(1.52,-8.2,2.99),(-.6,-8.19,2.71),(-.31,.52,2.18),(0,0,1.51),2.7,37,.046,0)
camera(668,690,(-.6,-8.19,2.71),(-.85,-8.25,2.65),(0,0,1.51),(0,0,1.86),2.7,37)
# Salute and airborne victory hop
for f,z in [(671,1.94),(680,1.822),(690,2.54),(702,2.082),(711,2.21),(780,2.21)]:move(pilot[0],f,(0,-.082,z))
for f in range(667,781):
 j=ease((f-674)/13)
 arms(pilot,f,[(-41,-61,4,6),(-41+41*j,-61-25*j,5+85*j+17*j*sin(f*.38),24)])
 look(pilot,f,7+7*sin(f*.17),9*sin(f*.115),9*sin(f*.19),1,-7,0,16*sin(f*.26))
 if j>0:
  turn(pilot[6][1][0],f,(R(-41*(1-j)),R(-j*(121+18*cos(f*.38))),0))
  turn(pilot[6][1][1],f,(R(-61*(1-j)),R(-j*(18+10*cos(f*.38))),0))
 if 704<=f<=715:size(pilot[4][1],f,(1,1,1-.93*sin(pi*(f-704)/11)))
camera(691,780,(.84,-6.92,3.55),(-.8,-7.9,3.28),(0,-.2,2.83),(0,0,2.31),1.37,48)
save('Touchdown',436,780,[445,660,706,725,749])
