import bpy,math,os
from mathutils import Vector,Quaternion
import kit as k
def lighting():
    s=k.sc
    k.collection('Lighting  •  Orbital studio',True)
    s.world=bpy.data.worlds.new('Low orbit')
    s.world.use_nodes=True
    w=s.world.node_tree
    b=w.nodes.get('Background')
    b.inputs[0].default_value=(.32,.42,.62,1);b.inputs[1].default_value=.36
    def area(name,pos,power,size,col,sy):
        d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='RECTANGLE';d.size=size;d.size_y=sy;d.color=col
        a=k.link(bpy.data.objects.new(name,d));a.location=pos;a.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    area('Solar key',(-6,-6,12),2500,7,(1,.9,.76),6)
    area('Reflected sky',(10,-3,5),1250,8,(.63,.81,1),3)
    area('Limb',(-2,11,4),2700,7,(.52,.74,1),2.4)
    area('Nose softbox',(1,-11,3),700,6,(1,.94,.88),2)
    s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.max_bounces=4;s.cycles.use_denoising=True
    s.render.resolution_x=1120;s.render.resolution_y=700;s.render.resolution_percentage=100
    s.view_settings.look='AgX - Medium High Contrast'
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
def camera(name,pos,target,lens=55,roll=0):
    d=bpy.data.cameras.new(name);d.lens=lens
    ob=k.link(bpy.data.objects.new(name,d));ob.location=pos;ob.rotation_euler=((Vector(target)-Vector(pos)).to_track_quat('-Z','Y') @ Quaternion((0,0,1),math.radians(roll))).to_euler()
    k.sc.camera=ob;return ob
def view(cam,center,dist):
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type!='VIEW_3D':continue
            a=area.spaces.active
            a.overlay.show_overlays=False
            a.shading.type='SOLID';a.shading.color_type='MATERIAL'
            a.shading.light='STUDIO';a.shading.show_cavity=True;a.shading.cavity_type='WORLD';a.shading.show_object_outline=False
            a.shading.background_type='VIEWPORT';a.shading.background_color=(.02,.03,.052)
            a.region_3d.view_perspective='PERSP';a.region_3d.view_rotation=cam.rotation_euler.to_quaternion();a.region_3d.view_location=center;a.region_3d.view_distance=dist
def space():
    s=k.sc; w=s.world.node_tree; nd=w.nodes;ln=w.links.new
    nd.get('Background').location=(-220,190)
    def new(tag,x,y):
        n=nd.new('ShaderNode'+tag);n.location=x,y;return n
    coord=new('TexCoord',-1120,-60);tex=new('TexImage',-819,-76)
    tex.image=bpy.data.images.load(os.path.abspath('work/orbit.png'));tex.image.pack()
    tex.extension='EXTEND';ln(coord.outputs['Window'],tex.inputs['Vector'])
    sky=new('Background',-220,-60);sky.inputs[1].default_value=1.5;ln(tex.outputs[0],sky.inputs[0])
    mix=new('MixShader',75,150);light=new('LightPath',-210,575)
    ln(light.outputs[0],mix.inputs[0]);ln(nd.get('Background').outputs[0],mix.inputs[1]);ln(sky.outputs[0],mix.inputs[2])
    out=nd.get('World Output');out.location=(380,150);ln(mix.outputs[0],out.inputs[0])
    g=bpy.data.node_groups.new('Optics   /   Ion bloom','CompositorNodeTree');s.compositing_node_group=g
    g.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    render=g.nodes.new('CompositorNodeRLayers');render.location=(-500,0)
    glow=g.nodes.new('CompositorNodeGlare');glow.location=(-190,0)
    for key,val in [('Type','Fog Glow'),('Quality','High'),('Strength',.55),('Threshold',1.7),('Size',.44)]: glow.inputs[key].default_value=val
    out=g.nodes.new('NodeGroupOutput');out.location=(180,0)
    g.links.new(render.outputs['Image'],glow.inputs[0]);g.links.new(glow.outputs[0],out.inputs[0])
