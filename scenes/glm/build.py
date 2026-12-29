#!/usr/bin/env python3
"""
build.py - Procedural San Francisco cable-car drone flyover scene for Blender 5.3.

Everything (geometry, materials, lighting, animation) is generated in code.
No external files, images, or asset libraries are used.

Run:
  /Applications/Blender.app/Contents/MacOS/Blender --factory-startup -b --python build.py
Saves: scene.blend next to this script.

Conventions (meters, Z up, street along +Y, pavement Z=0):
  frame f in [1..307], t=(f-1)/306
  Camera: loc (0.2, -2+64t, 16-7.4t), looks at (1, 40+64t, 6-8t),
          vertical FOV 52-8t deg, 36 mm horizontal sensor,
          lens = 10.125/tan(radians(vFOV)/2) mm
  TramRoot empty at (1.06, 35+43t, 0); cable car parented, rear toward camera.
"""

import bpy
import bmesh
import math
import random
from math import radians, sin, cos, tan, sqrt, pi
from mathutils import Vector, Euler, Matrix

MASTER_SEED = 20261229
rng = random.Random(MASTER_SEED)

Y_NEAR = -30.0          # street start (behind frame-1 camera)
Y_FAR = 175.0           # street end (past final look target)
CURB_X = 7.6            # curb line (roadway half width)
WALK_X = 13.0           # inner edge of facades
TRAM_TRACK_X = 1.06     # hero track centreline (matches tram centre)
SECOND_TRACK_X = -1.72  # oncoming cable track centreline

# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------
_COL = None


def col():
    global _COL
    if _COL is None:
        _COL = bpy.data.collections.new("SceneRoot")
        bpy.context.scene.collection.children.link(_COL)
    return _COL


def make_object(name, mesh, parent=None):
    ob = bpy.data.objects.new(name, mesh)
    col().objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def mesh_from_bm(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.validate()
    me.update()
    return me


def box(name, sx, sy, sz, loc=(0, 0, 0), rot=None, mat=None, bevel=0.0, segments=2,
        mesh=None):
    """Box (optionally beveled via bmesh), centered on loc, dims (sx,sy,sz).
    rot (Euler angles, radians) is applied about the box center BEFORE moving."""
    if mesh is not None:
        ob = make_object(name, mesh)
        ob.location = loc
        if rot is not None:
            ob.rotation_euler = rot
        if mat is not None:
            ob.data.materials.append(mat)
        return ob
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((sx, sy, sz)), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.verts[:] + bm.edges[:], offset=bevel,
                        offset_type='WIDTH', segments=segments, profile=0.7,
                        affect='EDGES')
    if rot is not None:
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Euler(rot, 'XYZ').to_matrix())
    bmesh.ops.translate(bm, vec=Vector(loc), verts=bm.verts)
    me = mesh_from_bm(name, bm)
    ob = make_object(name, me)
    if mat is not None:
        ob.data.materials.append(mat)
    return ob


def cylinder(name, r1, r2, h, loc=(0, 0, 0), rot=None, mat=None, segs=20, cap=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs,
                          radius1=r1, radius2=r2, depth=h)
    if rot is not None:
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Euler(rot, 'XYZ').to_matrix())
    bmesh.ops.translate(bm, vec=Vector(loc), verts=bm.verts)
    me = mesh_from_bm(name, bm)
    ob = make_object(name, me)
    if mat is not None:
        ob.data.materials.append(mat)
    return ob


def sphere(name, radius, loc=(0, 0, 0), mat=None, segs=12, rings=8):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bmesh.ops.translate(bm, vec=Vector(loc), verts=bm.verts)
    me = mesh_from_bm(name, bm)
    ob = make_object(name, me)
    if mat is not None:
        ob.data.materials.append(mat)
    return ob


def extruded_polyline(name, points, r, mat=None, loc=(0, 0, 0)):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    cu.fill_mode = 'FULL'
    cu.use_fill_caps = True
    spline = cu.splines.new('POLY')
    spline.points.add(len(points) - 1)
    for i, p in enumerate(points):
        spline.points[i].co = (p.x, p.y, p.z, 1.0)
    ob = make_object(name, cu)
    ob.location = loc
    if mat is not None:
        ob.data.materials.append(mat)
    return ob


def tri_smooth(ob):
    for f in ob.data.polygons:
        f.use_smooth = True


def seg_in_bm(bm, p0, p1, r0, r1, segs=6):
    """Tapered cylinder segment from p0 to p1 inside an existing bmesh."""
    d = p1 - p0
    length = d.length
    if length < 1e-5:
        return
    d.normalize()
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                                radius1=r1, radius2=r0, depth=length)
    verts = res['verts']
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(d)
    bmesh.ops.rotate(bm, verts=verts, matrix=q.to_matrix())
    bmesh.ops.translate(bm, vec=(p0 + p1) * 0.5, verts=verts)


# ---------------------------------------------------------------------------
# Material helpers (all procedural)
# ---------------------------------------------------------------------------
def nt_of(mat):
    return mat.node_tree


