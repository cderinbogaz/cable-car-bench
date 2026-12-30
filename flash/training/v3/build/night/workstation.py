exec(open('port.py').read())
from bpy_extras.object_utils import world_to_camera_view
import json
s.view_settings.exposure=-.87
s.world.node_tree.nodes.get('Background').inputs[1].default_value=.041
al=mat('Brushed titanium',(.081,.088,.104),.78,.34,bump=.095)
wood=paint('Smoked oak',(.012,.008,.007),(.104,.046,.021),3,.52,0,.26)
matt=mat('Paper',(.44,.426,.373),0,.68)
plum=mat('Lilac',(.31,.16,1),0,.2,3)
fog=mat('Translucent plastic',(.128,.154,.156),.23,.41)
root=axis()
# Scaled up two and a half times for macro depth of field.
box((0,0,-.094),(5.61,2.49,.18),wood,.019)
for i in range(9):box((0,i*.33-1.18,-.004),(5.83,.002,.004),dark,.0007)
box((-.02,0,.001),(1.94,1.12,.011),carbon,.018)
box((0,0,.027),(1.14,.757,.049),al,.023)
box((0,0,.054),(1.139,.756,.014),ink,.006)
box((0,0,.062),(1.129,.745,.008),al,.004)
box((0,-.211,.068),(.469,.251,.006),rub,.004)
box((0,-.211,.069),(.463,.247,.007),al,.003)
box((0,.109,.068),(.936,.364,.016),ink,.006)
for j in [-1,1]:
 for i in range(25):
  for k in range(3):
   box((j*(.484+.016*k),-.065+i*.0147,.067),(.009,.005,.003),dark,.001)
 for k in range(26):box((j*(.019+k*.018),.368,.044),(.011,.026,.036),rub,.002)
 cyl((j*.367,.348,.074),.048,.276,satin,None,side,.002)
for row,chars in enumerate(["1234567890-+","QWERTYUIOP[]","ASDFGHJKL;","ZXCVBNM,./"," " ]):
 x=0
 for j,ch in enumerate(chars):
  x=(j-(len(chars)-1)/2)*.068
  y=.216-.066*row
  w=.347 if row==4 else .062
  box((x,y,.076),(w,.059,.009),blue,.004)
  box((x,y,.085),(w+.001,.06,.017),rub,.006)
  if ch!=' ':mark((x,y,.094),ch,.023,ice,None,Z)
 for j in [-1,1]:
  gap=.461-(x+w/2+.008)
  if gap>.013:
   k=3 if row==4 else 1
   for n in range(k):
    xx=j*(.461-gap/k*(n+.5));box((xx,y,.086),(gap/k-.004,.058,.017),rub,.005)
    if row==2 and j==1:mark((xx,y,.095),'return',.017,ice,None,Z)
for k in range(14):
 x=(k-6.5)*.066;box((x,.269,.084),(.061,.031,.016),rub,.004);mark((x,.269,.093),'F'+str(k+1),.014,reflect,None,Z)
screen=axis((0,.347,.071),None,(-.161,0,0))
box((0,.014,.385),(1.141,.032,.79),al,.015,screen)
box((0,-.006,.39),(1.135,.012,.77),glass,.006,screen)
box((0,-.013,.386),(1.084,.006,.682),dark,.002,screen)
orb((0,-.015,.755),.009,blueglass,screen)
orb((.022,-.015,.755),.0034,gas,screen)
for i in range(2):cyl((.728,.227,.013+i*.009),.32,.009,web)
cup=axis((.749,.213,.014))
cyl((0,0,.143),.229,.263,ink,cup,w=.022,k=1.08)
ring((0,0,.274),.119,.006,fog,cup)
cyl((0,0,.275),.223,.003,night,cup)
ring((.102,.061,.154),.074,.014,rub,cup,(pi/2,0,.716))
for z in [.05,.064,.076]:ring((0,0,z),.114,.002,satin,cup)
# Notebook, pencil and controller
for i in range(9):
 box((-.87,-.191,.017+i*.004),(.375,.494,.004),matt,.002,rot=(0,0,-.232+.002*i))
