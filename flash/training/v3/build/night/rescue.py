def helmet(parent,variant):
 h=axis((0,-.057,.53),parent,name='Diver • head')
 # Seamed hood over a shaped skull.
 loft([(-.119,0,.02,.074,.075),(-.065,0,.002,.085,.085),(-.037,0,-.028,.067,.089),(-.010,0,-.021,.089,.107),(.05,0,-.012,.097,.116),(.137,0,0,.103,.122),(.197,0,0,.097,.115),(.234,0,.01,.061,.08)],carbon,h,40,.022)
 loft([(-.182,0,.025,.163,.16),(-.155,0,.018,.147,.154),(-.132,0,.017,.145,.151),(-.116,0,.016,.136,.15),(-.11,0,.016,.136,.139),(-.082,0,.026,.127,.138),(-.074,0,.014,.133,.14),(-.06,0,.011,.128,.141),(-.045,0,.014,.12,.129),(-.034,0,.013,.118,.123),(-.031,0,.014,.124,.134),(-.023,0,.014,.119,.126),(-.018,0,.016,.095,.117)],khaki,h,42,.061,'Neck gaiter')
 for j in [-1,1]:
  for u in range(5):
   wire([(j*.003,-.182,.002-u*.005),(j*.03,-.172,-.002-u*.006),(j*.052,-.142,-.006-u*.006)],.0018,dark,h)
 # Ballistic shell, lip, segmented side rails and a bungee harness
 helm=olive if not variant else night
 rows=[(.122,0,.017,.122,.143),(.13,0,.017,.133,.153),(.144,0,.018,.134,.155),(.182,0,.017,.131,.152),(.202,0,.02,.125,.147),(.228,0,.022,.116,.135),(.249,0,.023,.097,.113),(.267,0,.022,.065,.082),(.274,0,.021,.034,.048),(.277,0,.021,.002,.003)]
 loft(rows,helm,h,52,name='Ballistic composite',power=.87)
 ring((0,.017,.134),.135,.006,rub,h).scale.y=1.154
 ring((0,.017,.165),.133,.008,web,h).scale.y=1.16
 for j in [-1,1]:
  wire([(j*.046,-.126,.168),(j*.067,-.108,.222),(j*.06,-.056,.258),(j*.061,.021,.269),(j*.065,.108,.243),(j*.052,.156,.17)],.008,web,h)
  wire([(j*.025,-.134,.147),(j*.05,-.128,.168),(j*.118,-.073,.18),(j*.134,.01,.177),(j*.12,.105,.177)],.002,satin,h)
  for z in [.158,.19]:
   box((j*.128,.015,z),(.018,.14,.016),satin,.004,h)
  for k in range(5):
   y=-.038+k*.026
   box((j*.138,y,.174),(.008,.011,.025),rub,.002,h)
   rivet((j*.143,y,.174),.007,h,steel,side)
  for z in [.213,.229,.245]:box((j*.092,-.016,z),(.012,.062,.009),web,.002,h,(0,j*.61,0))
  # Ear protection, cable, boom
  orb((j*.107,.016,.081),(.061,.095,.132),rub,h)
  box((j*.124,.016,.083),(.049,.083,.106),olive,.023,h,(.08,0,0))
  box((j*.149,.018,.084),(.011,.066,.077),web,.011,h)
  for k in [-1,1]:
   rod((j*.15,k*.022+.02,.096),(j*.138,k*.018+.023,.169),.006,steel,h)
   rivet((j*.154,.023+k*.021,.087),.013,h,iron,side)
  wire([(j*.134,.04,.135),(j*.136,.098,.075),(j*.118,.12,.022),(j*.074,.12,-.05),(j*.098,.075,-.136)],.005,dark,h)
  strip((j*.096,-.061,.124),(j*.079,-.071,.003),.023,.015,web,h)
  # Eye protection
  orb((j*.043,-.101,.094),(.127,.076,.084),rub,h,rot=(0,j*.11,j*.26))
  orb((j*.042,-.108,.095),(.116,.069,.071),blueglass,h,rot=(0,j*.11,j*.26))
  for k in range(3):rivet((j*(.076+.006*k),-.135+k*.004,.087),.0038,h)
 # Angular respirator with ribbed rubber edge, filters and vent
 loft([(-.04,0,-.093,.031,.055),(-.026,0,-.1,.057,.061),(.023,0,-.097,.074,.074),(.055,0,-.098,.063,.068),(.086,0,-.105,.021,.045),(.095,0,-.109,.008,.022)],satin,h,20,name='Respirator',power=.73)
 for j in [-1,1]:
  mount=axis((j*.061,-.128,.011),h,(R(-9),0,j*.81))
  for y,d,a in [(0,.075,rub),(-.015,.071,web),(-.026,.068,dark),(-.034,.061,satin)]:
   cyl((0,y,0),d,.015,a,mount,front,.002)
  for i in range(7):
   box((0,-.042,(i-3)*.006),(.038-abs(3-i)*.003,.002,.0031),ink,.0006,mount)
  for k in range(3):
   strip((j*.026,-.163,.049-k*.015),(j*.069,-.123,.052-k*.016),.003,.003,iron,h)
 for j in range(5):box((0,-.171,.004+j*.006),(.032,.009,.0026),dark,.001,h)
 # Optical bridge with miniature mechanical hardware
 for j in [-1,1]:
  for k in range(6):
   wire([(j*(.031+k*.014),-.125+.008*k,.144),(j*(.034+k*.012),-.104+k*.008,.224),(j*(.026+k*.012),-.05,.256-.003*k),(j*(.023+k*.013),.066,.268-.004*k)],.0012,ink,h)
  for u in range(4):
   wire([(j*.033,-.139+.008*u,.152+.018*u),(j*.072,-.116+.007*u,.152+.018*u),(j*.11,-.073+.004*u,.152+.018*u)],.0014,rub,h)
 box((0,-.139,.183),(.07,.018,.073),satin,.01,h,(-.19,0,0))
 for j in [-1,1]:
  rivet((j*.024,-.152,.19),.01,h)
  box((j*.013,-.16,.17),(.011,.02,.058),iron,.003,h)
 box((0,-.17,.152),(.042,.045,.035),rub,.006,h)
 cyl((0,-.173,.143),.024,.067,satin,h,side)
 bridge=axis((0,-.172,.142),h,name='Optical bridge')
 if not variant:
  box((0,-.014,-.02),(.172,.039,.021),satin,.006,bridge)
  for j in [-1,1]:
   for idx in [0,1]:
    x=j*(.034+.061*idx)
    a=axis((x,-.019+idx*.013,-.046),bridge,(0,0,j*(.05+idx*.39)))
    for y,d,L,ma in [(0,.065,.088,olive),(-.029,.068,.028,rub),(-.045,.057,.015,steel),(-.058,.062,.026,satin),(-.069,.059,.014,rub),(-.074,.052,.007,steel),(-.076,.047,.006,dark)]:
     cyl((0,y,0),d,L,ma,a,front,.0017)
    for k in range(18):
     t=k*tau/18
     box((sin(t)*.034,-.028,cos(t)*.034),(.003,.017,.003),web,.0006,a,(0,t,0))
    for y,rad in [(-.08,.024),(-.081,.02)]:ring((0,y,0),rad,.0012,steel if idx else iron,a,front)
    orb((0,-.08,0),(.041,.014,.041),goggle,a,n=40)
    orb((-.007,-.086,.007),(.007,.001,.004),ice,a)
    orb((.008,-.086,-.001),(.003,.001,.003),gas,a)
    box((0,-.02,.034),(.027,.042,.011),satin,.003,a)
    cyl((0,-.023,.045),.021,.017,iron,a)
   wire([(j*.08,-.01,-.014),(j*.098,.032,.01),(j*.067,.07,.017),(j*.08,.082,0)],.003,ink,bridge)
  box((0,-.04,-.017),(.036,.064,.031),olive,.004,bridge)
  rivet((0,-.075,-.015),.008,bridge,gas)
 else:
  box((0,-.163,.188),(.057,.033,.048),amber,.005,h)
  box((0,-.183,.188),(.043,.01,.014),lamp,.003,h)
 for j in [-1,1]:
  for i in range(90):
   t=r.uniform(-1.4,1.6);z=r.uniform(.143,.223)
   orb((.135*j*cos(t)*(1-3*max(0,z-.18)),.017+.155*sin(t)*(1-3*max(0,z-.18)),z),r.uniform(.0006,.0034),chrome,h,n=8)
 bridge.scale=(.89,.92,.91)
 return h,bridge
