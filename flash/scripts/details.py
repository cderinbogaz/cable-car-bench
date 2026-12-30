import bpy as b,sys,math,json
from mathutils import Vector
from pathlib import Path
s=b.context.scene
name=sys.argv[-1]
out=Path('angles')/name
out.mkdir(parents=True,exist_ok=True)
s.timeline_markers.clear()
c=b.data.objects.new('Detail camera',b.data.cameras.new('Detail lens'))
s.collection.objects.link(c);s.camera=c
c.rotation_mode='QUATERNION'; c.data.sensor_fit='HORIZONTAL';c.data.sensor_width=36
c.data.clip_start=.04;c.data.clip_end=750
s.render.use_compositing=False;s.render.use_sequencer=False
s.render.use_border=False;s.render.filepath='//frames/'
s.render.image_settings.file_format='PNG'
s.render.use_motion_blur=True;s.render.motion_blur_shutter=.5
s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
assert s.cycles.samples==256 and s.render.fps==30
def pose(j,u,f):
 y=35+43*(f-1)/306
 return [
 ((-3.15+1.6*u,y+10.6,2.1-.55*u),(.85,y+2.35,1.82),37),
 ((-3.05,y-2.1+3.2*u,1.94),(.72,y-.84+1.6*u,1.83),27),
 ((.1+.8*u,4.25-1.05*u,1.48-.35*u),(5.25,9.3,.92),37),
 ((3.1,85.4+3*u,6.6), (10.65,90.5+3*u,6.35),28),
 ((-1.48,y-3.86+1.7*u,.49),(.62,y-1.86,.57),30),
 ((-2.7+1.6*u,y-10.1,4.5-1.45*u),(1.06,y-1.6,1.85),33)
 ][j]
labels=['Front platform','Cabin and windows','Parked vehicles','Architecture','Wheels and rails','Rear platform']
poses=[]
for j in range(6):
 a=1+j*51;z=a+50+(j==5)
 s.timeline_markers.new(labels[j],frame=a)
 for f in [a-.45,*range(a,z+1),z+.45]:
  eye,target,lens=pose(j,(f-a)/(z-a),f)
  c.location=eye;c.rotation_quaternion=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y')
  c.data.lens=lens
  for k in ('location','rotation_quaternion'):c.keyframe_insert(k,frame=f)
  c.data.keyframe_insert('lens',frame=f)
  poses.append([f,eye,target,lens])
for obj in [c,c.data]:
 for layer in obj.animation_data.action.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    for fc in bag.fcurves:
     for p in fc.keyframe_points:p.interpolation='LINEAR'
for f,eye,t,l in poses:
 if isinstance(f,int):
  s.frame_set(f)
  assert (c.matrix_world.translation-Vector(eye)).length<.001 and abs(c.data.lens-l)<.001 and s.camera==c
  assert (s.objects['TramRoot'].matrix_world.translation-Vector((1.06,35+43*(f-1)/306,0))).length<.01
(out/'poses.json').write_text(json.dumps(poses))
s.frame_set(26)
b.ops.wm.save_as_mainfile(filepath=str((out/'details.blend').resolve()),compress=True)
