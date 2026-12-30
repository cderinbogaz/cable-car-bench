from mathutils import Quaternion
from math import radians as rad
from bpy_extras.object_utils import world_to_camera_view
sc.frame_start=1;sc.frame_end=180;sc.render.fps=24
sc.sync_mode='FRAME_DROP'
sc.name='Kestrel   |   Low orbit'
# Local part origins for editing
parts=list(k.root.all_objects)
controller=k.link(bpy.data.objects.new('KESTREL   •   Flight control',None))
controller.empty_display_type='ARROWS';controller.empty_display_size=2.25
sc.collection.objects.link(controller);k.active.objects.unlink(controller)
for ob in parts:
    center=sum([Vector(c) for c in ob.bound_box],Vector())/8
    if center.length>.005 and ob.data.users==1:
        ob.data.transform(Matrix.Translation(-center))
        ob.location+=ob.matrix_basis.to_3x3()@center
    ob.parent=controller
def follow(ob):
    constraint=ob.constraints.new('COPY_LOCATION')
    constraint.target=controller;constraint.use_offset=True
for ob in sc.objects:
    if ob.type=='LIGHT':follow(ob)
for ob in [a,b]:follow(ob)
cam=look.camera('FLYBY   /   Follow camera',(22,-19,14),(1,-.21,.94),55)
follow(cam);cam.data.passepartout_alpha=1
sc.camera=cam
# Camera coordinates, framing, lens roll, ship bank
poses=[(1,(21,-72,16),(-9,0,-4),-9,-20),
       (25,(22,-44,14),(-3.25,0,-1.8),-9,-12),
       (45,(22,-28,13),(.03,-.25,.2),-8,-4),
       (61,(22.55,-19.7,14.34),(1.18,-.18,1.1),-6,0),
       (78,(29.33,-10,12),(1.36,-.93,.57),-2,11),
       (94,(34.7,1,9),(0,-.69,-.60),3,22),
       (112,(26,17,8),(-.43,-.47,-.55),1,13),
       (132,(14.5,25,10.5),(-.67,.5,-.34),-5,0),
       (148,(7,32,11),(-.45,.22,-.35),-10,-16),
       (161,(5,53,10),(-2,-.39,-2),-14,-29),
       (180,(6,139,8),(-14,-.3,-13),-15,-42)]
def key(o,tag,frame):
    o.keyframe_insert(data_path=tag,frame=frame)
def smooth(arr,f):
    for j in range(len(arr)-1):
        if arr[j+1][0]>=f:break
    a,b=arr[j:j+2];u=arr[max(0,j-1)];v=arr[min(j+2,len(arr)-1)];h=b[0]-a[0];t=(f-a[0])/h
    return [a[i]*((2*t+1)*(t-1)**2)+b[i]*((3-2*t)*t*t)+((b[i]-u[i])*((1-t)/(b[0]-u[0]))-(v[i]-a[i])*(t/(v[0]-a[0])))*(h*t*(1-t)) for i in range(1,len(a))]
poses=[(f,Vector(pos),Vector(tgt),roll,bank) for f,pos,tgt,roll,bank in poses]
for f in sorted(set(list(range(1,181,3))+[x[0] for x in poses])):
    pos,tgt,roll,bank=smooth(poses,f)
    t=(f-61)/24
    controller.location=(0,-17*t-max(0,t-3.45)**3*26,0)
    controller.rotation_euler=(0,rad(bank),0)
    cam.location=pos
    cam.rotation_euler=((tgt-pos).to_track_quat('-Z','Y') @ Quaternion((0,0,1),rad(roll))).to_euler('XYZ',cam.rotation_euler)
    for ob in [controller,cam]:
        for tag in ['location','rotation_euler']:key(ob,tag,f)
for f,name in [(1,'APPROACH'),(61,'INTERCEPT'),(94,'BANK'),(132,'DRIVES'),(151,'BOOST')]:
    sc.timeline_markers.new(name,frame=f)
# Distant sky drifts behind the chase camera
w=sc.world.node_tree
tex=next(i for i in w.nodes if i.type=='TEX_IMAGE')
coord=next(i for i in w.nodes if i.type=='TEX_COORD');coord.location=(-1510,0)
move=w.nodes.new('ShaderNodeMapping');move.location=(-1210,0)
w.links.new(coord.outputs['Window'],move.inputs[0]);w.links.new(move.outputs[0],tex.inputs[0])
move.inputs['Scale'].default_value=(.878,.878,1)
for f,ofs in [(1,(.119,.119,0)),(61,(.083,.077,0)),(132,(.029,.035,0)),(180,(.002,.002,0))]:
    move.inputs['Location'].default_value=ofs;key(move.inputs['Location'],'default_value',f)
