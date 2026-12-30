def airframe():
 craft=axis(name='LS-9 • Littoral rescue')
 hull=paint('Nonreflective epoxy',(.022,.028,.027),(.082,.098,.087),4,.341,.65,.18)
 faded=paint('Faded paint',(.05,.054,.047),(.29,.313,.309),4,.48,.39)
 smoked=mat('Armored glazing',(.004,.019,.029),.71,.109)
 # Elliptic fuselage station contours along the longitudinal datum
 stations=[(-3.869,.07,.08,-.32),(-3.82,.343,.22,-.321),(-3.665,.618,.355,-.27),(-3.46,.803,.444,-.217),(-3.22,.927,.55,-.147),(-2.95,1.014,.709,-.055),(-2.5,1.089,.931,.093),(-2.26,1.14,1.014,.137),(-1.98,1.16,1.056,.138),(-1.41,1.168,1.097,.125),(-.6,1.169,1.119,.129),(.15,1.169,1.122,.13),(1.52,1.139,1.112,.154),(2.05,1.076,1.064,.205),(2.48,.914,.84,.32),(3.25,.653,.627,.472),(3.83,.424,.43,.554),(4.12,.341,.319,.61)]
 def cross(R,u,extra=0):
  y,rx,rz,z=R;X=sin(u);Z=cos(u)
  return ((rx+extra)*m.copysign(abs(X)**.656,X),y,z+(rz+extra)*m.copysign(abs(Z)**.656,Z))
 def skin(rows,angs,a,extra=0,smooth=True):
  v=[cross(line,ang,extra) for line in rows for ang in angs];N=len(angs);f=[]
  for k in range(len(rows)-1):
   for i in range(N-1):
    j=k*N+i;f.append((j,j+1,j+N+1,j+N))
  g=mesh('Riveted fuselage',v,f,a)
  for face in g.polygons:face.use_smooth=smooth
  return add(g,Z,craft)
 angles=[i*tau/48 for i in range(49)]
 skin(stations,angles,hull)
 orb((0,-3.838,-.316),(.302,.081,.278),hull,craft)
 for idx in [2,4,7,9,10,12,13,14,15,16]:
  wire([cross(stations[idx],t,.004) for t in angles],.006,ink,craft,True)
  for t in angles[::2]:orb(cross(stations[idx],t,.007),.017,iron,craft,n=8)
 for j in [-1,1]:
  for idx in [0,1]:
   angs=[j*(.03+.823*i/12) for i in range(13)] if idx==0 else [j*(.921+.57*i/12) for i in range(13)]
   rr=stations[4:8] if idx==0 else stations[5:9]
   skin(rr,angs,smoked,.018,False)
   wire([cross(rr[0],t,.029) for t in angs]+[cross(v,angs[-1],.029) for v in rr[1:]]+[cross(rr[-1],t,.029) for t in angs[-2::-1]]+[cross(v,angs[0],.029) for v in rr[-2:0:-1]],.027,satin,craft,True)
  rod((j*.15,-3.255,.415),(j*.48,-2.788,.798),.021,satin,craft)
  rod((j*.11,-3.029,.645),(j*.736,-2.611,.847),.022,rub,craft)
  # Sliding side doors, two windows and service hatches
  for y,ly in [(-1.542,.964),(-.017,1.78),(1.376,.81)]:
   box((j*1.136,y,.041),(.101,ly,1.746),hull,.043,craft)
   box((j*1.195,y,.435),(.049,ly-.118,.766),rub,.019,craft)
   box((j*1.222,y,.437),(.022,ly-.185,.689),smoked,.009,craft)
   if ly>1:box((j*1.241,y,.439),(.016,.035,.712),satin,.004,craft)
   for z in [-.66,.858]:
    for m1 in range(9):
     rivet((j*1.19,y+(m1/8-.5)*(ly-.055),z),.021,craft,satin,side)
   box((j*1.201,y-ly*.3,-.082),(.073,.183,.044),satin,.013,craft)
  for z in [-.77,.935]:rod((j*1.211,-1,z),(j*1.211,2.11,z),.04,steel,craft)
  # Low-contrast unit markings and orange tail band
  mark((j*1.2,-.001,-.321),'COAST   RESCUE',.182,reflect,craft,(pi/2,0,j*pi/2))
  mark((j*1.2,-1.466,-.311),'09',.39,faded,craft,(pi/2,0,j*pi/2))
  box((j*1.2,1.362,-.338),(.016,.51,.129),reflect,.004,craft)
  box((j*1.201,1.362,-.338),(.016,.129,.51),reflect,.004,craft)
  # Engine pods, fan intake, cowling ribs and exhaust
  orb((j*.764,.219,1.2),(.912,3.631,.826),hull,craft)
  cyl((j*.793,-.978,1.203),.768,1.119,satin,craft,front,.096,44)
  cyl((j*.793,-1.547,1.203),.621,.055,dark,craft,front)
  ring((j*.793,-1.569,1.203),.315,.029,steel,craft,front)
  for v in range(23):
   t=tau*v/23
   box((j*.793+.192*sin(t),-1.583,1.203+.192*cos(t)),(.012,.052,.224),iron,.003,craft,(.05,t,.49))
  cyl((j*.793,-1.61,1.203),.166,.126,iron,craft,front,k=.54)
  for y in [1.147,1.356,1.55,1.88]:
   cyl((j*.861,y,1.288),.589,.432,iron,craft,(pi/2,.0,-j*.104),.037,40)
  cyl((j*.861,2.11,1.288),.515,.013,dark,craft,front)
  for v in range(13):
   box((j*1.184,.679+.046*v,1.18),(.037,.019,.283),satin,.005,craft,(.19,0,0))
  # External tanks and geared rear undercarriage
  orb((j*1.159,1.16,-.538),(.7,2.774,.711),hull,craft,n=40)
  for k in range(3):
   box((j*1.453,.84+k*.314,-.507),(.112,.273,.223),satin,.023,craft)
  for y in [.349,1.004]:
   rod((j*1.291,y,-.638),(j*1.411,.85,-1.173),.096,steel,craft)
   rod((j*.881,y,-.744),(j*1.411,.85,-1.173),.075,satin,craft)
  for y,x,z,rad in [(.851,1.431,-1.205,.213),(-2.73,.088,-1.285,.161)]:
   ring((j*x,y,z),rad,.093,dark,craft,side)
   cyl((j*x,y,z),rad*1.49,.184,iron,craft,side)
   cyl((j*(x+.095),y,z),rad,.053,satin,craft,side)
   rivet((j*(x+.125),y,z),.065,craft)
  rod((j*.112,-2.649,-.652),(j*.067,-2.741,-1.31),.078,steel,craft)
  rod((j*.762,-2.861,-.482),(j*.821,-3.675,-.831),.019,iron,craft)
  orb((j*1.49,.616,-.51),.118,signal if j<0 else gas,craft)
  point((j*1.596,.616,-.51),6,scarlet if j<0 else (.02,1,.48),.051,craft)
 # FLIR gimbal and lamps
 box((0,-3.276,-.632),(.47,.456,.18),iron,.047,craft)
 orb((0,-3.269,-.853),.479,satin,craft)
 for j in [-1,1]:
  cyl((j*.091,-3.461,-.874),.154,.111,steel,craft,front)
  cyl((j*.091,-3.522,-.874),.136,.016,blueglass,craft,front)
  for k in [-1,1]:
   orb((j*.614+k*.083,-3.627,-.277),(.121,.085,.118),xenon,craft)
  point((j*.617,-3.711,-.269),15,(.59,.78,1),.09,craft)
 # Tapered boom and fin
 boom=axis((0,3.23,.468),craft,(R(-82),0,0))
 cyl((0,0,3.48),1.03,6.96,hull,boom,k=.319)
 for z in [.41,.73,2.15,3.64,4.63,4.92,5.7,6.09,6.38]:
  cyl((0,0,z),1.047-.1*z,.21 if z>4.4 and z<5 else .04,amber if 4.4<z<5 else satin,boom)
 for j in [-1,1]:
  fin=[(0,9.38,1.13),(0,10.13,1.19),(0,11.21,3.42),(0,10.66,3.341)]
  box((0,10.249,2.235),(.231,.769,2.844),hull,.057,craft,(R(-29),0,0))
  box((0,9.117,1.11),(3.62,.72,.104),hull,.043,craft,(.018,0,.018))
  orb((j*1.774,9.067,1.14),.103,signal,craft)
 orb((0,10.986,3.421),.157,signal,craft)
 tail=axis((.213,10.62,2.812),craft)
 cyl(Z,.302,.792,iron,tail,side)
 for i in range(4):
  a=axis((.273,0,0),tail,(i*pi/2,0,0))
  box((0,0,.837),(.058,.149,1.59),satin,.016,a)
  box((0,0,1.524),(.06,.164,.086),reflect,.004,a)
 # rotor mast and bearings
 for z,d,h,a in [(1.2,1.301,.726,hull),(1.55,.783,.23,satin),(1.79,.239,.631,steel),(1.811,.61,.101,iron),(2.014,.652,.176,iron),(2.149,.233,.108,satin)]:
  cyl((0,0,z),d,h,a,craft,w=.017)
 hub=axis((0,0,2.033),craft)
 for i in range(4):
  a=axis(Z,hub,(0,0,i*pi/2))
  rod((0,0,-.09),(1.234,0,0),.146,iron,a);rod((.237,-.19,-.249),(.768,-.07,0),.042,steel,a)
  box((.738,0,.003),(.563,.211,.115),satin,.024,a)
  for x in [.583,.714,.856]:cyl((x,0,.068),.068,.061,steel,a)
  box((4.211,-.021,.015),(6.561,.374,.074),night,.031,a,(.066,-.009,.006))
  box((7.421,0,.044),(.183,.379,.078),amber,.007,a)
  box((7.59,-.052,.023),(.218,.362,.074),satin,.02,a,(.11,0,-.371))
 # winch and searchlight
 box((1.253,-.432,1.061),(.682,.394,.223),iron,.042,craft)
 cyl((1.681,-.432,1.075),.279,.438,steel,craft,front)
 box((1.781,-.432,1.036),(.224,.223,.299),satin,.025,craft)
 beam=axis((.669,-1.49,-.98),craft)
 cyl(Z,.413,.298,iron,beam)
 cyl((0,0,-.159),.34,.047,xenon,beam)
 torch=light((0,0,-.224),(0,0,-10),5200,(.75,.891,1),.145,beam,'SPOT')
 torch.data.spot_blend=.48;torch.data.spot_size=.61
 point((0,0,-.231),38,cold,.115,beam)
 return craft,hub,tail,beam