def grip(par,flaring=False):
 orb((0,0,0),(.1,.091,.132),dark,par)
 for j in range(4):
  z=-.04+.024*j
  orb((.001,-.036,z),(.087,.049,.03),web,par,(0,.05,0))
  orb((-.037,-.027,z),(.034,.057,.025),dark,par)
  orb((.032,-.041,z),(.025,.044,.026),rub,par)
 orb((-.045,-.012,.041),(.035,.073,.055),olive,par,rot=(0,.38,-.18))
 if flaring:
  cyl((0,-.017,.094),.037,.365,oxide,par)
  for z in [.075,.118,.21,.239,.27]:cyl((0,-.017,z),.041,.011,steel,par)
  cyl((0,-.017,.167),.038,.061,reflect,par)
  orb((0,-.017,.299),(.035,.035,.059),signal,par)
  orb((0,-.017,.298),(.031,.033,.051),xenon,par)
  flash=point((0,-.025,.334),28,scarlet,.086,par)
  return flash
def diver(parent,variant=0,flare=False):
 body=axis((0,0,1.03),parent,name='Spine')
 head,bridge=helmet(body,variant)
 cloth=khaki if variant else carbon
 loft([(-.167,0,.01,.145,.099),(-.1,0,.023,.171,.133),(.001,0,.013,.17,.127),(.05,0,.01,.164,.124),(.128,0,-.004,.175,.133),(.236,0,-.009,.204,.14),(.32,0,-.02,.22,.139),(.375,0,-.02,.229,.117),(.407,0,-.024,.185,.108),(.446,0,-.037,.089,.084)],cloth,body,36,.042,'Drysuit')
 # Harness plates, shoulder straps, buckles and stitching
 box((0,-.145,.202),(.337,.1,.318),web,.044,body,(-.05,0,0))
 box((0,-.205,.232),(.278,.039,.224),olive,.02,body,(-.08,0,0))
 for j in [-1,1]:
  wire([(j*.122,.112,.139),(j*.157,.082,.39),(j*.137,-.012,.421),(j*.145,-.117,.363),(j*.121,-.191,.303)],.034,web,body)
  strip((j*.125,-.198,.263),(j*.147,-.082,.414),.066,.028,olive,body)
  for i in range(5):
   box((j*(.126+i*.005),-.209+i*.016,.306+i*.017),(.061,.016,.012),web,.002,body,(-.48,0,0))
  box((j*.148,-.153,.373),(.064,.025,.048),satin,.006,body,(-.43,0,0))
  for k in [-1,1]:box((j*.146+k*.015,-.17,.376),(.004,.007,.036),steel,.001,body,(-.43,0,0))
 for i in range(5):
  for j in range(-3,4):
   box((j*.043,-.225,.112+i*.038),(.04,.019,.023),web,.003,body)
   box((j*.043,-.235,.12+i*.038),(.036,.002,.0011),olive,.0004,body)
 for j in [-1,0,1]:
  g=axis((j*.096,-.24,.119),body,(.05,.03*j,.06*j))
  box(Z,(.091,.08,.155),cloth,.018,g)
  for z in [-.047,.011,.055]:box((0,-.035,z),(.09,.019,.022),web,.003,g)
  box((0,-.05,.046),(.029,.014,.086),olive,.005,g)
  box((0,-.062,.02),(.036,.018,.033),satin,.006,g)
  rivet((0,-.073,.021),.014,g)
 box((.027,-.234,.301),(.143,.015,.051),rub,.004,body)
 mark((.027,-.243,.301),'K–07' if not variant else 'K–12',.04,reflect,body)
 for x in [-.075,-.052]:
  box((x,-.237,.301),(.017,.023,.042),amber,.002,body)
 # Communications
 radio=axis((-.167,-.176,.225),body,(-.2,0,-.31))
 box(Z,(.078,.064,.133),satin,.009,radio)
 box((0,-.035,.02),(.061,.013,.045),dark,.004,radio)
 for i in range(6):box((0,-.042,.004+i*.006),(.049,.003,.0024),iron,.001,radio)
 for j in [-1,1]:cyl((j*.022,0,.074),.017,.027,rub,radio)
 cyl((-.022,0,.154),.008,.15,dark,radio)
 orb((.02,-.033,.053),.007,gas,radio)
 wire([(-.181,-.181,.192),(-.181,-.224,.274),(-.149,-.217,.329),(-.141,-.182,.391),(-.154,-.04,.441),(-.134,.061,.524)],.008,ink,body)
 for i in range(33):cyl((-.173+.001*i,-.212,.209+i*.004),.016,.0028,rub,body)
 box((0,.152,.221),(.351,.175,.416),cloth,.063,body)
 for j in [-1,1]:
  box((j*.103,.226,.22),(.06,.067,.402),web,.019,body)
  box((j*.104,.262,.302),(.064,.012,.069),satin,.005,body)
 for k in range(6):box((0,.242,.087+k*.049),(.24,.019,.02),web,.004,body)
 mark((0,.264,.334),'RESCUE',.058,reflect,body,(pi/2,0,pi))
 for j in range(14):
  t=tau*j/14
  g=axis((sin(t)*.18,cos(t)*.139,-.018),body,(0,0,-t))
  box(Z,(.081,.07,.078),web,.012,g)
  box((0,.036,0),(.041,.011,.063),olive,.005,g)
 arms=[];legs=[]
 for j in [-1,1]:
  root=axis((j*.231,-.025,.337),body,name='Shoulder')
  link1,L=suit((0,0,0),(j*.031,0,-.305),.085,cloth,root)
  box((j*.082,.0,-.103),(.056,.14,.163),web,.024,root,(0,-j*.11,0))
  box((j*.111,0,-.103),(.011,.114,.088),rub,.005,root)
  box((j*.119,0,-.103),(.005,.016,.061),reflect,.002,root)
  box((j*.12,0,-.103),(.005,.064,.016),reflect,.002,root)
  elbow=axis((j*.031,0,-.305),root,name='Elbow')
  suit(Z,(0,0,-.265),.069,cloth,elbow)
  orb((0,.051,0),(.121,.07,.156),satin,elbow)
  cyl((0,0,-.226),.139,.042,web,elbow)
  cyl((0,0,-.251),.124,.017,rub,elbow)
  hand=axis((0,0,-.296),elbow,name='Glove')
  lit=grip(hand,flare and j==1)
  arms.append((root,elbow,hand,lit))
  hip=axis((j*.112,0,.91),parent,name='Hip')
  suit(Z,(j*.029,0,-.428),.111,cloth,hip,True)
  box((j*.098,-.007,-.208),(.098,.153,.178),web,.019,hip)
  for z in [-.143,-.264]:cyl((j*.013,0,z),.223,.032,web,hip)
  knee=axis((j*.029,0,-.428),hip,name='Knee')
  suit(Z,(0,0,-.389),.085,cloth,knee,True)
  orb((0,-.073,-.032),(.163,.097,.19),rub,knee)
  box((0,-.113,-.029),(.115,.041,.13),olive,.019,knee,(.15,0,0))
  for k in range(3):box((0,-.135,-.062+.029*k),(.081,.014,.009),dark,.003,knee)
  boot=axis((0,0,-.369),knee)
  box((0,-.054,-.031),(.153,.293,.122),rub,.043,boot)
  box((0,-.052,-.09),(.157,.303,.041),dark,.013,boot)
  for k in range(8):box((0,-.177+.036*k,-.11),(.152,.021,.012),satin,.003,boot)
  for k in range(5):box((0,-.087+.018*k,.009+.006*k),(.123,.011,.021),web,.003,boot)
  legs.append((hip,knee,boot))
 return body,head,bridge,arms,legs