# Additive exhaust with longitudinal falloff
collection('07    Ion trails')
def jet(keyname,color,width):
    m=bpy.data.materials.new('Ion trail   /   '+keyname);m.use_nodes=True;m.diffuse_color=(*color,1)
    g=m.node_tree;g.nodes.clear()
    def add(t,x,y):
        n=g.nodes.new('ShaderNode'+t);n.location=(x,y);return n
    ln=g.links.new
    coord=add('TexCoord',-970,20);sep=add('SeparateXYZ',-730,20)
    ln(coord.outputs[0],sep.inputs[0])
    fall=add('Math',-530,20);fall.operation='SUBTRACT';fall.inputs[0].default_value=1;ln(sep.outputs[2],fall.inputs[1])
    power=add('Math',-310,20);power.operation='POWER';power.inputs[1].default_value=2;ln(fall.outputs[0],power.inputs[0])
    gain=add('Math',-100,20);gain.operation='MULTIPLY';ln(power.outputs[0],gain.inputs[0])
    em=add('Emission',120,20);em.inputs[0].default_value=(*color,1);ln(gain.outputs[0],em.inputs[1])
    tr=add('BsdfTransparent',120,230);mix=add('AddShader',355,20)
    ln(tr.outputs[0],mix.inputs[0]);ln(em.outputs[0],mix.inputs[1]);output=add('OutputMaterial',573,20);ln(mix.outputs[0],output.inputs[0])
    jets=[]
    for side in [-1,1]:
        ob=loft('Plasma   /   '+keyname,[[(r*width*cos(j*pi/24),r*width*sin(j*pi/24),z) for j in range(48)] for z,r in [(0,.81),(.09,1),(.38,.72),(1,.035)]],m,0,True)
        ob.location=(side*2.5,6.85,.15);ob.rotation_euler.x=-pi/2;ob.parent=controller;ob.visible_shadow=False;ob.visible_diffuse=False;ob.visible_glossy=False
        jets.append(ob)
    for f,length,intensity in [(1,.15,0),(88,.15,0),(112,1.75,.34),(132,1.38,.32),(141,1.42,.35),(150,4.78,1.45),(162,9,2.24),(180,14,2.6)]:
        gain.inputs[1].default_value=intensity*(2.4 if width<.5 else .62)
        key(gain.inputs[1],'default_value',f)
        for ob in jets:
            ob.scale.z=length*(.77 if width<.5 else 1)
            key(ob,'scale',f)
jet('Plume',(.018,.353,1),.694);jet('Core',(.182,.8,1),.404)
sc.frame_set(61)
sc.render.filepath='//Kestrel-Flight'
sc.render.resolution_x=1280;sc.render.resolution_y=800
sc.cycles.use_denoising=True;sc.cycles.samples=8;sc.cycles.max_bounces=3
sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.08
sc.render.use_persistent_data=True
sc.render.image_settings.media_type='VIDEO';sc.render.image_settings.file_format='FFMPEG'
sc.render.ffmpeg.format='MPEG4';sc.render.ffmpeg.codec='H264';sc.render.ffmpeg.constant_rate_factor='HIGH'
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.light='STUDIO';sp.shading.studio_light='paint.sl'
            sp.shading.show_specular_highlight=True
            sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=8
            sp.clip_end=2000
bpy.context.view_layer.objects.active=controller
sc.frame_set(61)
mode=sys.argv[-1]
if mode=="margins":exec(open("work/margins.py").read());sys.exit()
if mode=='final':
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('outputs/Kestrel 07.blend'))
sc.render.image_settings.media_type='IMAGE';sc.render.image_settings.file_format='PNG'
if mode=='final':
    frames=[61,132];sc.cycles.samples=24;sc.cycles.adaptive_threshold=.043
    sc.render.resolution_x=2240;sc.render.resolution_y=1400
else:
    frames=[1,28,45,61,78,94,112,132,149,160,180];sc.cycles.samples=3
    sc.render.resolution_x=640;sc.render.resolution_y=400
for f in frames:
    sc.frame_set(f)
    sc.render.filepath=os.path.abspath(('outputs/'+('Kestrel 07' if f==61 else 'Kestrel 07 - Engines')+'.png') if mode=='final' else ('work/flight%03d.png'%f))
    bpy.ops.render.render(write_still=True)
