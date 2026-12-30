import bpy,sys,os,math
from mathutils import Vector,Matrix
from math import sin,cos,pi
sys.path.insert(0,os.path.dirname(__file__))
import kit as k
sc=bpy.context.scene
controller=next(o for o in sc.objects if 'Flight control' in o.name)
k.root=bpy.data.collections['HIDDEN RAVEN']
for idx,key in enumerate('white pearl orange black dark metal silver gold light ice ink glass red green amber'.split(),1):
    k.mat[key]=next(m for m in bpy.data.materials if m.name.startswith('%02d '%idx))
def paint(key,name,rgb,m,r,c):
    material=k.paint(key,name,rgb,m,r,c)
    shader=material.node_tree.nodes.get('Principled BSDF')
    if 'Thin Film Thickness' in shader.inputs:shader.inputs['Thin Film Thickness'].default_value=320
paint('raven','16   /   Raven   •   blue-black enamel',(.016,.033,.059),.66,.285,.32)
paint('crow','17   /   Raven   •   midnight',(.006,.011,.021),.48,.26,.29)
paint('quill','18   /   Raven   •   petrol blue',(.038,.102,.147),.68,.29,.31)
paint('edge','19   /   Raven   •   steel blue',(.104,.194,.246),.75,.24,.29)
def recolor(ob,key):
    ob.data.materials[0]=k.mat[key];ob.color=k.mat[key].diffuse_color
for ob in list(sc.objects):
    if not ob.active_material:continue
    name=ob.name;pos=ob.location;mt=ob.active_material
    if name.startswith(('Racing stripe','Nose sensor')):
        bpy.data.objects.remove(ob,do_unlink=True);continue
    if name.startswith('Navigation boom') and mt==k.mat['white']:recolor(ob,'quill')
    elif name.startswith('Shield') and pos.y < -5.82:
        recolor(ob,'crow' if pos.z<0 else 'raven')
    elif name.startswith(('Canted stabilizer','Turtledeck','Wing skin','Flight surface','Actuator shroud','Engine bearer','Shield')) and mt in (k.mat['white'],k.mat['pearl']):
        recolor(ob,'raven')
    elif name.startswith(('Livery   /   07','Kite','Fin bars')) and mt==k.mat['ink']:
        recolor(ob,'white')
    elif 'fore quadrants' in name or 'rear quadrants' in name:recolor(ob,'raven' if 'fore' in name else 'quill')
    elif name.startswith('Wing skin') and abs(pos.x)>6.05:recolor(ob,'crow')
    elif name.startswith('Elevon'):recolor(ob,'crow')
    elif name.startswith('Avionics') and pos.y<-4 and mt==k.mat['light']:recolor(ob,'amber')
    elif name.startswith('Avionics') and mt==k.mat['ink']:recolor(ob,'silver')
    if ob.type=='MESH' and pos.y < -6.2:
        # Upper and lower mandibles share a single curved taper.
        for p in ob.data.vertices:
            y=p.co.y+pos.y
            t=min(1,max(0,(-6.34-y)/3.11))
            p.co.z+=.24*sin(t*pi*.87)-.49*t**5
            p.co.x*=1+.09*t
        ob.data.update()
    if ob.type=='CURVE' and name.startswith('Chine seal'):bpy.data.objects.remove(ob,do_unlink=True)
org=set(sc.objects)
k.collection('08    Raven    /    Prow & sensors')
# Tapered ridged nose armor, stepped sensor recesses
stations=[(-9.635,.038,-.507,-.562),(-9.58,.104,-.349,-.548),(-9.446,.209,-.185,-.482),(-9.22,.37,.036,-.344),(-9.0,.51,.197,-.222),(-8.57,.625,.406,-.049),(-7.9,.765,.591,.069),(-7.3,.901,.691,.095),(-6.88,.953,.666,.04),(-6.41,.996,.591,-.066)]
def nose(y,w,top,low):
    points=[(0,top),(.23,top-.027),(.62,top*.77+low*.23),(.905,top*.41+low*.59),(1,low+.022),(.97,low-.014),(.46,low-.029)]
    return [(u*w,y,v) for u,v in points]+[(-u*w,y,v) for u,v in points[1:][::-1]]
noseplate=k.loft('Rostrum    /    curved upper shield',[nose(*row) for row in stations],'crow',.015,True)
noseplate.data.set_sharp_from_angle(angle=.46)
for side in (-1,1):
    k.line('Rostrum    /    parting line',[(side*w*.995,y,low+.015) for y,w,top,low in stations[2:]],.014,'edge')
    k.line('Rostrum    /    brow',[(side*w*.616,y,top*.77+low*.23) for y,w,top,low in stations[4:]],.017,'quill')
    def cheek(y,z,d):
        w=1.044+(y+5.83)*.182/1.73
        t=.56+(y+5.83)*.16/1.73
        return (side*(w*(1-.09*(z+.035)/(.65*t))+d),y,z)
    def plate(pts,offset,th,key):
        k.loft('Optical sensor    /    brow',[[cheek(y,z,off) for y,z in pts] for off in (offset-th,offset)],key,.009)
    plate([(-5.91,.274),(-5.58,.225),(-4.258,.32),(-4.857,.486),(-5.324,.462)],.088,.128,'quill')
    plate([(-5.74,.256),(-5.53,.24),(-4.592,.326),(-5.035,.353)],.099,.051,'gold')
    axis=Vector((side,-.124,.282)).normalized()
    c=Vector(cheek(-5.244,.142,.09))
    for r,d,m,h in [(.152,0,'black',.08),(.121,.04,'gold',.033),(.098,.063,'amber',.015),(.055,.074,'glass',.015)]:
        k.cyl('Optical sensor    /    iris',c+axis*d,r,h,m,axis,40,.006)
for ob in set(sc.objects)-org:
    ctr=sum((Vector(p) for p in ob.bound_box),Vector())/8
    ob.data.transform(Matrix.Translation(-ctr));ob.location+=ob.matrix_basis.to_3x3()@ctr
    ob.parent=controller
sc.frame_set(61)
cam=sc.camera;cam.data.lens=54;cam.data.shift_x=.001
sc.render.filepath='//Hidden Raven - Flight'
bpy.context.preferences.filepaths.save_version=0
sc.render.resolution_x=1280;sc.render.resolution_y=800
if sys.argv[-1]=='final':
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('outputs/Hidden Raven - Flight.blend'))
r=sc.render;r.image_settings.media_type='IMAGE';r.image_settings.file_format='PNG'
if sys.argv[-1]=='check':
    parts=[o for o in sc.objects if o.parent==controller and not o.name.startswith('Plasma')]
    exec(open('work/margins.py').read());sys.exit()
high=sys.argv[-1]=='final'
sc.cycles.samples=20 if high else 5;sc.cycles.adaptive_threshold=.049 if high else .092
r.resolution_x,r.resolution_y=(2240,1400) if high else (1024,640)
for f in ([61,132] if high else [61,92,132]):
    sc.frame_set(f)
    r.filepath=os.path.abspath(('outputs/Hidden Raven - '+('Approach' if f==61 else 'Departure')+'.png') if high else 'work/swept%d.png'%f)
    bpy.ops.render.render(write_still=True)