def stance(d,stance=.1):
 body,head,bridge,arms,legs=d
 for i,(hip,knee,boot) in enumerate(legs):
  j=i*2-1;hip.rotation_euler=(-.17+j*.19,-j*.101,j*.1);knee.rotation_euler=(.34,0,0);boot.rotation_euler=(-.17-j*.19,0,0)
 for i,(root,elbow,hand,_) in enumerate(arms):
  j=i*2-1
  root.rotation_euler=(-stance,-j*.14,-j*.06);elbow.rotation_euler=(-.83,j*.23,0);hand.rotation_euler=(1.,0,0)
def run(d,root,start,length,offset,speed=3.4):
 body,head,bridge,arms,legs=d
 for i in range(length):
  f=start+i;a=tau*i/21;u=cos(a)
  move(root,f,(offset[0]+.018*sin(a),offset[1]-i*speed/30,offset[2]+.041*cos(2*a-.82)-.039))
  turn(body,f,(.243+.043*sin(2*a),.044*sin(a),-.17*cos(a)));turn(head,f,(-.098+.047*sin(2*a),0,.122*cos(a)))
  for n,(hip,knee,boot) in enumerate(legs):
   j=n*2-1;alpha=a+pi*n;# Plant the boot on the quay, then tuck the heel for recovery.
   ph=(alpha-.42)%tau
   if ph<=2.4: dy=-.477+ph/2.4*.944;dz=.91+root.location.z-.11
   else:
    frac=(ph-2.4)/(tau-2.4)
    dy=.467-.944*ease(frac)+.113*sin(frac*tau)
    dz=.91+root.location.z-.11-.39*sin(frac*pi)**1.3
   L=min(.794,m.hypot(dy,dz));gamma=m.acos((L*L-.428**2-.369**2)/(2*.428*.369))
   beta=atan2(dy,dz)-atan2(.369*sin(gamma),.428+.369*cos(gamma))
   turn(hip,f,(beta,-j*.031,j*.037));turn(knee,f,(gamma,0,0));turn(boot,f,(-gamma-beta+.57*max(0,sin(ph-2.41)),0,0))
   shoulder,fore,hand,light1=arms[n]
   turn(shoulder,f,(.035+.67*cos(alpha),-j*.18,-j*.14))
   turn(fore,f,(-1.37-.19*cos(alpha),.19*j,0));turn(hand,f,(1.34,j*.05,0))
