import bpy,bmesh, math, os
from math import pi,cos,sin
from mathutils import Vector,Matrix,Quaternion
D=bpy.data
sc=bpy.context.scene
mat={}
def paint(tag,name,col,metal=0,rough=.32,coat=.14,emit=0,texture=False):
    t=D.materials.new(name)
    t.use_nodes=True
    mat[tag]=t
    t.diffuse_color=(*col,1);t.metallic=metal;t.roughness=rough
    tree=t.node_tree
    p=tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*col,1)
    p.inputs['Metallic'].default_value=metal
    p.inputs['Roughness'].default_value=rough
    p.inputs['Coat Weight'].default_value=coat
    p.inputs['Coat Roughness'].default_value=.18
    if emit:
        p.inputs['Emission Color'].default_value=(*col,1)
        p.inputs['Emission Strength'].default_value=emit
    if texture:
        coord=tree.nodes.new('ShaderNodeTexCoord');coord.location=(-920,80)
        noise=tree.nodes.new('ShaderNodeTexNoise');noise.location=(-710,80)
        noise.inputs['Scale'].default_value=12 if metal>.5 else 30
        noise.inputs['Detail'].default_value=3
        tree.links.new(coord.outputs['Object'],noise.inputs['Vector'])
        ramp=tree.nodes.new('ShaderNodeMapRange');ramp.location=(-400,80)
        ramp.inputs['To Min'].default_value=rough-.10
        ramp.inputs['To Max'].default_value=rough+.105
        tree.links.new(noise.outputs['Fac'],ramp.inputs['Value'])
        tree.links.new(ramp.outputs['Result'],p.inputs['Roughness'])
    return t
def palette():
    paint('white','01   /   Alabaster     •     thermal enamel',(.765,.778,.755),.25,.275,.26,texture=True)
    paint('pearl','02   /   Porcelain     •     cool ash',(.435,.492,.527),.4,.315,texture=True)
    paint('orange','03   /   Signal     •     vermilion',(1.0,.102,.012),.19,.265,.32,texture=True)
    paint('black','04   /   Carbon     •     ablative shield',(.009,.014,.022),.19,.45)
    paint('dark','05   /   Wolfram     •     graphite blue',(.047,.068,.094),.67,.34,texture=True)
    paint('metal','06   /   Titanium     •     brushed',(.205,.25,.309),.84,.30,texture=True)
    paint('silver','07   /   Duplex     •     machined',(.56,.63,.68),.84,.225)
    paint('gold','08   /   Zircon     •     warm bronze',(.68,.313,.078),.75,.243)
    paint('light','09   /   Ion     •     arc blue',(.022,.61,1.0),.22,.18,emit=5.0)
    paint('ice','10   /   Ion     •     core',(.42,.9,1),.14,.2,emit=11)
    paint('ink','11   /   Graphite     •     insignia',(.012,.021,.038),.04,.59,0)
    paint('glass','12   /   Polarised     •     blue quartz',(.013,.070,.132),.74,.125,.65)
    paint('red','13   /   Port     •     ruby',(1,.01,.002),.2,.17,emit=6)
    paint('green','14   /   Starboard     •     jade',(.012,1,.37),.2,.17,emit=6)
    paint('amber','15   /   Standby     •     amber',(1,.2,.012),.25,.23,emit=3)
def setup():
    global root
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global sc
    sc=bpy.context.scene
    palette()
    root=D.collections.new('KESTREL    /    07')
    sc.collection.children.link(root)
    collection('01    Airframe')
def collection(name,studio=False):
    global active
    active=D.collections.get(name)
    if not active:
        active=D.collections.new(name)
        (sc.collection if studio else root).children.link(active)
    return active
def link(o):
    active.objects.link(o)
    return o
def assign(o, key):
    if key is not None:
        material=mat[key] if isinstance(key,str) else key
        o.data.materials.append(material)
        o.color=material.diffuse_color
def finish(o,bevel=0,smooth=False):
    if smooth:
        for p in o.data.polygons:p.use_smooth=True
    if bevel:
        b=o.modifiers.new('Machined edges','BEVEL')
        b.width=bevel;b.segments=3;b.limit_method='ANGLE';b.angle_limit=.42
        b.harden_normals=True
        b.use_clamp_overlap=True
        if not smooth:
            w=o.modifiers.new('Face normals','WEIGHTED_NORMAL');w.keep_sharp=True;w.weight=50
    return o
def mesh(name,verts,faces,mat,bevel=0,smooth=False):
    me=D.meshes.new(name)
    me.from_pydata(verts,[],faces)
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bm.to_mesh(me);bm.free()
    me.update()
    o=link(D.objects.new(name,me))
    assign(o,mat)
    return finish(o,bevel,smooth)
def box(name,center,size,mat,bevel=0,rot=(0,0,0)):
    a,b,c=[s/2 for s in size]
    o=mesh(name,[(i*a,j*b,k*c) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat,bevel)
    o.location=center;o.rotation_euler=rot;return o
def orient(o,center,axis):
    o.location=center
    if isinstance(axis,str):
        o.rotation_euler={'Z':(0,0,0),'Y':(-pi/2,0,0),'X':(0,pi/2,0)}[axis.upper()]
    else:
        o.rotation_mode='QUATERNION';o.rotation_quaternion=Vector(axis).to_track_quat('Z','Y')
    return o
def cyl(name,center,radius,depth,mat,axis='Y',n=64,bevel=0):
    v=[(radius*cos(2*pi*i/n),radius*sin(2*pi*i/n),k*depth/2) for k in (-1,1) for i in range(n)]
    f=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    f.extend([tuple(reversed(range(n))),tuple(range(n,n*2))])
    o=mesh(name,v,f,mat,bevel)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return orient(o,center,axis)
def torus(name,center,major,minor,mat,axis='Y',n=64,m=10):
    v=[((major+minor*cos(2*pi*j/m))*cos(2*pi*i/n),(major+minor*cos(2*pi*j/m))*sin(2*pi*i/n),minor*sin(2*pi*j/m)) for i in range(n) for j in range(m)]
    f=[(i*m+j,i*m+(j+1)%m,((i+1)%n)*m+(j+1)%m,((i+1)%n)*m+j) for i in range(n) for j in range(m)]
    return orient(mesh(name,v,f,mat,0,True),center,axis)
def loft(name,loops,mat,bevel=0,smooth=False):
    n=len(loops[0]);k=len(loops)-1
    f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(k) for j in range(n)]
    f.extend([list(reversed(range(n))),list(range(n*k,n*(k+1)))])
    return mesh(name,[p for u in loops for p in u],f,mat,bevel,smooth)
def line(name,pts,r,key,cyclic=False):
    cu=D.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=2
    spline=cu.splines.new('POLY');spline.points.add(len(pts)-1);spline.use_cyclic_u=cyclic
    for p,v in zip(spline.points,pts):p.co=(*v,1)
    cu.use_fill_caps=True
    o=link(D.objects.new(name,cu));assign(o,key)
    return o
def strut(name,p,q,r,key,bevel=0,n=24):
    a,b=Vector(p),Vector(q)
    return cyl(name,(a+b)*.5,r,(a-b).length,key,b-a,n,bevel)
