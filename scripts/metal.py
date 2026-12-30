import bpy as b, os, json, math, sys
from mathutils import Vector
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
side=args[0]; dest=Path.cwd()/'output'/side
assert side in ("astra", "glm", "vanilla", "v2", "v3")
dest.mkdir(parents=True, exist_ok=True)
s=b.context.scene;r=s.render;c=s.cycles
prefs=b.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='METAL';prefs.refresh_devices()
for d in prefs.devices:d.use=d.type=='METAL'
devices=[d.name for d in prefs.devices if d.use]
assert devices and all(d.type=='METAL' for d in prefs.devices if d.use)
rules=[(r,dict(engine='CYCLES',resolution_x=1280,resolution_y=720,resolution_percentage=100,pixel_aspect_x=1.,pixel_aspect_y=1.,fps=30,fps_base=1.,use_motion_blur=True,motion_blur_shutter=.5,use_border=False,use_compositing=False,use_sequencer=False,film_transparent=False)),
(c,dict(device='GPU',samples=256,use_adaptive_sampling=True,adaptive_threshold=.01,adaptive_min_samples=16,use_denoising=True,denoiser='OPENIMAGEDENOISE',max_bounces=12,time_limit=0.)),
(s.view_settings,dict(view_transform='AgX',look='AgX - Medium High Contrast',exposure=0.,gamma=1.))]
def mismatch():
 return {k:[getattr(o,k),v] for o,vals in rules for k,v in vals.items() if not (math.isclose(getattr(o,k),v,abs_tol=1e-6) if type(v)==float else getattr(o,k)==v)}
def sky():
 seen=set()
 def visit(n):
  if n in seen or n.mute:return False
  seen.add(n)
  if n.type=='TEX_SKY' and n.sky_type=='MULTIPLE_SCATTERING':return True
  return any(visit(link.from_node) for i in n.inputs for link in i.links)
 return any(visit(n) for n in s.world.node_tree.nodes if n.type=='OUTPUT_WORLD' and n.is_active_output)
s.frame_set(229)
audit=dict(model=side,blender=b.app.version_string,devices=devices,original_deviations=mismatch(),frames=[s.frame_start,s.frame_end],physical_sky=sky(),libraries=len(b.data.libraries),images=[x.name for x in b.data.images if x.source!='VIEWER' and x.name!='Render Result'],objects=len(s.objects),settings={k:v for _,vals in rules for k,v in vals.items()})
for o,vals in rules:
 for k,v in vals.items():setattr(o,k,v)
for layer in s.view_layers:layer.samples=0
r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8';r.image_settings.compression=15
r.use_persistent_data=True
def check(f):
 s.frame_set(f)
 assert not mismatch() and sky() and s.camera
 cam=s.camera;t=(f-1)/306
 a=Vector((.2,-2+64*t,16-7.4*t));forward=(Vector((1,40+64*t,6-8*t))-a).normalized()
 fr=cam.data.view_frame(scene=s)
 fov=math.degrees(2*math.atan(abs(fr[0].y/fr[0].z)))
 return [(cam.matrix_world.translation-a).length,(cam.matrix_world.to_quaternion()@Vector((0,0,-1))-forward).length,abs(fov-(52-8*t)),(s.objects['TramRoot'].matrix_world.translation-Vector((1.06,35+43*t,0))).length if s.objects.get('TramRoot') else 999]
audit['camera_position_direction_fov_tram_max_error']=[max(v) for v in zip(*(check(f) for f in range(1,308)))]
(dest/'audit.json').write_text(json.dumps(audit,indent=2))
print(audit,flush=True)
assert not audit['libraries'] and not audit['images']
assert all(x<tol for x,tol in zip(audit['camera_position_direction_fov_tram_max_error'],[.01,.001,.02,.02]))
for f in map(int,args[1:]):
 path=dest/f'{f:04}.png'
 if path.exists():continue
 check(f)
 r.filepath=str(dest/'partial.png')
 b.ops.render.render(write_still=True)
 os.replace(r.filepath,path)
 with (dest/'verified.jsonl').open('a') as stream:print(json.dumps({'frame':f,'deviations':mismatch(),'sky':sky(),'metal':devices}),file=stream)
