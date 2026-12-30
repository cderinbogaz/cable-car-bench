from pathlib import Path
import json,ast,re,hashlib
root=Path(__file__).parent
rows=[];manifest=[]
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def read(k,n):
 return (root/'build'/k/('work' if k=='ship' else '')/(n+'.py')).read_text()
def add(k,n,brief,deps='',inline='',tool=False):
 code=read(k,n);src=[n]
 if inline:
  head=read(k,inline)
  call="exec(open('"+inline+".py').read())"
  assert call in code
  code=code.replace(call,head.rstrip(),1);src.insert(0,inline)
 ast.parse(code)
 path=('work/' if k=='ship' else '')+n+'.py'
 prompt='Use Blender 5.3 Python on macOS. '+brief+' Deliver '+path+'. '
 if k=='ship': prompt+='The project has work/ and outputs/ directories. The local kit, engines, look, flight and detail modules and orbit.png are available except for the requested file. '
 if tool:
  prompt+='Use the bash tool to write the complete module in the working directory in one command.'
  cmd="cat > "+path+" <<'BLENDER_PY'\n"+code.rstrip()+"\nBLENDER_PY"
  extra={'astra_bash':cmd}
  answer='I’ll write '+path+' now.'
 else:
  prompt+='Return only the complete Python source, without Markdown fences.'
  extra={};answer=code
 if deps:
  prompt+='\n\nAvailable project modules for reference. Use the existing interfaces.\n'
  for d in deps.split():prompt+='\n# '+d+'.py\n'+read(k,d)
 rows.append(dict(messages=[dict(role='user',content=prompt),dict(role='assistant',content=answer)],**extra))
 manifest.append(dict(project=k,files=[x+'.py' for x in src],dependencies=deps.split(),target='bash' if tool else 'python',code_sha256=sha(code),mode='inlined' if inline else 'source'))
add('ship','kit','Create the reusable spacecraft modeling kit. Include material setup, named collections, smooth lofts, beveled boxes, cylinders, rings, struts and lines.')
add('ship','look','Light a hard-surface orbital interceptor, frame it from two directions and use the supplied planet image in the camera background. Include an emissive glow pass.','kit')
add('ship','ship','Build the Kestrel 07 orbital interceptor. Model a tapered pressure hull, layered cockpit and swept planes with separate control surfaces. Connect engines.build_engines(k), detail.py and flight.py. Set up the hero camera and reverse angle.','kit look')
add('ship','detail','Add hull markings, stenciled identification, vents, service panels and underside fittings in the global namespace of the Kestrel builder. The builder invokes this file just before lighting.','ship',tool=True)
add('ship','flight','Animate the completed Kestrel over 180 frames. Use a flight controller, track the ship, animate the exhaust and provide camera checks and optional final output. Called from the end of ship.py.','ship')
add('ship','swept','Revise the existing Hidden Raven spacecraft. Retain the hard swept wings rather than feathers. Use darker panels and subtle raven-inspired silhouette changes to its forward hull and sensors. Preserve its Flight control object and animation.','kit')
add('moon','agent','Build a self-contained vertical 3D animation featuring a small robot and a giant laptop under heavy CPU load. Model the keys, glowing interface, expressive robot and animated camera. Include procedural helpers, lights and Agent.blend output.',inline='common')
add('moon','landing','Create a lunar touchdown sequence with a procedural cratered landscape, a lander with struts, robot, staged assembly, and animated close-ups. Save Landing.blend.','common')
add('ignition','sparky','Write a self-contained Cycles animation toolkit and an expressive mechanical robot rig. Support independent limbs, blinking eyes, a moving antenna and articulated rocket nozzles. Include camera and shot export helpers.',inline='studio')
add('ignition','act1','Animate the robot at a detailed miniature workstation. Stage the first 335 frames with readable expressions, hand poses, an ignition beat, light and camera changes. Save Desk.blend.','studio sparky')
add('ignition','flight','Animate a jet-powered robot sequence for frames 336 through 435 with detailed turbine geometry, thrust lights and a moving camera. Save Fleet.blend.','studio sparky',tool=True)
add('ignition','finale','Create the animated lunar finale in frames 436 through 780. Use metallic foil shading, detailed terrain, a landing vehicle, expressive robot poses, and a composed final shot. Save Touchdown.blend.','studio sparky')
add('night','port','Build a reusable industrial port environment with painted weathered surfaces, lofted geometry, harbor cranes, stacked cargo, towers, rivets and rain. Include reusable material and mesh helpers.','rig')
add('night','rescue','Model articulated rescue crew in the existing port scene. Include helmets, gloves, diving equipment, pose controls and a keyed running cycle.','port')
add('night','airframe','Build the LS-9 littoral rescue aircraft model with a lofted fuselage, painted panels, smoked glazing and detailed mechanical fittings. Use the port helpers.','port',tool=True)
add('night','distress','Stage a night harbor emergency on the quay with rescue characters, a signal flare, and camera cuts. Export projected flare locations in JSON for the editor. Save Distress.blend.','port rescue')
add('night','clearance','Animate a route through the harbor to the extraction pad with a rescue aircraft, luminous guidance markers and deliberate motion blur. Save Clearance.blend for frames 316–428.','port airframe')
add('night','extraction','Animate a helicopter rescue from frames 514–811. Coordinate winch and cable geometry with the crew. Export screen-space tracking and save Extraction.blend.','port rescue airframe')
add('night','workstation','Model and light an industrial workstation using smoked oak and brushed metal. Animate the shot, compute projected display positions, export screen.json and save Workstation.blend.','port',tool=True)
add('duck','harbor','Create Duck Shift, a vertical 810-frame miniature harbor animation. Build a vinyl duck, timber and brass harbor scenery and tugs. Animate the duck, direct the camera, export tracking.json and save DuckShift.blend.','rig')
v2=list(map(json.loads,(root/'cable.jsonl').read_text().splitlines()))
for j,i in enumerate((0,11,12,19)):
 row=v2[j];rows.append(row)
 manifest.append(dict(project='cable',v2_row=i+1,target='bash' if 'astra_bash' in row else 'python',code_sha256=sha(row.get('astra_bash',row['messages'][-1]['content']))))
assert len(set(x['code_sha256'] for x in manifest))==len(rows)==24
(root/'astra.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
(root/'manifest.json').write_text(json.dumps(manifest,indent=2))