for i in range(16):box((-.873-.0045*i,-.012-.021*i,.052),(.271,.0013,.001),iron,.0001,rot=(0,0,-.22))
rod((-.81,-.413,.062),(-.769,.02,.062),.019,amber)
rod((-.769,.02,.062),(-.762,.084,.062),.013,ink)
pad=axis((.836,-.221,.08),None,(.066,.05,.14))
box((0,0,0),(.384,.227,.109),rub,.052,pad)
for j in [-1,1]:
 orb((j*.16,-.067,-.01),(.145,.304,.143),rub,pad,rot=(0,0,.22*j))
 cyl((j*.063,-.041,.062),.09,.038,iron,pad)
 cyl((j*.063,-.041,.092),.068,.034,rub,pad)
 for k in range(4):
  v=tau*k/4;px=.138+.036*sin(v);py=.044+.036*cos(v)
  cyl((j*px,py,.062),.026,.031,dark,pad)
  if j==1:mark((px,py,.079),'YXAB'[k],.018,[orange,lamp,gas,signal][k],pad,Z)
box((0,.079,.059),(.092,.012,.021),plum,.002,pad)
wire([(.569,.272,.041),(.714,.314,.022),(.812,.41,.018),(.816,.69,.001),(.972,.915,.001)],.009,ink)
# Studio shadows
box((0,1.61,.58),(5.71,.12,4.361),plate)
for i in range(-12,13):
 box((i*.122,1.499,.735),(.061,.092,3.464),night,.013)
for j in [-1,1]:
 box((j*.99,.827,.431),(.319,.352,.866),ink,.023)
 for z,d1 in [(.596,.204),(.264,.278)]:
  cyl((j*.99,.639,z),d1,.048,satin,None,front,k=.77)
  ring((j*.99,.602,z),d1*.401,.019,rub,None,front)
  orb((j*.99,.618,z),d1*.356,ink)
 box((j*.994,.622,.064),(.068,.009,.006),sodium,.001)
for i in range(27):
 x=-1.04+i*.081
 box((x,1.371,.256),(.057,.022,.03),sodium,.004)
box((.762,1.317,.894),(.021,.029,1.429),sodium,.007)
box((-1.35,.893,1.26),(.049,.058,1.62),ice,.009)
light((-.74,-.454,1.47),(0,0,0),12,(.429,.67,1),.761)
light((.942,.562,1.04),(.32,0,.026),31,(1,.373,.11),.62)
point((-.72,.74,.241),6,(.177,.299,1),.174)
point((.56,1.28,.717),18,warm,.109)
lcd=light((0,-.033,.387),(0,-.58,.168),3,(.269,.62,1),.874,screen)
for f,color,power in [(139,(.29,.53,.87),3.4),(185,(.387,.627,.85),3.76),(190,(1,.077,.044),7),(231,(1,.038,.016),7.44),(250,(1,.041,.016),11),(256,(.505,.282,1),14),(645,(.36,.24,1),6),(658,(.381,.242,1),7.6),(666,(.103,.96,.61),8.34)]:
 key(lcd.data,'color',f,color);key(lcd.data,'energy',f,power)
corners=[(-.541,-.017,.725),(.541,-.017,.725),(.541,-.017,.047),(-.541,-.017,.047)]
screens={}
for f in [*range(139,257),*range(646,683)]:
 if f<190:
  u=ease((f-139)/54)
  pos=(-.014-.258*u,-.512-1.613*u,.559+.841*u);aim=(0,.408,.467-.152*u);lens=41-5*u;roll=-.012-.072*u
 elif f<231:
  u=(f-190)/41
  pos=(.433-.332*u,-.31+.124*u,.47+.148*u);aim=(.079,.421,.373);lens=47+2*u;roll=.065-u*.066
 elif f<257:
  u=(f-231)/25
  pos=(-.549+.227*u,-.334+.077*u,.158+.026*u);aim=(.026,.096,.097);lens=51;roll=.153-u*.076
 else:
  u=(f-646)/36
  pos=(.185-.163*u,-.619+.223*u,.629-.17*u);aim=(0,.414,.458);lens=48;roll=.037-.041*u
 shot(f,pos,aim,3.4,lens,None,roll)
 s.frame_set(f)
 px=[world_to_camera_view(s,c,screen.matrix_world@V(p)) for p in corners]
 screens[f]=[[v.x,1-v.y,v.z] for v in px]
open('screen.json','w').write(json.dumps(screens))
save('Workstation',139,682,[139,184,211,239,665])
