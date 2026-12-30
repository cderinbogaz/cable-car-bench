font=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Black.ttf')
def stencil(body,center,width,fn,m='ink',slant=0,spacing=1):
    cu=bpy.data.curves.new(body,'FONT');cu.body=body;cu.font=font;cu.align_x='CENTER';cu.align_y='CENTER';cu.shear=slant;cu.space_character=spacing
    ob=k.link(bpy.data.objects.new(body,cu))
    dg=bpy.context.evaluated_depsgraph_get()
    me=bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob,do_unlink=True);bpy.data.curves.remove(cu)
    ob=k.link(bpy.data.objects.new('Livery   /   '+body,me));k.assign(ob,m)
    x=[v.co.x for v in me.vertices];y=[v.co.y for v in me.vertices];f=width/(max(x)-min(x))
    cx=(min(x)+max(x))/2;cy=(min(y)+max(y))/2
    for v in me.vertices:v.co=fn(center[0]+(v.co.x-cx)*f,center[1]+(v.co.y-cy)*f)
    me.update()
    return ob
for s,side in [(-1,'Port'),(1,'Starboard')]:
    collection('05    '+side+'    /    Livery & trim')
    def wing(x,y,z=0):return (s*x,y,.29-.054*(x-3)+z)
    def pad(pts,key,z=.06,b=.008):
        return panel('Wing hardpoint',pts,lambda x,y,d:wing(x,y,z+d),z-.029,key,b)
    def wtop(x,y):return wing(x if s==1 else 9.9-x,y,.051)
    stencil('07',(4.951,3.44),1.066,wtop,'ink',.17)
    def foil(x,y):return (s*(2.47+.43*(y-1)+.109),x if s==1 else 7.4-x,y)
    stencil('07',(3.67,2.44),.71,foil,'ink',.21)
    for i in range(3):
        def flank(a,b,d):return (s*(2.47+.43*(b-1)+.111+d),a,b)
        panel('Fin bars',[(2.61+i*.175,1.788),(2.705+i*.175,1.788),(3.043+i*.175,2.077),(2.95+i*.175,2.077)],flank,.02,'orange' if i==0 else 'ink',.002)
    for i in range(2):
        pad(cham(3.935,2.73+i*.687,.414,.59,.075),'metal',.073)
        pad(cham(3.935,2.73+i*.687,.36,.536,.07),'black',.086)
        for j in range(5):
            pad(rect(3.935,2.56+i*.687+j*.084,.307,.036),'pearl',.107,.004)
    for j in range(7):pad(rect(6.422,3.72+j*.078,.12,.031),'white',.05,.001)
    for x,y in [(4.36,1.22),(4.36,3.698),(4.09,3.678),(5.59,2.474),(5.59,3.957),(6.68,4.15),(6.68,3.63)]:
        cyl('Cam lock',wing(x,y,.045),.032,.018,'metal','Z',12,.004)
        cyl('Key',wing(x,y,.055),.014,.005,'black','Z',6)
    # dark cockpit cheeks with integrated systems
    def cheek(y,z,r=0):
        w,t,b=sample(body,y);h=t-.35*(t+.1)
        return (s*(w*(1-.09*(z+.035)/(h+.035))+r),y,z)
    def cp(pts,m,offset=.025,th=.045):
        return panel('Avionics',pts,lambda y,z,d:cheek(y,z,offset+d),th,m,.009)
    cp([(-5.77,.038),(-4.34,.038),(-4.17,.18),(-4.17,.334),(-5.61,.252)],'pearl')
    cp([(-5.736,.08),(-4.37,.08),(-4.208,.185),(-4.21,.28),(-5.55,.219)],'black',.047)
    for i in range(5):
        cp(rect(-4.775+i*.108,.182,.044,.134),'metal',.068)
    cp(rect(-5.181,.15,.575,.046),'light',.067)
    cp([(-4.037,.018),(-2.732,.018),(-2.712,.408),(-3.71,.368),(-4.03,.23)],'white',.046,.081)
    stencil('KESTREL',(-3.35,.204),.996,lambda y,z:cheek(y if s==1 else -6.7-y,z,.059),'ink',.13,1.15)
    for j in range(3):
        cp(rect(-6.602+j*.109,.134,.054,.133),'ink',.039)
    # secondary aft bridge
    box('Stabilizer rail',(s*.964,3.399,.902),(.116,2.98,.035),'orange',.012)
    for i in range(5):
        box('Thermal baffle',(s*.964,2.251+.164*i,.923),(.212,.073,.022),'dark',.004)
    # sensor array
    for a,b,r,key in [(5.32,5.86,.25,'black'),(5.86,6.12,.202,'metal'),(6.12,6.19,.146,'light')]:
        cyl('Vernier',(s*.731,(a+b)/2,-.178),r,b-a,key,bevel=.021)
    torus('Vernier collar',(s*.731,6.108,-.178),.18,.041,'dark')
    # lower chine
    beam=[]
    for y in [-8.84,-7.28,-5.83,-4.1,-2.64,-1.15]:
        w,t,b=sample(body,y)
        beam.append((s*(w*.986),y,-.126))
    line('Chine seal',beam,.034,'black')
    line('Nose sensor',[(s*.47,-8.9,-.12),(s*.565,-8.414,-.12)],.021,'light')
    # integrated airbrake ridge
    for i in range(2):
        box('Actuator',(s*(5.84+i*1.04),4.764+i*.10,.072-i*.056),(.138,.831,.127),'pearl',.036)
