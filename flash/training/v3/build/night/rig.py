import bpy as b, bmesh, math as m, random as r,os,sys
from mathutils import Vector as V, Matrix
from math import pi,sin,cos,radians as R
from functools import lru_cache
r.seed(407)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.max_bounces=3;s.cycles.use_denoising=True
s.world=b.data.worlds.new('Blue hour');s.world.use_nodes=True;s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.009,.016,.028,1)
s.render.fps=30;s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=100;s.render.image_settings.color_mode='RGB'
s.view_settings.look='AgX - Medium High Contrast'
s.render.film_transparent=False
def mat(name,rgb,metal=0,rough=.36,e=0,bump=0):
 a=b.data.materials.new(name);a.use_nodes=True;n=a.node_tree;p=n.nodes.get('Principled BSDF')
 for key,val in [('Base Color',(*rgb,1)),('Metallic',metal),('Roughness',rough),('Emission Color',(*rgb,1)),('Emission Strength',e)]:p.inputs[key].default_value=val
 if bump:
  noise=n.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=85;noise.inputs['Detail'].default_value=3
  tex=n.nodes.new('ShaderNodeTexCoord');n.links.new(tex.outputs['Object'],noise.inputs['Vector'])
  bm=n.nodes.new('ShaderNodeBump');bm.inputs['Strength'].default_value=bump;bm.inputs['Distance'].default_value=.003
  n.links.new(noise.outputs[0],bm.inputs['Height']);n.links.new(bm.outputs[0],p.inputs['Normal'])
  v=n.nodes.new('ShaderNodeMapRange');v.inputs[3].default_value=rough-.18;v.inputs[4].default_value=rough+.18
  n.links.new(noise.outputs[0],v.inputs[0]);n.links.new(v.outputs[0],p.inputs['Roughness'])
 return a
ink=mat('Rubber',(.009,.012,.017),0,.52,bump=.23);steel=mat('Gunmetal',(.155,.195,.22),.88,.3,bump=.09)
iron=mat('Anodized blue',(.033,.056,.073),.66,.37,bump=.1)
chrome=mat('Brushed alloy',(.52,.58,.61),.92,.27,bump=.1)
enamel=mat('Bone lacquer',(.86,.789,.61),.19,.33,bump=.09)
orange=mat('Rescue enamel',(.95,.124,.009),.25,.29,bump=.16)
gold=mat('Brass',(.84,.413,.083),.83,.29,bump=.3);red=mat('Vermilion',(.53,.022,.008),.28)
glass=mat('Black oxide',(.004,.009,.013),.42,.21)
led=mat('Cyan beam',(.018,.75,1),0,.27,5);fire=mat('Ignition',(1,.085,.008),0,.3,6)
lamp=mat('Tungsten',(1,.57,.17),0,.3,7)
face=mat('Phosphor',(.26,1,.82),0,.24,5)
chalk=mat('Silkscreen',(.96,.88,.7),0,.36,.22)
ice=mat('Strip',(.7,.91,1),0,.35,6);blue=mat('Status',(.023,.42,.64),0,.3,2)
cool=(.32,.7,1);warm=(1,.29,.065)
Z=(0,0,0);front=(pi/2,0,0);side=(0,pi/2,0);tau=pi*2
def add(data,p,par=None,rot=Z,name=None):
 o=b.data.objects.new(name or (data.name if data else 'Joint'),data);s.collection.objects.link(o);o.parent=par;o.location=p;o.rotation_euler=rot;return o
def axis(p=Z,par=None,rot=Z,name='Joint'):return add(None,p,par,rot,name)
def mesh(name,v,f,a):
 data=b.data.meshes.new(name);data.from_pydata(v,[],f);data.materials.append(a);return data
@lru_cache(None)
def geo(kind,d,a,w,n):
 bm=bmesh.new()
 if kind=='block':bmesh.ops.create_cube(bm,size=1)
 elif kind=='round':bmesh.ops.create_uvsphere(bm,u_segments=n,v_segments=n//2,radius=.5)
 elif kind=='rock':bmesh.ops.create_icosphere(bm,subdivisions=2,radius=.5)
 else:bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=n,radius1=.5,radius2=kind*.5,depth=1)
 bmesh.ops.scale(bm,vec=d,verts=bm.verts[:])
 bm.normal_update()
 if w:bmesh.ops.bevel(bm,geom=bm.edges[:]+bm.verts[:],offset=min(w,min(d)*.496),segments=5 if w>.055 else 3,profile=.5,affect='EDGES',clamp_overlap=True)
 bm.normal_update()
 for f in bm.faces:
  if kind=='rock':continue
  if kind=='round' or (kind!='block' and abs(f.normal.z)<.999) or (kind=='block' and max(abs(v) for v in f.normal)<.999):f.smooth=True
 data=b.data.meshes.new(a.name+' • '+str(kind));bm.to_mesh(data);bm.free();data.materials.append(a);return data