def new_mat(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = nt_of(mat)
    for n in list(nt.nodes):
        if n.type not in ('OUTPUT_MATERIAL', 'BSDF_PRINCIPLED'):
            nt.nodes.remove(n)
    return mat


def set_principled(mat, **kwargs):
    nt = nt_of(mat)
    pr = nt.nodes['Principled BSDF']
    for k, v in kwargs.items():
        pr.inputs[k].default_value = v
    return pr


def link(mat, a, b):
    nt_of(mat).links.new(a, b)


def tex_coord(mat):
    nt = nt_of(mat)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    tc.location = (-1400, 300)
    return tc


def mix_rgba_sockets(mix):
    """ShaderNodeMix RGBA sockets by index (5.3 socket order, names duplicate)."""
    mix.data_type = 'RGBA'
    return mix.inputs[0], mix.inputs[6], mix.inputs[7], mix.outputs[2]


def noise_bump_rough(mat, scale=12.0, detail=6.0, height=0.02, rough_lo=0.75,
                     rough_hi=0.95, color_a=None, color_b=None, color_fac=0.06,
                     seed=0.0, bump_scale_comp=None):
    """Noise-driven bump + roughness variation (+ optional color grime mix)."""
    nt = nt_of(mat)
    pr = nt.nodes['Principled BSDF']
    tc = tex_coord(mat)
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.location = (-1100, 100)
    ns.noise_dimensions = '4D'
    ns.inputs['W'].default_value = float(seed)
    ns.inputs['Scale'].default_value = scale
    ns.inputs['Detail'].default_value = detail
    ns.inputs['Roughness'].default_value = 0.45
    ns.inputs['Distortion'].default_value = 1.5
    link(mat, tc.outputs['Object'], ns.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.location = (-500, -80)
    bump.inputs['Strength'].default_value = height
    if bump_scale_comp is not None:
        bump.inputs['Strength'].default_value = height / bump_scale_comp
    link(mat, ns.outputs['Fac'], bump.inputs['Height'])
    link(mat, bump.outputs['Normal'], pr.inputs['Normal'])
    map_r = nt.nodes.new('ShaderNodeMapRange')
    map_r.location = (-700, -450)
    map_r.inputs['From Min'].default_value = 0.35
    map_r.inputs['From Max'].default_value = 0.75
    map_r.inputs['To Min'].default_value = rough_lo
    map_r.inputs['To Max'].default_value = rough_hi
    link(mat, ns.outputs['Fac'], map_r.inputs['Value'])
    link(mat, map_r.outputs['Result'], pr.inputs['Roughness'])
    if color_a is not None and color_b is not None:
        mix = nt.nodes.new('ShaderNodeMix')
        mix.location = (-700, 500)
        fa_in, a_in, b_in, res_out = mix_rgba_sockets(mix)
        a_in.default_value = color_a
        b_in.default_value = color_b
        map_c = nt.nodes.new('ShaderNodeMapRange')
        map_c.location = (-900, 500)
        map_c.inputs['To Max'].default_value = color_fac
        link(mat, ns.outputs['Fac'], map_c.inputs['Value'])
        link(mat, map_c.outputs['Result'], fa_in)
        link(mat, res_out, pr.inputs['Base Color'])


def wave_siding(mat, scale=1.4, strength=0.03, axis='X'):
    """Lap-siding / corrugation bump from a wave texture."""
    nt = nt_of(mat)
    pr = nt.nodes['Principled BSDF']
    tc = tex_coord(mat)
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.location = (-1100, 100)
    wv.wave_type = 'BANDS'
    wv.bands_direction = axis
    wv.inputs['Scale'].default_value = scale
    wv.inputs['Distortion'].default_value = 2.0
    wv.inputs['Detail'].default_value = 2.0
    wv.inputs['Detail Scale'].default_value = 1.0
    link(mat, tc.outputs['Object'], wv.inputs['Vector'])
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.location = (-500, -80)
    bmp.inputs['Strength'].default_value = strength
    link(mat, wv.outputs['Fac'], bmp.inputs['Height'])
    link(mat, bmp.outputs['Normal'], pr.inputs['Normal'])


def brick_tex(mat, scale=9.0, brick_col=(0.55, 0.24, 0.17, 1.0), seed=2.0, bump=0.9):
    nt = nt_of(mat)
    pr = nt.nodes['Principled BSDF']
    tc = tex_coord(mat)
    br = nt.nodes.new('ShaderNodeTexBrick')
    br.location = (-1100, 100)
    br.inputs['Scale'].default_value = scale
    br.offset = 0.5
    br.offset_frequency = 2
    br.squash = 1.0
    br.inputs['Color1'].default_value = brick_col
    br.inputs['Color2'].default_value = (brick_col[0] * 0.92, brick_col[1] * 1.05,
                                         brick_col[2] * 1.1, 1.0)
    br.inputs['Mortar'].default_value = (0.62, 0.60, 0.57, 1.0)
    link(mat, tc.outputs['Object'], br.inputs['Vector'])
    link(mat, br.outputs['Color'], pr.inputs['Base Color'])
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.location = (-500, -80)
    bmp.inputs['Strength'].default_value = bump
    link(mat, br.outputs['Fac'], bmp.inputs['Height'])
    link(mat, bmp.outputs['Normal'], pr.inputs['Normal'])
    rms = nt.nodes.new('ShaderNodeMapRange')
    rms.location = (-700, -450)
    rms.inputs['From Min'].default_value = 0.2
    rms.inputs['From Max'].default_value = 0.9
    rms.inputs['To Min'].default_value = 0.8
    rms.inputs['To Max'].default_value = 0.95
    link(mat, br.outputs['Color'], rms.inputs['Value'])
    link(mat, rms.outputs['Result'], pr.inputs['Roughness'])


def M(name):
    return bpy.data.materials[name]


# ---------------------------------------------------------------------------
# Shared materials
# ---------------------------------------------------------------------------
def build_shared_materials():
    # asphalt
    m = new_mat('Asphalt')
    set_principled(m, **{'Base Color': (0.085, 0.086, 0.092, 1.0), 'Roughness': 0.93,
                         'Specular IOR Level': 0.35})
    noise_bump_rough(m, scale=38.0, detail=7.0, height=0.16, rough_lo=0.82, rough_hi=0.97,
                     color_a=(0.085, 0.086, 0.092, 1.0), color_b=(0.14, 0.135, 0.13, 1.0),
                     color_fac=0.45, seed=3.0)
    # patch asphalt
    m = new_mat('AsphaltPatch')
    set_principled(m, **{'Base Color': (0.065, 0.066, 0.072, 1.0), 'Roughness': 0.85})
    noise_bump_rough(m, scale=60.0, detail=6.0, height=0.10, rough_lo=0.78, rough_hi=0.9,
                     color_a=(0.065, 0.066, 0.072, 1.0), color_b=(0.10, 0.10, 0.105, 1.0),
                     color_fac=0.5, seed=7.0)
    # worn red transit lane
    m = new_mat('TransitRed')
    set_principled(m, **{'Base Color': (0.42, 0.11, 0.085, 1.0), 'Roughness': 0.9,
                         'Specular IOR Level': 0.4})
    noise_bump_rough(m, scale=26.0, detail=7.5, height=0.12, rough_lo=0.8, rough_hi=0.96,
                     color_a=(0.42, 0.11, 0.085, 1.0), color_b=(0.52, 0.34, 0.27, 1.0),
                     color_fac=0.75, seed=11.0)
    # rail steel
    m = new_mat('RailSteel')
    set_principled(m, **{'Base Color': (0.42, 0.43, 0.45, 1.0), 'Metallic': 1.0,
                         'Roughness': 0.4})
    noise_bump_rough(m, scale=70.0, detail=4.0, height=0.03, rough_lo=0.28, rough_hi=0.55,
                     color_a=(0.42, 0.43, 0.45, 1.0), color_b=(0.28, 0.27, 0.26, 1.0),
                     color_fac=0.5, seed=17.0)
    # polished rail head
    m = new_mat('RailHead')
    set_principled(m, **{'Base Color': (0.75, 0.76, 0.78, 1.0), 'Metallic': 1.0,
                         'Roughness': 0.06})
    # slot steel
    m = new_mat('SlotSteel')
    set_principled(m, **{'Base Color': (0.30, 0.30, 0.32, 1.0), 'Metallic': 1.0,
                         'Roughness': 0.62})
    noise_bump_rough(m, scale=45.0, detail=5.0, height=0.06, rough_lo=0.5, rough_hi=0.75,
                     color_a=(0.30, 0.30, 0.32, 1.0), color_b=(0.18, 0.17, 0.16, 1.0),
                     color_fac=0.6, seed=19.0)
    # sidewalk concrete
    m = new_mat('Sidewalk')
    set_principled(m, **{'Base Color': (0.52, 0.51, 0.49, 1.0), 'Roughness': 0.9,
                         'Specular IOR Level': 0.3})
    noise_bump_rough(m, scale=48.0, detail=6.0, height=0.09, rough_lo=0.82, rough_hi=0.95,
                     color_a=(0.52, 0.51, 0.49, 1.0), color_b=(0.40, 0.40, 0.39, 1.0),
                     color_fac=0.5, seed=23.0)
    # curb stone
    m = new_mat('CurbStone')
    set_principled(m, **{'Base Color': (0.46, 0.45, 0.43, 1.0), 'Roughness': 0.85})
    noise_bump_rough(m, scale=14.0, detail=5.0, height=0.05, rough_lo=0.7, rough_hi=0.92,
                     color_a=(0.46, 0.45, 0.43, 1.0), color_b=(0.36, 0.37, 0.37, 1.0),
                     color_fac=0.5, seed=29.0)
    # crosswalk paint
    m = new_mat('Crosswalk')
    set_principled(m, **{'Base Color': (0.75, 0.74, 0.70, 1.0), 'Roughness': 0.82})
    noise_bump_rough(m, scale=30.0, detail=6.0, height=0.05, rough_lo=0.7, rough_hi=0.9,
                     color_a=(0.75, 0.74, 0.70, 1.0), color_b=(0.55, 0.53, 0.48, 1.0),
                     color_fac=0.7, seed=31.0)
    # tree bark
    m = new_mat('TreeBark')
    set_principled(m, **{'Base Color': (0.16, 0.11, 0.08, 1.0), 'Roughness': 0.92})
    noise_bump_rough(m, scale=9.0, detail=7.0, height=0.35, rough_lo=0.85, rough_hi=0.98,
                     color_a=(0.16, 0.11, 0.08, 1.0), color_b=(0.28, 0.19, 0.13, 1.0),
                     color_fac=0.7, seed=37.0)
    # leaves (translucent)
    for li, (gname, hue) in enumerate([('LeafA', (0.10, 0.30, 0.06)),
                                       ('LeafB', (0.16, 0.34, 0.05)),
                                       ('LeafC', (0.09, 0.22, 0.04))]):
        m = new_mat(gname)
        pr = set_principled(m, **{'Base Color': (hue[0], hue[1], hue[2], 1.0),
                                  'Roughness': 0.55, 'Specular IOR Level': 0.35,
                                  'Transmission Weight': 0.45})
        pr.inputs['Subsurface Weight'].default_value = 0.12
        noise_bump_rough(m, scale=140.0, detail=5.0, height=0.30, rough_lo=0.45,
                         rough_hi=0.7, color_a=(hue[0], hue[1], hue[2], 1.0),
                         color_b=(hue[0] * 2.2, hue[1] * 1.8, hue[2] * 1.4, 1.0),
                         color_fac=0.8, seed=40.0 + li)
    # glass
    m = new_mat('GlassWindow')
    set_principled(m, **{'Base Color': (0.75, 0.82, 0.80, 1.0), 'Roughness': 0.08,
                         'Transmission Weight': 1.0, 'IOR': 1.52})
    nt = nt_of(m)
    pr = nt.nodes['Principled BSDF']
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.location = (-800, -300)
    ns.inputs['Scale'].default_value = 30.0
    ns.inputs['Detail'].default_value = 3.0
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.location = (-550, -350)
    mr.inputs['From Min'].default_value = 0.4
    mr.inputs['From Max'].default_value = 0.7
    mr.inputs['To Min'].default_value = 0.03
    mr.inputs['To Max'].default_value = 0.25
    link(m, ns.outputs['Fac'], mr.inputs['Value'])
    link(m, mr.outputs['Result'], pr.inputs['Roughness'])
    # dark interior backdrop
    m = new_mat('RoomDark')
    set_principled(m, **{'Base Color': (0.035, 0.03, 0.03, 1.0), 'Roughness': 0.9})
    # warm lit interior
    m = new_mat('RoomLit')
    set_principled(m, **{'Base Color': (0.55, 0.38, 0.22, 1.0), 'Roughness': 0.8,
                         'Emission Color': (1.0, 0.75, 0.45, 1.0),
                         'Emission Strength': 1.4})
    # curtain
    m = new_mat('Curtain')
    set_principled(m, **{'Base Color': (0.78, 0.74, 0.68, 1.0), 'Roughness': 0.95})
    noise_bump_rough(m, scale=25.0, detail=4.0, height=0.25, rough_lo=0.9, rough_hi=1.0,
                     color_a=(0.78, 0.74, 0.68, 1.0), color_b=(0.60, 0.55, 0.48, 1.0),
                     color_fac=0.5, seed=53.0)
    # painted trims
    m = new_mat('TrimWhite')
    set_principled(m, **{'Base Color': (0.82, 0.80, 0.75, 1.0), 'Roughness': 0.45,
                         'Specular IOR Level': 0.5})
    noise_bump_rough(m, scale=16.0, detail=4.0, height=0.04, rough_lo=0.35, rough_hi=0.6,
                     color_a=(0.82, 0.80, 0.75, 1.0), color_b=(0.66, 0.62, 0.55, 1.0),
                     color_fac=0.35, seed=59.0)
    m = new_mat('TrimGreen')
    set_principled(m, **{'Base Color': (0.07, 0.14, 0.10, 1.0), 'Roughness': 0.5})
    noise_bump_rough(m, scale=16.0, detail=4.0, height=0.04, rough_lo=0.4, rough_hi=0.65,
                     color_a=(0.07, 0.14, 0.10, 1.0), color_b=(0.04, 0.08, 0.06, 1.0),
                     color_fac=0.4, seed=61.0)
    # brass
    m = new_mat('Brass')
    set_principled(m, **{'Base Color': (0.78, 0.60, 0.28, 1.0), 'Metallic': 1.0,
                         'Roughness': 0.25})
    noise_bump_rough(m, scale=90.0, detail=3.0, height=0.015, rough_lo=0.15, rough_hi=0.45,
                     color_a=(0.78, 0.60, 0.28, 1.0), color_b=(0.55, 0.40, 0.16, 1.0),
                     color_fac=0.5, seed=67.0)
    # tar roof
    m = new_mat('RoofTar')
    set_principled(m, **{'Base Color': (0.10, 0.10, 0.105, 1.0), 'Roughness': 0.95})
    noise_bump_rough(m, scale=110.0, detail=7.0, height=0.22, rough_lo=0.9, rough_hi=1.0,
                     color_a=(0.10, 0.10, 0.105, 1.0), color_b=(0.22, 0.21, 0.20, 1.0),
                     color_fac=0.6, seed=71.0)
    # corrugated metal roof
    m = new_mat('RoofMetal')
    set_principled(m, **{'Base Color': (0.35, 0.36, 0.37, 1.0), 'Metallic': 0.9,
                         'Roughness': 0.5})
    wave_siding(m, scale=28.0, strength=0.10, axis='X')
    # wood deck/planks
    m = new_mat('WoodDeck')
    set_principled(m, **{'Base Color': (0.35, 0.24, 0.14, 1.0), 'Roughness': 0.7})
    wave_siding(m, scale=6.0, strength=0.09, axis='Y')
    noise_bump_rough(m, scale=20.0, detail=5.0, height=0.10, rough_lo=0.6, rough_hi=0.9,
                     color_a=(0.35, 0.24, 0.14, 1.0), color_b=(0.24, 0.16, 0.09, 1.0),
                     color_fac=0.5, seed=73.0)
    # dark iron (fire escapes, undercarriages, poles)
    m = new_mat('IronDark')
    set_principled(m, **{'Base Color': (0.06, 0.06, 0.065, 1.0), 'Metallic': 0.6,
                         'Roughness': 0.55})
    noise_bump_rough(m, scale=30.0, detail=4.0, height=0.05, rough_lo=0.4, rough_hi=0.7,
                     color_a=(0.06, 0.06, 0.065, 1.0), color_b=(0.12, 0.11, 0.10, 1.0),
                     color_fac=0.6, seed=79.0)
    # brick
    m = new_mat('BrickRed')
    set_principled(m, **{'Base Color': (0.5, 0.24, 0.17, 1.0)})
    brick_tex(m, scale=9.0, brick_col=(0.5, 0.24, 0.17, 1.0), seed=2.0, bump=0.9)
    m = new_mat('BrickTan')
    set_principled(m, **{'Base Color': (0.6, 0.45, 0.33, 1.0)})
    brick_tex(m, scale=9.0, brick_col=(0.6, 0.45, 0.33, 1.0), seed=5.0, bump=0.9)


# ---------------------------------------------------------------------------
# STREET
# ---------------------------------------------------------------------------
def build_street():
    L = Y_FAR - Y_NEAR
    ymid = 0.5 * (Y_FAR + Y_NEAR)

    # base roadway
    box('Roadway', 2 * CURB_X + 0.3, L, 0.4, loc=(0, ymid, -0.2), mat=M('Asphalt'))

    # worn red transit lanes hosting the rails
    for cx in (TRAM_TRACK_X, SECOND_TRACK_X):
        box(f'RedLane_{cx:.2f}', 2.45, L, 0.02, loc=(cx, ymid, 0.011),
            mat=M('TransitRed'), bevel=0.012)

    # asphalt repair patches
    patch_rects = []
    tries = 0
    while len(patch_rects) < 26 and tries < 600:
        tries += 1
        w = rng.uniform(1.2, 3.6)
        h = rng.uniform(1.5, 5.0)
        cx = rng.uniform(-CURB_X + 0.6, CURB_X - 0.6)
        cy = rng.uniform(Y_NEAR + 2, Y_FAR - 2)
        # keep patches off the rail lanes a bit
        if abs(abs(cx - TRAM_TRACK_X) - 0) < 1.4 or abs(cx - SECOND_TRACK_X) < 1.4:
            continue
        ok = True
        for (px, py, pw, ph) in patch_rects:
            if abs(cx - px) < (w + pw) * 0.55 and abs(cy - py) < (h + ph) * 0.55:
                ok = False
                break
        if ok:
            patch_rects.append((cx, cy, w, h))
            box(f'Patch{len(patch_rects)}', w, h, 0.024, loc=(cx, cy, 0.013),
                mat=M('AsphaltPatch'), bevel=0.02)

    # manhole covers
    for i in range(9):
        cy = rng.uniform(Y_NEAR + 6, Y_FAR - 6)
        cx = rng.choice([-4.6, -3.4, 4.2, 5.2, 3.6])
        mh = cylinder(f'Manhole{i}', 0.34, 0.34, 0.015, loc=(cx, cy, 0.008),
                      mat=M('IronDark'), segs=18)
        tri_smooth(mh)

    # rails + slot for both tracks (SF cable gauge 3'6" = 1.067 m)
    gauge = 1.067
    for ti, tx in enumerate((TRAM_TRACK_X, SECOND_TRACK_X)):
        for si, sgn in enumerate((-1, 1)):
            rx = tx + sgn * gauge / 2.0
            box(f'RailWeb_t{ti}_s{si}', 0.075, L, 0.03, loc=(rx, ymid, 0.03),
                mat=M('RailSteel'))
            box(f'RailHead_t{ti}_s{si}', 0.062, L, 0.022, loc=(rx, ymid, 0.056),
                mat=M('RailHead'), bevel=0.008)
        # cable slot: two steel lips with a dark running gap between them
        for li, lsgn in enumerate((-1, 1)):
            box(f'SlotLip_t{ti}_{li}', 0.14, L, 0.05,
                loc=(tx + lsgn * 0.083, ymid, 0.025), mat=M('SlotSteel'))
        box(f'SlotGap_t{ti}', 0.026, L, 0.024, loc=(tx, ymid, 0.012),
            mat=M('RoomDark'))
        # rail joint plates every ~12 m
        ny = int(L / 12.0)
        for j in range(ny):
            jy = Y_NEAR + (j + 0.5) * (L / ny)
            for si, sgn in enumerate((-1, 1)):
                rx = tx + sgn * gauge / 2.0
                box(f'RailJoint_t{ti}_s{si}_{j}', 0.10, 0.10, 0.012,
                    loc=(rx, jy, 0.048), mat=M('IronDark'))

    # sidewalks: jointed slabs with height jitter + curb segments
    for side in (-1, 1):
        inner = side * CURB_X
        outer = side * WALK_X
        mid = 0.5 * (inner + outer)
        width = abs(outer - inner)
        n_slabs = int(L / 1.9)
        slab_l = L / n_slabs
        for i in range(n_slabs):
            hjit = rng.uniform(0.0, 0.006)
            cy = Y_NEAR + (i + 0.5) * slab_l
            box(f'Walk_slab_{side}_{i}', width - 0.015, slab_l - 0.02, 0.16 + hjit,
                loc=(mid, cy, 0.08 + hjit / 2), mat=M('Sidewalk'))
        n_curbs = int(L / 2.4)
        curb_l = L / n_curbs
        for i in range(n_curbs):
            cy = Y_NEAR + (i + 0.5) * curb_l
            box(f'Curb_{side}_{i}', 0.32, curb_l - 0.015, 0.19,
                loc=(inner + side * 0.14, cy, 0.095), mat=M('CurbStone'), bevel=0.012)

    # crosswalks at two intersections-suggestive spots
    for cy in (46.0, 118.0):
        for k in range(7):
            box(f'CWstripe_y{cy}_{k}', 0.62, 3.4, 0.006,
                loc=(-CURB_X + 1.1 + k * 2.15, cy, 0.009), mat=M('Crosswalk'),
                bevel=0.004)
        # curb ramps: darker dip plates at the ends
        for side in (-1, 1):
            box(f'CWramp_{cy}_{side}', 1.8, 3.2, 0.004,
                loc=(side * (CURB_X - 1.35), cy, 0.005), mat=M('AsphaltPatch'))

    # gutter strip: darker worn channel next to curbs
    for side in (-1, 1):
        box(f'Gutter_{side}', 0.55, L, 0.008,
            loc=(side * (CURB_X - 0.42), ymid, 0.004), mat=M('AsphaltPatch'))


# ---------------------------------------------------------------------------
# THE HERO CABLE CAR (Powell-class, burgundy & cream)
# ---------------------------------------------------------------------------
def build_cable_car():
    root = bpy.data.objects.new('TramRoot', None)
    root.empty_display_size = 0.5
    col().objects.link(root)

    parts = bpy.data.collections.new('CableCar')
    col().children.link(parts)

    def add(ob):
        parts.objects.link(ob)
        ob.parent = root
        return ob

    # -- materials --
    burg = new_mat('TramBurgundy')
    set_principled(burg, **{'Base Color': (0.30, 0.045, 0.05, 1.0), 'Roughness': 0.35,
                            'Specular IOR Level': 0.55, 'Coat Weight': 0.3,
                            'Coat Roughness': 0.15})
    noise_bump_rough(burg, scale=8.0, detail=4.0, height=0.02, rough_lo=0.22,
                     rough_hi=0.5, color_a=(0.30, 0.045, 0.05, 1.0),
                     color_b=(0.22, 0.03, 0.035, 1.0), color_fac=0.4, seed=83.0)
    cream = new_mat('TramCream')
    set_principled(cream, **{'Base Color': (0.87, 0.82, 0.70, 1.0), 'Roughness': 0.4})
    noise_bump_rough(cream, scale=9.0, detail=4.0, height=0.02, rough_lo=0.3,
                     rough_hi=0.55, color_a=(0.87, 0.82, 0.70, 1.0),
                     color_b=(0.75, 0.68, 0.55, 1.0), color_fac=0.4, seed=89.0)
    gold = M('Brass')
    glass = M('GlassWindow')
    dark = M('IronDark')
    roofmat = new_mat('TramRoofCanvas')
    set_principled(roofmat, **{'Base Color': (0.55, 0.50, 0.42, 1.0), 'Roughness': 0.85})
    noise_bump_rough(roofmat, scale=7.0, detail=6.0, height=0.10, rough_lo=0.8,
                     rough_hi=0.98, color_a=(0.55, 0.50, 0.42, 1.0),
                     color_b=(0.42, 0.37, 0.30, 1.0), color_fac=0.5, seed=97.0)
    woodmat = new_mat('TramWoodInterior')
    set_principled(woodmat, **{'Base Color': (0.38, 0.24, 0.13, 1.0), 'Roughness': 0.6})
    wave_siding(woodmat, scale=9.0, strength=0.05, axis='X')
    noise_bump_rough(woodmat, scale=20.0, detail=5.0, height=0.08, rough_lo=0.5,
                     rough_hi=0.85, color_a=(0.38, 0.24, 0.13, 1.0),
                     color_b=(0.26, 0.16, 0.09, 1.0), color_fac=0.5, seed=101.0)
    woodbench = new_mat('TramWoodBench')
    set_principled(woodbench, **{'Base Color': (0.44, 0.29, 0.16, 1.0), 'Roughness': 0.55})
    wave_siding(woodbench, scale=14.0, strength=0.04, axis='X')

    L, W, H = 8.35, 2.44, 3.10
    rail_top = 0.067  # rail head top in street

    # ---- undercarriage ----
    add(box('tc_underframe', W * 0.84, L * 0.96, 0.30, loc=(0, 0, 0.44), mat=dark,
            bevel=0.03))
    wheel_r = 0.30
    wheel_z = rail_top + wheel_r
    gauge = 1.067
    for fy, name in ((2.55, 'grip'), (-2.65, 'trailer')):
        add(box(f'tc_truck_{name}', 1.15, 1.55, 0.20, loc=(0, fy, 0.36), mat=dark,
                bevel=0.02))
        for wx in (-gauge / 2, gauge / 2):
            for wy in (fy - 0.52, fy + 0.52):
                wh = add(cylinder(f'tc_wheel_{name}_{wx}_{wy}', wheel_r, wheel_r, 0.11,
                                  loc=(wx, wy, wheel_z), rot=(radians(90), 0, 0),
                                  mat=dark, segs=22))
                tri_smooth(wh)
                # outer hub cap
                add(cylinder(f'tc_hub_{name}_{wx}_{wy}', 0.09, 0.09, 0.13,
                             loc=(wx + (0.06 if wx > 0 else -0.06), wy, wheel_z),
                             rot=(radians(90), 0, 0), mat=gold, segs=12))
    # grip plough in the slot (front truck) + release lever
    add(box('tc_gripbar', 0.075, 1.30, 0.34, loc=(0, 2.42, 0.30), mat=dark, bevel=0.015))
    add(box('tc_gripplough', 0.045, 0.85, 0.30, loc=(0, 2.30, 0.16), mat=dark,
            bevel=0.01))
    # brake beams skimming the slot rails
    for fy in (2.9, -2.95):
        add(box(f'tc_brakebeam_{fy}', 0.34, 0.4, 0.09, loc=(0, fy, 0.14), mat=gold,
                bevel=0.01))

    # ---- body ----
    # floor deck
    add(box('tc_floor', W - 0.06, L - 0.1, 0.14, loc=(0, 0, 0.72), mat=woodbench,
            bevel=0.01))
    # lower burgundy body panels (sides)
    for sx in (-1, 1):
        add(box(f'tc_lowerpanel_{sx}', 0.075, L - 0.9, 0.78,
                loc=(sx * (W / 2 - 0.038), 0, 1.18), mat=burg, bevel=0.015))
    # end aprons (burgundy) at both ends
    for ey, en in ((L / 2 - 0.10, 'f'), (-L / 2 + 0.10, 'r')):
        add(box(f'tc_endapron_{en}', W - 0.10, 0.075, 0.78, loc=(0, ey, 1.18), mat=burg,
                bevel=0.015))
    # cream belt rail
    for sx in (-1, 1):
        add(box(f'tc_beltrail_{sx}', 0.10, L - 0.75, 0.22,
                loc=(sx * (W / 2 - 0.05), 0, 1.68), mat=cream, bevel=0.02))
    # cream skirting stripe at the very bottom edge of the body
    for sx in (-1, 1):
        add(box(f'tc_skirt_{sx}', 0.078, L - 0.9, 0.10,
                loc=(sx * (W / 2 - 0.039), 0, 0.86), mat=cream, bevel=0.01))

    # ---- open platforms ----
    plat_y = 1.55          # platform half-length section centre offset
    for ey, en, sgn in ((L / 2 - plat_y, 'front', 1), (-L / 2 + plat_y, 'rear', -1)):
        # platform floor (wood, slightly lower than cabin floor)
        add(box(f'tc_platform_{en}', W - 0.12, plat_y * 2 - 0.05, 0.10,
                loc=(0, ey, 0.70), mat=woodbench, bevel=0.012))
        # corner posts (burgundy) with brass finials
        for px in (-(W / 2 - 0.08), (W / 2 - 0.08)):
            add(cylinder(f'tc_postA_{en}_{px:.1f}', 0.05, 0.045, 2.16,
                         loc=(px, ey + sgn * (plat_y - 0.10), 1.83), mat=burg, segs=12))
            add(cylinder(f'tc_postB_{en}_{px:.1f}', 0.05, 0.045, 2.16,
                         loc=(px, ey - sgn * (plat_y - 0.10), 1.83), mat=burg, segs=12))
            add(sphere(f'tc_finial_{en}_{px:.1f}', 0.055,
                       loc=(px, ey + sgn * (plat_y - 0.10), 2.95), mat=gold, segs=8))
            add(sphere(f'tc_finialB_{en}_{px:.1f}', 0.055,
                       loc=(px, ey - sgn * (plat_y - 0.10), 2.95), mat=gold, segs=8))
        # longitudinal side benches (riders face the street)
        for bx in (-(W / 2 - 0.33), (W / 2 - 0.33)):
            add(box(f'tc_bench_{en}_{bx:.1f}', 0.34, plat_y * 2 - 0.55, 0.07,
                    loc=(bx, ey, 1.12), mat=woodbench, bevel=0.012))
            add(box(f'tc_benchseat_{en}_{bx:.1f}', 0.30, plat_y * 2 - 0.55, 0.055,
                    loc=(bx, ey, 1.19), mat=woodbench, bevel=0.012))
            # seat back toward the car body
            innx = bx - (0.17 if bx > 0 else -0.17)
            add(box(f'tc_benchback_{en}_{bx:.1f}', 0.07, plat_y * 2 - 0.55, 0.52,
                    loc=(innx, ey, 1.47), mat=woodbench, bevel=0.012))
        # end gates: frame + vertical slats (cream)
        gy = ey + sgn * (plat_y - 0.06)
        add(box(f'tc_gateframeH_{en}', W - 0.14, 0.06, 0.09, loc=(0, gy, 1.72),
                mat=cream, bevel=0.015))
        add(box(f'tc_gateframeH2_{en}', W - 0.14, 0.06, 0.09, loc=(0, gy, 0.98),
                mat=cream, bevel=0.015))
        for k in range(11):
            gx = -(W / 2 - 0.20) + k * ((W - 0.40) / 10)
            add(box(f'tc_gateslat_{en}_{k}', 0.075, 0.05, 0.72,
                    loc=(gx, gy, 1.36), mat=cream, bevel=0.008))
        # steps down at the ends (flush with body end)
        end_y = sgn * (L / 2 - 0.32)
        for st in range(2):
            add(box(f'tc_step_{en}_{st}', W - 0.7, 0.30, 0.05,
                    loc=(0, end_y - sgn * st * 0.30, 0.52 - st * 0.22), mat=dark,
                    bevel=0.01))

    # ---- enclosed cabin ----
    cab_l = 3.55
    cab_c = 0.0
    # lower burgundy cabin band
    add(box('tc_cabin_lower', W - 0.10, cab_l, 0.70, loc=(0, cab_c, 1.30), mat=burg,
            bevel=0.02))
    # cream upper band (window level)
    add(box('tc_cabin_upper', W - 0.14, cab_l + 0.06, 0.66, loc=(0, cab_c, 1.98),
            mat=cream, bevel=0.02))
    # letterboard (cream) with dark lettering dashes: "POWELL & HYDE"
    for sx in (-1, 1):
        add(box(f'tc_letterboard_{sx}', 0.05, cab_l - 0.2, 0.26,
                loc=(sx * (W / 2 - 0.005), cab_c, 2.48), mat=cream, bevel=0.008))
        phrase = [0.34, 0.62, 0.30, 0.55, 0.12, 0.62, 0.62, 0.55, 0.18, 0.18,
                  0.55, 0.30, 0.62, 0.55, 0.12, 0.18, 0.50, 0.55, 0.34, 0.55]
        cursor = -(cab_l - 0.3) / 2 + 0.05
        for gi, gw in enumerate(phrase):
            if cursor + gw > (cab_l - 0.3) / 2:
                break
            add(box(f'tc_txt_{sx}_{gi}', 0.012, gw, 0.15,
                    loc=(sx * (W / 2 + 0.004), cab_c + cursor + gw / 2, 2.48), mat=burg))
            if gi % 4 == 1:
                add(box(f'tc_txtup_{sx}_{gi}', 0.012, gw * 0.45, 0.055,
                        loc=(sx * (W / 2 + 0.004), cab_c + cursor + gw / 4, 2.51),
                        mat=burg))
            cursor += gw + 0.09
    # cabin windows (both sides): recessed glass + interior wall
    n_win = 4
    win_h = 0.46
    for sx in (-1, 1):
        for i in range(n_win):
            wy = cab_c - (cab_l - 0.75) / 2 + (i + 0.5) * ((cab_l - 0.75) / n_win)
            win_w = (cab_l - 0.75) / n_win - 0.24
            # interior wall
            add(box(f'tc_intwall_{sx}_{i}', 0.03, win_w, win_h,
                    loc=(sx * (W / 2 - 0.26), wy, 1.98), mat=woodmat))
            # glass
            add(box(f'tc_win_{sx}_{i}', 0.05, win_w, win_h,
                    loc=(sx * (W / 2 - 0.07), wy, 1.98), mat=glass))
            # mullions
            add(box(f'tc_winmull_{sx}_{i}', 0.055, 0.035, win_h,
                    loc=(sx * (W / 2 - 0.07), wy, 1.98), mat=cream))
            add(box(f'tc_winmullH_{sx}_{i}', 0.055, win_w, 0.03,
                    loc=(sx * (W / 2 - 0.07), wy, 1.98), mat=cream))
            # interior bench visible through glass
            add(box(f'tc_intbench_{sx}_{i}', 0.42, win_w * 0.9, 0.07,
                    loc=(sx * (W / 2 - 0.50), wy, 1.62), mat=woodbench))
    # cabin end windows (front & rear of cabin)
    for ey, en in ((cab_c + cab_l / 2, 'f'), (cab_c - cab_l / 2, 'r')):
        add(box(f'tc_cabwin_{en}', W - 0.7, 0.05, win_h, loc=(0, ey, 1.98), mat=glass))
        add(box(f'tc_cabwinmull_{en}', 0.035, 0.06, win_h, loc=(0, ey, 1.98),
                mat=cream))
    # interior floor + back bench inside cabin
    add(box('tc_intfloor', W - 0.5, cab_l - 0.5, 0.03, loc=(0, cab_c, 0.80),
            mat=woodmat))
    add(box('tc_intbenchL', 0.4, cab_l - 0.9, 0.5, loc=(-(W / 2 - 0.45), cab_c, 1.35),
            mat=woodbench, bevel=0.02))
    add(box('tc_intbenchR', 0.4, cab_l - 0.9, 0.5, loc=((W / 2 - 0.45), cab_c, 1.35),
            mat=woodbench, bevel=0.02))

    # ---- roof ----
    add(box('tc_roof', W + 0.30, L - 0.05, 0.10, loc=(0, 0, 3.00), mat=roofmat,
            bevel=0.035))
    # clerestory monitor
    add(box('tc_clerestory', 1.15, cab_l + 0.35, 0.16, loc=(0, cab_c, 3.13),
            mat=roofmat, bevel=0.02))
    add(box('tc_clerewinL', 0.02, cab_l - 0.1, 0.10, loc=(-0.60, cab_c, 3.13),
            mat=glass))
    add(box('tc_clerewinR', 0.02, cab_l - 0.1, 0.10, loc=(0.60, cab_c, 3.13),
            mat=glass))
    # cream fascia boards around the eaves
    for sx in (-1, 1):
        add(box(f'tc_fascia_{sx}', 0.10, L - 0.08, 0.24,
                loc=(sx * (W / 2 + 0.10), 0, 2.90), mat=cream, bevel=0.025))
    for ey, en in ((L / 2 - 0.03, 'f'), (-L / 2 + 0.03, 'r')):
        add(box(f'tc_endfascia_{en}', W + 0.26, 0.10, 0.24, loc=(0, ey, 2.90),
                mat=cream, bevel=0.025))
    # brass roof grab rails
    for sx in (-1, 1):
        add(cylinder(f'tc_roofgrab_{sx}', 0.028, 0.028, L - 1.6,
                     loc=(sx * 0.92, 0, 3.09), rot=(radians(90), 0, 0), mat=gold,
                     segs=10))
    # destination sign boxes at roof ends (cream box + dark roll board)
    for ey, en, sgn in ((L / 2 - 0.22, 'f', 1), (-L / 2 + 0.22, 'r', -1)):
        add(box(f'tc_destsign_{en}', 1.30, 0.16, 0.36, loc=(0, ey, 2.62), mat=cream,
                bevel=0.015))
        add(box(f'tc_destboard_{en}', 1.14, 0.07, 0.24,
                loc=(0, ey + sgn * 0.085, 2.62), mat=dark))
        # dash "sign text"
        cursor2 = -0.45
        for li, lw in enumerate([0.5, 0.14, 0.42, 0.42, 0.14, 0.4, 0.42]):
            add(box(f'tc_desttxt_{en}_{li}', 0.02, lw, 0.10,
                    loc=(0, ey + sgn * 0.125, 2.62), mat=cream))
            cursor2 += lw + 0.1
    # brass bell + lamps
    bell = add(cylinder('tc_bell', 0.11, 0.06, 0.10, loc=(0.35, L / 2 - 0.05, 3.10),
                        mat=gold, segs=16))
    tri_smooth(bell)
    for ey in (L / 2 - 0.28, -L / 2 + 0.28):
        add(cylinder(f'tc_lamppost_{ey:.1f}', 0.035, 0.05, 0.42, loc=(-0.45, ey, 3.22),
                     mat=gold, segs=10))
        lamp = add(sphere(f'tc_lamp_{ey:.1f}', 0.09, loc=(-0.45, ey, 3.47), mat=gold,
                          segs=10, rings=8))
    # brake levers on the front platform
    for lx in (-0.55, 0.55):
        add(cylinder(f'tc_brakelever_{lx:.1f}', 0.028, 0.022, 0.85,
                     loc=(lx, L / 2 - 0.9, 1.25), rot=(radians(16), 0, 0), mat=dark,
                     segs=8))
        add(sphere(f'tc_brakeknob_{lx:.1f}', 0.045, loc=(lx, L / 2 - 0.9, 1.68),
                   mat=woodbench, segs=8))
    # small US flag holder at rear (thin brass pole)
    add(cylinder('tc_flagpole', 0.014, 0.014, 0.9, loc=(0.8, -L / 2 + 0.3, 1.9),
                 mat=gold, segs=8))

    return root


# ---------------------------------------------------------------------------
# VICTORIAN / EDWARDIAN FACADE ROW
# ---------------------------------------------------------------------------
FACADE_DEPTH = 0.30


def facade_wall_bm(bm, y0, y1, h, cols, rows, side, x_face):
    """Wall with rectangular window openings. Returns list of openings
    (cy, cz, halfw, halfh). Panels fill the grid between openings."""
    openings = []
    inward = side

    def panel(cy0, cy1, cz0, cz1):
        if cy1 - cy0 < 0.005 or cz1 - cz0 < 0.005:
            return
        res = bmesh.ops.create_cube(bm, size=1.0)
        vs = res['verts']
        bmesh.ops.scale(bm, verts=vs, vec=Vector((FACADE_DEPTH, cy1 - cy0, cz1 - cz0)))
        bmesh.ops.translate(bm, verts=vs, vec=Vector((x_face + inward * FACADE_DEPTH * 0.5,
                                                      (cy0 + cy1) / 2.0, (cz0 + cz1) / 2.0)))

    def reveal(cy, cz, hw, hh):
        # recess reveals around each opening (wall material)
        for (sy, sh) in ((0.03, hw * 2 + 0.03), ):
            for z_edge in (cz - hh, cz + hh):
                res = bmesh.ops.create_cube(bm, size=1.0)
                vs = res['verts']
                bmesh.ops.scale(bm, verts=vs, vec=Vector((FACADE_DEPTH, sh, 0.03)))
                bmesh.ops.translate(bm, verts=vs,
                                    vec=Vector((x_face + inward * FACADE_DEPTH * 0.5, cy,
                                                z_edge + (0.015 if z_edge < cz else -0.015))))
            for sy2 in (-1, 1):
                res = bmesh.ops.create_cube(bm, size=1.0)
                vs = res['verts']
                bmesh.ops.scale(bm, verts=vs, vec=Vector((FACADE_DEPTH, 0.03, hh * 2)))
                bmesh.ops.translate(bm, verts=vs,
                                    vec=Vector((x_face + inward * FACADE_DEPTH * 0.5,
                                                cy + sy2 * (hw + 0.015), cz)))

    # wall bands between rows (full width)
    zedges = [0.0]
    for (cz, hh, bay) in rows:
        zedges.append(cz - hh)
        zedges.append(cz + hh)
    zedges.append(h)
    zedges = sorted(zedges)
    for fi in range(len(rows) + 1):
        za = zedges[2 * fi]
        zb = zedges[2 * fi + 1]
        panel(y0, y1, za, zb)
    # panels left/right of each window within its row band
    for ki, (cy, hw) in enumerate(cols):
        wya, wyb = cy - hw, cy + hw
        prev_wyb = cols[ki - 1][0] + cols[ki - 1][1] if ki > 0 else y0
        nxt_wya = cols[ki + 1][0] - cols[ki + 1][1] if ki < len(cols) - 1 else y1
        for (cz, hh, bay) in rows:
            za, zb2 = cz - hh, cz + hh
            panel(prev_wyb, wya, za, zb2)
            panel(wyb, nxt_wya, za, zb2)
            reveal(cy, cz, hw, hh)
            openings.append((cy, cz, hw, hh))
    return openings


def bay_shell_bm(bm, cy, z0, z1, side, x_face, width=1.85, depth=0.72, wall_th=0.07):
    """Hollow bay window shell protruding toward the street. Returns pane rect
    (front plane x, cy, zc, halfw, halfh)."""
    outw = -side  # toward street
    x_in = x_face  # at the wall face
    x_out = x_face + outw * depth
    x_mid = 0.5 * (x_in + x_out)
    # side walls (trapezoid approximated by boxes)
    for sy in (-1, 1):
        res = bmesh.ops.create_cube(bm, size=1.0)
        vs = res['verts']
        bmesh.ops.scale(bm, verts=vs, vec=Vector((depth, wall_th, z1 - z0)))
        bmesh.ops.translate(bm, verts=vs, vec=Vector((x_mid, cy + sy * (width / 2 - wall_th / 2),
                                                      (z0 + z1) / 2.0)))
    # floor + roof of bay
    for zc in (z0 + 0.035, z1 - 0.035):
        res = bmesh.ops.create_cube(bm, size=1.0)
        vs = res['verts']
        bmesh.ops.scale(bm, verts=vs, vec=Vector((depth + 0.08, width, 0.07)))
        bmesh.ops.translate(bm, verts=vs, vec=Vector((x_mid, cy, zc)))
    # front wall (thin, glass replaced by panes; keep top/bottom rails)
    for zc in (z0 + 0.05, z1 - 0.05):
        res = bmesh.ops.create_cube(bm, size=1.0)
        vs = res['verts']
        bmesh.ops.scale(bm, verts=vs, vec=Vector((0.07, width, 0.10)))
        bmesh.ops.translate(bm, verts=vs, vec=Vector((x_out, cy, zc)))
    return (x_out, cy, (z0 + z1) / 2.0, width / 2 - 0.06, (z1 - z0) / 2 - 0.16)


def build_building(side, bi, y0, w, seedv):
    """One building; returns its end y."""
    r = random.Random(int(seedv * 1000) + 17)
    storeys = r.choice([2, 3, 3, 3, 4])
    fl_h = r.uniform(3.3, 3.9)
    h = storeys * fl_h + 1.3
    style = r.random()
    x_face = side * WALK_X
    y1 = y0 + w
    yc = 0.5 * (y0 + y1)
    bw_depth = r.uniform(7.0, 11.0)  # block depth behind the facade

    # -- wall material (unique per building) --
    palette = [(0.72, 0.60, 0.44), (0.66, 0.55, 0.47), (0.76, 0.70, 0.55),
               (0.60, 0.50, 0.42), (0.68, 0.62, 0.52), (0.58, 0.54, 0.48),
               (0.74, 0.64, 0.50), (0.64, 0.58, 0.46), (0.70, 0.66, 0.60),
               (0.50, 0.36, 0.30)]
    base = palette[r.randrange(len(palette))]
    wm = new_mat(f'Wall_{side}_{bi}')
    if style < 0.25:
        # brick building
        set_principled(wm, **{'Base Color': (base[0] * 0.8, base[1] * 0.5, base[2] * 0.45, 1.0)})
        brick_tex(wm, scale=11.0,
                  brick_col=(base[0] * 0.8, base[1] * 0.5, base[2] * 0.45, 1.0),
                  seed=float(bi), bump=0.9)
    else:
        set_principled(wm, **{'Base Color': (base[0], base[1], base[2], 1.0),
                              'Roughness': 0.8})
        noise_bump_rough(wm, scale=10.0, detail=5.0, height=0.06, rough_lo=0.7,
                         rough_hi=0.95, color_a=(base[0], base[1], base[2], 1.0),
                         color_b=(base[0] * 0.8, base[1] * 0.8, base[2] * 0.78, 1.0),
                         color_fac=0.55, seed=float(seedv))
        if style > 0.72:
            wave_siding(wm, scale=r.uniform(1.8, 3.0), strength=0.05, axis='X')
    trim = M('TrimWhite') if r.random() < 0.7 else M('TrimGreen')

    # -- window grid --
    n_cols = max(2, int(w / 3.2))
    col_w = w / (n_cols + 1)
    cols = []
    for k in range(1, n_cols + 1):
        cols.append((y0 + col_w * k + r.uniform(-0.1, 0.1), r.uniform(0.48, 0.62)))
    rows = []
    is_shop = (r.random() < 0.5 and w > 8.5)
    for f in range(storeys):
        cz = 1.15 + f * fl_h + fl_h * 0.52
        if f == 0 and is_shop:
            rows.append((cz, 1.05, False))       # big storefront glass
        else:
            rows.append((cz, r.uniform(0.62, 0.82), False))
    bay_col = None
    if style > 0.35 and r.random() < 0.75 and n_cols >= 2:
        bay_col = r.randrange(n_cols)
        if is_shop:
            bay_from = 1
        else:
            bay_from = 0
        # bay rows: storeys above ground
        for f in range(bay_from, storeys):
            rows[f] = (rows[f][0], rows[f][1], True)

    # -- wall mesh --
    bm = bmesh.new()
    openings = facade_wall_bm(bm, y0, y1, h, cols, rows, side, x_face)
    me = mesh_from_bm(f'B{side}_{bi}_wall', bm)
    ob = make_object(f'B{side}_{bi}_wall', me)
    ob.data.materials.append(wm)

    # -- body block behind facade --
    box(f'B{side}_{bi}_body', bw_depth, w, h, loc=(x_face + side * (FACADE_DEPTH + bw_depth / 2),
                                                   yc, h / 2), mat=wm)
    # party-firewalls visible in gaps between buildings
    box(f'B{side}_{bi}_firew', 0.12, 0.35, h + 0.35, loc=(x_face + side * 0.7, y1 - 0.02,
                                                           (h + 0.35) / 2), mat=M('BrickTan'))

    # -- inserts: glass panes, room backdrops, curtains, trim --
    # grouped into one mesh per material (robust face/material assignment)

    def inserts(matname, gen):
        bm2 = bmesh.new()
        gen(bm2)
        me2 = mesh_from_bm(f'B{side}_{bi}_{matname}', bm2)
        ob2 = make_object(f'B{side}_{bi}_{matname}', me2)
        ob2.data.materials.append(M(matname) if isinstance(matname, str) else matname)
        return ob2

    def gen_glass(bm2):
        for ki, (cy, hw) in enumerate(cols):
            for fi, (cz, hh, bay) in enumerate(rows):
                if bay and ki == bay_col:
                    continue
                xg0 = x_face - side * 0.02
                xg1 = x_face + side * 0.10
                res = bmesh.ops.create_cube(bm2, size=1.0)
                vs = res['verts']
                bmesh.ops.scale(bm2, verts=vs,
                                vec=Vector((abs(xg1 - xg0), hw * 2 - 0.10, hh * 2 - 0.10)))
                bmesh.ops.translate(bm2, verts=vs, vec=Vector(((xg0 + xg1) / 2.0, cy, cz)))

    inserts('GlassWindow', gen_glass)

    def gen_room(bm2):
        for ki, (cy, hw) in enumerate(cols):
            for fi, (cz, hh, bay) in enumerate(rows):
                if bay and ki == bay_col:
                    continue
                xr0 = x_face + side * 0.12
                xr1 = x_face + side * 0.55
                res = bmesh.ops.create_cube(bm2, size=1.0)
                vs = res['verts']
                bmesh.ops.scale(bm2, verts=vs, vec=Vector((abs(xr1 - xr0), hw * 2 - 0.06, hh * 2 - 0.06)))
                bmesh.ops.translate(bm2, verts=vs, vec=Vector(((xr0 + xr1) / 2.0, cy, cz)))

    inserts('RoomDark', gen_room)

    # curtains / lit rooms: separate per-window objects (few, random)
    for ki, (cy, hw) in enumerate(cols):
        for fi, (cz, hh, bay) in enumerate(rows):
            if bay and ki == bay_col:
                continue
            rr = r.random()
            if rr < 0.22:
                xr0 = x_face + side * 0.16
                box(f'B{side}_{bi}_curt_{ki}_{fi}', abs(x_face - xr0), hw * 1.4, hh * 1.7,
                    loc=((x_face + xr0) / 2.0, cy, cz), mat=M('Curtain'))
            elif rr < 0.30:
                xr0 = x_face + side * 0.20
                box(f'B{side}_{bi}_lit_{ki}_{fi}', 0.05, hw * 1.5, hh * 1.6,
                    loc=(x_face + side * 0.22, cy, cz), mat=M('RoomLit'))

    # sills & headers (trim)
    def gen_trim(bm2):
        for ki, (cy, hw) in enumerate(cols):
            for fi, (cz, hh, bay) in enumerate(rows):
                if bay and ki == bay_col:
                    continue
                # sill
                res = bmesh.ops.create_cube(bm2, size=1.0)
                vs = res['verts']
                bmesh.ops.scale(bm2, verts=vs, vec=Vector((0.16, hw * 2 + 0.16, 0.07)))
                bmesh.ops.translate(bm2, verts=vs, vec=Vector((x_face - side * 0.06, cy, cz - hh - 0.045)))
                # header
                res = bmesh.ops.create_cube(bm2, size=1.0)
                vs = res['verts']
                bmesh.ops.scale(bm2, verts=vs, vec=Vector((0.14, hw * 2 + 0.18, 0.08)))
                bmesh.ops.translate(bm2, verts=vs, vec=Vector((x_face - side * 0.05, cy, cz + hh + 0.05)))
                # mullion cross
                res = bmesh.ops.create_cube(bm2, size=1.0)
                vs = res['verts']
                bmesh.ops.scale(bm2, verts=vs, vec=Vector((0.05, 0.05, hh * 2 - 0.1)))
                bmesh.ops.translate(bm2, verts=vs, vec=Vector((x_face - side * 0.02, cy, cz)))
                res = bmesh.ops.create_cube(bm2, size=1.0)
                vs = res['verts']
                bmesh.ops.scale(bm2, verts=vs, vec=Vector((0.05, hw * 2 - 0.1, 0.05)))
                bmesh.ops.translate(bm2, verts=vs, vec=Vector((x_face - side * 0.02, cy, cz)))

    trimname = 'TrimWhite' if trim == M('TrimWhite') else 'TrimGreen'
    inserts(trimname, gen_trim)

    # bay windows (shell uses wall mat; panes glass; caps trim)
    if bay_col is not None:
        bay_cy = cols[bay_col][0]
        bay_hw = cols[bay_col][1] + 0.28
        z0 = 1.15 + 0.35
        z1 = h - 0.9
        bm2 = bmesh.new()
        pane = bay_shell_bm(bm2, bay_cy, z0, z1, side, x_face, width=bay_hw * 2)
        me2 = mesh_from_bm(f'B{side}_{bi}_bay', bm2)
        ob2 = make_object(f'B{side}_{bi}_bay', me2)
        ob2.data.materials.append(wm)
        # bay glass panes (2 across)
        for sy in (-1, 1):
            box(f'B{side}_{bi}_baywin_{sy}', 0.06, bay_hw * 0.85, (z1 - z0) * 0.62,
                loc=(pane[0] - side * 0.05, bay_cy + sy * bay_hw * 0.45,
                     pane[2]), mat=M('GlassWindow'))
        # dark interior inside bay
        box(f'B{side}_{bi}_bayroom', 0.5, bay_hw * 1.6, (z1 - z0) * 0.8,
            loc=(x_face - side * 0.3, bay_cy, pane[2]), mat=M('RoomDark'))
        # cap + skirt (trim)
        box(f'B{side}_{bi}_baycap', 0.85, bay_hw * 2 + 0.25, 0.18,
            loc=(x_face - side * 0.38, bay_cy, z1 + 0.09), mat=trim, bevel=0.03)
        box(f'B{side}_{bi}_bayskirt', 0.80, bay_hw * 2 + 0.18, 0.35,
            loc=(x_face - side * 0.36, bay_cy, z0 - 0.18), mat=wm, bevel=0.03)

    # storefront details
    if is_shop:
        sign_col = new_mat(f'SignCol_{side}_{bi}')
        sc = r.choice([(0.35, 0.08, 0.06), (0.07, 0.12, 0.35), (0.30, 0.22, 0.05),
                       (0.05, 0.25, 0.18)])
        set_principled(sign_col, **{'Base Color': (sc[0], sc[1], sc[2], 1.0),
                                    'Roughness': 0.5})
        sw = w * r.uniform(0.45, 0.75)
        sy = yc + r.uniform(-w * 0.12, w * 0.12)
        box(f'B{side}_{bi}_sign', 0.18, sw, 0.55, loc=(x_face - side * 0.10, sy, 3.45),
            mat=sign_col, bevel=0.02)
        nl = int(sw / 0.42)
        for li in range(nl):
            lw = r.uniform(0.10, 0.28)
            box(f'B{side}_{bi}_signtxt{li}', 0.05, lw, 0.26,
                loc=(x_face - side * 0.20, sy - sw / 2 + 0.25 + li * 0.42, 3.45),
                mat=M('TramCream'))
        # awning on some
        if r.random() < 0.5:
            aw = new_mat(f'Awning_{side}_{bi}')
            ac = r.choice([(0.65, 0.12, 0.10), (0.10, 0.25, 0.45), (0.55, 0.45, 0.12)])
            set_principled(aw, **{'Base Color': (ac[0], ac[1], ac[2], 1.0),
                                  'Roughness': 0.8})
            box(f'B{side}_{bi}_awning', 1.15, sw * 0.8, 0.05,
                loc=(x_face - side * 0.60, sy, 3.05), rot=(radians(side * 18), 0, 0),
                mat=aw, bevel=0.02)

    # cornice + parapet + dentils
    box(f'B{side}_{bi}_roofslab', bw_depth + 0.6, w + 0.6, 0.22,
        loc=(x_face + side * (FACADE_DEPTH + bw_depth / 2), yc, h + 0.09),
        mat=M('RoofTar'))
    box(f'B{side}_{bi}_cornice', 0.9, w + 0.7, 0.30, loc=(x_face + side * 0.28, yc, h + 0.32),
        mat=trim, bevel=0.03)
    box(f'B{side}_{bi}_parapet', 0.30, w + 0.55, 0.55, loc=(x_face + side * 0.35, yc, h + 0.72),
        mat=wm)
    box(f'B{side}_{bi}_cornice2', 0.55, w + 0.72, 0.09, loc=(x_face + side * 0.18, yc, h + 1.02),
        mat=trim, bevel=0.02)
    # dentil strip (merged mesh)
    bm2 = bmesh.new()
    nd = int(w / 0.5)
    for d in range(nd):
        dy = y0 + 0.3 + d * (w - 0.6) / max(nd - 1, 1)
        res = bmesh.ops.create_cube(bm2, size=1.0)
        vs = res['verts']
        bmesh.ops.scale(bm2, verts=vs, vec=Vector((0.16, 0.18, 0.22)))
        bmesh.ops.translate(bm2, verts=vs, vec=Vector((x_face - side * 0.08, dy, h + 0.22)))
    me2 = mesh_from_bm(f'B{side}_{bi}_dentils', bm2)
    make_object(f'B{side}_{bi}_dentils', me2).data.materials.append(trim)

    # fire escape (iron) on some
    if r.random() < 0.45 and bay_col is None and w > 8.0:
        fe_y = y0 + w * 0.5
        fe_x = x_face - side * 0.85
        iron = M('IronDark')
        for fl in range(storeys - 1):
            z = 4.4 + fl * fl_h
            box(f'B{side}_{bi}_feplat{fl}', 1.05, 0.05, 0.75,
                loc=(fe_x, fe_y, z), mat=iron)
            box(f'B{side}_{bi}_ferail{fl}', 1.05, 0.04, 0.04,
                loc=(fe_x, fe_y, z + 0.92), mat=iron)
            for bi2 in range(5):
                box(f'B{side}_{bi}_febal{fl}_{bi2}', 0.035, 0.035, 0.92,
                    loc=(fe_x - 0.45 + bi2 * 0.22, fe_y, z + 0.46), mat=iron)
            box(f'B{side}_{bi}_festair{fl}', 0.6, 0.05, 3.0,
                loc=(fe_x - side * 0.45, fe_y + 0.85, z + 1.55),
                rot=(radians(-side * 40), 0, 0), mat=iron)
            box(f'B{side}_{bi}_felad{fl}', 0.5, 0.04, 0.04,
                loc=(fe_x, fe_y + 1.6, z + 0.92), mat=iron)

    # roof clutter
    rc = r.random()
    if rc < 0.35:
        tx = x_face + side * (FACADE_DEPTH + bw_depth * r.uniform(0.3, 0.7))
        tank = cylinder(f'B{side}_{bi}_tank', 1.0, 1.0, 2.1, loc=(tx, yc + r.uniform(-2, 2), h + 2.2),
                        mat=M('WoodDeck'), segs=14)
        tri_smooth(tank)
        tankcap = cylinder(f'B{side}_{bi}_tankcap', 0.15, 1.05, 0.6,
                           loc=(tx, tank.location.y, h + 3.55), mat=M('RoofMetal'), segs=14)
        tri_smooth(tankcap)
        for la in range(4):
            ang = la * pi / 2 + 0.4
            box(f'B{side}_{bi}_tankleg{la}', 0.12, 0.12, 1.1,
                loc=(tx + cos(ang) * 0.75, tank.location.y + sin(ang) * 0.75, h + 1.45),
                mat=M('IronDark'))
    elif rc < 0.65:
        for ch in range(r.randint(1, 3)):
            chx = x_face + side * (FACADE_DEPTH + bw_depth * r.uniform(0.15, 0.85))
            chy = yc + r.uniform(-w * 0.3, w * 0.3)
            chz = h + r.uniform(0.6, 1.0) + 0.5
            box(f'B{side}_{bi}_chim{ch}', 0.55, 0.55, chz - h,
                loc=(chx, chy, (h + chz) / 2), mat=M('BrickRed'), bevel=0.03)
            box(f'B{side}_{bi}_chimcap{ch}', 0.68, 0.68, 0.12, loc=(chx, chy, chz + 0.06),
                mat=trim, bevel=0.02)
    else:
        box(f'B{side}_{bi}_cupola', 1.8, 1.8, 1.3, loc=(x_face + side * (FACADE_DEPTH + 2.0), yc, h + 1.25),
            mat=wm, bevel=0.04)
        box(f'B{side}_{bi}_cupolaroof', 2.1, 2.1, 0.6,
            loc=(x_face + side * (FACADE_DEPTH + 2.0), yc, h + 2.2), mat=M('RoofMetal'),
            bevel=0.05)
    return y1


def build_facade_row():
    for side in (-1, 1):
        y = Y_NEAR + 2.0
        bi = 0
        while y < Y_FAR - 6.0:
            bi += 1
            w = rng.uniform(7.5, 13.5)
            if y + w > Y_FAR - 2.0:
                w = Y_FAR - 2.0 - y
                if w < 5.0:
                    w = 5.0
            seedv = 100.0 + side * 33.3 + bi * 7.7
            y_end = build_building(side, bi, y, w, seedv)
            y = y_end + rng.uniform(0.25, 2.0)


# ---------------------------------------------------------------------------
# MIDGROUND BLOCKS + DOWNTOWN TOWERS (atmospheric perspective)
# ---------------------------------------------------------------------------
def hazy_tower_mat(name, haze, seedv, glassy=True, win_scale=4.0):
    m = new_mat(name)
    tint = (haze[0] * rng.uniform(0.72, 0.95), haze[1] * rng.uniform(0.75, 0.98),
            haze[2] * rng.uniform(0.92, 1.05))
    set_principled(m, **{'Base Color': (tint[0], tint[1], tint[2], 1.0),
                         'Roughness': 0.25 if glassy else 0.6,
                         'Metallic': 0.15 if glassy else 0.0})
    nt = nt_of(m)
    tc = tex_coord(m)
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.location = (-1100, 100)
    ns.noise_dimensions = '4D'
    ns.inputs['W'].default_value = float(seedv)
    ns.inputs['Scale'].default_value = win_scale
    ns.inputs['Detail'].default_value = 8.0
    ns.inputs['Roughness'].default_value = 0.55
    link(m, tc.outputs['Object'], ns.inputs['Vector'])
    pr = nt.nodes['Principled BSDF']
    # window pattern: darker cells
    map1 = nt.nodes.new('ShaderNodeMapRange')
    map1.location = (-800, 250)
    map1.inputs['From Min'].default_value = 0.42
    map1.inputs['From Max'].default_value = 0.58
    map1.inputs['To Min'].default_value = 0.0
    map1.inputs['To Max'].default_value = 1.0
    link(m, ns.outputs['Fac'], map1.inputs['Value'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.location = (-400, 250)
    fa_in, a_in, b_in, res_out = mix_rgba_sockets(mix)
    a_in.default_value = (tint[0], tint[1], tint[2], 1.0)
    b_in.default_value = (tint[0] * 0.28, tint[1] * 0.32, tint[2] * 0.40, 1.0)
    link(m, map1.outputs['Result'], fa_in)
    link(m, res_out, pr.inputs['Base Color'])
    return m


def build_midground_towers():
    # continuous midrise blocks right behind the facade rows (fill gaps)
    hazes = [(0.52, 0.58, 0.64), (0.60, 0.66, 0.72), (0.68, 0.73, 0.78),
             (0.74, 0.78, 0.83)]
    for side in (-1, 1):
        y = Y_NEAR
        i = 0
        while y < Y_FAR + 6.0:
            w = rng.uniform(10.0, 18.0)
            h = rng.uniform(11.0, 26.0)
            d = rng.uniform(14.0, 22.0)
            xc = side * (WALK_X + 10.0 + rng.uniform(0.0, 6.0) + d / 2)
            tm = hazy_tower_mat(f'Mid_{side}_{i}', hazes[0], 200.0 + i * 3.1 + side,
                                glassy=False, win_scale=7.0)
            box(f'MidB_{side}_{i}', d, w, h, loc=(xc, y + w / 2, h / 2), mat=tm)
            box(f'MidB_{side}_{i}_roof', d + 0.4, w + 0.4, 0.3,
                loc=(xc, y + w / 2, h + 0.15), mat=M('RoofTar'))
            y += w + rng.uniform(0.1, 0.5)
            i += 1
    # distant downtown layers
    layers = [
        (155, 210, -100, 100, 30, 70, 26, 1),
        (215, 295, -180, 180, 50, 115, 34, 2),
        (310, 430, -280, 280, 75, 170, 44, 3),
    ]
    for li, (y0, y1, x0, x1, h0, h1, count, hz) in enumerate(layers):
        for i in range(count):
            w = rng.uniform(14, 30)
            d = rng.uniform(14, 30)
            h = rng.uniform(h0, h1)
            x = rng.uniform(x0, x1)
            y = rng.uniform(y0, y1)
            tm = hazy_tower_mat(f'TowL{li}_{i}', hazes[hz], 300.0 + i * 7.7 + li * 41.0,
                                glassy=(li < 2), win_scale=4.0 + li)
            box(f'TowerL{li}_{i}', w, d, h, loc=(x, y, h / 2), mat=tm)
            if rng.random() < 0.5:
                box(f'TowerL{li}_{i}_top', w * 0.62, d * 0.62, h * 0.16,
                    loc=(x, y, h + h * 0.08), mat=tm)
            if rng.random() < 0.3:
                box(f'TowerL{li}_{i}_spire', 1.2, 1.2, h * rng.uniform(0.08, 0.2),
                    loc=(x, y, h + h * 0.16 + h * 0.1), mat=tm)
    # skyline accents
    for i, (x, y, h) in enumerate([(-85, 340, 215), (60, 360, 195), (0, 380, 230),
                                   (-30, 400, 185), (95, 330, 165), (35, 315, 175),
                                   (150, 350, 185), (-160, 370, 205), (210, 380, 160),
                                   (-230, 340, 170), (120, 300, 150), (-110, 310, 155)]):
        tm = hazy_tower_mat(f'Sky_{i}', hazes[3], 400.0 + i * 13.0, glassy=False,
                            win_scale=5.0)
        box(f'Skyline_{i}', rng.uniform(15, 22), rng.uniform(15, 22), h,
            loc=(x, y, h / 2), mat=tm)
        if i % 2 == 0:
            box(f'Skyline_{i}_tip', 2.0, 2.0, h * 0.12, loc=(x, y, h + h * 0.06),
                mat=tm)
    # guaranteed flank skyline so no frame corner sees past the city
    for i, (x, y, h) in enumerate([(180, 300, 120), (215, 330, 140), (250, 290, 105),
                                   (160, 360, 150), (200, 395, 130), (270, 360, 115),
                                   (-180, 300, 125), (-215, 330, 145), (-250, 290, 110),
                                   (-160, 360, 150), (-200, 395, 135), (-270, 360, 120)]):
        tm = hazy_tower_mat(f'Flank_{i}', hazes[3], 480.0 + i * 9.0, glassy=False,
                            win_scale=5.0)
        box(f'FlankB_{i}', rng.uniform(16, 26), rng.uniform(16, 26), h,
            loc=(x, y, h / 2), mat=tm)


# ---------------------------------------------------------------------------
# TREES
# ---------------------------------------------------------------------------
def build_tree(name, base_xy, scale=1.0, seed=0):
    rt = random.Random(1000 + seed)
    x0, y0 = base_xy
    parts = bpy.data.collections.new(f'Tree_{name}')
    col().children.link(parts)

    def addp(ob):
        parts.objects.link(ob)
        return ob

    bark = M('TreeBark')
    trunk_h = rt.uniform(2.6, 4.0) * scale
    trunk_r = rt.uniform(0.14, 0.21) * scale
    lean = Vector((rt.uniform(-0.12, 0.12), rt.uniform(-0.08, 0.08), 1.0)).normalized()

    # trunk + branches merged into one mesh
    bm = bmesh.new()
    base_p = Vector((x0, y0, 0.0))
    top_p = base_p + lean * trunk_h
    seg_in_bm(bm, base_p, top_p, trunk_r * 1.25, trunk_r * 0.72, segs=8)
    # root flare
    for a in range(5):
        ang = a * 2 * pi / 5 + rt.uniform(-0.3, 0.3)
        fr = rt.uniform(0.35, 0.6) * scale
        seg_in_bm(bm, base_p + Vector((0, 0, 0.12)),
                  base_p + Vector((cos(ang) * fr, sin(ang) * fr, 0.0)),
                  trunk_r * 0.55, trunk_r * 0.28, segs=5)

    def branch(origin, direction, length, radius, depth, bname):
        if depth > 4 or radius < 0.02:
            return
        end = origin + direction * length
        seg_in_bm(bm, origin, end, radius, radius * 0.62, segs=6 if depth < 3 else 5)
        n_sub = 2 if depth < 2 else rt.choice([2, 3])
        for s in range(n_sub):
            nd = direction.copy()
            nd.rotate(Euler((radians(rt.uniform(-45, 45)), radians(rt.uniform(-45, 45)),
                             radians(rt.uniform(-60, 60))), 'XYZ'))
            if nd.z < 0.1 and depth < 3:
                nd.z = abs(nd.z) + 0.2
            nd.normalize()
            branch(end, nd, length * rt.uniform(0.58, 0.78),
                   radius * rt.uniform(0.52, 0.7), depth + 1, f'{bname}{s}')
        # small twigs tip markers for canopy anchors
        if depth >= 3:
            tips.append(end)

    tips = []
    n_main = rt.choice([3, 4, 5])
    for b in range(n_main):
        d = Vector((rt.uniform(-1, 1), rt.uniform(-1, 1), rt.uniform(0.6, 1.3))).normalized()
        branch(top_p, d, rt.uniform(1.3, 2.1) * scale, trunk_r * 0.55, 1, f'm{b}')
    me = mesh_from_bm(f'Tree_{name}_wood', bm)
    ob = addp(make_object(f'Tree_{name}_wood', me))
    ob.data.materials.append(bark)

    # leaf clusters: merged blobs, 3 leaf material slots
    leaf_mats = [M('LeafA'), M('LeafB'), M('LeafC')]
    bm = bmesh.new()
    canopy_c = top_p + Vector((lean.x * 0.8, lean.y * 0.8, 1.2 * scale))
    canopy_r = rt.uniform(1.8, 2.7) * scale
    anchors = tips + [canopy_c + Vector((rt.uniform(-1, 1), rt.uniform(-1, 1),
                                         rt.uniform(-0.6, 0.8))) * canopy_r * 0.8
                      for _ in range(6)]
    blob_faces = []   # (face_list, material_index)
    for c, anchor in enumerate(anchors):
        cr = rt.uniform(0.55, 1.0) * scale
        res = bmesh.ops.create_uvsphere(bm, u_segments=7, v_segments=5, radius=cr)
        vs = res['verts']
        sx = rt.uniform(0.9, 1.25)
        sy = rt.uniform(0.7, 1.1)
        sz = rt.uniform(0.5, 0.8)
        bmesh.ops.scale(bm, verts=vs, vec=Vector((sx, sy, sz)))
        off = anchor + Vector((rt.uniform(-0.2, 0.2) * scale, rt.uniform(-0.2, 0.2) * scale,
                               rt.uniform(-0.1, 0.3) * scale))
        bmesh.ops.translate(bm, verts=vs, vec=off)
        new_faces = [f for f in bm.faces if any(v in vs for v in f.verts)]
        blob_faces.append((new_faces, c % 3))
    me = mesh_from_bm(f'Tree_{name}_leaves', bm)
    for lm in leaf_mats:
        me.materials.append(lm)
    ob = addp(make_object(f'Tree_{name}_leaves', me))
    # assign per-blob material indices (mesh polygons follow face order)
    face_idx = 0
    for (flist, mslot) in blob_faces:
        for f in flist:
            if face_idx < len(me.polygons):
                me.polygons[face_idx].material_index = mslot
                face_idx += 1
    return parts


def build_trees():
    for side in (-1, 1):
        y = Y_NEAR + 7.0
        seed = 500
        while y < Y_FAR - 4.0:
            if abs(y - 46.0) < 4.5 or abs(y - 118.0) < 4.5:
                y += rng.uniform(3.0, 4.0)
                continue
            scale = rng.uniform(0.85, 1.4)
            tx = side * (WALK_X - 3.7 - rng.uniform(0, 0.7))
            build_tree(f'{side}_{y:.0f}', (tx, y), scale=scale, seed=seed)
            seed += 7
            y += rng.uniform(9.0, 15.0)
    for i in range(14):
        x = rng.choice([-1, 1]) * rng.uniform(16.5, 24.0)
        y = rng.uniform(20, 165)
        build_tree(f'bg{i}', (x, y), scale=rng.uniform(1.15, 1.7), seed=700 + i * 13)


# ---------------------------------------------------------------------------
# PARKED CARS
# ---------------------------------------------------------------------------
def build_car(name, loc, rot_z, seed):
    rc = random.Random(3000 + seed)
    parts = bpy.data.collections.new(f'Car_{name}')
    col().children.link(parts)

    root = bpy.data.objects.new(f'CarRoot_{name}', None)
    parts.objects.link(root)
    root.location = loc
    root.rotation_euler = (0, 0, rot_z)

    def addc(ob):
        parts.objects.link(ob)
        ob.parent = root
        return ob

    palette = [(0.55, 0.57, 0.60), (0.16, 0.17, 0.19), (0.75, 0.74, 0.72),
               (0.42, 0.07, 0.06), (0.10, 0.16, 0.30), (0.62, 0.58, 0.50),
               (0.28, 0.30, 0.28), (0.68, 0.70, 0.74), (0.55, 0.30, 0.10)]
    body_col = palette[rc.randrange(len(palette))]
    is_van = rc.random() < 0.16
    is_suv = (not is_van) and rc.random() < 0.25
    L = 4.6
    W = 1.86
    if is_van:
        L = 5.35
    if is_suv:
        L = 4.85
    bodyH = 0.68
    cabH = 0.62 if is_van else (0.58 if is_suv else 0.52)
    cabZ0 = 0.30 if is_van else 0.42

    paint = new_mat(f'CarPaint_{name}')
    set_principled(paint, **{'Base Color': (body_col[0], body_col[1], body_col[2], 1.0),
                             'Roughness': 0.22, 'Metallic': 0.35,
                             'Coat Weight': 0.6, 'Coat Roughness': 0.08,
                             'Specular IOR Level': 0.7})
    noise_bump_rough(paint, scale=40.0, detail=3.0, height=0.008, rough_lo=0.15,
                     rough_hi=0.4, color_a=(body_col[0], body_col[1], body_col[2], 1.0),
                     color_b=(body_col[0] * 0.55, body_col[1] * 0.55,
                              body_col[2] * 0.55, 1.0),
                     color_fac=0.25, seed=float(seed))
    glass = M('GlassWindow')
    tire = new_mat('Tire')
    set_principled(tire, **{'Base Color': (0.045, 0.045, 0.05, 1.0), 'Roughness': 0.95})
    noise_bump_rough(tire, scale=90.0, detail=6.0, height=0.05, rough_lo=0.9,
                     rough_hi=1.0, color_a=(0.045, 0.045, 0.05, 1.0),
                     color_b=(0.02, 0.02, 0.02, 1.0), color_fac=0.4, seed=9.0)
    hub = new_mat('Hubcap')
    set_principled(hub, **{'Base Color': (0.72, 0.73, 0.75, 1.0), 'Metallic': 1.0,
                           'Roughness': 0.15})
    trimd = M('IronDark')
    plate = new_mat('Plate')
    set_principled(plate, **{'Base Color': (0.85, 0.85, 0.86, 1.0), 'Roughness': 0.4})

    def superellipse_ring(bm, halfw, zc, hh, m_exp, n, y):
        pts = []
        for i in range(n):
            a = 2 * pi * i / n
            c, s = cos(a), sin(a)
            x = halfw * (abs(c) ** (2.0 / m_exp)) * (1 if c >= 0 else -1)
            z = hh * (abs(s) ** (2.0 / m_exp)) * (1 if s >= 0 else -1)
            pts.append(bm.verts.new((x, y, zc + z)))
        return pts

    def loft(name, sections, zc, hh, m_exp, mat):
        bm = bmesh.new()
        rings = [superellipse_ring(bm, hw, zc + dz, hh, m_exp, 22, y)
                 for (y, hw, dz) in sections]
        for ridx in (0, len(rings) - 1):
            cy = sections[ridx][0]
            centre = bm.verts.new((0.0, cy, zc))
            ring = rings[ridx]
            for i in range(len(ring)):
                bm.faces.new([centre, ring[i], ring[(i + 1) % len(ring)]])
        for ri in range(len(rings) - 1):
            r0, r1 = rings[ri], rings[ri + 1]
            for i in range(len(r0)):
                bm.faces.new([r0[i], r0[(i + 1) % len(r0)],
                              r1[(i + 1) % len(r1)], r1[i]])
        me = mesh_from_bm(name, bm)
        ob = addc(make_object(name, me))
        ob.data.materials.append(mat)
        tri_smooth(ob)
        return ob

    # body shell
    if is_van or is_suv:
        mid_hw = W * 0.5
    else:
        mid_hw = W * 0.47
    sections = [
        (-L / 2 + 0.10, 0.40, 0.02),
        (-L / 2 + 0.55, 0.52, 0.0),
        (-L * 0.30, mid_hw, 0.0),
        (-L * 0.05, mid_hw, 0.0),
        (L * 0.22, mid_hw * 0.99, 0.0),
        (L / 2 - 0.65, 0.46, -0.02),
        (L / 2 - 0.10, 0.31, -0.04),
    ]
    loft(f'{name}_shell', sections, bodyH * 0.62, bodyH * 0.62, 2.8, paint)

    # greenhouse / cabin
    cy0, cy1 = (-L * 0.34, L * 0.24) if not is_van else (-L * 0.42, L * 0.34)
    span = cy1 - cy0
    cabs = [
        (cy0, W * 0.40, 0.0),
        (cy0 + span * 0.3, W * 0.445, 0.05),
        (cy0 + span * 0.65, W * 0.45, 0.07),
        (cy1 - span * 0.18, W * 0.42, 0.0),
        (cy1, W * 0.33, -0.06),
    ]
    loft(f'{name}_cabin', cabs, cabZ0 + cabH * 0.5, cabH * 0.52, 2.4, glass)
    # cabin interior (dark, visible through glass)
    addc(box(f'{name}_cabdark', W * 0.62, span * 0.9, cabH * 0.8,
             loc=(0, (cy0 + cy1) / 2, cabZ0 + cabH * 0.42), mat=M('RoomDark')))
    # pillars (paint) around the greenhouse
    for px in (-1, 1):
        addc(box(f'{name}_pillarA_{px}', 0.09, 0.16, cabH * 1.05,
                 loc=(px * W * 0.44, cy0 + 0.05, cabZ0 + cabH * 0.52), mat=paint,
                 bevel=0.02))
        addc(box(f'{name}_pillarB_{px}', 0.09, 0.16, cabH * 1.05,
                 loc=(px * W * 0.445, cy1 - 0.08, cabZ0 + cabH * 0.48), mat=paint,
                 bevel=0.02))
    # roof panel (paint) above greenhouse
    addc(box(f'{name}_roofpanel', W * 0.66, span * 0.72, 0.05,
             loc=(0, (cy0 + cy1) / 2 + 0.1, cabZ0 + cabH * 1.02), mat=paint,
             bevel=0.02))

    # wheels
    wheelbase = L * 0.60
    for wx in (-1, 1):
        for wy in (-1, 1):
            wxp = (W / 2 - 0.13) * wx
            wyp = (wheelbase / 2) * wy
            tire_o = addc(cylinder(f'{name}_tire_{wx}_{wy}', 0.335, 0.335, 0.245,
                                   loc=(wxp, wyp, 0.335), rot=(radians(90), 0, 0),
                                   mat=tire, segs=20))
            tri_smooth(tire_o)
            hub_o = addc(cylinder(f'{name}_hub_{wx}_{wy}', 0.19, 0.19, 0.26,
                                  loc=(wxp, wyp, 0.335), rot=(radians(90), 0, 0),
                                  mat=hub, segs=14))
            tri_smooth(hub_o)
            # wheel arch trim
            addc(box(f'{name}_arch_{wx}_{wy}', 0.05, 0.80, 0.48,
                     loc=((W / 2 - 0.026) * wx, wyp, 0.47), mat=trimd, bevel=0.02))

    # bumpers, grill, lights, plates, mirrors
    for sgn in (-1, 1):
        ey = sgn * (L / 2 + 0.02)
        addc(box(f'{name}_bumper_{sgn}', W * 0.94, 0.15, 0.13, loc=(0, ey, 0.42),
                 mat=trimd, bevel=0.035))
        addc(box(f'{name}_plate_{sgn}', 0.37, 0.02, 0.14,
                 loc=(0, ey + sgn * 0.085, 0.60), mat=plate, bevel=0.01))
    addc(box(f'{name}_grill', W * 0.55, 0.08, 0.26, loc=(0, L / 2 - 0.02, 0.62),
             mat=trimd, bevel=0.02))
    for sx in (-1, 1):
        hl = addc(cylinder(f'{name}_head_{sx}', 0.085, 0.085, 0.07,
                           loc=(sx * 0.64, L / 2 - 0.02, 0.75), rot=(radians(90), 0, 0),
                           mat=hub, segs=12))
        tri_smooth(hl)
        tl = addc(cylinder(f'{name}_tail_{sx}', 0.055, 0.055, 0.06,
                           loc=(sx * 0.66, -L / 2 + 0.02, 0.78),
                           rot=(radians(90), 0, 0), mat=M('TramBurgundy'), segs=10))
        tri_smooth(tl)
        addc(box(f'{name}_mirror_{sx}', 0.06, 0.17, 0.10,
                 loc=(sx * (W / 2 + 0.08), L * 0.26, cabZ0 + cabH * 0.62), mat=trimd,
                 bevel=0.02))
        addc(box(f'{name}_mirrorstalk_{sx}', 0.10, 0.03, 0.03,
                 loc=(sx * (W / 2 + 0.01), L * 0.26, cabZ0 + cabH * 0.62), mat=trimd))
    if rc.random() < 0.3:
        addc(box(f'{name}_rack', W * 0.68, span * 0.55, 0.05,
                 loc=(0, (cy0 + cy1) / 2 + 0.1, cabZ0 + cabH * 1.12), mat=trimd))
    return root


def build_parked_cars():
    for side in (-1, 1):
        y = Y_NEAR + 5.0
        seed = 10
        while y < Y_FAR - 8.0:
            if abs(y - 46.0) < 6.0 or abs(y - 118.0) < 6.0:
                y += rng.uniform(2.0, 4.0)
                continue
            if rng.random() < 0.16:
                y += rng.uniform(2.5, 5.0)
                continue
            cx = side * (CURB_X - 1.08)
            rot = pi if side > 0 else 0.0   # right-hand traffic: east curb faces -Y
            rot += rng.uniform(-0.05, 0.05)
            build_car(f'{side}_{y:.0f}', (cx, y, 0.0), rot, seed + int(y) * 3)
            y += rng.uniform(6.6, 8.6)
            seed += 1


# ---------------------------------------------------------------------------
# OVERHEAD TROLLEY WIRES & POLES
# ---------------------------------------------------------------------------
def build_overhead():
    wire = new_mat('TrolleyWire')
    set_principled(wire, **{'Base Color': (0.20, 0.20, 0.21, 1.0), 'Metallic': 0.85,
                            'Roughness': 0.35})
    span_m = new_mat('SpanWire')
    set_principled(span_m, **{'Base Color': (0.13, 0.13, 0.13, 1.0), 'Metallic': 0.6,
                              'Roughness': 0.6})
    iron = M('IronDark')

    wire_z = 5.85
    feeder_z = 5.50
    span_z = 6.50
    pole_x = WALK_X - 1.4          # 11.6
    pole_step = 26.0
    ys = []
    y = Y_NEAR + 12.0
    while y < Y_FAR - 6.0:
        ys.append(y)
        y += pole_step

    # contact wires over each track lane (straight, full length)
    for tx in (TRAM_TRACK_X, SECOND_TRACK_X):
        extruded_polyline(f'ContactWire_{tx:.2f}',
                          [Vector((tx, Y_NEAR, wire_z)), Vector((tx, Y_FAR, wire_z))],
                          0.018, mat=wire)
    # trolleybus-style feeders nearer the curbs
    for fx in (-5.6, 5.6):
        extruded_polyline(f'FeederWire_{fx:.1f}',
                          [Vector((fx, Y_NEAR, feeder_z)), Vector((fx, Y_FAR, feeder_z))],
                          0.013, mat=span_m)

    for y in ys:
        for side in (-1, 1):
            px = side * pole_x
            cylinder(f'TrolleyPole_{side}_{y:.0f}', 0.09, 0.12, span_z + 0.35,
                     loc=(px, y, (span_z + 0.35) / 2.0), mat=iron, segs=10)
            # short bracket arm toward the street
            arm_end = side * 4.4
            box(f'TrolleyArm_{side}_{y:.0f}', abs(px - arm_end), 0.07, 0.07,
                loc=((px + arm_end) / 2.0, y, 6.30), mat=iron, bevel=0.02)
            ins = cylinder(f'TrolleyIns_{side}_{y:.0f}', 0.05, 0.05, 0.16,
                           loc=(arm_end, y, 6.16), mat=M('TrimWhite'), segs=8)
            # hangers: span wire down to contact wires and feeders
            for tx in (TRAM_TRACK_X, SECOND_TRACK_X):
                box(f'TrolleyHanger_{side}_{y:.0f}_{tx:.1f}', 0.03, 0.03,
                    span_z - wire_z, loc=(tx, y, (span_z + wire_z) / 2.0), mat=span_m)
            fx = side * 5.6
            box(f'FeederHanger_{side}_{y:.0f}', 0.03, 0.03, span_z - feeder_z,
                loc=(fx, y, (span_z + feeder_z) / 2.0), mat=span_m)
        # span wire across the street
        extruded_polyline(f'SpanWire_{y:.0f}',
                          [Vector((-pole_x, y, span_z)), Vector((pole_x, y, span_z))],
                          0.011, mat=span_m)

    # street lights on separate poles, staggered
    y = Y_NEAR + 20.0
    while y < Y_FAR - 8.0:
        for side in (-1, 1):
            if (int(y) // 20) % 2 == (1 if side > 0 else 0):
                continue
            px = side * (WALK_X - 2.8)
            cylinder(f'StLightPole_{side}_{y:.0f}', 0.055, 0.075, 5.2,
                     loc=(px, y, 2.6), mat=iron, segs=8)
            box(f'StLightArm_{side}_{y:.0f}', 1.3, 0.05, 0.05,
                loc=(px - side * 0.65, y, 5.15), mat=iron)
            box(f'StLightHead_{side}_{y:.0f}', 0.45, 0.20, 0.12,
                loc=(px - side * 1.25, y, 5.05), mat=M('IronDark'), bevel=0.03)
        y += 20.0


# ---------------------------------------------------------------------------
# END-OF-STREET BACKDROP + GROUND PLANE (no empty edges)
# ---------------------------------------------------------------------------
def build_backdrop():
    hazes = [(0.60, 0.66, 0.72), (0.70, 0.75, 0.80)]
    # hazy city ground beyond the modeled street
    ground = new_mat('HazyGround')
    set_principled(ground, **{'Base Color': (0.42, 0.46, 0.52, 1.0), 'Roughness': 0.9})
    noise_bump_rough(ground, scale=6.0, detail=4.0, height=0.05, rough_lo=0.85,
                     rough_hi=1.0, color_a=(0.42, 0.46, 0.52, 1.0),
                     color_b=(0.36, 0.39, 0.44, 1.0), color_fac=0.7, seed=501.0)
    box('CityGround', 560.0, 340.0, 0.3, loc=(0, 200.0 + 170.0, -0.15), mat=ground)
    box('CityGroundBack', 700.0, 60.0, 0.3, loc=(0, -60.0, -0.15), mat=ground)

    # transverse blocks across the far street end (masks the street ending)
    x = -84.0
    i = 0
    while x < 84.0:
        w = rng.uniform(12.0, 22.0)
        h = rng.uniform(14.0, 30.0)
        d = rng.uniform(12.0, 20.0)
        yb = rng.uniform(Y_FAR + 2.0, Y_FAR + 22.0)
        tm = hazy_tower_mat(f'Cross_{i}', hazes[0], 600.0 + i * 5.3, glassy=False,
                            win_scale=6.0)
        box(f'CrossB_{i}', w, d, h, loc=(x + w / 2, yb, h / 2), mat=tm)
        x += w + rng.uniform(0.2, 2.5)
        i += 1
    # a second, taller ring behind
    x = -260.0
    i = 0
    while x < 260.0:
        w = rng.uniform(16.0, 28.0)
        h = rng.uniform(25.0, 60.0)
        d = rng.uniform(14.0, 24.0)
        yb = rng.uniform(230.0, 280.0)
        tm = hazy_tower_mat(f'Cross2_{i}', hazes[1], 650.0 + i * 4.1, glassy=False,
                            win_scale=5.0)
        box(f'Cross2B_{i}', w, d, h, loc=(x + w / 2, yb, h / 2), mat=tm)
        x += w + rng.uniform(0.5, 4.0)
        i += 1
    # low filler blocks between midrise rows and cross blocks
    for i in range(16):
        w = rng.uniform(10.0, 20.0)
        h = rng.uniform(8.0, 16.0)
        x = rng.uniform(-80.0, 80.0)
        yb = rng.uniform(Y_FAR + 4.0, 235.0)
        tm = hazy_tower_mat(f'Fill_{i}', hazes[0], 700.0 + i * 3.7, glassy=False,
                            win_scale=7.0)
        box(f'FillB_{i}', w, w * 0.8, h, loc=(x, yb, h / 2), mat=tm)


# ---------------------------------------------------------------------------
# CAMERA + ANIMATION
# ---------------------------------------------------------------------------
def build_camera():
    cam_data = bpy.data.cameras.new('Camera')
    cam_data.type = 'PERSP'
    cam_data.sensor_fit = 'HORIZONTAL'
    cam_data.sensor_width = 36.0
    cam = make_object('Camera', cam_data)
    scene = bpy.context.scene
    scene.camera = cam

    for f in range(1, 308):
        t = (f - 1) / 306.0
        loc = Vector((0.2, -2.0 + 64.0 * t, 16.0 - 7.4 * t))
        target = Vector((1.0, 40.0 + 64.0 * t, 6.0 - 8.0 * t))
        d = target - loc
        q = d.to_track_quat('-Z', 'Y')
        cam.location = loc
        cam.rotation_euler = q.to_euler('XYZ')
        vfov = radians(52.0 - 8.0 * t)
        cam_data.lens = 10.125 / tan(vfov / 2.0)
        cam.keyframe_insert(data_path='location', frame=f)
        cam.keyframe_insert(data_path='rotation_euler', frame=f)
        cam_data.keyframe_insert(data_path='lens', frame=f)
    return cam


def animate_tram(root):
    for f in range(1, 308):
        t = (f - 1) / 306.0
        root.location = Vector((1.06, 35.0 + 43.0 * t, 0.0))
        root.keyframe_insert(data_path='location', frame=f)


# ---------------------------------------------------------------------------
# WORLD / SKY
# ---------------------------------------------------------------------------
def build_world():
    world = bpy.data.worlds.new('Sky')
    world.use_nodes = True
    nt = world.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING'
    # sun: elevation ~51 deg, from the -X/+Y quadrant (lights +X-facing facades)
    elev = radians(51.0)
    horiz = sin(elev)
    azim = radians(152.0)   # measured from +X toward +Y
    sky.sun_direction = (cos(azim) * horiz, sin(azim) * horiz, cos(elev))
    sky.sun_elevation = elev
    sky.sun_rotation = azim - pi / 2.0
    sky.altitude = 25.0
    sky.air_density = 1.0
    sky.aerosol_density = 0.72
    sky.ozone_density = 1.0
    sky.turbidity = 2.4
    sky.ground_albedo = 0.30
    sky.sun_disc = True
    sky.sun_size = 0.0095
    sky.sun_intensity = 2.2
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 0.07
    out = nt.nodes.new('ShaderNodeOutputWorld')
    sky.location = (-300, 100)
    bg.location = (0, 100)
    out.location = (300, 100)
    nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    bpy.context.scene.world = world
    return sky


# ---------------------------------------------------------------------------
# RENDER SETTINGS
# ---------------------------------------------------------------------------
def setup_render():
    scene = bpy.context.scene
    r = scene.render
    r.engine = 'CYCLES'
    r.resolution_x = 1280
    r.resolution_y = 720
    r.resolution_percentage = 100
    r.pixel_aspect_x = 1.0
    r.pixel_aspect_y = 1.0
    r.fps = 30
    r.fps_base = 1.0
    r.use_motion_blur = True
    r.motion_blur_shutter = 0.5
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.compression = 15
    r.filepath = '//frames/frame_####'
    r.use_persistent_data = True

    # color management
    vs = scene.view_settings
    vs.view_transform = 'AgX'
    vs.look = 'AgX - Medium High Contrast'
    vs.exposure = 0.0
    vs.gamma = 1.0

    # scene range
    scene.frame_start = 1
    scene.frame_end = 307
    scene.frame_step = 1
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0

    # cycles
    c = scene.cycles
    c.device = 'GPU'
    c.samples = 256
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.01
    c.adaptive_min_samples = 16
    c.max_bounces = 12
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.use_animated_seed = False

    # Metal GPU device
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'METAL'
    except Exception:
        pass
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == 'METAL')


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------
def main():
    scene = bpy.context.scene
    # linear keyframes for exact per-frame values
    try:
        bpy.context.preferences.edit.default_keyframe_interpolation = 'LINEAR'
    except Exception:
        pass
    # clean default scene
    for ob in list(bpy.data.objects):
        if ob.name in ('Cube', 'Light', 'Camera'):
            bpy.data.objects.remove(ob, do_unlink=True)
    for blk in list(bpy.data.meshes):
        if blk.users == 0:
            bpy.data.meshes.remove(blk)

    setup_render()
    sky = build_world()
    build_shared_materials()
    build_street()
    root = build_cable_car()
    animate_tram(root)
    build_facade_row()
    build_midground_towers()
    build_backdrop()
    build_trees()
    build_parked_cars()
    build_overhead()
    build_camera()

    print('Sun direction:', tuple(round(v, 3) for v in sky.sun_direction))
    print('Objects:', len(bpy.data.objects), ' Meshes:', len(bpy.data.meshes),
          ' Materials:', len(bpy.data.materials))

    # save blend next to this script
    import os
    blend_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scene.blend')
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print('Saved:', blend_path)


main()