collection('06    Aft avionics')
box('Telemetry',(0,5.523,.078),(1.16,1.077,.639),'metal',.12)
box('Optical housing',(0,6.055,.05),(.933,.118,.413),'black',.061)
for i in range(7):box('Position lamp',(-.311+.104*i,6.129,.059),(.055,.036,.138),'amber' if i in [0,6] else 'light',.01)
for i in range(4):box('Field shaper',(0,5.365+i*.142,.472-i*.013),(.825,.094,.156),'dark',.018)
bpy.data.fonts.remove(font)
for s in [-1,1]:
    collection('06    Aft avionics')
    # Inboard flight group insignia, three swept feathers
    def inward(y,z,h):return (s*(2.47+.43*(z-1)-.106-h),y,z)
    panel('Kite  /  delta',[(2.69,1.918),(3.64,2.69),(4.27,2.9),(3.81,2.598),(4.43,2.586),(3.83,2.435)],inward,.03,'ink',.002)
    panel('Kite  /  wing',[(3.04,1.915),(3.91,2.385),(4.273,2.456),(3.908,2.216)],inward,.03,'orange',.002)
    panel('Kite  /  wing',[(3.21,1.868),(3.946,2.165),(3.821,1.975)],inward,.03,'ink',.002)
    # Keel cooling slots and wheel well covers
    def belly(x,y,z):return (s*x,y,sample(body,y)[2]+z)
    for ya,yb,width in [(-5.61,-4.19,.5),(-4,-2.701,.56),(-2.58,-1.21,.63),(-1,1.55,.86),(1.69,3.616,.88),(3.8,5.11,.72)]:
        pts=cham(width*.5+.041,(ya+yb)*.5,width,yb-ya,.129)
        panel('Keel   /   service door',pts,lambda x,y,z:belly(x,y,z+.141),.184,'dark',.026)
    for i in range(8):
        y=1.97+i*.194
        box('Keel   /   cooling slot',belly(.47,y,-.051),(.465,.085,.056),'black',.011,(.05,0,0))
    for i in range(3):
        cyl('Keel   /   maneuvering port',belly(.409,-.43+.55*i,-.07),.155,.1,'black','Z',bevel=.021)
        torus('Keel   /   thrust collar',belly(.409,-.43+.55*i,-.093),.148,.031,'metal','Z')
        cyl('Keel   /   gas valve',belly(.409,-.43+.55*i,-.122),.057,.02,'gold','Z',32,.004)