def box(p,d,a,w=0,par=None,rot=Z):return add(geo('block',tuple(d),a,w,0),p,par,rot)
def orb(p,d,a,par=None,rot=Z,n=24):return add(geo('round',(d,d,d) if isinstance(d,(float,int)) else tuple(d),a,0,n),p,par,rot)
def cyl(p,d,h,a,par=None,rot=Z,w=.004,n=32,k=1):return add(geo(k,(d,d,h),a,w,n),p,par,rot)
def rod(p,q,d,a,par=None,n=14):
 v=V(q)-V(p);return cyl((V(p)+V(q))/2,d,v.length,a,par,v.to_track_quat('Z','Y').to_euler(),.002,n)
def wire(points,radius,a,par=None,closed=False):
 data=b.data.curves.new(a.name+' conduit','CURVE');data.dimensions='3D';data.bevel_depth=radius;data.bevel_resolution=2;data.resolution_u=8
 sp=data.splines.new('POLY');sp.points.add(len(points)-1)
 for v,p in zip(sp.points,points):v.co=(*p,1)
 sp.use_cyclic_u=closed;data.materials.append(a);return add(data,Z,par)
@lru_cache(None)
def torus(rad,w,a,n):
 v=[];f=[]
 for i in range(n):
  for j in range(8):
   u=i*tau/n;t=j*pi/4;v.append(((rad+w*cos(t))*sin(u),(rad+w*cos(t))*cos(u),w*sin(t)))
   k=i*8+j;k1=i*8+(j+1)%8;f.append((k,k1,(k1+8)%(n*8),(k+8)%(n*8)))
 data=mesh('Seal',v,f,a)
 for p in data.polygons:p.use_smooth=True
 return data
def ring(p,rad,w,a,par=None,rot=Z,n=48):return add(torus(rad,w,a,n),p,par,rot)
fonts={}
def mark(p,t,size,a,par=None,rot=front,style='DIN Alternate Bold'):
 if style not in fonts:
  path='/System/Library/Fonts/Supplemental/'+style+'.ttf';fonts[style]=b.data.fonts.load(path);fonts[style].pack()
 c=b.data.curves.new(t,'FONT');c.font=fonts[style];c.body=t;c.align_x='CENTER';c.align_y='CENTER';c.size=size;c.materials.append(a)
 return add(c,p,par,rot)
def light(p,target,energy,color,size,par=None,kind='AREA'):
 l=b.data.lights.new('Softbox',kind);l.energy=energy;l.color=color
 if kind=='AREA':
  l.shape='RECTANGLE';l.size=size;l.size_y=size*.63
 else:l.shadow_soft_size=size
 return add(l,p,par,(V(target)-V(p)).to_track_quat('-Z','Y').to_euler())
def point(p,energy,color,size,par=None):return light(p,Z,energy,color,size,par,'POINT')
def key(o,prop,f,val):
 setattr(o,prop,val);o.keyframe_insert(data_path=prop,frame=f)
def move(o,f,p):key(o,'location',f,p)
def turn(o,f,p):key(o,'rotation_euler',f,p)
def size(o,f,v):key(o,'scale',f,(v,)*3 if isinstance(v,(int,float)) else v)
def path(o,rows):
 for f,p,*a in rows:
  if p!=None:move(o,f,p)
  if a:turn(o,f,a[0])
def animate(o,rows):
 for f,p in rows:turn(o,f,p)
def pulse(o,rows):
 for f,p in rows:key(o.data,'energy',f,p)
def window(o,l,h):
 for f,k in [(l-1,1),(l,0),(h,0),(h+1,1)]:key(o,'hide_render',f,bool(k))
def ease(t):
 t=min(1,max(t,0));return t*t*(3-2*t)
def interp(a,b_,t):return a+(b_-a)*t
cam=b.data.cameras.new('Prime');c=add(cam,Z);s.camera=c;cam.lens=43;cam.dof.use_dof=True;cam.dof.aperture_blades=7
def shot(f,p,t,stop=1.4,lens=43,focus=None,roll=0):
 v=V(t)-V(p);move(c,f,p);rot=v.to_track_quat('-Z','Y').to_euler();rot.rotate_axis('Z',roll);turn(c,f,rot)
 key(cam.dof,'focus_distance',f,v.length if focus==None else focus);key(cam.dof,'aperture_fstop',f,stop);key(cam,'lens',f,lens)
def camera(a,b_,p,q,t,u,stop=1.5,lens=43,roll=0,roll2=0):
 shot(a,p,t,stop,lens,roll=roll);shot(b_,q,u,stop,lens,roll=roll2)
def save(name,lo,hi,tests):
 s.frame_start=lo;s.frame_end=hi;s.frame_set(lo)
 for a in b.data.actions:
  for fc in a.layers[0].strips[0].channelbag(a.slots[0]).fcurves:
   for pt in fc.keyframe_points:pt.interpolation='LINEAR'
 b.context.preferences.filepaths.save_version=0
 b.ops.wm.save_as_mainfile(filepath=os.path.abspath(name+'.blend'),compress=True)
 if os.getenv('SKIP'):return
 s.render.resolution_percentage=int(os.getenv('RES','35'));s.cycles.samples=6;s.render.use_persistent_data=True
 for f in tests:
  s.frame_set(f);s.render.filepath='/tmp/nw%d.png'%f;b.ops.render.render(write_still=True)
