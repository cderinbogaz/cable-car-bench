# San Francisco Cable Car — continuous photorealistic drone shot (Blender 5.3, Cycles, Metal)
# Fully procedural: every asset and material is built in code. No external files, textures or libraries.
# Run:  /Applications/Blender.app/Contents/MacOS/Blender --factory-startup -b -P build.py
# Outputs (next to this file): scene.blend, preview.png (frame 229),
#                               check_frame_001.png, check_frame_307.png
#
# Dev-only env toggles (defaults produce the mandated configuration):
#   NO_RENDER=1      -> build + save scene only
#   ONLY_PREVIEW=1   -> render only preview.png (skip frame 1/307 verification renders)

import bpy
import bmesh
import math
import os
import random
from math import radians, sin, cos, tan, pi
from mathutils import Vector, Matrix, Euler

WORK = os.path.dirname(os.path.abspath(__file__))
SCENE_PATH = os.path.join(WORK, "scene.blend")
PREVIEW_PATH = os.path.join(WORK, "preview.png")
CHECK1_PATH = os.path.join(WORK, "check_frame_001.png")
CHECK307_PATH = os.path.join(WORK, "check_frame_307.png")

NO_RENDER = os.environ.get("NO_RENDER") == "1"
ONLY_PREVIEW = os.environ.get("ONLY_PREVIEW") == "1"

NFRAMES = 307
FPS = 30

R = random.Random(0xC4B1E5)
def rr(a, b): return R.uniform(a, b)
def ri(a, b): return R.randint(a, b)
def rc(seq): return R.choice(seq)

# ----------------------------------------------------------------------------
# Scene reset
# ----------------------------------------------------------------------------
scene = bpy.context.scene
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
for coll in list(bpy.data.collections):
    bpy.data.collections.remove(coll)
for blk in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.images,
            bpy.data.cameras, bpy.data.lights, bpy.data.worlds):
    for d in list(blk):
        blk.remove(d)

scene.name = "CableCarFlyover"
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.0
scene.frame_start = 1
scene.frame_end = NFRAMES
scene.render.fps = FPS
scene.render.fps_base = 1.0

COLS = {}
def new_col(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    COLS[name] = c
    return c
for nm in ["Street", "Buildings", "Towers", "Trees", "Vehicles", "Wires", "Props", "Tram"]:
    new_col(nm)

# ----------------------------------------------------------------------------
# Render / color management (mandated settings)
# ----------------------------------------------------------------------------
rd = scene.render
rd.engine = 'CYCLES'
rd.resolution_x = 1280
rd.resolution_y = 720
rd.resolution_percentage = 100
rd.pixel_aspect_x = 1.0
rd.pixel_aspect_y = 1.0
rd.image_settings.file_format = 'PNG'
rd.image_settings.color_mode = 'RGB'
rd.image_settings.color_depth = '8'
rd.image_settings.compression = 15
rd.use_motion_blur = True
rd.motion_blur_shutter = 0.5
rd.use_persistent_data = True
rd.use_sequencer = False
scene.use_nodes = False

cy = scene.cycles
cy.samples = 256
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.01
cy.adaptive_min_samples = 16
cy.use_denoising = True
cy.denoiser = 'OPENIMAGEDENOISE'
cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
cy.denoising_prefilter = 'ACCURATE'
cy.denoising_quality = 'HIGH'
try:
    cy.denoising_use_gpu = True
except Exception:
    pass
cy.max_bounces = 12
cy.transparent_max_bounces = 12
cy.transmission_bounces = 12
cy.diffuse_bounces = 12
cy.glossy_bounces = 12
cy.volume_bounces = 0
cy.caustics_reflective = False
cy.caustics_refractive = False
cy.device = 'GPU'

prefs = bpy.context.preferences
cyc_prefs = prefs.addons['cycles'].preferences
cyc_prefs.compute_device_type = 'METAL'
cyc_prefs.get_devices()
for d in cyc_prefs.devices:
    d.use = (d.type == 'METAL')
print("GPU devices:", [(d.name, d.type, d.use) for d in cyc_prefs.devices])

vs = scene.view_settings
vs.view_transform = 'AgX'
vs.look = 'AgX - Medium High Contrast'
vs.exposure = 0.0
vs.gamma = 1.0
scene.display_settings.display_device = 'sRGB'

# ----------------------------------------------------------------------------
# World: physical sky (MULTIPLE_SCATTERING) + calibrated sun
# ----------------------------------------------------------------------------
world = bpy.data.worlds.new("SkyDay")
scene.world = world
wnt = world.node_tree
for n in list(wnt.nodes):
    wnt.nodes.remove(n)
sky = wnt.nodes.new('ShaderNodeTexSky')
sky.location = (-400, 0)
sky.sky_type = 'MULTIPLE_SCATTERING'
sky.sun_elevation = radians(23.6)       # matches the Sun lamp below
sky.sun_rotation = radians(74.0)
sky.sun_disc = False                   # direct sunlight comes from the calibrated Sun lamp
sky.sun_intensity = 1.0
sky.altitude = 20.0
sky.air_density = 1.0
sky.aerosol_density = 1.0
sky.ozone_density = 1.0
sky.ground_albedo = 0.2
bg = wnt.nodes.new('ShaderNodeBackground')
bg.inputs[1].default_value = 0.15     # Nishita sky irradiance is strong; keep ambient subordinate to the sun
wout = wnt.nodes.new('ShaderNodeOutputWorld')
wnt.links.new(sky.outputs[0], bg.inputs[0])
wnt.links.new(bg.outputs[0], wout.inputs[0])

sun = bpy.data.lights.new("Sun", 'SUN')
sun.type = 'SUN'
sun.energy = 40.0           # low golden-hour sun; street canyon raked end to end
sun.angle = radians(0.6)
sun.color = (1.0, 0.88, 0.72)
sun_ob = bpy.data.objects.new("Sun", sun)
scene.collection.objects.link(sun_ob)
sun_ob.rotation_euler = (radians(66.2), 0.0, radians(-15.9))  # ~24 deg elevation, down-street from behind camera-left

# ----------------------------------------------------------------------------
# Material helpers
# ----------------------------------------------------------------------------
MORD = []          # ordered material names
MATS = {}          # name -> material
MIDX = {}          # name -> slot index (all meshes get the full list)

def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs[0], out.inputs[0])
    return m, nt, b

def mix_rgba(nt, blend='MIX'):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    n.blend_type = blend
    A = [i for i in n.inputs if i.name == 'A' and i.type == 'RGBA'][0]
    B = [i for i in n.inputs if i.name == 'B' and i.type == 'RGBA'][0]
    out = [o for o in n.outputs if o.type == 'RGBA'][0]
    return n, n.inputs[0], A, B, out

def flt(nt, op='MULTIPLY'):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    return n

def noise_node(nt, scale=5.0, detail=6.0, rough=0.55, coord='Object'):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    nt.links.new(tc.outputs[coord], mp.inputs['Vector'])
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    nt.links.new(mp.outputs[0], n.inputs['Vector'])
    return n, mp, tc

def bump_setup(nt, bsdf, height_socket, strength=0.2, prev_normal=None):
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = strength
    bp.inputs['Distance'].default_value = 0.05
    nt.links.new(height_socket, bp.inputs['Height'])
    if prev_normal:
        nt.links.new(prev_normal, bp.inputs['Normal'])
    nt.links.new(bp.outputs[0], bsdf.inputs['Normal'])
    return bp.outputs[0]

def reg(name, m):
    MATS[name] = m
    MORD.append(name)
    MIDX[name] = len(MORD) - 1
    return m

def flat(name, color, rough=0.6, metal=0.0, coat=0.0, spec=0.5, emit_col=None, emit_str=0.0):
    m, nt, b = new_mat(name)
    b.inputs['Base Color'].default_value = (*color, 1.0)
    b.inputs['Roughness'].default_value = rough
    if metal:
        b.inputs['Metallic'].default_value = metal
    if coat:
        b.inputs['Coat Weight'].default_value = coat
    b.inputs['Specular IOR Level'].default_value = spec
    if emit_str:
        b.inputs['Emission Color'].default_value = (*(emit_col or color), 1.0)
        b.inputs['Emission Strength'].default_value = emit_str
    return reg(name, m)

