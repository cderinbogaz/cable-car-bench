import bpy as b, math as m, random as r,os
from mathutils import Vector as V
from math import pi,sin,cos
r.seed(39)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.render.engine='CYCLES';s.cycles.samples=10;s.cycles.max_bounces=3;s.cycles.use_denoising=True
s.render.resolution_x=810;s.render.resolution_y=1440;s.render.fps=12;s.frame_end=312
s.world=b.data.worlds.new('Midnight');s.world.color=(.003,.004,.009)
s.view_settings.look='AgX - Medium High Contrast'
def mat(c,metal=0,e=0):
 a=b.data.materials.new(str(c));a.use_nodes=True;p=a.node_tree.nodes.get('Principled BSDF');p.inputs[0].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=.35;p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=e;return a
black=mat((.013,.017,.022),.35);steel=mat((.19,.22,.26),.85);white=mat((.67,.68,.68));red=mat((.64,.016,.004),.4);glow=mat((1,.036,.004),0,4);ice=mat((.48,.83,1),0,4);dust=mat((.95,.58,.3),0,1.4);dark=mat((.032,.043,.064));gold=mat((.75,.34,.055),.8)
cache={}
def obj(kind,pos,d,a,bev=0,rot=(0,0,0),parent=None):
 k=(kind,d,a,bev)
 if k in cache:
  o=b.data.objects.new(kind,cache[k]);s.collection.objects.link(o)
 else:
  if kind=='box':b.ops.mesh.primitive_cube_add(size=1)
  elif kind=='disc':b.ops.mesh.primitive_cylinder_add(vertices=64,radius=.5,depth=1)
  else:b.ops.mesh.primitive_ico_sphere_add(subdivisions=int(kind),radius=.5)
  o=b.context.object
  for v in o.data.vertices:v.co=V([v.co[i]*d[i] for i in range(3)])
  if kind in ('4','5','6'):
   for p in o.data.polygons:p.use_smooth=True
  o.data.materials.append(a);cache[k]=o.data
 o.location=pos;o.rotation_euler=rot;o.parent=parent
 if bev:
  h=o.modifiers.new('Machined edges','BEVEL');h.width=bev;h.segments=3;h.harden_normals=True
 return o
def box(*args,**kw):return obj('box',*args,**kw)
def axis(pos,parent=None):
 o=b.data.objects.new('Axis',None);s.collection.objects.link(o);o.location=pos;o.parent=parent;return o
def key(o,prop,f,val):setattr(o,prop,val);o.keyframe_insert(data_path=prop,frame=f)
def label(t,pos,size,a,parent=None):
 c=b.data.curves.new(t,'FONT');c.body=t;c.align_x='CENTER';c.align_y='CENTER';c.size=size;c.materials.append(a);o=b.data.objects.new(t,c);s.collection.objects.link(o);o.location=pos;o.rotation_euler.x=pi/2;o.parent=parent;return o
def light(pos,target,power,color,size):
 l=b.data.lights.new('Softbox','AREA');l.energy=power;l.color=color;l.shape='DISK';l.size=size;o=b.data.objects.new('Light',l);s.collection.objects.link(o);o.location=pos;o.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
cool=(.36,.62,1);warm=(1,.085,.018)
s.world.use_nodes=True;s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.003,.006,.025,1)
s.render.fps=30;s.render.resolution_x=864;s.render.resolution_y=1536;s.cycles.samples=9;s.frame_end=780
cam=b.data.cameras.new('Prime');c=b.data.objects.new('Camera',cam);s.collection.objects.link(c);s.camera=c;cam.lens=44;cam.dof.use_dof=True;cam.dof.aperture_fstop=1.2
def shot(f,p,t,stop=1.2):
 v=V(t)-V(p);key(c,'location',f,p);key(c,'rotation_euler',f,v.to_track_quat('-Z','Y').to_euler());key(cam.dof,'focus_distance',f,v.length);key(cam.dof,'aperture_fstop',f,stop)
def save(name,tests):
 for a in b.data.actions:
  for fc in a.layers[0].strips[0].channelbag(a.slots[0]).fcurves:
   for pt in fc.keyframe_points:pt.interpolation='LINEAR'
 b.ops.wm.save_as_mainfile(filepath=os.path.abspath(name+'.blend'),compress=True)
 s.render.resolution_percentage=30;s.cycles.samples=3
 for f in tests:
  s.frame_set(f);s.render.filepath='/tmp/moon%d.png'%f;b.ops.render.render(write_still=True)
amber=mat((1,.15,.013),0,5);blue=mat((.02,.64,1),0,5);shell=mat((.87,.8,.65),.25);orange=mat((.98,.076,.004),.23)
def robot(p,scale):
 root=axis(p);root.scale=(scale,)*3
 head=axis((0,0,1.07),root)
 def block(p,d,a,w,par=head):return box(p,d,a,w,parent=par)
 block((0,0,0),(1.45,.91,1.01),shell,.26)
 block((0,-.315,0),(1.28,.42,.82),black,.2)
 for sign in [-1,1]:
  eye=block((sign*.236,-.538,.028),(.099,.035,.314),blue,.017)
  for f in [28,92,158,225,305]:
   for df,h in [(-3,1),(0,.09),(3,1)]:key(eye,'scale',f+df,(1,1,h))
  obj('disc',(sign*.733,0,0),(.48,.48,.105),orange,.03,(0,pi/2,0),head)
  obj('disc',(sign*.793,0,0),(.29,.29,.025),steel,.01,(0,pi/2,0),head)
  block((sign*.408,-.037,.33),(.22,.4,.44),shell,.1,root)
  block((sign*.21,-.06,.012),(.337,.5,.18),black,.066,root)
 block((0,0,.36),(.74,.61,.63),shell,.15,root)
 block((0,-.312,.33),(.37,.04,.177),orange,.02,root)
 label('01',(0,-.337,.33),.15,white,root)
 block((.43,0,.605),(.034,.034,.38),steel,.01)
 obj('4',(.43,0,.819),(.151,)*3,amber,parent=head)
 return root,head