def build_materials():
    # ---- ground / street ----
    m, nt, b = new_mat("M_Asphalt")
    n1, mp1, _ = noise_node(nt, 0.35, 4)
    n2, _, _ = noise_node(nt, 9.0, 8)
    mixn, fac, A, B, out = mix_rgba(nt)
    A.default_value = (0.040, 0.040, 0.042, 1)
    B.default_value = (0.062, 0.062, 0.065, 1)
    nt.links.new(n1.outputs['Fac'], fac)
    nt.links.new(out, b.inputs['Base Color'])
    rmp = nt.nodes.new('ShaderNodeMapRange')
    rmp.inputs['From Min'].default_value = 0.3
    rmp.inputs['From Max'].default_value = 0.7
    rmp.inputs['To Min'].default_value = 0.62
    rmp.inputs['To Max'].default_value = 0.92
    nt.links.new(n2.outputs['Fac'], rmp.inputs['Value'])
    nt.links.new(rmp.outputs[0], b.inputs['Roughness'])
    vo = nt.nodes.new('ShaderNodeTexVoronoi')
    vo.inputs['Scale'].default_value = 45.0
    h1 = flt(nt, 'ADD')
    nt.links.new(vo.outputs['Distance'], h1.inputs[0])
    nt.links.new(n2.outputs['Fac'], h1.inputs[1])
    bump_setup(nt, b, h1.outputs[0], 0.16)
    reg("M_Asphalt", m)

    flat("M_Patch", (0.028, 0.028, 0.030), 0.85)
    flat("M_Gutter", (0.032, 0.033, 0.034), 0.78)

    m, nt, b = new_mat("M_TransitRed")
    n1, _, _ = noise_node(nt, 6.0, 8)
    n2, _, _ = noise_node(nt, 0.5, 4)
    mixn, fac, A, B, out = mix_rgba(nt)
    A.default_value = (0.235, 0.048, 0.036, 1)   # worn red paint
    B.default_value = (0.055, 0.055, 0.058, 1)   # worn through to asphalt
    rmp = nt.nodes.new('ShaderNodeMapRange')
    rmp.inputs['From Min'].default_value = 0.35
    rmp.inputs['From Max'].default_value = 0.75
    rmp.inputs['To Min'].default_value = 0.05
    rmp.inputs['To Max'].default_value = 0.62
    nt.links.new(n2.outputs['Fac'], rmp.inputs['Value'])
    nt.links.new(rmp.outputs[0], fac)
    nt.links.new(out, b.inputs['Base Color'])
    rmp2 = nt.nodes.new('ShaderNodeMapRange')
    rmp2.inputs['From Min'].default_value = 0.0
    rmp2.inputs['From Max'].default_value = 0.4
    rmp2.inputs['To Min'].default_value = 0.50
    rmp2.inputs['To Max'].default_value = 0.85
    nt.links.new(n1.outputs['Fac'], rmp2.inputs['Value'])
    nt.links.new(rmp2.outputs[0], b.inputs['Roughness'])
    vo = nt.nodes.new('ShaderNodeTexVoronoi')
    vo.inputs['Scale'].default_value = 60.0
    bump_setup(nt, b, vo.outputs['Distance'], 0.10)
    reg("M_TransitRed", m)

    flat("M_LineWhite", (0.52, 0.52, 0.50), 0.72)
    flat("M_Slot", (0.014, 0.014, 0.015), 0.9)
    flat("M_TrackBed", (0.075, 0.075, 0.078), 0.75)

    m, nt, b = new_mat("M_SteelRail")
    b.inputs['Metallic'].default_value = 1.0
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Normal'], sep.inputs[0])
    rmp = nt.nodes.new('ShaderNodeMapRange')
    rmp.inputs['From Min'].default_value = 0.55
    rmp.inputs['From Max'].default_value = 0.95
    nt.links.new(sep.outputs['Z'], rmp.inputs['Value'])
    mixr, fac, A, B, out = mix_rgba(nt, 'MIX')
    A.default_value = (0.16, 0.055, 0.02, 1)     # rust on the sides
    B.default_value = (0.45, 0.45, 0.46, 1)      # polished steel on top
    nt.links.new(rmp.outputs[0], fac)
    nt.links.new(out, b.inputs['Base Color'])
    mixr2, fac2, A2, B2, out2 = mix_rgba(nt, 'MIX')
    A2.default_value = (0.38, 0.38, 0.38, 1)
    B2.default_value = (0.15, 0.15, 0.15, 1)
    nt.links.new(rmp.outputs[0], fac2)
    nt.links.new(out2, b.inputs['Roughness'])
    nrm = nt.nodes.new('ShaderNodeTexNoise')
    nrm.inputs['Scale'].default_value = 18.0
    bump_setup(nt, b, nrm.outputs['Fac'], 0.06)
    reg("M_SteelRail", m)

    flat("M_YokeSteel", (0.09, 0.09, 0.095), 0.5, metal=0.85)
    flat("M_Manhole", (0.055, 0.055, 0.058), 0.7, metal=0.8)
    flat("M_Grate", (0.045, 0.045, 0.048), 0.7, metal=0.7)

    m, nt, b = new_mat("M_Concrete")
    br = nt.nodes.new('ShaderNodeTexBrick')
    br.offset = 0.5
    br.offset_frequency = 2
    br.inputs['Color1'].default_value = (0.37, 0.365, 0.355, 1)
    br.inputs['Color2'].default_value = (0.345, 0.34, 0.33, 1)
    br.inputs['Mortar'].default_value = (0.28, 0.28, 0.28, 1)
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Mortar Size'].default_value = 0.006
    br.inputs['Brick Width'].default_value = 1.55
    br.inputs['Row Height'].default_value = 1.55
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
    n1, _, _ = noise_node(nt, 2.5, 6)
    rr2 = flt(nt, 'ADD')
    rr2.inputs[1].default_value = 0.25
    nt.links.new(n1.outputs['Fac'], rr2.inputs[0])
    nt.links.new(rr2.outputs[0], b.inputs['Roughness'])
    bump_setup(nt, b, br.outputs['Fac'], 0.35)
    reg("M_Concrete", m)
    flat("M_Curb", (0.26, 0.26, 0.255), 0.55)
    flat("M_Mulch", (0.045, 0.035, 0.025), 0.95)
    flat("M_GroundFar", (0.055, 0.06, 0.045), 0.95)

    # ---- roofs ----
    m, nt, b = new_mat("M_RoofTar")
    n1, _, _ = noise_node(nt, 0.8, 5)
    mixn, fac, A, B, out = mix_rgba(nt)
    A.default_value = (0.038, 0.038, 0.040, 1)
    B.default_value = (0.058, 0.058, 0.058, 1)
    nt.links.new(n1.outputs['Fac'], fac)
    nt.links.new(out, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.88
    bump_setup(nt, b, n1.outputs['Fac'], 0.12)
    reg("M_RoofTar", m)
    flat("M_Brick", (0.16, 0.075, 0.055), 0.85)

    # ---- facades (procedural painted wood + weathering) ----
    BODIES = [
        ("M_Fac_01", (0.62, 0.51, 0.30)), ("M_Fac_02", (0.36, 0.44, 0.30)),
        ("M_Fac_03", (0.30, 0.38, 0.47)), ("M_Fac_04", (0.60, 0.36, 0.30)),
        ("M_Fac_05", (0.70, 0.64, 0.47)), ("M_Fac_06", (0.44, 0.32, 0.38)),
        ("M_Fac_07", (0.42, 0.39, 0.35)), ("M_Fac_08", (0.72, 0.71, 0.66)),
        ("M_Fac_09", (0.20, 0.38, 0.40)), ("M_Fac_10", (0.53, 0.39, 0.21)),
        ("M_Fac_11", (0.24, 0.09, 0.06)), ("M_Fac_12", (0.48, 0.40, 0.30)),
        ("M_Fac_13", (0.31, 0.31, 0.32)), ("M_Fac_14", (0.64, 0.61, 0.56)),
        ("M_Fac_15", (0.30, 0.31, 0.21)),
    ]
    for nm, col in BODIES:
        m, nt, b = new_mat(nm)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        wv = nt.nodes.new('ShaderNodeTexWave')
        wv.wave_type = 'BANDS'
        wv.bands_direction = 'Z'
        wv.inputs['Scale'].default_value = 5.2
        wv.inputs['Distortion'].default_value = 1.2
        wv.inputs['Detail'].default_value = 2.0
        nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
        n1, mpn, _ = noise_node(nt, 2.2, 8)
        mpn.inputs['Scale'].default_value = (2.0, 2.0, 0.28)   # vertical weather streaks
        n2, _, _ = noise_node(nt, 14.0, 6)
        mixw, fw, Aw, Bw, outw = mix_rgba(nt)
        Aw.default_value = (*col, 1)
        Bw.default_value = (col[0] * 0.66, col[1] * 0.66, col[2] * 0.66, 1)
        rmpw = nt.nodes.new('ShaderNodeMapRange')
        rmpw.inputs['From Min'].default_value = 0.35
        rmpw.inputs['From Max'].default_value = 0.8
        rmpw.inputs['To Min'].default_value = 0.0
        rmpw.inputs['To Max'].default_value = 1.0
        nt.links.new(n1.outputs['Fac'], rmpw.inputs['Value'])
        nt.links.new(rmpw.outputs[0], fw)
        nt.links.new(outw, b.inputs['Base Color'])
        rmp = nt.nodes.new('ShaderNodeMapRange')
        rmp.inputs['From Min'].default_value = 0.25
        rmp.inputs['From Max'].default_value = 0.75
        rmp.inputs['To Min'].default_value = 0.42
        rmp.inputs['To Max'].default_value = 0.75
        nt.links.new(n2.outputs['Fac'], rmp.inputs['Value'])
        nt.links.new(rmp.outputs[0], b.inputs['Roughness'])
        hmix = flt(nt, 'MULTIPLY')
        hmix.inputs[1].default_value = 0.12
        nt.links.new(wv.outputs['Fac'], hmix.inputs[0])
        bump_setup(nt, b, hmix.outputs[0], 0.30)
        reg(nm, m)

    TRIMS = [
        ("M_Trim_01", (0.78, 0.77, 0.72)), ("M_Trim_02", (0.76, 0.70, 0.53)),
        ("M_Trim_03", (0.08, 0.11, 0.08)), ("M_Trim_04", (0.09, 0.035, 0.04)),
        ("M_Trim_05", (0.62, 0.60, 0.56)), ("M_Trim_06", (0.16, 0.13, 0.09)),
    ]
    for nm, col in TRIMS:
        m, nt, b = new_mat(nm)
        b.inputs['Base Color'].default_value = (*col, 1)
        n2, _, _ = noise_node(nt, 9.0, 6)
        rmp = nt.nodes.new('ShaderNodeMapRange')
        rmp.inputs['From Min'].default_value = 0.3
        rmp.inputs['From Max'].default_value = 0.7
        rmp.inputs['To Min'].default_value = 0.30
        rmp.inputs['To Max'].default_value = 0.62
        nt.links.new(n2.outputs['Fac'], rmp.inputs['Value'])
        nt.links.new(rmp.outputs[0], b.inputs['Roughness'])
        bump_setup(nt, b, n2.outputs['Fac'], 0.05)
        reg(nm, m)

    flat("M_FireEscape", (0.048, 0.048, 0.05), 0.55, metal=0.7)
    flat("M_Door", (0.055, 0.05, 0.045), 0.5)
    flat("M_DoorPaint", (0.10, 0.06, 0.05), 0.45)

    # window glass: see-through, reflective at grazing angles (cheap, clean interiors)
    m, nt, b = new_mat("M_WindowGlass")
    outn = nt.nodes[0]
    for l in list(nt.links):
        if l.to_node == outn:
            nt.links.remove(l)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    gl = nt.nodes.new('ShaderNodeBsdfGlossy')
    gl.inputs['Color'].default_value = (0.85, 0.88, 0.92, 1)
    gl.inputs['Roughness'].default_value = 0.05
    fr = nt.nodes.new('ShaderNodeFresnel')
    fr.inputs['IOR'].default_value = 1.45
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(fr.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], outn.inputs['Surface'])
    reg("M_WindowGlass", m)

    # interiors
    m, nt, b = new_mat("M_RoomWall")
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.50, 0.45, 0.38, 1)
    ramp.color_ramp.elements[1].color = (0.60, 0.55, 0.46, 1)
    e = ramp.color_ramp.elements.new(0.5)
    e.color = (0.42, 0.44, 0.40, 1)
    nt.links.new(oi.outputs['Random'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    reg("M_RoomWall", m)
    flat("M_RoomFloor", (0.22, 0.15, 0.09), 0.55)
    flat("M_RoomCeilDark", (0.28, 0.26, 0.22), 0.9)
    flat("M_FurnA", (0.09, 0.10, 0.12), 0.8)
    flat("M_FurnB", (0.42, 0.33, 0.22), 0.75)
    flat("M_FurnC", (0.55, 0.50, 0.40), 0.85)

    m, nt, b = new_mat("M_RoomLight")
    outn = nt.nodes[0]
    for l in list(nt.links):
        if l.to_node == outn:
            nt.links.remove(l)
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (1.0, 0.80, 0.58, 1)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mpn = nt.nodes.new('ShaderNodeMapping')
    mpn.inputs['Scale'].default_value = (0.25, 0.25, 0.25)
    nsl = nt.nodes.new('ShaderNodeTexNoise')
    nsl.inputs['Scale'].default_value = 1.4
    nsl.inputs['Detail'].default_value = 2.0
    nt.links.new(tc.outputs['Object'], mpn.inputs['Vector'])
    nt.links.new(mpn.outputs[0], nsl.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.25
    mr.inputs['From Max'].default_value = 0.75
    mr.inputs['To Min'].default_value = 0.35
    mr.inputs['To Max'].default_value = 2.1
    nt.links.new(nsl.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs[0], em.inputs['Strength'])
    nt.links.new(em.outputs[0], outn.inputs['Surface'])
    reg("M_RoomLight", m)

    flat("M_CurtainA", (0.62, 0.55, 0.42), 0.85)
    flat("M_CurtainB", (0.28, 0.32, 0.34), 0.85)
    flat("M_CurtainC", (0.70, 0.68, 0.62), 0.85)
    flat("M_AwningA", (0.06, 0.19, 0.10), 0.85)
    flat("M_AwningB", (0.42, 0.10, 0.08), 0.85)
    flat("M_AwningC", (0.60, 0.55, 0.38), 0.85)
    flat("M_AwningD", (0.13, 0.16, 0.25), 0.85)
    flat("M_SignA", (0.35, 0.06, 0.05), 0.45)
    flat("M_SignB", (0.75, 0.70, 0.55), 0.45)
    flat("M_SignC", (0.05, 0.09, 0.07), 0.45)
    flat("M_SignGold", (0.75, 0.52, 0.16), 0.35, metal=0.9)

    # ---- vegetation ----
    m, nt, b = new_mat("M_Bark")
    b.inputs['Base Color'].default_value = (0.13, 0.10, 0.075, 1)
    vo = nt.nodes.new('ShaderNodeTexVoronoi')
    vo.inputs['Scale'].default_value = 22.0
    bump_setup(nt, b, vo.outputs['Distance'], 0.5)
    b.inputs['Roughness'].default_value = 0.9
    reg("M_Bark", m)
    for nm, c1, c2 in (("M_LeafA", (0.055, 0.115, 0.028), (0.10, 0.19, 0.05)),
                       ("M_LeafB", (0.10, 0.16, 0.035), (0.16, 0.24, 0.06))):
        m, nt, b = new_mat(nm)
        n1, _, _ = noise_node(nt, 6.0, 6)
        mixn, fac, A, B, out = mix_rgba(nt)
        A.default_value = (*c1, 1)
        B.default_value = (*c2, 1)
        nt.links.new(n1.outputs['Fac'], fac)
        outn = nt.nodes[0]
        for l in list(nt.links):
            if l.to_node == outn:
                nt.links.remove(l)
        dif = nt.nodes.new('ShaderNodeBsdfDiffuse')
        nt.links.new(out, dif.inputs['Color'])
        tl = nt.nodes.new('ShaderNodeBsdfTranslucent')
        nt.links.new(out, tl.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMixShader')
        mx.inputs[0].default_value = 0.35
        nt.links.new(dif.outputs[0], mx.inputs[1])
        nt.links.new(tl.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], outn.inputs['Surface'])
        reg(nm, m)

    # ---- vehicles ----
    CARPAINTS = [
        ("M_CarW", (0.72, 0.72, 0.71)), ("M_CarK", (0.026, 0.026, 0.028)),
        ("M_CarB", (0.030, 0.055, 0.13)), ("M_CarR", (0.34, 0.020, 0.025)),
        ("M_CarG", (0.20, 0.24, 0.21)), ("M_CarS", (0.42, 0.43, 0.44)),
        ("M_CarY", (0.52, 0.32, 0.02)), ("M_CarT", (0.30, 0.27, 0.23)),
    ]
    for nm, col in CARPAINTS:
        m, nt, b = new_mat(nm)
        b.inputs['Base Color'].default_value = (*col, 1)
        b.inputs['Coat Weight'].default_value = 0.22
        b.inputs['Coat Roughness'].default_value = 0.24
        metal = 0.25 if nm in ("M_CarS", "M_CarT") else 0.05
        b.inputs['Metallic'].default_value = metal
        n2, _, _ = noise_node(nt, 4.0, 6)
        rmp = nt.nodes.new('ShaderNodeMapRange')
        rmp.inputs['From Min'].default_value = 0.35
        rmp.inputs['From Max'].default_value = 0.7
        rmp.inputs['To Min'].default_value = 0.30
        rmp.inputs['To Max'].default_value = 0.52
        nt.links.new(n2.outputs['Fac'], rmp.inputs['Value'])
        nt.links.new(rmp.outputs[0], b.inputs['Roughness'])
        bump_setup(nt, b, n2.outputs['Fac'], 0.02)
        reg(nm, m)
    flat("M_Tire", (0.014, 0.014, 0.015), 0.88)
    flat("M_Hub", (0.35, 0.35, 0.36), 0.3, metal=0.9)
    flat("M_CarTrim", (0.025, 0.025, 0.027), 0.5)
    flat("M_HeadLamp", (0.85, 0.85, 0.88), 0.15)
    flat("M_TailLamp", (0.32, 0.012, 0.012), 0.15)
    flat("M_Plate", (0.72, 0.72, 0.70), 0.5)
    flat("M_TruckBox", (0.68, 0.67, 0.64), 0.6)
    m, nt, b = new_mat("M_CarGlass")
    outn = nt.nodes[0]
    for l in list(nt.links):
        if l.to_node == outn:
            nt.links.remove(l)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    gl = nt.nodes.new('ShaderNodeBsdfGlossy')
    gl.inputs['Color'].default_value = (0.9, 0.92, 0.95, 1)
    gl.inputs['Roughness'].default_value = 0.03
    fr = nt.nodes.new('ShaderNodeFresnel')
    fr.inputs['IOR'].default_value = 1.45
    mx = nt.nodes.new('ShaderNodeMixShader')
    mx.inputs[0].default_value = 0.25
    nt.links.new(fr.outputs[0], mx.inputs[0])
    nt.links.new(gl.outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], outn.inputs['Surface'])
    reg("M_CarGlass", m)

    # ---- tram ----
    m, nt, b = new_mat("M_TramBurgundy")
    b.inputs['Base Color'].default_value = (0.082, 0.014, 0.019, 1)
    b.inputs['Coat Weight'].default_value = 0.22
    b.inputs['Coat Roughness'].default_value = 0.26
    b.inputs['Roughness'].default_value = 0.38
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'Y'
    wv.inputs['Scale'].default_value = 40.0
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    bump_setup(nt, b, wv.outputs['Fac'], 0.02)
    reg("M_TramBurgundy", m)

    m, nt, b = new_mat("M_TramCream")
    b.inputs['Base Color'].default_value = (0.66, 0.59, 0.42, 1)
    n2, _, _ = noise_node(nt, 8.0, 6)
    mixr, fac, A, B, out = mix_rgba(nt, 'MULTIPLY')
    A.default_value = (1, 1, 1, 1)
    B.default_value = (0.82, 0.82, 0.82, 1)
    nt.links.new(n2.outputs['Fac'], fac)
    nt.links.new(out, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.38
    bump_setup(nt, b, n2.outputs['Fac'], 0.02)
    reg("M_TramCream", m)

    flat("M_TramGold", (0.78, 0.55, 0.18), 0.28, metal=1.0)

    m, nt, b = new_mat("M_TramWood")
    b.inputs['Base Color'].default_value = (0.30, 0.185, 0.09, 1)
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'Y'
    wv.inputs['Scale'].default_value = 7.0
    wv.inputs['Distortion'].default_value = 4.0
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    mixr, fac, A, B, out = mix_rgba(nt, 'MULTIPLY')
    A.default_value = (1, 1, 1, 1)
    B.default_value = (0.78, 0.78, 0.78, 1)
    nt.links.new(wv.outputs['Fac'], fac)
    nt.links.new(out, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.45
    bump_setup(nt, b, wv.outputs['Fac'], 0.05)
    reg("M_TramWood", m)

    flat("M_TramFloor", (0.14, 0.10, 0.06), 0.4)
    flat("M_TramBrass", (0.72, 0.47, 0.15), 0.18, metal=1.0)

    m, nt, b = new_mat("M_TramGlass")
    outn = nt.nodes[0]
    for l in list(nt.links):
        if l.to_node == outn:
            nt.links.remove(l)
    gl = nt.nodes.new('ShaderNodeBsdfGlass')
    gl.inputs['Color'].default_value = (0.92, 0.93, 0.95, 1)
    gl.inputs['Roughness'].default_value = 0.02
    gl.inputs['IOR'].default_value = 1.45
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader')
    mx.inputs[0].default_value = 0.5
    nt.links.new(gl.outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], outn.inputs['Surface'])
    reg("M_TramGlass", m)

    flat("M_TramSkirt", (0.018, 0.028, 0.022), 0.6)
    flat("M_TramRoof", (0.50, 0.465, 0.37), 0.72)
    flat("M_TramCeil", (0.58, 0.53, 0.42), 0.7)
    flat("M_TramSteel", (0.05, 0.05, 0.052), 0.45, metal=0.85)
    flat("M_LeverRed", (0.30, 0.015, 0.015), 0.28, coat=0.4)
    flat("M_LampGlow", (1.0, 0.8, 0.5), 0.3, emit_col=(1.0, 0.75, 0.45), emit_str=7.0)

    # ---- street furniture / wires ----
    flat("M_PoleSteel", (0.16, 0.16, 0.17), 0.5, metal=0.85)
    flat("M_Wire", (0.012, 0.012, 0.013), 0.5, metal=0.8)
    flat("M_Hydrant", (0.26, 0.02, 0.02), 0.45, coat=0.3)
    flat("M_BenchWood", (0.30, 0.22, 0.13), 0.7)
    flat("M_BinGreen", (0.045, 0.07, 0.05), 0.7)
    flat("M_TankWood", (0.36, 0.27, 0.16), 0.8)

    # ---- towers / distance (with baked aerial haze) ----
    HAZE = (0.58, 0.66, 0.76)
    for tag, hz in (("N", 0.35), ("M", 0.6), ("F", 0.82)):
        m, nt, b = new_mat(f"M_TowerGlass_{tag}")
        b.inputs['Metallic'].default_value = 0.7
        b.inputs['Roughness'].default_value = 0.18
        br = nt.nodes.new('ShaderNodeTexBrick')
        br.inputs['Color1'].default_value = (1, 1, 1, 1)
        br.inputs['Color2'].default_value = (0.6, 0.6, 0.6, 1)
        br.inputs['Mortar'].default_value = (0.1, 0.1, 0.1, 1)
        br.inputs['Scale'].default_value = 1.0
        br.inputs['Mortar Size'].default_value = 0.01
        br.inputs['Brick Width'].default_value = 1.6
        br.inputs['Row Height'].default_value = 0.28
        br.offset = 0.0
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
        mixh, fh, Ah, Bh, outh = mix_rgba(nt)
        Ah.default_value = (0.035, 0.055, 0.075, 1)
        Bh.default_value = (*HAZE, 1)
        fh.default_value = hz
        nt.links.new(outh, b.inputs['Base Color'])
        bump_setup(nt, b, br.outputs['Fac'], 0.1)
        reg(f"M_TowerGlass_{tag}", m)

        m, nt, b = new_mat(f"M_TowerConc_{tag}")
        b.inputs['Roughness'].default_value = 0.6
        br = nt.nodes.new('ShaderNodeTexBrick')
        br.inputs['Color1'].default_value = (0.32, 0.31, 0.30, 1)
        br.inputs['Color2'].default_value = (0.27, 0.26, 0.25, 1)
        br.inputs['Mortar'].default_value = (0.2, 0.2, 0.2, 1)
        br.inputs['Scale'].default_value = 1.0
        br.inputs['Mortar Size'].default_value = 0.012
        br.inputs['Brick Width'].default_value = 1.2
        br.inputs['Row Height'].default_value = 0.35
        br.offset = 0.0
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
        nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
        mixh, fh, Ah, Bh, outh = mix_rgba(nt)
        Ah.default_value = (0.3, 0.29, 0.28, 1)
        Bh.default_value = (*HAZE, 1)
        fh.default_value = hz
        nt.links.new(outh, b.inputs['Base Color'])
        bump_setup(nt, b, br.outputs['Fac'], 0.12)
        reg(f"M_TowerConc_{tag}", m)

        m, nt, b = new_mat(f"M_Midrise_{tag}")
        b.inputs['Roughness'].default_value = 0.65
        br = nt.nodes.new('ShaderNodeTexBrick')
        br.inputs['Color1'].default_value = (0.38, 0.35, 0.31, 1)
        br.inputs['Color2'].default_value = (0.33, 0.30, 0.26, 1)
        br.inputs['Mortar'].default_value = (0.16, 0.16, 0.15, 1)
        br.inputs['Scale'].default_value = 1.0
        br.inputs['Mortar Size'].default_value = 0.014
        br.inputs['Brick Width'].default_value = 1.1
        br.inputs['Row Height'].default_value = 0.9
        br.offset = 0.0
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
        nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
        mixh, fh, Ah, Bh, outh = mix_rgba(nt)
        Ah.default_value = (0.35, 0.32, 0.28, 1)
        Bh.default_value = (*HAZE, 1)
        fh.default_value = hz
        nt.links.new(outh, b.inputs['Base Color'])
        bump_setup(nt, b, br.outputs['Fac'], 0.14)
        reg(f"M_Midrise_{tag}", m)

    m, nt, b = new_mat("M_HillFar")
    b.inputs['Roughness'].default_value = 0.9
    reg("M_HillFar", m)

build_materials()

ALL_MATS = [MATS[n] for n in MORD]
def set_mats(me):
    for m in ALL_MATS:
        me.materials.append(m)

# ----------------------------------------------------------------------------
# Geometry helpers
# ----------------------------------------------------------------------------
def _M(parent, center, rot, size=None):
    T = Matrix.Translation(Vector(center)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
    if size is not None:
        T = T @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    if parent is not None:
        T = parent @ T
    return T

def add_box(bm, parent, mat, center, size, rot=(0, 0, 0), bevel=0.0, seg=2):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    vs = ret['verts']
    bmesh.ops.transform(bm, matrix=_M(parent, center, rot, size), verts=vs)
    seed_fs = set()
    for v in vs:
        for f in v.link_faces:
            seed_fs.add(f)
    if bevel > 0:
        es = set()
        for v in vs:
            es.update(v.link_edges)
        bmesh.ops.bevel(bm, geom=list(vs) + list(es), offset=bevel, segments=seg, profile=0.62,
                        affect='EDGES', clamp_overlap=True)
        fs = set()
        stack = [f for f in seed_fs if f.is_valid]
        while stack:
            f = stack.pop()
            if f in fs:
                continue
            fs.add(f)
            for e in f.edges:
                stack.extend(f2 for f2 in e.link_faces if f2 not in fs)
        seed_fs = fs
    for f in seed_fs:
        f.material_index = mat

def _set_mat_faces(verts, mat):
    fs = set()
    for v in verts:
        for f in v.link_faces:
            fs.add(f)
    for f in fs:
        f.material_index = mat

def add_cyl(bm, parent, mat, center, r1, r2, depth, rot=(0, 0, 0), seg=16, cap=True):
    ret = bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg,
                                radius1=r1, radius2=r2, depth=depth)
    vs = ret['verts']
    bmesh.ops.transform(bm, matrix=_M(parent, center, rot), verts=vs)
    _set_mat_faces(vs, mat)
    return vs

def add_sphere(bm, parent, mat, center, radius, lumpy=0.0, subdiv=2, rng=None, rot=(0, 0, 0)):
    ret = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    vs = ret['verts']
    if lumpy and rng is not None:
        for v in vs:
            v.co += v.co.normalized() * rng.uniform(-lumpy, lumpy) * radius
    bmesh.ops.transform(bm, matrix=_M(parent, center, rot), verts=vs)
    _set_mat_faces(vs, mat)
    for v in vs:
        for f in v.link_faces:
            f.smooth = True
    return vs

def add_torus(bm, parent, mat, center, R_, r, maj=18, mino=8, arc=2 * pi, rot=(0, 0, 0)):
    rings = []
    for i in range(maj + 1):
        u = arc * i / maj
        ring = []
        for j in range(mino):
            v = 2 * pi * j / mino
            x = (R_ + r * cos(v)) * cos(u)
            y = (R_ + r * cos(v)) * sin(u)
            z = r * sin(v)
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    vs_all = [v for ring in rings for v in ring]
    for i in range(maj):
        for j in range(mino):
            a = rings[i][j]
            b_ = rings[i + 1][j]
            c = rings[i + 1][(j + 1) % mino]
            d = rings[i][(j + 1) % mino]
            try:
                f = bm.faces.new((a, b_, c, d))
                f.material_index = mat
                f.smooth = True
            except ValueError:
                pass
    bmesh.ops.transform(bm, matrix=_M(parent, center, rot), verts=vs_all)
    bmesh.ops.remove_doubles(bm, verts=vs_all, dist=1e-5)
    return vs_all

def add_text(bm, parent, mat, body, size, extrude, loc, rot=(0, 0, 0)):
    cu = bpy.data.curves.new('tmp_text', 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    tob = bpy.data.objects.new('tmp_text', cu)
    me = tob.to_mesh()
    tmp = bmesh.new()
    tmp.from_mesh(me)
    tob.to_mesh_clear()
    bpy.data.objects.remove(tob)
    bpy.data.curves.remove(cu)
    T = _M(parent, loc, rot)
    vmap = {}
    for v in tmp.verts:
        vmap[v] = bm.verts.new(T @ v.co)
    for f in tmp.faces:
        try:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = mat
            nf.smooth = False
        except ValueError:
            pass
    tmp.free()

def smooth_by_angle(obj, ang=38.0):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    a = radians(ang)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            if e.calc_face_angle() > a:
                e.smooth = False
        else:
            e.smooth = False
    bm.to_mesh(obj.data)
    bm.free()

def commit(bm, name, col, smooth=38.0, mats=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if mats is None:
        set_mats(me)
    else:
        for m in mats:
            me.materials.append(m)
    if smooth:
        smooth_by_angle(ob, smooth)
    return ob

def side_matrix(side, y0, w):
    if side == 'W':
        return Matrix.Translation((-10.4, y0, 0))
    return Matrix.Translation((11.4, y0 + w, 0)) @ Matrix.Rotation(pi, 4, 'Z')

# ----------------------------------------------------------------------------
# Street
# ----------------------------------------------------------------------------
STREET_Y0, STREET_Y1 = -70.0, 280.0
STREET_LEN = STREET_Y1 - STREET_Y0

bm = bmesh.new()
add_box(bm, None, MIDX["M_Asphalt"], (0.8, (STREET_Y0 + STREET_Y1) / 2, -0.03), (12.0, STREET_LEN + 4, 0.06))
add_box(bm, None, MIDX["M_TransitRed"], (1.1, (STREET_Y0 + STREET_Y1) / 2, 0.006), (3.6, STREET_LEN, 0.012))
for x in (0.55, 1.57):
    add_box(bm, None, MIDX["M_TrackBed"], (x, (STREET_Y0 + STREET_Y1) / 2, 0.008), (0.28, STREET_LEN, 0.016))
add_box(bm, None, MIDX["M_Slot"], (1.06, (STREET_Y0 + STREET_Y1) / 2, 0.0225), (0.075, STREET_LEN, 0.045))
for x in (0.298, 1.822):
    add_box(bm, None, MIDX["M_SteelRail"], (x, (STREET_Y0 + STREET_Y1) / 2, 0.03), (0.10, STREET_LEN, 0.06))
yy = STREET_Y0 + 4
while yy < STREET_Y1:
    add_box(bm, None, MIDX["M_YokeSteel"], (1.06, yy, 0.058), (2.3, 0.09, 0.016))
    yy += 8.0
for x in (-5.03, 6.62):
    add_box(bm, None, MIDX["M_Gutter"], (x, (STREET_Y0 + STREET_Y1) / 2, 0.005), (0.34, STREET_LEN, 0.010))
for x in (-0.90, 3.10):
    add_box(bm, None, MIDX["M_LineWhite"], (x, (STREET_Y0 + STREET_Y1) / 2, 0.007), (0.09, STREET_LEN, 0.012))
for i in range(12):
    cy_ = rr(STREET_Y0 + 10, STREET_Y1 - 10)
    cx_ = rr(-4.4, 6.0)
    vs = []
    n = ri(5, 7)
    ang0 = rr(0, 6.28)
    for k in range(n):
        a = ang0 + 2 * pi * k / n + rr(-0.2, 0.2)
        r_ = rr(0.35, 1.3)
        vs.append(bm.verts.new((cx_ + r_ * cos(a), cy_ + r_ * 1.7 * sin(a), 0.009)))
    f = bm.faces.new(vs)
    f.material_index = MIDX["M_Patch"]
    f.smooth = False
for i in range(6):
    y0 = rr(STREET_Y0 + 5, STREET_Y1 - 40)
    L = rr(8, 30)
    x0 = rr(-4.5, 5.5)
    add_box(bm, None, MIDX["M_Patch"], (x0, y0 + L / 2, 0.009), (0.05, L, 0.018))
for (mx_, my_) in [(-2.5, 30), (5.0, 82), (-2.2, 190), (4.6, 236), (5.2, -20), (-3.0, 120)]:
    add_cyl(bm, None, MIDX["M_Manhole"], (mx_, my_, 0.012), 0.35, 0.35, 0.024, seg=24)
for (gx, gy) in [(-5.0, 18), (-5.0, 118), (-5.0, 218), (6.62, 65), (6.62, 165)]:
    add_box(bm, None, MIDX["M_Grate"], (gx, gy, 0.012), (0.26, 0.5, 0.024))
cwy = 148.0
xx = -5.0
while xx < 6.8:
    add_box(bm, None, MIDX["M_LineWhite"], (xx + 0.3, cwy, 0.008), (0.6, 2.6, 0.014))
    xx += 1.3
add_box(bm, None, MIDX["M_LineWhite"], (0.8, 144.2, 0.008), (12.0, 0.45, 0.014))
for (x0, x1) in ((-10.4, -5.2), (6.8, 11.4)):
    add_box(bm, None, MIDX["M_Concrete"], ((x0 + x1) / 2, (STREET_Y0 + STREET_Y1) / 2, 0.075),
            (x1 - x0, STREET_LEN + 4, 0.15))
for cx_ in (-5.28, 6.88):
    add_box(bm, None, MIDX["M_Curb"], (cx_, (STREET_Y0 + STREET_Y1) / 2, 0.075), (0.16, STREET_LEN + 4, 0.16))
commit(bm, "Street", COLS["Street"])

# tree pits
bm = bmesh.new()
TREE_SPOTS = []
for tx in (-6.6, 8.1):
    yy = -50.0
    while yy < 255.0:
        if not (140 < yy < 156) and R.random() < 0.92:
            off = rr(-2.5, 2.5)
            TREE_SPOTS.append((tx, yy + off))
            add_box(bm, None, MIDX["M_Mulch"], (tx, yy + off, 0.152), (1.3, 1.3, 0.02))
        yy += rr(11.0, 19.0)
commit(bm, "TreePits", COLS["Trees"])

# ground far beyond city
bm = bmesh.new()
add_box(bm, None, MIDX["M_GroundFar"], (0, 900, -0.6), (3000, 3000, 1.2))
add_box(bm, None, MIDX["M_GroundFar"], (0, -400, -0.6), (3000, 800, 1.2))
commit(bm, "GroundFar", COLS["Street"])

# ----------------------------------------------------------------------------
# Buildings
# ----------------------------------------------------------------------------
SHOP_NAMES = ["MOLLIE'S", "GREENS & CO", "PHARMACY", "RECORDS", "SUPPER CLUB", "MARKET", "COFFEE", "BOOKS",
              "HARDWARE", "LAUNDRY", "DELI", "FLOWERS", "HOTEL SAN CARLOS", "PIES", "BARBER", "CAMERA",
              "TICKETS", "TOYS"]
BODY_NAMES = [n for n in MORD if n.startswith("M_Fac_")]
TRIM_NAMES = [n for n in MORD if n.startswith("M_Trim_")]
AWNING_MATS = ["M_AwningA", "M_AwningB", "M_AwningC", "M_AwningD"]
SIGN_MATS = ["M_SignA", "M_SignB", "M_SignC"]
CURTAIN_MATS = ["M_CurtainA", "M_CurtainB", "M_CurtainC"]
FURN_MATS = ["M_FurnA", "M_FurnB", "M_FurnC"]
GROUND_Y0 = -62.0
BUILD_END = 252.0

def window_assembly(bm, P, mat_trim, wy, sill, wh, ww, with_ac=False):
    I = MIDX
    for sy in (-1, 1):
        add_box(bm, P, I["M_RoomWall"], (-0.125, wy + sy * (ww / 2 - 0.03), sill + wh / 2), (0.25, 0.06, wh))
    add_box(bm, P, I["M_RoomWall"], (-0.125, wy, sill + wh - 0.03), (0.25, ww, 0.06))
    add_box(bm, P, I["M_RoomWall"], (-0.125, wy, sill + 0.03), (0.25, ww, 0.06))
    for sy in (-1, 1):
        add_box(bm, P, mat_trim, (0.012, wy + sy * (ww / 2 + 0.035), sill + wh / 2), (0.09, 0.07, wh + 0.14))
    add_box(bm, P, mat_trim, (0.012, wy, sill + wh + 0.035), (0.09, ww + 0.14, 0.07))
    add_box(bm, P, mat_trim, (0.03, wy, sill - 0.03), (0.16, ww + 0.2, 0.07))
    add_box(bm, P, mat_trim, (0.012, wy, sill), (0.07, ww + 0.06, 0.06))
    add_box(bm, P, I["M_WindowGlass"], (-0.20, wy, sill + wh / 2), (0.015, ww - 0.04, wh - 0.04))
    add_box(bm, P, mat_trim, (-0.215, wy, sill + wh / 2), (0.02, ww - 0.06, 0.05))
    room_w = ww + 0.14
    add_box(bm, P, I["M_RoomWall"], (-1.32, wy, sill + wh / 2 + 0.1), (0.04, room_w, wh + 0.25))
    for sy in (-1, 1):
        add_box(bm, P, I["M_RoomWall"], (-0.80, wy + sy * (room_w / 2 - 0.02), sill + wh / 2 + 0.1), (1.06, 0.04, wh + 0.25))
    add_box(bm, P, I["M_RoomLight"], (-0.80, wy, sill + wh + 0.06), (1.06, room_w, 0.05))
    add_box(bm, P, I["M_RoomFloor"], (-0.80, wy, sill - 0.02), (1.06, room_w, 0.05))
    nf = ri(0, 2)
    for k in range(nf):
        fx = rr(-0.55, -1.15)
        fy = wy + rr(-room_w / 2 + 0.3, room_w / 2 - 0.3)
        add_box(bm, P, I[rc(FURN_MATS)], (fx, fy, sill + rr(0.2, 0.45)),
                (rr(0.35, 0.75), rr(0.35, 0.7), rr(0.3, 0.9)), rot=(0, 0, rr(-0.15, 0.15)))
    if R.random() < 0.42:
        sy = rc((-1, 1))
        add_box(bm, P, I[rc(CURTAIN_MATS)], (-0.33, wy + sy * (ww / 2 - 0.18), sill + wh / 2 + 0.05),
                (0.03, ww * rr(0.3, 0.5), wh * 0.92))
    if R.random() < 0.15:
        add_box(bm, P, I["M_CurtainC"], (-0.31, wy, sill + wh - 0.28), (0.02, ww - 0.1, 0.5))
    if with_ac:
        add_box(bm, P, I["M_FurnA"], (0.20, wy, sill + 0.20), (0.38, 0.44, 0.32), bevel=0.03, seg=1)

def ground_residential(bm, P, I, mat_body, mat_trim, w):
    door_y = w * 0.5 + rr(-w * 0.2, w * 0.2)
    for s in range(3):
        add_box(bm, P, I["M_Concrete"], (0.55 - s * 0.24, door_y, 0.08 + s * 0.13), (1.6 + s * 0.4, 1.5, 0.16))
    add_box(bm, P, I["M_Concrete"], (0.28, door_y, 0.55), (1.4, 1.7, 0.18))
    for sy in (-1, 1):
        for sgn in range(3):
            add_cyl(bm, P, I["M_FireEscape"], (0.85, door_y + sy * 0.7, 0.41 + 0.16 * sgn), 0.014, 0.014, 1.0, seg=8)
    add_cyl(bm, P, I["M_FireEscape"], (0.85, door_y, 0.9), 0.014, 0.014, 1.4, rot=(0, pi / 2, 0), seg=8)
    add_box(bm, P, mat_body, (-0.06, door_y, 1.7), (0.24, 1.15, 3.4))
    add_box(bm, P, I["M_DoorPaint"], (-0.10, door_y, 1.02), (0.06, 0.95, 2.05))
    add_box(bm, P, I["M_TramGlass"], (-0.135, door_y, 1.75), (0.02, 0.8, 0.62))
    add_box(bm, P, mat_trim, (0.02, door_y, 2.15), (0.1, 1.35, 0.1))
    add_box(bm, P, mat_trim, (0.10, door_y, 2.42), (0.55, 1.45, 0.09))
    for sy in (-1, 1):
        wy = door_y + sy * (1.6 + rr(0, 1.2))
        if 0.8 < wy < w - 0.8:
            window_assembly(bm, P, mat_trim, wy, 0.85, 1.5, 1.0)

def ground_storefront(bm, P, I, mat_trim, w, name):
    nseg = max(2, int(w / 2.6))
    segw = (w - 0.7) / nseg
    add_box(bm, P, mat_trim, (-0.10, w / 2, 0.275), (0.26, w - 0.6, 0.55))
    for k in range(nseg + 1):
        y = min(0.35 + k * segw, w - 0.35)
        add_box(bm, P, mat_trim, (-0.11, y, 1.62), (0.28, 0.09, 2.35))
    add_box(bm, P, I["M_WindowGlass"], (-0.17, w / 2, 1.58), (0.03, w - 0.85, 1.9))
    add_box(bm, P, I["M_WindowGlass"], (-0.17, w / 2, 2.68), (0.03, w - 0.7, 0.42))
    add_box(bm, P, I["M_DoorPaint"], (-0.16, w / 2 + rr(-1.2, 1.2), 1.42), (0.06, 1.0, 1.95))
    add_box(bm, P, I[rc(SIGN_MATS)], (0.06, w / 2, 3.22), (0.14, w - 0.5, 0.62))
    add_text(bm, P, I["M_SignGold"], name, min(0.30, (w - 1.4) / max(6, len(name)) * 1.7), 0.012,
             (0.145, w / 2, 3.22), rot=(0, pi / 2, 0))
    a_i = MIDX[rc(AWNING_MATS)]
    add_box(bm, P, a_i, (0.72, w / 2, 2.62), (1.45, w - 1.0, 0.05), rot=(0, radians(-24), 0))
    if R.random() < 0.4:
        by = rr(1.2, w - 1.2)
        add_box(bm, P, I["M_FireEscape"], (0.30, by, 3.1), (0.7, 0.03, 0.03))
        add_box(bm, P, I[rc(SIGN_MATS)], (0.62, by, 3.55), (0.06, 0.05, 0.95))
        add_text(bm, P, I["M_SignGold"], name[:10], 0.085, 0.008, (0.655, by, 3.55), rot=(0, pi / 2, 0))

def building(side, y0, w):
    style = rc("AABBBC")
    floors = rng = 0
    floors = ri(2, 4) if style == 'C' else ri(3, 5)
    ground_h = 3.55 if style in ('B', 'C') and R.random() < 0.65 else 2.9
    fl_h = 2.80
    depth = rr(12.5, 15.0)
    h = ground_h + (floors - 1) * fl_h
    body_i = MIDX[rc(BODY_NAMES)]
    trim_i = MIDX[rc(TRIM_NAMES)]
    I = MIDX
    bm = bmesh.new()
    P = side_matrix(side, y0, w)

    # structural shell (slabs, party walls, rear wall, roof)
    for fl in range(floors + 1):
        z = 0.05 if fl == 0 else max(0.0, ground_h + fl * fl_h - fl_h / 2) if fl < floors else h + 0.02
        add_box(bm, P, I["M_RoomFloor"], (-depth / 2 - 0.1, w / 2, z), (depth, w, 0.12))
    add_box(bm, P, I["M_RoomCeilDark"], (-depth + 0.07, w / 2, h / 2), (0.14, w, h))
    for sy in (0.07, w - 0.07):
        add_box(bm, P, I["M_RoomCeilDark"], (-depth / 2 - 0.1, sy, h / 2), (depth - 0.2, 0.14, h))
    add_box(bm, P, I["M_RoofTar"], (-depth / 2 - 0.1, w / 2, h + 0.10), (depth + 0.2, w, 0.14))

    # facade: edge pilasters + piers
    margin = rr(1.0, 1.4)
    n_win = max(2, int((w - 2 * margin) / 2.3) + 1)
    pitch = (w - 2 * margin) / n_win
    ww = min(1.15, pitch * 0.60)
    wh = 1.5
    for py in (0.0, w):
        add_box(bm, P, body_i, (0.05, py, h / 2), (0.22, 0.24, h + 0.55), bevel=0.03, seg=1)
    for k in range(n_win - 1):
        py = margin + (k + 1) * pitch
        add_box(bm, P, body_i, (0.035, py, h / 2), (0.16, 0.20, h + 0.5), bevel=0.02, seg=1)
    for fl in range(floors):
        base = ground_h + fl * fl_h
        add_box(bm, P, body_i, (0.035, w / 2, base - 0.36), (0.16, w, 0.55), bevel=0.02, seg=1)
    add_box(bm, P, body_i, (0.04, w / 2, 0.45), (0.20, w, 0.9))
    add_box(bm, P, body_i, (0.035, w / 2, h - 0.25), (0.16, w, 0.5), bevel=0.02, seg=1)

    # ground floor
    if style in ('B', 'C') and R.random() < 0.72:
        ground_storefront(bm, P, I, trim_i, w, rc(SHOP_NAMES))
    else:
        ground_residential(bm, P, I, body_i, trim_i, w)

    # upper floors
    for fl in range(floors):
        base = ground_h + fl * fl_h
        sill = base + 0.80
        for k in range(n_win):
            wy = margin + pitch * (k + 0.5)
            if style == 'A' and fl > 0 and k % 2 == 0:
                bw = min(1.75, pitch * 0.92)
                bh = fl_h - 0.1
                add_box(bm, P, body_i, (0.28, wy, base + bh / 2 - 0.05), (0.20, bw, bh))
                add_box(bm, P, trim_i, (0.32, wy, base + bh - 0.02), (0.34, bw + 0.25, 0.10), bevel=0.02, seg=1)
                add_box(bm, P, trim_i, (0.30, wy - bw / 2 + 0.1, base + 0.2), (0.22, 0.1, 0.45), rot=(radians(15), 0, 0))
                add_box(bm, P, trim_i, (0.30, wy + bw / 2 - 0.1, base + 0.2), (0.22, 0.1, 0.45), rot=(radians(-15), 0, 0))
                Pb = P @ Matrix.Translation((0.38, 0, 0))
                window_assembly(bm, Pb, trim_i, wy, sill, wh, bw - 0.55)
                for sy in (-1, 1):
                    Ps = P @ Matrix.Translation((0.24, sy * (bw / 2 - 0.07), 0)) @ \
                        Euler((0, 0, sy * radians(-58)), 'XYZ').to_matrix().to_4x4()
                    add_box(bm, Ps, body_i, (-0.02, 0, base + bh / 2 - 0.05), (0.14, 0.78, bh))
                    add_box(bm, Ps, I["M_WindowGlass"], (-0.09, 0.0, base + bh / 2 - 0.05), (0.02, 0.6, wh - 0.1))
                    add_box(bm, Ps, trim_i, (-0.02, 0.34, base + bh / 2 - 0.05), (0.12, 0.07, bh))
                    add_box(bm, Ps, trim_i, (-0.02, -0.34, base + bh / 2 - 0.05), (0.12, 0.07, bh))
            else:
                window_assembly(bm, P, trim_i, wy, sill, wh, ww, with_ac=(R.random() < 0.10 and fl > 0))
        add_box(bm, P, trim_i, (0.045, w / 2, base - 0.075), (0.14, w, 0.15), bevel=0.015, seg=1)

    # fire escape
    if style in ('B', 'C') and R.random() < 0.55:
        fe_y = margin + pitch * ri(0, n_win - 1) + pitch / 2
        for fl in range(1, floors):
            z = ground_h + fl * fl_h
            add_box(bm, P, I["M_FireEscape"], (0.52, fe_y, z + 0.02), (0.7, 1.7, 0.04))
            add_box(bm, P, I["M_FireEscape"], (0.88, fe_y, z + 0.52), (0.03, 1.7, 0.03))
            add_box(bm, P, I["M_FireEscape"], (0.88, fe_y, z + 1.02), (0.03, 1.7, 0.03))
            for sy in (-0.75, 0.0, 0.75):
                add_cyl(bm, P, I["M_FireEscape"], (0.88, fe_y + sy, z + 0.55), 0.016, 0.016, 1.05, seg=8)
            if fl < floors - 1:
                L = math.hypot(0.72, fl_h)
                rot_y = math.atan2(0.72, fl_h)
                sgn = 1 if (fl % 2 == 0) else -1
                add_box(bm, P, I["M_FireEscape"], (0.52 + sgn * 0.36, fe_y, z + fl_h / 2 + 0.02),
                        (L, 0.62, 0.035), rot=(0, sgn * rot_y, 0))

    # cornice + parapet + roof items
    add_box(bm, P, trim_i, (0.16, w / 2, h + 0.13), (0.34, w + 0.35, 0.30), bevel=0.03, seg=1)
    add_box(bm, P, trim_i, (0.07, w / 2, h - 0.10), (0.16, w + 0.15, 0.16), bevel=0.02, seg=1)
    nd = int((w + 0.2) / 0.24)
    for k in range(nd):
        yy = 0.1 + k * 0.24
        add_box(bm, P, trim_i, (0.045, yy, h - 0.02), (0.10, 0.09, 0.16))
    add_box(bm, P, body_i, (0.05, w / 2, h + 0.65), (0.16, w + 0.3, 0.85))
    add_box(bm, P, trim_i, (0.07, w / 2, h + 1.08), (0.24, w + 0.42, 0.08))
    for k in range(ri(0, 2)):
        chy = rr(0.8, w - 0.8)
        chx = -1.6 - rr(0, 3)
        add_box(bm, P, I["M_Brick"], (chx, chy, h + 0.75), (0.55, 0.75, 1.5))
        add_box(bm, P, I["M_Curb"], (chx, chy, h + 1.53), (0.7, 0.9, 0.08))
    if R.random() < 0.3:
        add_box(bm, P, I["M_FurnA"], (-3.0, rr(2, w - 2), h + 0.35), (0.85, 0.85, 0.5), bevel=0.04, seg=1)
    if R.random() < 0.09 and floors >= 4:
        tx, ty = -3.2, w / 2
        for sx in (-0.55, 0.55):
            for sy2 in (-0.5, 0.5):
                add_cyl(bm, P, I["M_TramWood"], (tx + sx, ty + sy2, h + 0.75), 0.06, 0.06, 1.5, seg=10)
        add_cyl(bm, P, I["M_TankWood"], (tx, ty, h + 2.25), 0.95, 0.95, 1.7, seg=20)
        add_cyl(bm, P, I["M_TramRoof"], (tx, ty, h + 3.2), 0.06, 1.08, 0.45, seg=20)
    if R.random() < 0.5:
        add_cyl(bm, P, I["M_Trim_06"], (0.05, rr(0.6, w - 0.6), h * 0.5), 0.028, 0.028, h * 0.95, seg=8)
    commit(bm, f"Bld_{side}_{y0:.0f}", COLS["Buildings"])

cursors = {'W': GROUND_Y0, 'E': GROUND_Y0}
while cursors['W'] < BUILD_END or cursors['E'] < BUILD_END:
    for side in ('W', 'E'):
        if cursors[side] < BUILD_END:
            w = rr(9.0, 15.5)
            building(side, cursors[side], w)
            cursors[side] += w + 0.05

# ----------------------------------------------------------------------------
# Mid-rise row + distant towers + hills
# ----------------------------------------------------------------------------
def midrise(side, y0, w, h, d):
    bm = bmesh.new()
    P = side_matrix(side, y0, w)
    mi = MIDX[f"M_Midrise_{rc('NMF')}"]
    add_box(bm, P, mi, (-d / 2, w / 2, h / 2), (d, w, h), bevel=0.05, seg=1)
    add_box(bm, P, MIDX["M_RoofTar"], (-d / 2, w / 2, h + 0.06), (d + 0.1, w + 0.1, 0.12))
    add_box(bm, P, MIDX["M_Curb"], (0.03, w / 2, h + 0.5), (0.2, w + 0.2, 0.85))
    commit(bm, f"Mid_{side}_{y0:.0f}", COLS["Towers"])

for side in ('W', 'E'):
    y = 240.0
    while y < 330.0:
        w = rr(10, 18)
        midrise(side, y, w, rr(12, 30), rr(10, 14))
        y += w + 0.5

def tower(x, y, w, d, h, style):
    bm = bmesh.new()
    if style == 0:
        m1 = MIDX[f"M_TowerGlass_{rc('NMF')}"]
        m2 = MIDX[f"M_TowerConc_{rc('NMF')}"]
    else:
        m1 = MIDX[f"M_TowerConc_{rc('NMF')}"]
        m2 = MIDX[f"M_TowerGlass_{rc('NMF')}"]
    tiers = ri(2, 4)
    z = 0.0
    cw, cd = w, d
    for t in range(tiers):
        th = h * rr(0.3, 0.6) / (t + 1) if t < tiers - 1 else h - z
        add_box(bm, None, m1, (x, y, z + th / 2), (cw, cd, th), bevel=0.12, seg=1)
        z += th
        cw *= rr(0.72, 0.88)
        cd *= rr(0.72, 0.88)
    add_box(bm, None, m2, (x, y, z + 0.5), (cw + 1.5, cd + 1.5, 1.0))
    if R.random() < 0.4:
        add_cyl(bm, None, m2, (x, y, z + rr(4, 9)), 0.25, 0.1, rr(8, 18), seg=8)
    commit(bm, f"Tower_{x:.0f}_{y:.0f}", COLS["Towers"])

for i in range(26):
    x = rr(-190, 195)
    y = rr(360, 660)
    if abs(x) < 25 and y < 420:
        continue
    tower(x, y, rr(16, 44), rr(16, 44), rr(45, 165), ri(0, 1))
tower(-45, 330, 24, 24, 62, 0)
tower(52, 355, 26, 26, 80, 1)
tower(120, 300, 22, 22, 48, 1)

bm = bmesh.new()
for (hx, hy, rx, ry, rz) in ((-420, 900, 340, 300, 95), (380, 950, 420, 340, 120), (60, 1250, 520, 380, 80)):
    ret = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    T = Matrix.Translation((hx, hy, -15)) @ Matrix.Diagonal((rx, ry, rz, 1.0))
    bmesh.ops.transform(bm, matrix=T, verts=ret['verts'])
    for f in ret['verts'][0].link_faces:
        f.material_index = MIDX["M_HillFar"]
        f.smooth = True
    for v in ret['verts']:
        for f in v.link_faces:
            f.material_index = MIDX["M_HillFar"]
            f.smooth = True
commit(bm, "FarHills", COLS["Towers"], smooth=50.0)

# ----------------------------------------------------------------------------
# Trees (3 variants, instanced)
# ----------------------------------------------------------------------------
def build_tree_variant(seed):
    rng = random.Random(seed)
    bm = bmesh.new()
    I = MIDX
    h = rng.uniform(6.5, 10.5)
    tip = Vector((0, 0, 0))
    zc = 0.0
    segs = rng.randint(3, 5)
    for s in range(segs):
        t0, t1 = s / segs, (s + 1) / segs
        r0 = 0.22 * (1 - 0.55 * t0)
        r1 = 0.22 * (1 - 0.55 * t1)
        dzz = h / segs
        c0 = tip.copy()
        nseg = tip + Vector((rng.uniform(-0.28, 0.28), rng.uniform(-0.28, 0.28), dzz))
        dvec = nseg - c0
        rot = dvec.to_track_quat('Z', 'Y').to_euler()
        add_cyl(bm, None, I["M_Bark"], (c0 + nseg) / 2 + Vector((0, 0, zc)), r0, r1, dvec.length, rot=rot, seg=10)
        tip = nseg
    nb = rng.randint(4, 6)
    tips = []
    for b in range(nb):
        a = 2 * pi * b / nb + rng.uniform(-0.4, 0.4)
        el = rng.uniform(0.55, 1.15)
        bl = rng.uniform(1.4, 2.6)
        base = tip + Vector((0, 0, -h * 0.18 * rng.random()))
        dvec = Vector((cos(a) * cos(el), sin(a) * cos(el), sin(el)))
        end = base + dvec * bl
        mid = base + dvec * (bl * 0.55) + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 0.2))
        rot = (mid - base).to_track_quat('Z', 'Y').to_euler()
        add_cyl(bm, None, I["M_Bark"], (base + mid) / 2, 0.09, 0.05, (mid - base).length, rot=rot, seg=8)
        rot2 = (end - mid).to_track_quat('Z', 'Y').to_euler()
        add_cyl(bm, None, I["M_Bark"], (mid + end) / 2, 0.05, 0.03, (end - mid).length, rot=rot2, seg=8)
        tips.append(end)
        for t in range(2):
            a2 = a + rng.uniform(-1.2, 1.2)
            end2 = mid + Vector((cos(a2), sin(a2), rng.uniform(0.3, 0.9))) * rng.uniform(0.7, 1.2)
            rot3 = (end2 - mid).to_track_quat('Z', 'Y').to_euler()
            add_cyl(bm, None, I["M_Bark"], (mid + end2) / 2, 0.03, 0.015, (end2 - mid).length, rot=rot3, seg=6)
            tips.append(end2)
    lm = rc(("M_LeafA", "M_LeafA", "M_LeafB"))
    li = MIDX[lm]
    for t in tips:
        ncl = rng.randint(2, 4)
        for k in range(ncl):
            c = t + Vector((rng.uniform(-0.9, 0.9), rng.uniform(-0.9, 0.9), rng.uniform(-0.55, 0.75)))
            add_sphere(bm, None, li, c, rng.uniform(0.55, 1.05), 0.30, 2, rng)
    return commit(bm, f"Tree_{seed}", COLS["Trees"], smooth=50.0)

tree_protos = [build_tree_variant(101 + k) for k in range(3)]
tree_leaf_variants = ["M_LeafA", "M_LeafB"]
for k, (tx, ty) in enumerate(TREE_SPOTS):
    proto = tree_protos[k % 3]
    ob = bpy.data.objects.new(f"Tree_{k}", proto.data)
    COLS["Trees"].objects.link(ob)
    ob.location = (tx + rr(-0.4, 0.4), ty + rr(-1.0, 1.0), 0.15)
    ob.rotation_euler = (0, 0, rr(0, 6.28))
    s = rr(0.85, 1.18)
    ob.scale = (s, s, s * rr(0.9, 1.1))
    for slot in ob.material_slots:
        if slot.material and slot.material.name.startswith("M_Leaf"):
            slot.link = 'OBJECT'
            slot.material = MATS[rc(tree_leaf_variants)]

# ----------------------------------------------------------------------------
# Vehicles (archetypes, instanced with per-object paint)
# ----------------------------------------------------------------------------
CARSPECS = {
    'sedan': (4.62, 1.82, 1.42), 'suv': (4.78, 1.92, 1.74), 'hatch': (4.15, 1.76, 1.48),
    'van': (5.25, 1.96, 1.98), 'pickup': (5.35, 1.92, 1.82), 'taxi': (4.62, 1.82, 1.44),
    'boxtruck': (6.6, 2.25, 2.75),
}

def build_car(kind):
    L, W, H = CARSPECS[kind]
    wr = 0.33 if kind != 'boxtruck' else 0.42
    wb = L * 0.30
    bm = bmesh.new()
    I = MIDX
    zb = 0.34
    body_h = H - 0.28 - zb
    add_box(bm, None, 0, (0, L * 0.02, zb + body_h / 2), (W, L, body_h), bevel=0.30, seg=3)
    if kind in ('sedan', 'taxi', 'hatch'):
        cab_l = L * 0.52 if kind == 'hatch' else L * 0.46
        cab_y = L * 0.10
        gh = 0.56
        add_box(bm, None, 1, (0, cab_y, H - 0.20), (W - 0.14, cab_l, gh), bevel=0.20, seg=3)
        add_box(bm, None, 0, (0, cab_y, H - 0.02), (W - 0.10, cab_l * 0.92, 0.10), bevel=0.14, seg=2)
        for sx in (-1, 1):
            for dy in (cab_l / 2 - 0.3, -cab_l / 2 + 0.3):
                add_box(bm, None, 0, (sx * (W / 2 - 0.05), cab_y + dy, H - 0.22), (0.08, 0.16, gh), bevel=0.02, seg=1)
        if kind in ('sedan', 'taxi'):
            for sx in (-1, 1):
                add_box(bm, None, 1, (sx * (W / 2 - 0.09), L * 0.30, H - 0.28), (0.02, 0.12, 0.16))
    elif kind == 'suv':
        add_box(bm, None, 1, (0, -L * 0.02, H - 0.34), (W - 0.16, L * 0.72, 0.62), bevel=0.18, seg=3)
        add_box(bm, None, 0, (0, -L * 0.02, H - 0.02), (W - 0.08, L * 0.74, 0.10), bevel=0.10, seg=2)
    elif kind == 'van':
        add_box(bm, None, 1, (0, L * 0.24, H - 0.44), (W - 0.20, L * 0.34, 0.42), bevel=0.16, seg=3)
        add_box(bm, None, 1, (0, -L * 0.30, H - 0.30), (W - 0.04, L * 0.36, 0.26))
    elif kind == 'pickup':
        add_box(bm, None, 1, (0, L * 0.18, H - 0.36), (W - 0.16, L * 0.30, 0.6), bevel=0.16, seg=3)
        add_box(bm, None, 0, (0, L * 0.18, H + 0.0), (W - 0.08, L * 0.32, 0.09), bevel=0.08, seg=2)
        add_box(bm, None, I["M_CarTrim"], (0, -L * 0.28, H - 0.22), (W - 0.25, L * 0.40, 0.2))
    elif kind == 'boxtruck':
        add_box(bm, None, 0, (0, L * 0.30, H - 0.55), (W - 0.05, L * 0.26, 1.3), bevel=0.2, seg=2)
        add_box(bm, None, 1, (0, L * 0.33, H - 0.42), (W - 0.30, 0.1, 0.55))
        add_box(bm, None, 8, (0, -L * 0.27, zb + 1.1), (W, L * 0.62, 2.05), bevel=0.08, seg=1)
        add_box(bm, None, 8, (0, -L * 0.27, zb + 2.1), (W + 0.06, L * 0.64, 0.08))
    for sy in (wb, -wb):
        for sx in (W / 2 - 0.03, -W / 2 + 0.03):
            add_torus(bm, None, 2, (sx, sy, wr), wr - 0.085, 0.085, 20, 8, rot=(0, pi / 2, 0))
            add_cyl(bm, None, 2, (sx, sy, wr), 0.0, wr - 0.17, 0.17, rot=(0, pi / 2, 0), seg=14)
            add_cyl(bm, None, 3, (sx, sy, wr), 0.0, wr - 0.13, 0.16, rot=(0, pi / 2, 0), seg=14)
            add_cyl(bm, None, 4, (sx * 1.0, sy, wr), 0.0, wr - 0.10, 0.045, rot=(0, pi / 2, 0), seg=14)
    add_box(bm, None, 4, (0, L / 2 - 0.06, 0.42), (W - 0.1, 0.10, 0.22), bevel=0.05, seg=2)
    add_box(bm, None, 4, (0, -L / 2 + 0.06, 0.42), (W - 0.1, 0.10, 0.22), bevel=0.05, seg=2)
    add_box(bm, None, 4, (0, L / 2 - 0.02, 0.62), (W - 0.55, 0.06, 0.16))
    for sx in (-1, 1):
        add_box(bm, None, 5, (sx * (W / 2 - 0.18), L / 2 - 0.03, 0.72), (0.3, 0.06, 0.14), bevel=0.03, seg=2)
        add_box(bm, None, 6, (sx * (W / 2 - 0.18), -L / 2 + 0.03, 0.74), (0.3, 0.06, 0.14), bevel=0.03, seg=2)
        add_box(bm, None, 4, (sx * (W / 2 + 0.02), L * 0.16, 1.05), (0.07, 0.16, 0.10), bevel=0.02, seg=1)
    add_box(bm, None, 7, (0, L / 2 + 0.005, 0.55), (0.34, 0.012, 0.11))
    add_box(bm, None, 7, (0, -L / 2 - 0.005, 0.55), (0.34, 0.012, 0.11))
    if kind == 'taxi':
        add_box(bm, None, 4, (0, L * 0.12, H + 0.06), (0.55, 0.24, 0.15), bevel=0.02, seg=1)
    mats = [MATS["M_CarW"], MATS["M_CarGlass"], MATS["M_Tire"], MATS["M_Hub"], MATS["M_CarTrim"],
            MATS["M_HeadLamp"], MATS["M_TailLamp"], MATS["M_Plate"], MATS["M_TruckBox"]]
    return commit(bm, f"Car_{kind}", COLS["Vehicles"], smooth=42.0, mats=mats)

car_protos = {k: build_car(k) for k in CARSPECS}
paint_list = [n for n in MORD if n.startswith("M_Car") and n not in ("M_CarGlass", "M_CarTrim")]

def place_car(y, side, kind):
    proto = car_protos[kind]
    ob = bpy.data.objects.new(f"Car_{side}_{y:.0f}", proto.data)
    COLS["Vehicles"].objects.link(ob)
    x = -3.95 if side == 'W' else 5.65
    ob.location = (x + rr(-0.12, 0.12), y, 0.0)
    ob.rotation_euler = (0, 0, (0.0 if side == 'E' else pi) + rr(-0.012, 0.012))
    slot = ob.material_slots[0]
    slot.link = 'OBJECT'
    slot.material = MATS[rc(('M_CarY', 'M_CarR'))] if kind == 'taxi' else MATS[rc(paint_list)]

for side in ('E', 'W'):
    y = -52.0 if side == 'E' else -55.0
    while y < 245.0:
        if R.random() < 0.9:
            kind = rc(('sedan', 'sedan', 'suv', 'suv', 'hatch', 'van', 'pickup', 'taxi', 'boxtruck'))
            place_car(y, side, kind)
            y += CARSPECS[kind][0] + rr(1.2, 3.4)
        else:
            y += rr(2.0, 5.0)

# ----------------------------------------------------------------------------
# Overhead wires, poles, streetlights
# ----------------------------------------------------------------------------
POLE = MIDX["M_PoleSteel"]
bm = bmesh.new()
pole_list = []
yy = -58.0
while yy < 270.0:
    pole_list.append((yy, 'W'))
    pole_list.append((yy + 18.0, 'E'))
    yy += 36.0
for (py, side) in pole_list:
    px = -5.62 if side == 'W' else 7.15
    add_cyl(bm, None, POLE, (px, py, 3.6), 0.075, 0.055, 7.2, seg=10)
    arm_sgn = 1 if side == 'W' else -1
    add_box(bm, None, POLE, (px + arm_sgn * 1.9, py, 7.05), (3.6, 0.06, 0.06))
    for wx in (0.3, 1.822):
        add_cyl(bm, None, POLE, (wx, py, 6.98), 0.03, 0.03, 0.24, seg=6)
for k, ly in enumerate((12, 96, 180, 264)):
    side = 'W' if k % 2 == 0 else 'E'
    px = -5.75 if side == 'W' else 7.28
    arm_sgn = 1 if side == 'W' else -1
    add_cyl(bm, None, POLE, (px, ly, 3.9), 0.07, 0.05, 7.8, seg=10)
    add_cyl(bm, None, POLE, (px + arm_sgn * 1.2, ly, 7.86), 0.04, 0.03, 2.4, rot=(0, -arm_sgn * radians(18), 0), seg=8)
    add_box(bm, None, POLE, (px + arm_sgn * 2.34, ly, 8.16), (0.62, 0.24, 0.14), bevel=0.03, seg=1)
    add_box(bm, None, MIDX["M_HeadLamp"], (px + arm_sgn * 2.34, ly, 8.07), (0.5, 0.18, 0.03))
commit(bm, "Poles", COLS["Wires"])

def wire_curve(name, x, z0, sag):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 0.007
    cu.bevel_resolution = 2
    sp = cu.splines.new('POLY')
    pts = []
    y = STREET_Y0 - 8
    span = 36.0
    while y < STREET_Y1 + 8:
        frac = (((y % span) + span) % span) / span
        z = z0 - sag * sin(pi * frac)
        pts.append((x, y, z))
        y += 2.0
    sp.points.add(len(pts) - 1)
    for k, p in enumerate(pts):
        sp.points[k].co = (*p, 1.0)
    ob = bpy.data.objects.new(name, cu)
    COLS["Wires"].objects.link(ob)
    cu.materials.append(MATS["M_Wire"])

wire_curve("Wire_A", -2.8, 6.2, 0.30)
wire_curve("Wire_B", 4.4, 6.2, 0.30)
wire_curve("Wire_C", -1.6, 6.85, 0.20)
wire_curve("Wire_D", 3.6, 6.85, 0.20)

# ----------------------------------------------------------------------------
# Props
# ----------------------------------------------------------------------------
bm = bmesh.new()
for (hx, hy) in ((7.65, 55), (7.65, 178), (-5.9, 100)):
    add_cyl(bm, None, MIDX["M_Hydrant"], (hx, hy, 0.33), 0.10, 0.12, 0.5, seg=12)
    add_cyl(bm, None, MIDX["M_Hydrant"], (hx, hy, 0.62), 0.07, 0.05, 0.08, seg=12)
    add_cyl(bm, None, MIDX["M_Hydrant"], (hx, hy, 0.66), 0.055, 0.055, 0.05, seg=12)
    for sa in (0, pi / 2):
        add_cyl(bm, None, MIDX["M_Hydrant"], (hx + 0.13 * cos(sa), hy + 0.13 * sin(sa), 0.42),
                0.035, 0.035, 0.12, rot=(pi / 2, 0, sa), seg=8)
for (bx, by, rot) in ((8.0, 70, -pi / 2), (8.0, 186, -pi / 2), (-6.3, 140, pi / 2), (-6.2, 36, pi / 2)):
    add_box(bm, None, MIDX["M_BenchWood"], (bx, by, 0.52), (0.5, 1.7, 0.05), rot=(0, 0, rot))
    add_box(bm, None, MIDX["M_BenchWood"], (bx, by, 0.86), (0.06, 1.7, 0.5), rot=(0, 0, rot))
    for sy in (-0.7, 0.7):
        add_cyl(bm, None, MIDX["M_FireEscape"], (bx, by + sy, 0.24), 0.025, 0.025, 0.5, seg=8)
for (bx, by) in ((7.5, 92), (-6.4, 33), (7.5, 210)):
    add_cyl(bm, None, MIDX["M_BinGreen"], (bx, by, 0.44), 0.27, 0.25, 0.88, seg=14)
    add_cyl(bm, None, MIDX["M_TramSkirt"], (bx, by, 0.90), 0.27, 0.23, 0.06, seg=14)
commit(bm, "Props", COLS["Props"])

# ----------------------------------------------------------------------------
# Cable car (Powell-type) — root-local coordinates, front = +Y
# ----------------------------------------------------------------------------
I = MIDX
TB = I["M_TramBurgundy"]
TC = I["M_TramCream"]
TG = I["M_TramGold"]
TW = I["M_TramWood"]
TF = I["M_TramFloor"]
TBR = I["M_TramBrass"]
TGL = I["M_TramGlass"]
TSK = I["M_TramSkirt"]
TRF = I["M_TramRoof"]
TCE = I["M_TramCeil"]
TST = I["M_TramSteel"]
TLV = I["M_LeverRed"]
FW, BW = 2.44, 4.44
fl, wt = 0.88, 2.66
WIN_YS = (-1.35, 0.0, 1.35)

def tram_body():
    bm = bmesh.new()
    for sx in (-1, 1):
        x = sx * (FW / 2 - 0.03)
        add_box(bm, None, TB, (x, 0, fl + (1.58 - fl) / 2), (0.06, BW, 1.58 - fl))
        add_box(bm, None, TG, (sx * (FW / 2 - 0.02), 0, 1.555), (0.025, BW, 0.012))
        add_box(bm, None, TG, (sx * (FW / 2 - 0.02), 0, 2.395), (0.025, BW, 0.012))
        add_box(bm, None, TC, (x, 0, 2.52), (0.06, BW, 0.28))
        segs = [(-2.22, -1.66), (-1.04, -0.31), (0.31, 1.04), (1.66, 2.22)]
        for (a, b) in segs:
            add_box(bm, None, TB, (x, (a + b) / 2, 1.97), (0.06, b - a, 0.78))
        xw = sx * (FW / 2 - 0.045)
        for wy in WIN_YS:
            add_box(bm, None, TGL, (xw, wy, 1.98), (0.02, 0.62, 0.76))
            for dy in (-0.345, 0.345):
                add_box(bm, None, TC, (sx * (FW / 2 - 0.04), wy + dy, 1.98), (0.05, 0.07, 0.80))
            for dz in (1.585, 2.375):
                add_box(bm, None, TC, (sx * (FW / 2 - 0.04), wy, dz), (0.05, 0.70, 0.07))
        xi = sx * (FW / 2 - 0.10)
        add_box(bm, None, TW, (xi, 0, fl + 0.36), (0.03, BW - 0.02, 0.7))
        add_box(bm, None, TCE, (xi, 0, 2.10), (0.03, BW - 0.02, 1.1))
    for sy in (-1, 1):
        y = sy * (BW / 2 - 0.03)
        for sx2 in (-1, 1):
            add_box(bm, None, TB, (sx2 * 0.85, y, fl + (2.3 - fl) / 2), (0.74, 0.06, 2.3 - fl))
        add_box(bm, None, TB, (0, y, 2.48), (FW, 0.06, 0.36))
        add_box(bm, None, TC, (0, y - sy * 0.02, 2.52), (1.5, 0.025, 0.22))
    add_box(bm, None, TF, (0, 0, fl - 0.03), (FW - 0.12, BW, 0.07))
    add_box(bm, None, TCE, (0, 0, 2.60), (FW - 0.10, BW, 0.06))
    for sx in (-1, 1):
        bx = sx * (FW / 2 - 0.42)
        add_box(bm, None, TW, (bx, 0, fl + 0.50), (0.46, 3.9, 0.09))
        for k in (1, 2):
            add_box(bm, None, TW, (bx, 0, fl + 0.50 - 0.09 * k), (0.46, 3.9, 0.055))
        add_box(bm, None, TW, (sx * (FW / 2 - 0.15), 0, fl + 0.95), (0.08, 3.9, 0.55), rot=(sx * radians(-6), 0, 0))
    for sy in (-0.9, 0.9):
        add_cyl(bm, None, TBR, (0, sy, fl + 0.86), 0.014, 0.014, 1.72, seg=10)
        add_cyl(bm, None, TBR, (0, sy, fl + 0.02), 0.09, 0.09, 0.045, seg=10)
    for sy in (-1.3, 1.3):
        add_sphere(bm, None, I["M_LampGlow"], (0, sy, 2.52), 0.085, 0.0, 2)
        add_cyl(bm, None, TBR, (0, sy, 2.60), 0.05, 0.03, 0.06, seg=10)
        add_sphere(bm, None, I["M_LampGlow"], (0, sy * 1.90, 2.24), 0.060, 0.0, 2)
        add_cyl(bm, None, TBR, (0, sy * 1.90, 2.36), 0.035, 0.02, 0.05, seg=8)
        add_box(bm, None, TW, (0, sy * 2.16, fl + 0.28), (1.00, 0.045, 0.05), bevel=0.012, seg=1)
    for sx in (-1, 1):
        add_box(bm, None, TW, (sx * (FW / 2 - 0.11), 0, 1.62), (0.02, BW, 0.05))
    return bm

def tram_roof():
    bm = bmesh.new()
    R_, zc = 3.2, 3.10
    xe = 1.55
    nx, ny = 13, 19
    verts = {}
    for iy in range(ny):
        yv = -4.30 + 8.60 * iy / (ny - 1)
        for ix in range(nx):
            xv = -xe + 2 * xe * ix / (nx - 1)
            z = zc - math.sqrt(R_ ** 2 - xv ** 2)
            verts[(ix, iy)] = bm.verts.new((xv, yv, z))
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            f = bm.faces.new((verts[(ix, iy)], verts[(ix + 1, iy)], verts[(ix + 1, iy + 1)], verts[(ix, iy + 1)]))
            f.material_index = TRF
            f.smooth = True
    verts2 = {}
    for iy in range(ny):
        yv = -4.30 + 8.60 * iy / (ny - 1)
        for ix in range(nx):
            xv = -xe + 2 * xe * ix / (nx - 1)
            z = zc - math.sqrt(R_ ** 2 - xv ** 2) - 0.05
            verts2[(ix, iy)] = bm.verts.new((xv, yv, z))
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            f = bm.faces.new((verts2[(ix, iy + 1)], verts2[(ix + 1, iy + 1)], verts2[(ix + 1, iy)], verts2[(ix, iy)]))
            f.material_index = TCE
            f.smooth = True
    for sx in (-1, 1):
        add_box(bm, None, TB, (sx * (xe - 0.02), 0, 2.79), (0.045, 8.6, 0.19))
        add_box(bm, None, TG, (sx * xe, 0, 2.87), (0.02, 8.62, 0.035))
    for sy in (-1, 1):
        add_box(bm, None, TB, (0, sy * 4.28, 2.86), (2 * xe, 0.045, 0.30))
    for sy in (-1.7, 1.7):
        add_box(bm, None, TC, (0, sy, zc - 0.02), (0.42, 0.3, 0.08), bevel=0.03, seg=1)
        add_cyl(bm, None, TC, (0, sy, zc + 0.045), 0.10, 0.10, 0.09, seg=12)
    for sy in (-1, 1):
        add_box(bm, None, TC, (0, sy * 4.02, 2.99), (1.15, 0.10, 0.30), bevel=0.01, seg=1)
        rot = (radians(90), 0, 0) if sy < 0 else (radians(-90), 0, 0)
        add_text(bm, None, TB, "POWELL", 0.13, 0.006, (0, sy * 4.075, 2.99), rot=rot)
    return bm

def tram_undercarriage():
    bm = bmesh.new()
    for sx in (-1, 1):
        add_box(bm, None, TSK, (sx * 1.10, 0, 0.59), (0.05, 4.4, 0.56))
        add_box(bm, None, TSK, (0, sx * 2.2, 0.59), (2.2, 0.05, 0.56))
    for sy in (-1.35, 1.35):
        for sx in (-0.78, 0.78):
            add_torus(bm, None, TST, (sx, sy, 0.35), 0.21, 0.08, 16, 8, rot=(0, pi / 2, 0))
            add_cyl(bm, None, TST, (sx, sy, 0.35), 0.0, 0.145, 0.09, rot=(0, pi / 2, 0), seg=12)
        add_cyl(bm, None, TST, (0, sy, 0.35), 0.045, 0.045, 1.56, rot=(0, pi / 2, 0), seg=10)
        for sx in (-0.62, 0.62):
            add_box(bm, None, TSK, (sx, sy, 0.36), (0.16, 0.28, 0.26), bevel=0.02, seg=1)
    add_box(bm, None, TST, (0, 0.25, 0.31), (0.78, 1.65, 0.42), bevel=0.03, seg=1)
    add_box(bm, None, TST, (0, 0.25, 0.055), (0.055, 0.09, 0.16))
    add_cyl(bm, None, TST, (0, 0.8, 0.56), 0.09, 0.09, 0.5, rot=(pi / 2, 0, 0), seg=12)
    for sx in (-1, 1):
        add_box(bm, None, TST, (sx * 1.12, -1.7, 0.115), (0.06, 1.1, 0.11), bevel=0.01, seg=1)
        add_box(bm, None, TST, (sx * 1.12, 1.7, 0.115), (0.06, 1.1, 0.11), bevel=0.01, seg=1)
    return bm

def tram_platforms():
    bm = bmesh.new()
    for sy in (-1, 1):
        py = sy * 3.16
        add_box(bm, None, TW, (0, py, fl - 0.035), (2.44, 1.92, 0.08))
        for sx in (-1, 1):
            add_box(bm, None, TW, (sx * 1.37, py, fl - 0.05), (0.30, 1.9, 0.05))
            add_box(bm, None, TST, (sx * 1.50, py + 0.75, fl - 0.09), (0.05, 0.06, 0.10))
            add_box(bm, None, TST, (sx * 1.50, py - 0.75, fl - 0.09), (0.05, 0.06, 0.10))
            add_cyl(bm, None, TC, (sx * 1.30, py + sy * 0.92, 1.78), 0.038, 0.030, 1.94, seg=10)
            bx = sx * 1.30
            add_box(bm, None, TW, (bx, py - sy * 0.15, fl + 0.42), (0.40, 1.5, 0.07))
            add_box(bm, None, TW, (bx, py + sy * 0.42, fl + 0.75), (0.07, 1.5, 0.55), rot=(0, radians(-10) * sy, 0))
            for k in (0, 1):
                add_cyl(bm, None, TW, (bx, py - sy * 0.15, fl + 0.30 - k * 0.14), 0.024, 0.024, 0.36, rot=(0, pi / 2, 0), seg=8)
        add_cyl(bm, None, TST, (-0.95, py + sy * 0.1, fl + 0.2), 0.022, 0.022, 0.44, seg=10)
        add_box(bm, None, TLV, (-0.72, py + sy * 0.1, fl + 0.46), (0.5, 0.05, 0.05), bevel=0.012, seg=2)
        add_box(bm, None, TST, (1.12, py + sy * 0.90, fl + 0.55), (0.04, 0.95, 0.06))
        add_box(bm, None, TST, (1.12, py + sy * 0.42, fl + 0.55), (0.04, 0.62, 0.06), rot=(radians(70), 0, 0))
        for sx in (-1, 1):
            add_cyl(bm, None, TBR, (sx * 0.62, py - sy * 0.05, 1.45), 0.012, 0.012, 0.7, seg=8)
            add_cyl(bm, None, TBR, (sx * 0.62, py - sy * 0.05, 1.80), 0.012, 0.012, 0.10, rot=(pi / 2, 0, 0), seg=8)
        add_sphere(bm, None, I["M_HeadLamp"], (0, sy * 2.24, 2.05), 0.055, 0.0, 2)
        add_cyl(bm, None, TBR, (0, sy * 2.20, 2.05), 0.035, 0.045, 0.05, rot=(pi / 2, 0, 0), seg=10)
    return bm

def tram_details():
    bm = bmesh.new()
    for sy in (-2.6, 2.6):
        add_torus(bm, None, TBR, (0, sy, 3.06), 0.31, 0.010, 16, 6, arc=pi, rot=(pi / 2, 0, 0))
        for sxx in (-1, 1):
            add_cyl(bm, None, TBR, (sxx * 0.31, sy, 2.94), 0.010, 0.010, 0.30, seg=6)
    add_sphere(bm, None, TBR, (0.6, -3.2, 2.36), 0.11, 0.0, 2)
    add_cyl(bm, None, TBR, (0.6, -3.2, 2.72), 0.012, 0.012, 0.6, seg=8)
    return bm

def tram_text():
    bm = bmesh.new()
    for sx in (-1, 1):
        rot = (0, pi / 2, 0) if sx > 0 else (0, -pi / 2, 0)
        add_text(bm, None, TG, "POWELL & MARKET", 0.105, 0.006, (sx * 1.225, 0, 2.52), rot=rot)
    for sy in (-1, 1):
        rot = (radians(90), 0, 0) if sy < 0 else (radians(-90), 0, 0)
        add_text(bm, None, TB, "15", 0.19, 0.006, (0, sy * 2.252, 2.52), rot=rot)
    return bm

root = bpy.data.objects.new("TramRoot", None)
scene.collection.objects.link(root)
root.location = (1.06, 35.0, 0.0)
root.keyframe_insert('location', frame=1)
root.location = (1.06, 78.0, 0.0)
root.keyframe_insert('location', frame=NFRAMES)

def action_fcurves(action):
    if hasattr(action, 'fcurves'):
        try:
            if len(action.fcurves):
                return list(action.fcurves)
        except AttributeError:
            pass
    out = []
    for layer in action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                out.extend(cb.fcurves)
    return out

for fc in action_fcurves(root.animation_data.action):
    for kp in fc.keyframe_points:
        kp.interpolation = 'LINEAR'

for pname, pbm in (("body", tram_body()), ("roof", tram_roof()), ("under", tram_undercarriage()),
                   ("platforms", tram_platforms()), ("details", tram_details()), ("text", tram_text())):
    ob = commit(pbm, f"Tram_{pname}", COLS["Tram"], smooth=40.0)
    ob.parent = root

# ----------------------------------------------------------------------------
# Camera
# ----------------------------------------------------------------------------
cam_data = bpy.data.cameras.new("CameraData")
cam_data.sensor_fit = 'HORIZONTAL'
cam_data.sensor_width = 36.0
cam_data.clip_start = 0.08
cam_data.clip_end = 4000.0
cam = bpy.data.objects.new("Camera", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam.rotation_mode = 'QUATERNION'

def cam_params(f):
    t = (f - 1) / (NFRAMES - 1)
    loc = Vector((0.2, -2.0 + 64.0 * t, 16.0 - 7.4 * t))
    tgt = Vector((1.0, 40.0 + 64.0 * t, 6.0 - 8.0 * t))
    vfov = 52.0 - 8.0 * t
    lens = 10.125 / tan(radians(vfov) / 2)
    d = tgt - loc
    q = d.to_track_quat('-Z', 'Y')
    return loc, q, lens, tgt, vfov

for f in range(1, NFRAMES + 1):
    loc, q, lens, tgt, vfov = cam_params(f)
    cam.location = loc
    cam.rotation_quaternion = q
    cam_data.lens = lens
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_quaternion', frame=f)
    cam_data.keyframe_insert('lens', frame=f)
for act in (cam.animation_data.action, cam_data.animation_data.action):
    for fc in action_fcurves(act):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'

# ----------------------------------------------------------------------------
# Verification
# ----------------------------------------------------------------------------
def verify():
    print("=== VERIFICATION ===")
    for f in (1, 229, NFRAMES):
        scene.frame_set(f)
        loc, q, lens, tgt, vfov = cam_params(f)
        wloc = cam.matrix_world.translation
        d = (tgt - wloc).normalized()
        camdir = (cam.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
        root_eval = root.matrix_world.translation
        print(f"frame {f}: t={(f - 1) / (NFRAMES - 1):.4f} cam=({wloc.x:.4f},{wloc.y:.4f},{wloc.z:.4f}) "
              f"expect=({loc.x:.4f},{loc.y:.4f},{loc.z:.4f}) aim_dot={d.dot(camdir):.6f} "
              f"lens={cam_data.lens:.3f} expect={lens:.3f} vfov={vfov:.2f} tram=({root_eval.x:.3f},{root_eval.y:.3f},{root_eval.z:.3f})")
    scene.frame_set(1)
    minz = 1e9
    maxz = -1e9
    maxy = -1e9
    for ob in COLS["Tram"].objects:
        for c in ob.bound_box:
            wv = ob.matrix_world @ Vector(c)
            minz = min(minz, wv.z)
            maxz = max(maxz, wv.z)
            maxy = max(maxy, wv.y)
    print(f"tram bbox: min_z={minz:.4f} (wheel contact at rail top 0.06) max_z={maxz:.4f} (wires ~5.9) max_y={maxy:.3f} length~{2 * maxy:.2f}")
    print(f"objects: buildings={len(COLS['Buildings'].objects)} vehicles={len(COLS['Vehicles'].objects)} "
          f"trees={len(COLS['Trees'].objects)} towers={len(COLS['Towers'].objects)}")
    print(f"meshes={len(bpy.data.meshes)} materials={len(bpy.data.materials)} faces={sum(len(me.polygons) for me in bpy.data.meshes)}")

verify()

# ----------------------------------------------------------------------------
# Render + pixel stats
# ----------------------------------------------------------------------------
def render_frame(f, path):
    scene.frame_set(f)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

def img_stats(path, label):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = img.pixels[:]
    n = w * h
    clip = 0
    mx = 0.0
    tot = [0.0, 0.0, 0.0]
    sky_tot = 0.0
    sky_n = 0
    low_tot = 0.0
    low_n = 0
    for i in range(n):
        r_ = px[4 * i]
        g_ = px[4 * i + 1]
        b_ = px[4 * i + 2]
        v = max(r_, g_, b_)
        mx = max(mx, v)
        tot[0] += r_
        tot[1] += g_
        tot[2] += b_
        if v > 0.99:
            clip += 1
        row = i // w
        if row < h // 6:
            sky_tot += v
            sky_n += 1
        if row > h * 3 // 4:
            low_tot += v
            low_n += 1
    print(f"[{label}] {w}x{h} mean=({tot[0] / n:.3f},{tot[1] / n:.3f},{tot[2] / n:.3f}) max={mx:.3f} "
          f"clip%={100.0 * clip / n:.3f} sky_top_mean={sky_tot / max(1, sky_n):.3f} lower_mean={low_tot / max(1, low_n):.3f}")
    bpy.data.images.remove(img)

if not NO_RENDER:
    render_frame(229, PREVIEW_PATH)
    img_stats(PREVIEW_PATH, "preview 229")
    if not ONLY_PREVIEW:
        render_frame(1, CHECK1_PATH)
        img_stats(CHECK1_PATH, "check 1")
        render_frame(NFRAMES, CHECK307_PATH)
        img_stats(CHECK307_PATH, "check 307")
        scene.frame_set(229)

bpy.ops.wm.save_as_mainfile(filepath=SCENE_PATH, compress=True)
print(f"saved {SCENE_PATH}")
print("BUILD DONE")
