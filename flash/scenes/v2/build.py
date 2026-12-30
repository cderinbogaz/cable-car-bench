import bpy
import bmesh
import math
import os
import random
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

OUT = os.path.dirname(os.path.abspath(__file__))
SEED = 1129
rng = random.Random(SEED)

N_FRAMES = 307
FPS = 30
TRAM_X = 1.06
GAUGE_HALF = 0.762
RAIL_TOP = 0.03
WIRE_Z = 5.82
STREET_X = 10.45
SIDEWALK_IN = 6.9
PARK_X = 5.85
Y_MIN, Y_MAX = -150.0, 340.0
SUN_TO_SUN = Vector((-0.55, -0.28, 0.79)).normalized()
SUN_ENERGY = [15.0]
SKY_STRENGTH = [0.12]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

MATS = {}


def col_new(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


COLL = {
    'street': col_new('Street'),
    'buildings': col_new('Buildings'),
    'trees': col_new('Trees'),
    'vehicles': col_new('Vehicles'),
    'tram': col_new('Tram'),
    'overhead': col_new('Overhead'),
    'far': col_new('FarBackground'),
}


def link(ob, c):
    for coll in ob.users_collection:
        coll.objects.unlink(ob)
    c.objects.link(ob)


def set_in(node, key, value):
    if key in node.inputs:
        node.inputs[key].default_value = value
        return True
    return False


def pmat(name, col, rough=0.5, metal=0.0, spec=0.5, trans=0.0, ior=1.45,
         coat=0.0, sheen=0.0, emis=None, emis_s=0.0, alpha=1.0,
         bump=0.0, bump_scale=25.0, bump_detail=10.0,
         var_amt=0.0, var_col=None, var_scale=4.0,
         streak_amt=0.0, streak_scale=(1.2, 1.2, 0.12),
         translucency=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    n = nt.nodes['Principled BSDF']
    out = nt.nodes['Material Output']
    set_in(n, 'Base Color', (*col, 1.0))
    set_in(n, 'Roughness', rough)
    set_in(n, 'Metallic', metal)
    set_in(n, 'Specular IOR Level', spec)
    set_in(n, 'Transmission Weight', trans)
    set_in(n, 'IOR', ior)
    set_in(n, 'Coat Weight', coat)
    set_in(n, 'Sheen Weight', sheen)
    set_in(n, 'Alpha', alpha)
    set_in(n, 'Emission Color', (*(emis if emis else col), 1.0))
    set_in(n, 'Emission Strength', emis_s)
    if var_amt > 0 or bump > 0 or streak_amt > 0:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (var_scale, var_scale, var_scale)
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Detail'].default_value = 8.0
        nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    if var_amt > 0:
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.0
        mr.inputs['From Max'].default_value = 1.0
        mr.inputs['To Min'].default_value = max(rough - var_amt, 0.02)
        mr.inputs['To Max'].default_value = min(rough + var_amt, 1.0)
        mr.clamp = True
        nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
        nt.links.new(mr.outputs['Result'], n.inputs['Roughness'])
    base_src = ('PLAIN', col)
    if var_amt > 0 and var_col is not None:
        cr = nt.nodes.new('ShaderNodeValToRGB')
        cr.color_ramp.elements[0].position = 0.35
        cr.color_ramp.elements[0].color = (*col, 1.0)
        cr.color_ramp.elements[1].position = 0.65
        cr.color_ramp.elements[1].color = (*var_col, 1.0)
        nt.links.new(nz.outputs['Fac'], cr.inputs['Fac'])
        base_src = ('CR', cr.outputs['Color'])
    if streak_amt > 0:
        mp2 = nt.nodes.new('ShaderNodeMapping')
        mp2.inputs['Scale'].default_value = streak_scale
        nt.links.new(tc.outputs['Object'], mp2.inputs['Vector'])
        nz2 = nt.nodes.new('ShaderNodeTexNoise')
        nz2.inputs['Detail'].default_value = 6.0
        nt.links.new(mp2.outputs['Vector'], nz2.inputs['Vector'])
        cr2 = nt.nodes.new('ShaderNodeValToRGB')
        cr2.color_ramp.elements[0].position = 0.42
        cr2.color_ramp.elements[0].color = (1.0 - streak_amt,) * 3 + (1.0,)
        cr2.color_ramp.elements[1].position = 0.78
        cr2.color_ramp.elements[1].color = (1.0,) * 3 + (1.0,)
        nt.links.new(nz2.outputs['Fac'], cr2.inputs['Fac'])
        vm = nt.nodes.new('ShaderNodeVectorMath')
        vm.operation = 'MULTIPLY'
        if base_src[0] == 'CR':
            nt.links.new(base_src[1], vm.inputs[0])
        else:
            vm.inputs[0].default_value = (*col, 1.0)
        nt.links.new(cr2.outputs['Color'], vm.inputs[1])
        nt.links.new(vm.outputs['Vector'], n.inputs['Base Color'])
    elif base_src[0] == 'CR':
        nt.links.new(base_src[1], n.inputs['Base Color'])
    if bump > 0:
        mp3 = nt.nodes.new('ShaderNodeMapping')
        mp3.inputs['Scale'].default_value = (bump_scale,) * 3
        nt.links.new(tc.outputs['Object'], mp3.inputs['Vector'])
        nz3 = nt.nodes.new('ShaderNodeTexNoise')
        nz3.inputs['Detail'].default_value = bump_detail
        nt.links.new(mp3.outputs['Vector'], nz3.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.02
        nt.links.new(nz3.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], n.inputs['Normal'])
    if translucency > 0:
        mixs = nt.nodes.new('ShaderNodeMixShader')
        tl = nt.nodes.new('ShaderNodeBsdfTranslucent')
        tl.inputs['Color'].default_value = (*col, 1.0)
        mixs.inputs['Fac'].default_value = translucency
        nt.links.new(n.outputs['BSDF'], mixs.inputs[1])
        nt.links.new(tl.outputs['BSDF'], mixs.inputs[2])
        nt.links.new(mixs.outputs['Shader'], out.inputs['Surface'])
    MATS[name] = m
    return m


class MB:
    def __init__(self):
        self.v = []
        self.f = []
        self.fm = []
        self.matnames = []

    def mi(self, name):
        if name not in self.matnames:
            self.matnames.append(name)
        return self.matnames.index(name)

    def add(self, verts, faces, mi):
        if isinstance(mi, str):
            mi = self.mi(mi)
        b = len(self.v)
        self.v.extend([tuple(p) for p in verts])
        for fc in faces:
            self.f.append(tuple(b + i for i in fc))
            self.fm.append(mi)

    def box(self, c, s, mi):
        hx, hy, hz = s[0] / 2.0, s[1] / 2.0, s[2] / 2.0
        vs = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
              (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
        self.add([Vector((vv[0], vv[1], vv[2])) + Vector(c) for vv in vs],
                 [(0, 1, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0), (6, 7, 3, 2),
                  (0, 3, 7, 4), (5, 6, 2, 1)], mi)

    def fbox(self, side, b0, b1, u0, u1, z0, z1, mi, xoff=STREET_X):
        c = (side * (xoff + (b0 + b1) / 2.0), (u0 + u1) / 2.0, (z0 + z1) / 2.0)
        s = (abs(b1 - b0), abs(u1 - u0), abs(z1 - z0))
        self.box(c, s, mi)

    def cyl(self, c, r, h, seg=12, mi=0, axis='Z', r2=None):
        r2 = r if r2 is None else r2
        vs = []
        for zi in (-h / 2.0, h / 2.0):
            rr = r if zi < 0 else r2
            for a in range(seg):
                t = 2.0 * math.pi * a / seg
                p = Vector((math.cos(t) * rr, math.sin(t) * rr, zi))
                if axis == 'X':
                    p = Vector((p.z, p.x, p.y))
                elif axis == 'Y':
                    p = Vector((p.y, p.z, p.x))
                vs.append(Vector(c) + p)
        faces = []
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((i, j, seg + j, seg + i))
        faces.append(tuple(range(seg - 1, -1, -1)))
        faces.append(tuple(range(seg, seg + seg)))
        self.add(vs, faces, mi)

    def uv_sphere(self, c, r, seg=10, rings=6, mi=0):
        vs = [Vector(c) + Vector((0, 0, r))]
        for ri in range(1, rings):
            th = math.pi * ri / rings
            for a in range(seg):
                ph = 2.0 * math.pi * a / seg
                vs.append(Vector(c) + Vector((r * math.sin(th) * math.cos(ph),
                                              r * math.sin(th) * math.sin(ph),
                                              r * math.cos(th))))
        vs.append(Vector(c) + Vector((0, 0, -r)))
        faces = []
        for a in range(seg):
            faces.append((0, 1 + a, 1 + (a + 1) % seg))
        for ri in range(rings - 2):
            b0 = 1 + ri * seg
            b1 = b0 + seg
            for a in range(seg):
                an = (a + 1) % seg
                faces.append((b0 + a, b0 + an, b1 + an, b1 + a))
        last = len(vs) - 1
        b0 = 1 + (rings - 2) * seg
        for a in range(seg):
            faces.append((last, b0 + (a + 1) % seg, b0 + a))
        self.add(vs, faces, mi)

    def prism_y(self, prof, y0, y1, mi, xoff=0.0, zoff=0.0):
        n = len(prof)
        vs = []
        for y in (y0, y1):
            for (x, z) in prof:
                vs.append(Vector((x + xoff, y, z + zoff)))
        faces = []
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
        faces.append(tuple(range(n - 1, -1, -1)))
        faces.append(tuple(range(n, n + n)))
        self.add(vs, faces, mi)

    def quad(self, pts, mi):
        self.add(pts, [tuple(range(len(pts)))], mi)

    def tube(self, pts, r, mi, seg=5):
        up = Vector((0, 0, 1))
        P = [Vector(p) for p in pts]
        off = len(self.v)
        for i, p in enumerate(P):
            if i == 0:
                d = P[1] - P[0]
            elif i == len(P) - 1:
                d = P[-1] - P[-2]
            else:
                d = P[i + 1] - P[i - 1]
            d.normalize()
            side = d.cross(up)
            if side.length < 1e-4:
                side = Vector((1, 0, 0))
            side.normalize()
            up2 = side.cross(d).normalized()
            for k in range(seg):
                ang = 2 * math.pi * k / seg
                self.v.append(tuple(p + side * r * math.cos(ang) + up2 * r * math.sin(ang)))
        faces = []
        for i in range(len(P) - 1):
            for k in range(seg):
                k2 = (k + 1) % seg
                faces.append((off + i * seg + k, off + i * seg + k2,
                              off + (i + 1) * seg + k2, off + (i + 1) * seg + k))
        self.f.extend(faces)
        self.fm.extend([mi] * len(faces))

    def blob(self, c, r, mi, n=12, irregular=0.35):
        pts = []
        for i in range(n):
            t = 2.0 * math.pi * i / n
            rr = r * (1.0 + rng.uniform(-irregular, irregular))
            pts.append(Vector(c) + Vector((math.cos(t) * rr, math.sin(t) * rr, 0)))
        self.add(pts, [tuple(range(n))], mi)

    def to_object(self, name, c, smooth=False, bevel=None, subsurf=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for mn in self.matnames:
            me.materials.append(MATS[mn])
        me.polygons.foreach_set('material_index', self.fm)
        me.validate()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        if bevel:
            mod = ob.modifiers.new('Bevel', 'BEVEL')
            mod.width = bevel
            mod.segments = 2
            mod.limit_method = 'ANGLE'
            mod.angle_limit = math.radians(50)
        if subsurf:
            mod = ob.modifiers.new('Subdivision', 'SUBSURF')
            mod.levels = subsurf[0]
            mod.render_levels = subsurf[1]
        link(ob, c)
        return ob


def setup_render():
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'GPU'
    scene.cycles.samples = 256
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.01
    scene.cycles.adaptive_min_samples = 16
    scene.cycles.max_bounces = 12
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
        scene.cycles.denoising_use_gpu = True
    except Exception:
        pass
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.5
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = 1.0
    scene.render.pixel_aspect_y = 1.0
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = N_FRAMES
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    scene.view_settings.use_curve_mapping = False
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.use_persistent_data = True
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'METAL'
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use = (d.type == 'METAL')
    except Exception as e:
        print('GPU setup fallback:', e)


sunlamp = None
world_bg = None


def setup_world_sun():
    global sunlamp, world_bg
    w = bpy.data.worlds.new('World')
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_disc = False
    sky.sun_elevation = math.asin(max(-1.0, min(1.0, SUN_TO_SUN.z)))
    sky.sun_rotation = math.atan2(SUN_TO_SUN.y, SUN_TO_SUN.x) % (2 * math.pi)
    sky.altitude = 30.0
    sky.air_density = 1.0
    sky.aerosol_density = 1.4
    sky.ozone_density = 1.0
    sky.ground_albedo = 0.25
    nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    world_bg = bg
    sd = bpy.data.lights.new('Sun', 'SUN')
    sd.energy = SUN_ENERGY[0]
    sd.angle = math.radians(0.55)
    so = bpy.data.objects.new('Sun', sd)
    so.rotation_euler = (-SUN_TO_SUN).to_track_quat('-Z', 'Y').to_euler()
    link(so, scene.collection)
    sunlamp = sd


def action_fcurves(act):
    if act is None:
        return []
    try:
        return list(act.fcurves)
    except AttributeError:
        pass
    fcs = []
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                fcs.extend(cb.fcurves)
    return fcs


def setup_camera():
    cd = bpy.data.cameras.new('Camera')
    cd.sensor_fit = 'HORIZONTAL'
    cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = 3000.0
    cam = bpy.data.objects.new('Camera', cd)
    cam.rotation_mode = 'QUATERNION'
    link(cam, scene.collection)
    scene.camera = cam
    for f in range(1, N_FRAMES + 1):
        t = (f - 1) / (N_FRAMES - 1)
        loc = Vector((0.2, -2 + 64 * t, 16 - 7.4 * t))
        tgt = Vector((1, 40 + 64 * t, 6 - 8 * t))
        d = tgt - loc
        cd.lens = 10.125 / math.tan(math.radians(52 - 8 * t) / 2)
        cd.keyframe_insert('lens', frame=f)
        cam.location = loc
        cam.keyframe_insert('location', frame=f)
        cam.rotation_quaternion = d.to_track_quat('-Z', 'Y')
        cam.keyframe_insert('rotation_quaternion', frame=f)
    for act in (cam.animation_data.action, cd.animation_data.action):
        for fc in action_fcurves(act):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
    return cam


def setup_tramroot():
    root = bpy.data.objects.new('TramRoot', None)
    root.empty_display_size = 0.4
    link(root, COLL['tram'])
    for f in range(1, N_FRAMES + 1):
        t = (f - 1) / (N_FRAMES - 1)
        root.location = (TRAM_X, 35 + 43 * t, 0)
        root.keyframe_insert('location', frame=f)
    for fc in action_fcurves(root.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    return root


def build_street():
    mb = MB()
    a = mb.mi('M_asphalt')
    red = mb.mi('M_red_lane')
    patch = mb.mi('M_patch')
    white = mb.mi('M_paint_worn')
    man = mb.mi('M_manhole')
    mb.box((0, (Y_MIN + Y_MAX) / 2, -0.25), (2 * STREET_X, Y_MAX - Y_MIN, 0.5), a)
    mb.box((0, (Y_MIN + Y_MAX) / 2, 0.002), (6.8, Y_MAX - Y_MIN, 0.004), red)
    for i in range(26):
        y = Y_MIN + 6 + (Y_MAX - Y_MIN - 12) * rng.random()
        x = -3.0 + 6.0 * rng.random()
        mb.blob((x, y, 0.006), rng.uniform(0.7, 2.6), patch, n=13, irregular=0.4)
    for i in range(14):
        y = Y_MIN + 10 + (Y_MAX - Y_MIN - 20) * rng.random()
        x = rng.choice([-5.2, -4.5, 4.6, 5.4])
        mb.blob((x, y, 0.006), rng.uniform(0.5, 1.7), patch, n=12, irregular=0.4)
    for xs in (-2.78, 2.78):
        y = Y_MIN + 1
        while y < Y_MAX - 5:
            mb.box((xs, y + 1.3, 0.004), (0.12, 2.6, 0.003), white)
            y += 8.6
    for cy in (124.0, -38.0):
        x = -6.0
        while x < 6.0:
            mb.box((x + 0.26, cy, 0.004), (0.52, 2.5, 0.003), white)
            x += 0.92
        mb.box((-6.15, cy, 0.004), (0.5, 2.5, 0.003), white)
    for i in range(16):
        y = Y_MIN + 15 + (Y_MAX - Y_MIN - 30) * rng.random()
        x = rng.choice([-2.3, -1.06, 0.4, 2.2, 4.9, -4.9])
        mb.cyl((x, y, 0.011), rng.choice([0.33, 0.22]), 0.02, seg=18, mi=man)
    mb.to_object('Street_Base', COLL['street'])

    sb = MB()
    con = sb.mi('M_concrete')
    curb = sb.mi('M_curb')
    for side in (-1, 1):
        xin = side * SIDEWALK_IN
        xout = side * STREET_X
        cx = (xin + xout) / 2
        w = abs(xout - xin)
        sb.box((cx, (Y_MIN + Y_MAX) / 2, 0.075), (w, Y_MAX - Y_MIN, 0.35), con)
        sb.box((side * (SIDEWALK_IN - 0.06), (Y_MIN + Y_MAX) / 2, 0.075),
               (0.12, Y_MAX - Y_MIN, 0.32), curb)
        for i in range(46):
            y = Y_MIN + 8 + (Y_MAX - Y_MIN - 16) * rng.random()
            sb.blob((cx + rng.uniform(-w / 3, w / 3), y, 0.153),
                    rng.uniform(0.12, 0.3), curb, n=10, irregular=0.3)
    sb.to_object('Street_Sidewalks', COLL['street'])

    rb = MB()
    steel = rb.mi('M_rail_steel')
    sdark = rb.mi('M_rail_dark')
    slot = rb.mi('M_slot')
    for cx in (-TRAM_X, TRAM_X):
        for s in (-1, 1):
            xr = cx + s * GAUGE_HALF
            rb.prism_y([(-0.09, -0.08), (0.09, -0.08), (0.09, 0.0), (-0.09, 0.0)],
                       Y_MIN, Y_MAX, sdark, xoff=xr)
            rb.prism_y([(-0.05, -0.02), (0.05, -0.02), (0.05, RAIL_TOP), (-0.05, RAIL_TOP)],
                       Y_MIN, Y_MAX, steel, xoff=xr)
            rb.prism_y([(-0.093, -0.015), (-0.05, -0.015), (-0.05, 0.02), (-0.093, 0.02)],
                       Y_MIN, Y_MAX, sdark, xoff=xr)
            rb.prism_y([(0.05, -0.015), (0.093, -0.015), (0.093, 0.02), (0.05, 0.02)],
                       Y_MIN, Y_MAX, sdark, xoff=xr)
        rb.prism_y([(-0.028, -0.03), (0.028, -0.03), (0.028, 0.026), (-0.028, 0.026)],
                   Y_MIN, Y_MAX, slot, xoff=cx)
    rb.to_object('Street_Rails', COLL['street'])


PALETTE = [
    ('M_wall_0', (0.402, 0.475, 0.441)),
    ('M_wall_1', (0.541, 0.435, 0.402)),
    ('M_wall_2', (0.663, 0.620, 0.529)),
    ('M_wall_3', (0.439, 0.475, 0.353)),
    ('M_wall_4', (0.402, 0.459, 0.545)),
    ('M_wall_5', (0.490, 0.463, 0.420)),
    ('M_wall_6', (0.494, 0.310, 0.259)),
    ('M_wall_7', (0.596, 0.502, 0.263)),
    ('M_wall_8', (0.639, 0.631, 0.600)),
    ('M_wall_9', (0.353, 0.361, 0.325)),
    ('M_wall_10', (0.749, 0.667, 0.502)),
    ('M_wall_11', (0.302, 0.337, 0.325)),
]


def build_materials():
    pmat('M_asphalt', (0.034, 0.033, 0.033), rough=0.72, var_amt=0.08,
         var_col=(0.020, 0.020, 0.021), var_scale=0.35, bump=0.28, bump_scale=90)
    pmat('M_red_lane', (0.095, 0.020, 0.017), rough=0.66, var_amt=0.10,
         var_col=(0.036, 0.036, 0.035), var_scale=0.8, bump=0.32, bump_scale=45)
    pmat('M_patch', (0.038, 0.037, 0.037), rough=0.80, bump=0.45, bump_scale=55)
    pmat('M_paint_worn', (0.75, 0.74, 0.70), rough=0.60, var_amt=0.2,
         var_col=(0.052, 0.051, 0.050), var_scale=0.5)
    pmat('M_manhole', (0.100, 0.100, 0.100), rough=0.55, metal=0.7, bump=0.5, bump_scale=30)
    pmat('M_concrete', (0.300, 0.295, 0.282), rough=0.62, var_amt=0.06,
         var_col=(0.240, 0.235, 0.228), var_scale=1.1, bump=0.38, bump_scale=55)
    pmat('M_curb', (0.270, 0.266, 0.255), rough=0.68, bump=0.5, bump_scale=45)
    pmat('M_rail_steel', (0.560, 0.560, 0.570), rough=0.22, metal=1.0,
         var_amt=0.1, var_col=(0.450, 0.320, 0.250), var_scale=3.0, bump=0.15, bump_scale=30)
    pmat('M_rail_dark', (0.230, 0.230, 0.235), rough=0.50, metal=0.8,
         var_amt=0.1, var_col=(0.300, 0.180, 0.120), var_scale=2.5, bump=0.3, bump_scale=35)
    pmat('M_slot', (0.014, 0.014, 0.014), rough=0.75)
    for i, (nm, c) in enumerate(PALETTE):
        cc = tuple(x * 0.82 for x in c)
        pmat(nm, cc, rough=0.55, var_amt=0.08, var_col=tuple(x * 0.72 for x in cc),
             var_scale=1.5, bump=0.25, bump_scale=8.0, streak_amt=0.22)
    pmat('M_trim_cream', (0.620, 0.600, 0.545), rough=0.50, var_amt=0.08,
         var_col=(0.500, 0.478, 0.430), var_scale=2.0, bump=0.15, bump_scale=18)
    pmat('M_trim_dark', (0.088, 0.106, 0.084), rough=0.50, bump=0.15, bump_scale=18)
    pmat('M_glass_window', (0.520, 0.580, 0.620), rough=0.03, trans=1.0, ior=1.45)
    pmat('M_interior', (0.420, 0.380, 0.330), rough=0.72, emis=(1.0, 0.82, 0.55),
         emis_s=0.055, var_amt=0.1, var_col=(0.300, 0.280, 0.260), var_scale=2.5)
    pmat('M_interior_warm', (0.520, 0.420, 0.310), rough=0.70, emis=(1.0, 0.72, 0.42),
         emis_s=0.28, var_amt=0.12, var_col=(0.380, 0.300, 0.220), var_scale=2.0)
    pmat('M_blind', (0.780, 0.760, 0.720), rough=0.80, bump=0.2, bump_scale=40)
    pmat('M_lamp_glow', (1.0, 1.0, 1.0), rough=0.4, emis=(1.0, 0.75, 0.45), emis_s=6.0)
    pmat('M_wood_bench', (0.360, 0.220, 0.110), rough=0.40, var_amt=0.06,
         var_col=(0.280, 0.170, 0.090), var_scale=8.0, bump=0.22, bump_scale=40)
    pmat('M_wood_dark', (0.160, 0.100, 0.055), rough=0.45, bump=0.22, bump_scale=40)
    pmat('M_tram_burgundy', (0.033, 0.004, 0.006), rough=0.28, coat=0.5,
         var_amt=0.03, var_col=(0.020, 0.002, 0.004), var_scale=3.0, bump=0.07, bump_scale=25)
    pmat('M_tram_cream', (0.780, 0.700, 0.520), rough=0.30, coat=0.35,
         var_amt=0.04, var_col=(0.620, 0.550, 0.400), var_scale=3.0, bump=0.06, bump_scale=25)
    pmat('M_letter_gold', (0.780, 0.630, 0.300), rough=0.35, metal=0.2)
    pmat('M_brass', (0.780, 0.580, 0.240), rough=0.22, metal=1.0, var_amt=0.08,
         var_col=(0.650, 0.470, 0.180), var_scale=9.0)
    pmat('M_steel_dark', (0.060, 0.060, 0.065), rough=0.45, metal=0.85, bump=0.2, bump_scale=30)
    pmat('M_roof_canvas', (0.230, 0.220, 0.200), rough=0.75, var_amt=0.1,
         var_col=(0.180, 0.175, 0.160), var_scale=6.0, bump=0.32, bump_scale=18)
    pmat('M_leaf_a', (0.045, 0.105, 0.024), rough=0.45, var_amt=0.1,
         var_col=(0.070, 0.150, 0.032), var_scale=6.0, translucency=0.15,
         bump=0.35, bump_scale=60)
    pmat('M_leaf_b', (0.058, 0.090, 0.020), rough=0.48, var_amt=0.1,
         var_col=(0.042, 0.125, 0.028), var_scale=6.0, translucency=0.14,
         bump=0.35, bump_scale=60)
    pmat('M_trunk', (0.115, 0.082, 0.055), rough=0.80, var_amt=0.12,
         var_col=(0.070, 0.050, 0.035), var_scale=2.0, bump=0.85, bump_scale=22)
    for i, c in enumerate([(0.680, 0.660, 0.620), (0.400, 0.410, 0.430),
                           (0.055, 0.055, 0.060), (0.230, 0.052, 0.045),
                           (0.095, 0.140, 0.260), (0.300, 0.305, 0.320),
                           (0.400, 0.360, 0.290), (0.115, 0.205, 0.125)]):
        pmat('M_car_%d' % i, c, rough=0.22, metal=0.35, coat=0.55, var_amt=0.04,
             var_col=tuple(x * 0.85 for x in c), var_scale=3.0, bump=0.08, bump_scale=14)
    pmat('M_car_glass', (0.060, 0.070, 0.075), rough=0.05, trans=1.0, ior=1.45)
    pmat('M_tire', (0.013, 0.013, 0.013), rough=0.72, bump=0.9, bump_scale=60)
    pmat('M_rim', (0.620, 0.620, 0.650), rough=0.28, metal=1.0)
    pmat('M_chrome', (0.750, 0.760, 0.780), rough=0.08, metal=1.0)
    pmat('M_headlight', (0.850, 0.850, 0.900), rough=0.05, trans=0.6, ior=1.45)
    pmat('M_taillight', (0.350, 0.020, 0.020), rough=0.10)
    pmat('M_sign_0', (0.140, 0.250, 0.230), rough=0.45)
    pmat('M_sign_1', (0.400, 0.120, 0.100), rough=0.45)
    pmat('M_sign_2', (0.100, 0.140, 0.280), rough=0.45)
    pmat('M_sign_3', (0.450, 0.400, 0.220), rough=0.45)
    pmat('M_awning_0', (0.160, 0.300, 0.140), rough=0.65, var_amt=0.06,
         var_col=(0.110, 0.220, 0.100), var_scale=5.0)
    pmat('M_awning_1', (0.550, 0.160, 0.120), rough=0.65)
    pmat('M_hydrant', (0.280, 0.030, 0.020), rough=0.40, coat=0.3)
    pmat('M_pole_green', (0.050, 0.080, 0.055), rough=0.55, bump=0.3, bump_scale=25)
    pmat('M_wire', (0.030, 0.030, 0.032), rough=0.40, metal=0.8)
    pmat('M_ground_far', (0.085, 0.085, 0.080), rough=0.82, bump=0.2, bump_scale=12)
    haze = (0.700, 0.780, 0.860)
    for i, (base, fade, rr) in enumerate([
            ((0.350, 0.420, 0.500), 0.35, 0.12),
            ((0.420, 0.470, 0.520), 0.55, 0.18),
            ((0.480, 0.510, 0.540), 0.72, 0.25)]):
        fcol = tuple(b * (1 - fade) + h * fade for b, h in zip(base, haze))
        pmat('M_tower_%d' % i, fcol, rough=rr, metal=0.6, bump=0.2, bump_scale=4.5)
    pmat('M_tower_crete', (0.600, 0.600, 0.590), rough=0.4, metal=0.2, bump=0.2, bump_scale=9)


def add_text(name, body, size, col, matname, loc, normal, hint, extrude=0.003):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    ob = bpy.data.objects.new(name, cu)
    n = Vector(normal).normalized()
    h = Vector(hint).normalized()
    z = n
    x = h - z * h.dot(z)
    if x.length < 1e-4:
        x = Vector((0, 1, 0)) - z * z.y
    x.normalize()
    y = z.cross(x)
    rot = Matrix(((x.x, y.x, z.x, 0), (x.y, y.y, z.y, 0), (x.z, y.z, z.z, 0), (0, 0, 0, 1)))
    ob.matrix_world = Matrix.Translation(Vector(loc)) @ rot
    cu.materials.append(MATS[matname])
    link(ob, col)
    return ob


def window_unit(mb, side, uc, w, zs, zh, bsh=0.0, trim='M_trim_cream', sill=True,
                blind_chance=0.35, lamp_chance=0.12):
    frame = mb.mi(trim)
    glass = mb.mi('M_glass_window')
    inte = mb.mi('M_interior')
    bl = mb.mi('M_blind')
    lp = mb.mi('M_lamp_glow')
    jt = 0.045
    mb.fbox(side, bsh - 0.018, bsh + 0.09, uc - w / 2 - jt, uc - w / 2, zs, zs + zh, frame)
    mb.fbox(side, bsh - 0.018, bsh + 0.09, uc + w / 2, uc + w / 2 + jt, zs, zs + zh, frame)
    mb.fbox(side, bsh - 0.030, bsh + 0.09, uc - w / 2 - jt, uc + w / 2 + jt, zs + zh, zs + zh + 0.07, frame)
    if sill:
        mb.fbox(side, bsh - 0.055, bsh + 0.03, uc - w / 2 - 0.09, uc + w / 2 + 0.09, zs - 0.06, zs, frame)
    mb.fbox(side, bsh + 0.085, bsh + 0.11, uc - w / 2 + 0.02, uc + w / 2 - 0.02, zs + 0.02, zs + zh - 0.02, glass)
    mb.fbox(side, bsh + 3.0, bsh + 3.04, uc - w / 2, uc + w / 2, zs, zs + zh, inte)
    mb.fbox(side, bsh + 0.18, bsh + 3.0, uc - w / 2 - 0.04, uc - w / 2, zs, zs + zh, inte)
    mb.fbox(side, bsh + 0.18, bsh + 3.0, uc + w / 2, uc + w / 2 + 0.04, zs, zs + zh, inte)
    mb.fbox(side, bsh + 0.18, bsh + 3.0, uc - w / 2, uc + w / 2, zs + zh - 0.04, zs + zh, inte)
    mb.fbox(side, bsh + 0.18, bsh + 3.0, uc - w / 2, uc + w / 2, zs, zs + 0.04, inte)
    if rng.random() < blind_chance:
        mb.fbox(side, bsh + 0.4, bsh + 0.42, uc - w / 2, uc + w / 2, zs + zh * 0.45, zs + zh - 0.02, bl)
    if rng.random() < lamp_chance:
        mb.fbox(side, bsh + 2.4, bsh + 2.44, uc - w * 0.18, uc + w * 0.18, zs + zh * 0.6, zs + zh * 0.75, lp)


def wall_run(mb, side, b0, b1, u0, u1, z0, z1, holes, mat, xoff=STREET_X):
    mi = mb.mi(mat)
    holes = sorted(holes)
    cur = u0
    solid = []
    for (uc, w, zs, zh) in holes:
        a = uc - w / 2
        b = uc + w / 2
        if a > cur:
            solid.append((cur, a, z0, z1))
        if zs > z0:
            mb.fbox(side, b0, b1, cur, a, z0, zs, mat, xoff=xoff)
        if zs + zh < z1:
            mb.fbox(side, b0, b1, cur, a, zs + zh, z1, mat, xoff=xoff)
        cur = b
    if cur < u1:
        solid.append((cur, u1, z0, z1))
    for (a, bb, za, zb) in solid:
        mb.fbox(side, b0, b1, a, bb, za, zb, mat, xoff=xoff)


def fire_escape(mb, side, uc, floors, fh, zbase):
    met = mb.mi('M_steel_dark')
    for k in range(1, floors):
        zp = zbase + fh * k + 0.25
        mb.fbox(side, -0.75, -0.68, uc - 0.8, uc + 0.8, zp, zp + 0.05, met)
        for uu in (uc - 0.8, uc + 0.8):
            mb.fbox(side, -0.75, -0.60, uu - 0.02, uu + 0.02, zp, zp + 0.9, met)
        mb.fbox(side, -0.75, -0.60, uc - 0.8, uc + 0.8, zp + 0.88, zp + 0.92, met)
        for uu in (uc - 0.55, uc, uc + 0.55):
            mb.fbox(side, -0.75, -0.60, uu - 0.02, uu + 0.02, zp + 0.35, zp + 0.9, met)
        z2 = zp + fh
        mb.fbox(side, -0.75, 0.05, uc - 0.75, uc - 0.65, zp + 0.05, z2 - 0.05, met)
        mb.fbox(side, -0.68, -0.62, uc - 0.72, uc + 0.72, zp + 0.02, zp + 0.06, met)
    mb.fbox(side, -0.72, -0.70, uc - 0.4, uc - 0.38, 0.3, zbase + fh + 0.2, met)
    mb.fbox(side, -0.72, -0.70, uc + 0.38, uc + 0.4, 0.3, zbase + fh + 0.2, met)
    mb.fbox(side, -0.72, -0.70, uc - 0.42, uc + 0.42, 0.3, 0.34, met)


def awning(mb, side, u0, u1, ztop, mat, depth=1.15):
    mi = mb.mi(mat)
    steps = 7
    prev = None
    for i in range(steps + 1):
        f = i / steps
        b = 0.06 + depth * f
        z = ztop - 0.38 * f * f
        pts = [(side * (STREET_X - b), u0, z), (side * (STREET_X - b), u1, z)]
        if prev is not None:
            mb.quad([prev[0], prev[1], pts[1], pts[0]], mi)
            mb.quad([prev[0], pts[0], pts[1], prev[1]], mi)
        prev = pts
    mb.fbox(side, -0.05, 0.05, u0, u1, ztop - 0.42, ztop + 0.06, mi)


def water_tank(mb, side, u, H):
    st = mb.mi('M_steel_dark')
    mi = mb.mi('M_wood_dark')
    for db in (-0.55, 0.55):
        for du in (-0.55, 0.55):
            mb.fbox(side, db - 0.04, db + 0.04, u + du - 0.04, u + du + 0.04, H, H + 1.6, st)
    mb.cyl((side * (STREET_X + 3.6), u, H + 2.3), 0.95, 1.7, seg=14, mi=mi)
    mb.cyl((side * (STREET_X + 3.6), u, H + 3.3), 0.05, 0.7, seg=8, mi=st)
    mb.cyl((side * (STREET_X + 3.6), u, H + 3.5), 0.95, 0.45, seg=14, mi=mi, r2=0.06)


def add_building(side, y0, w):
    mb = MB()
    style = rng.random()
    fh = rng.uniform(2.95, 3.35)
    floors = rng.choice([3, 3, 3, 4])
    zbase = 0.15
    depth = rng.uniform(15, 22)
    wallmat = rng.choice(PALETTE)[0]
    trim = rng.choice(['M_trim_cream', 'M_trim_dark', 'M_trim_cream'])
    u0, u1 = y0, y0 + w
    if style < 0.38:
        H = zbase + fh * floors + 0.9
        mb.fbox(side, 0.0, depth, u0, u1, 0.0, H, wallmat)
        bay_u = y0 + w * rng.uniform(0.22, 0.38)
        bw = rng.uniform(1.8, 2.2)
        bay_c = bay_u + bw / 2
        door_u = y0 + rng.uniform(1.0, 1.8)
        dw = 1.05
        mb.fbox(side, -0.05, 0.2, door_u, door_u + dw, zbase, zbase + 2.25, 'M_wood_dark')
        mb.fbox(side, -0.07, 0.12, door_u - 0.09, door_u + dw + 0.09, zbase + 2.25, zbase + 2.85, trim)
        for st in range(3):
            mb.fbox(side, -0.32, -0.02 + 0.1 * st, door_u - 0.15, door_u + dw + 0.15,
                    zbase + 0.12 * st, zbase + 0.13 * st, trim)
        holes_g = [(bay_c, bw - 0.3, zbase + 0.95, fh - 1.15),
                   (door_u + dw + 1.0, 0.8, zbase + 0.95, fh - 1.35)]
        wall_run(mb, side, 0.0, 0.22, u0, u1, zbase, zbase + fh, holes_g, wallmat)
        for (uc, ww, zs, zh) in holes_g:
            window_unit(mb, side, uc, ww, zs, zh)
        for k in range(1, floors):
            zf = zbase + fh * k
            holes = [(bay_c, bw - 0.3, zf + 0.85, fh - 1.25)]
            fu = u0 + rng.uniform(0.7, 1.3)
            while fu + 1.0 < u1:
                if not (bay_u - 0.6 < fu < bay_u + bw + 0.6):
                    holes.append((fu, 0.86, zf + 0.85, fh - 1.25))
                fu += rng.uniform(2.2, 3.1)
            wall_run(mb, side, 0.0, 0.22, u0, u1, zf, zf + fh, holes, wallmat)
            for (uc, ww, zs, zh) in holes:
                if abs(uc - bay_c) < bw:
                    continue
                window_unit(mb, side, uc, ww, zs, zh)
            mb.fbox(side, -0.5, -0.03, bay_u - 0.06, bay_u + bw + 0.06, zf, zf + 0.09, trim)
            mb.fbox(side, -0.5, -0.03, bay_u - 0.06, bay_u + bw + 0.06, zf + fh - 0.09, zf + fh, trim)
            wall_run(mb, side, -0.48, -0.42, bay_u, bay_u + bw, zf + 0.09, zf + fh - 0.09,
                     [(bay_c, bw - 0.34, zf + 0.85, fh - 1.35)], wallmat)
            window_unit(mb, side, bay_c, bw - 0.34, zf + 0.85, fh - 1.35, bsh=-0.46, sill=False)
            for sbx in (bay_u + 0.035, bay_u + bw - 0.035):
                mb.fbox(side, -0.42, 0.0, sbx - 0.035, sbx + 0.035, zf, zf + fh, trim)
        mb.fbox(side, -0.3, 0.02, bay_u, bay_u + bw, zbase + fh - 0.02, zbase + fh, trim)
        mb.fbox(side, -0.22, 0.05, u0, u1, H - 0.35, H, trim)
        mb.fbox(side, -0.24, -0.02, u0, u1, H - 0.85, H - 0.35, wallmat)
        bx = u0 + 0.5
        while bx < u1 - 0.4:
            mb.fbox(side, -0.22, -0.02, bx, bx + 0.1, H - 0.85, H - 0.3, trim)
            bx += 0.78
        if rng.random() < 0.4:
            water_tank(mb, side, y0 + w * rng.uniform(0.3, 0.7), H)
    elif style < 0.74:
        H = zbase + fh * floors + 1.0
        mb.fbox(side, 0.0, depth, u0, u1, 0.0, H, wallmat)
        mb.fbox(side, -0.07, 0.14, u0, u1, zbase, zbase + 0.5, 'M_trim_cream')
        door_u = y0 + rng.uniform(0.9, w - 2.4)
        mb.fbox(side, -0.04, 0.18, door_u, door_u + 1.0, zbase, zbase + 2.15, 'M_wood_dark')
        mb.fbox(side, -0.06, 0.1, door_u - 0.08, door_u + 1.08, zbase + 2.15, zbase + 2.7, trim)
        for st in range(2):
            mb.fbox(side, -0.24, -0.02 + 0.11 * st, door_u - 0.12, door_u + 1.12,
                    zbase + 0.11 * st, zbase + 0.12 * st, 'M_trim_cream')
        for k in range(floors):
            zf = zbase + fh * k + (0.75 if k == 0 else 0.85)
            zh = fh - (1.45 if k == 0 else 1.55)
            holes = []
            fu = u0 + rng.uniform(0.8, 1.6)
            while fu + 2.3 < u1:
                holes.append((fu, 0.66, zf, zh))
                holes.append((fu + 0.82, 0.66, zf, zh))
                fu += rng.uniform(3.1, 4.0)
            wall_run(mb, side, 0.0, 0.22, u0, u1, zbase + fh * k, zbase + fh * (k + 1), holes, wallmat)
            for (uc, ww, zs, zhh) in holes:
                window_unit(mb, side, uc, ww, zs, zhh)
                mb.fbox(side, -0.06, 0.02, uc - 0.45, uc + 0.45, zf + zh + 0.06, zf + zh + 0.22, trim)
        mb.fbox(side, -0.2, 0.04, u0, u1, H - 0.3, H, trim)
        if rng.random() < 0.42:
            fire_escape(mb, side, y0 + w * rng.uniform(0.35, 0.6), floors, fh, zbase)
        if rng.random() < 0.35:
            water_tank(mb, side, y0 + w * rng.uniform(0.3, 0.7), H)
    else:
        H = zbase + fh * (floors + 1) + 0.7
        mb.fbox(side, 0.0, depth, u0, u1, 0.0, H, wallmat)
        signmat = rng.choice(['M_sign_0', 'M_sign_1', 'M_sign_2', 'M_sign_3'])
        mb.fbox(side, 0.0, 0.3, u0 + 0.15, u1 - 0.15, zbase, zbase + 2.65, 'M_interior_warm')
        mb.fbox(side, 0.08, 0.12, u0 + 0.35, u1 - 0.35, zbase + 0.12, zbase + 2.45, 'M_glass_window')
        door_u = y0 + rng.uniform(1.2, w - 2.6)
        mb.fbox(side, 0.05, 0.2, door_u, door_u + 0.95, zbase, zbase + 2.2, 'M_wood_dark')
        mb.fbox(side, -0.24, 0.02, u0 + 0.05, u1 - 0.05, zbase + 2.65, zbase + 3.35, signmat)
        awning(mb, side, u0 + 0.3, u1 - 0.3, zbase + 3.4, rng.choice(['M_awning_0', 'M_awning_1']))
        for k in range(1, floors + 1):
            zf = zbase + 3.4 + fh * (k - 1) + 0.55
            holes = []
            fu = u0 + rng.uniform(0.7, 1.5)
            while fu + 1.2 < u1:
                holes.append((fu, 0.9, zf, fh - 1.35))
                fu += rng.uniform(2.6, 3.6)
            wall_run(mb, side, 0.0, 0.22, u0, u1, zbase + 3.4 + fh * (k - 1), zbase + 3.4 + fh * k, holes, wallmat)
            for (uc, ww, zs, zh) in holes:
                window_unit(mb, side, uc, ww, zs, zh)
        mb.fbox(side, -0.24, 0.04, u0, u1, H - 0.28, H, trim)
        mb.fbox(side, -0.2, 0.0, u0 + 0.2, u1 - 0.2, zbase + 3.42, zbase + 3.5, trim)
        sign_txt = rng.choice(['BLUE FOX CAFE', 'GOODS AND CO.', 'VALLEY CLEANERS', 'LUIGI AND SONS', 'PALACE LIQUOR'])
        add_text('Sign_%s_%s' % (sign_txt[:4], side), sign_txt, 0.24,
                 COLL['buildings'], 'M_trim_cream',
                 (side * (STREET_X + 0.27), (u0 + u1) / 2, zbase + 3.02),
                 (-side, 0, 0), (0, -side, 0), extrude=0.004)
    ob = mb.to_object('Building_%s_%d' % ('E' if side > 0 else 'W', int(y0)), COLL['buildings'])
    return ob


def build_buildings():
    for side in (-1, 1):
        y = -85.0 if side < 0 else -80.0
        i = 0
        while y < 285.0:
            w = rng.uniform(11.0, 20.0)
            add_building(side, y, w)
            y += w + (2.6 if i % 7 == 5 else rng.uniform(0.1, 0.5))
            i += 1


cluster_meshes = []


def make_cluster(idx):
    mb = MB()
    mi = mb.mi('M_leaf_a' if idx % 2 == 0 else 'M_leaf_b')
    verts = []
    faces = []
    for _ in range(13):
        r = rng.uniform(0.22, 0.42)
        c = Vector((rng.uniform(-0.55, 0.55), rng.uniform(-0.55, 0.55), rng.uniform(-0.2, 0.4)))
        seg, rings = 10, 6
        base = len(verts)
        verts.append(tuple(c + Vector((0, 0, r))))
        for ri in range(1, rings):
            th = math.pi * ri / rings
            for a in range(seg):
                ph = 2 * math.pi * a / seg
                p = Vector((r * math.sin(th) * math.cos(ph), r * math.sin(th) * math.sin(ph), r * math.cos(th)))
                p = Vector((p.x * rng.uniform(0.75, 1.3), p.y * rng.uniform(0.75, 1.3), p.z * rng.uniform(0.55, 1.0)))
                verts.append(tuple(c + p))
        verts.append(tuple(c + Vector((0, 0, -r * 0.8))))
        for a in range(seg):
            faces.append((base, base + 1 + a, base + 1 + (a + 1) % seg))
        for ri in range(rings - 2):
            b0 = base + 1 + ri * seg
            b1 = b0 + seg
            for a in range(seg):
                an = (a + 1) % seg
                faces.append((b0 + a, b0 + an, b1 + an, b1 + a))
        last = base + len(verts) - base - 1
        b0 = base + 1 + (rings - 2) * seg
        for a in range(seg):
            faces.append((last, b0 + (a + 1) % seg, b0 + a))
    mb.add(verts, faces, mi)
    ob = mb.to_object('LeafCluster_%d' % idx, COLL['trees'], smooth=True)
    ob.hide_render = True
    ob.hide_viewport = True
    cluster_meshes.append(ob.data)


def build_tree(x, y):
    mb = MB()
    trunk = mb.mi('M_trunk')
    tips = []

    def branch(base, dvec, length, r0, depth):
        tip = base + dvec * length
        mb.tube([base, tip], r0, trunk, seg=6)
        if depth == 0:
            tips.append(tip)
            return
        n = 3 if depth > 1 else 2
        for _ in range(n):
            off = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.3, 1.2)))
            nd = (dvec * 0.75 + off.normalized() * 0.55).normalized()
            branch(tip, nd, length * rng.uniform(0.6, 0.8), r0 * 0.62, depth - 1)

    h = rng.uniform(5.2, 7.4)
    branch(Vector((x, y, 0.15)),
           Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 1)).normalized(),
           h * 0.45, 0.16, 3)
    ob = mb.to_object('Tree_%d_%d' % (int(x * 10), int(y * 10)), COLL['trees'])
    for tip in tips:
        if rng.random() < 0.85:
            data = rng.choice(cluster_meshes)
            cl = bpy.data.objects.new('Leaves', data)
            cl.location = tip + Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0))
            cl.rotation_euler = (rng.uniform(0, 6.3), rng.uniform(0, 6.3), rng.uniform(0, 6.3))
            s = rng.uniform(0.7, 1.25)
            cl.scale = (s, s, s)
            link(cl, COLL['trees'])


def build_trees():
    for idx in range(6):
        make_cluster(idx)
    y = -78.0
    while y < 275.0:
        for side in (-1, 1):
            if rng.random() < 0.82:
                build_tree(side * (SIDEWALK_IN + 1.85 + rng.uniform(-0.3, 0.3)),
                           y + rng.uniform(-2.5, 2.5))
        y += rng.uniform(11.0, 17.0)


def make_car(y, side, kind, cidx):
    paint = 'M_car_%d' % cidx
    body = MB()
    glass = MB()
    parts = MB()
    bp = body.mi(paint)
    bg = glass.mi('M_car_glass')
    pt = parts.mi('M_tire')
    pr = parts.mi('M_rim')
    pc = parts.mi('M_chrome')
    ph = parts.mi('M_headlight')
    ptl = parts.mi('M_taillight')
    if kind == 0:
        L, W, H = 4.6, 1.86, 0.55
        cz = 0.30 + H / 2
        body.box((0, 0, cz), (W, L, H), bp)
        body.box((0, -0.25, 1.28), (1.66, 2.3, 0.5), bp)
        glass.box((0, -0.25, 1.30), (1.58, 2.2, 0.42), bg)
        wheel_y = (1.5, -1.55)
        wr = 0.30
    elif kind == 1:
        L, W, H = 4.85, 1.92, 0.75
        cz = 0.30 + H / 2
        body.box((0, 0, cz), (W, L, H), bp)
        body.box((0, -0.35, 1.62), (1.74, 2.9, 0.55), bp)
        glass.box((0, -0.35, 1.64), (1.66, 2.8, 0.47), bg)
        wheel_y = (1.6, -1.6)
        wr = 0.33
    elif kind == 2:
        L, W, H = 5.25, 2.02, 0.85
        cz = 0.30 + H / 2
        body.box((0, 0, cz), (W, L, H), bp)
        body.box((0, 1.9, 1.72), (1.9, 1.4, 0.6), bp)
        glass.box((0, 1.9, 1.74), (1.82, 1.3, 0.5), bg)
        body.box((0, -1.55, 0.75), (1.94, 2.1, 0.6), bp)
        wheel_y = (1.75, -1.75)
        wr = 0.33
    else:
        L, W, H = 4.3, 1.80, 0.55
        cz = 0.30 + H / 2
        body.box((0, 0, cz), (W, L, H), bp)
        body.box((0, -0.15, 1.20), (1.60, 1.9, 0.52), bp)
        glass.box((0, -0.15, 1.22), (1.52, 1.8, 0.44), bg)
        wheel_y = (1.35, -1.35)
        wr = 0.29
    for wy in wheel_y:
        for sgn in (-1, 1):
            parts.cyl((sgn * (W / 2 - 0.06), wy, wr), wr, 0.21, seg=22, mi=pt, axis='X')
            parts.cyl((sgn * (W / 2 - 0.02), wy, wr), wr * 0.52, 0.23, seg=16, mi=pr, axis='X')
    body.box((0, L / 2 + 0.02, 0.48), (W - 0.1, 0.12, 0.16), pc)
    body.box((0, -L / 2 - 0.02, 0.48), (W - 0.1, 0.12, 0.16), pc)
    for sgn in (-1, 1):
        parts.box((sgn * W / 3.2, L / 2 + 0.03, 0.66), (0.3, 0.06, 0.14), ph)
        parts.box((sgn * W / 3.2, -L / 2 - 0.03, 0.70), (0.3, 0.06, 0.14), ptl)
        parts.box((sgn * (W / 2 + 0.08), 0.95, 1.02), (0.16, 0.07, 0.11), bp)
    parts.box((0, -L / 2 - 0.035, 0.52), (0.5, 0.02, 0.14), pc)
    rot = 0.0 if rng.random() < 0.5 else math.pi
    loc = (side * PARK_X, y, 0)
    ob = body.to_object('CarBody_%d_%d' % (int(y * 10), int(side)), COLL['vehicles'], smooth=True,
                        bevel=0.09, subsurf=(1, 2))
    ob.location = loc
    ob.rotation_euler = (0, 0, rot)
    g = glass.to_object('CarGlass_%d_%d' % (int(y * 10), int(side)), COLL['vehicles'], smooth=True,
                        bevel=0.06, subsurf=(1, 2))
    g.location = loc
    g.rotation_euler = (0, 0, rot)
    ob2 = parts.to_object('CarParts_%d_%d' % (int(y * 10), int(side)), COLL['vehicles'])
    ob2.location = loc
    ob2.rotation_euler = (0, 0, rot)


def build_cars():
    y = -25.0
    while y < 305.0:
        if rng.random() < 0.85:
            make_car(y, 1, rng.randrange(4), rng.randrange(8))
        y += rng.uniform(6.5, 11.0)
    y = -20.0
    while y < 300.0:
        if rng.random() < 0.82:
            make_car(y, -1, rng.randrange(4), rng.randrange(8))
        y += rng.uniform(7.0, 12.0)


def build_overhead():
    mb = MB()
    pole = mb.mi('M_pole_green')
    wire = mb.mi('M_wire')
    ys = list(range(-95, 300, 38))
    for y in ys:
        for side in (-1, 1):
            x = side * 9.6
            mb.cyl((x, y, 0.15 + 3.8), 0.09, 7.6, seg=8, mi=pole)
            mb.box((side * 9.25, y, 7.5), (0.85, 0.09, 0.09), pole)
    for y in ys:
        for i in range(11):
            f = i / 10.0
            x = -8.9 + 17.8 * f
            z = 7.5 - 0.55 * (1.0 - (x / 8.9) ** 2)
            if i == 0:
                prev = (x, y, z)
            else:
                mb.tube([prev, (x, y, z)], 0.010, wire, seg=4)
                prev = (x, y, z)
        for wx in (-1.39, -0.73, 0.73, 1.39):
            z_span = 7.5 - 0.55 * (1.0 - (wx / 8.9) ** 2)
            mb.tube([(wx, y, z_span), (wx, y, WIRE_Z)], 0.006, wire, seg=4)
    for wx in (-1.39, -0.73, 0.73, 1.39):
        mb.tube([(wx, Y_MIN, WIRE_Z), (wx, Y_MAX, WIRE_Z)], 0.012, wire, seg=5)
    mb.to_object('TrolleyWires', COLL['overhead'])
    lg = MB()
    poleg = lg.mi('M_pole_green')
    for y in range(-70, 300, 62):
        for side in (-1, 1):
            x = side * 7.55
            lg.cyl((x, y, 0.15 + 3.05), 0.085, 6.1, seg=8, mi=poleg)
            lg.tube([(x, y, 5.95), (x - side * 0.5, y, 6.05), (x - side * 0.95, y, 5.88)],
                    0.045, poleg, seg=6)
            lg.box((x - side * 0.98, y, 5.78), (0.5, 0.24, 0.14), poleg)
    lg.to_object('StreetLamps', COLL['overhead'])


def build_far():
    mb = MB()
    glass0 = mb.mi('M_tower_0')
    glass1 = mb.mi('M_tower_1')
    glass2 = mb.mi('M_tower_2')
    crete = mb.mi('M_tower_crete')
    mb.box((0, (Y_MIN + Y_MAX) / 2, -0.6), (1600, 3000, 1.2), mb.mi('M_ground_far'))
    for side in (-1, 1):
        y = 290.0
        while y < 420.0:
            w = rng.uniform(14, 26)
            hh = rng.uniform(16, 34)
            x = side * (STREET_X + rng.uniform(4, 16))
            mi = glass1 if rng.random() < 0.5 else crete
            mb.box((x, y + w / 2, hh / 2), (rng.uniform(10, 18), w, hh), mi)
            y += w + rng.uniform(2, 6)
    for row, yy in enumerate([420, 505, 590, 670]):
        for k in range(9):
            if rng.random() < 0.22:
                continue
            x = -330 + k * 82 + rng.uniform(-22, 22)
            y = yy + rng.uniform(-18, 18)
            w = rng.uniform(16, 34)
            d = rng.uniform(16, 34)
            hh = rng.uniform(45, 150) * (1.0 - row * 0.08)
            band = min(2, row)
            mi = [glass0, glass1, glass2][band]
            if rng.random() < 0.12:
                mb.cyl((x, y, hh / 2), w * 0.32, hh, seg=16, mi=mi)
                mb.uv_sphere((x, y, hh + w * 0.1), w * 0.28, seg=14, rings=8, mi=mi)
            elif rng.random() < 0.10:
                mb.cyl((x, y, hh / 2), w * 0.42, hh, seg=4, mi=mi, r2=w * 0.10)
            else:
                mb.box((x, y, hh / 2), (w, d, hh), mi)
                if rng.random() < 0.5:
                    mb.box((x, y, hh + w * 0.1), (w * 0.5, d * 0.5, w * 0.2), mi)
            if rng.random() < 0.3:
                mb.cyl((x, y, hh + 9), 0.6, 18, seg=6, mi=crete)
    mb.to_object('FarCity', COLL['far'])


def build_props():
    mb = MB()
    hyd = mb.mi('M_hydrant')
    for i in range(4):
        y = rng.uniform(-40, 240)
        side = rng.choice([-1, 1])
        x = side * (SIDEWALK_IN + 0.45)
        mb.cyl((x, y, 0.15 + 0.11), 0.11, 0.22, seg=10, mi=hyd)
        mb.uv_sphere((x, y, 0.15 + 0.28), 0.09, seg=8, rings=5, mi=hyd)
        mb.cyl((x, y, 0.15 + 0.16), 0.14, 0.06, seg=10, mi=hyd)
    mb.to_object('Hydrants', COLL['street'])


def build_tram(root):
    panels = MB()
    wood = MB()
    metal = MB()
    brass = MB()
    glass = MB()
    interior = MB()
    roofm = MB()
    XO = 0

    def tb(mb, s, x0, x1, u0, u1, z0, z1, mi):
        mb.fbox(s, x0, x1, u0, u1, z0, z1, mi, xoff=XO)

    burg = panels.mi('M_tram_burgundy')
    cream = panels.mi('M_tram_cream')
    wd = wood.mi('M_wood_bench')
    wdk = wood.mi('M_wood_dark')
    st = metal.mi('M_steel_dark')
    br = brass.mi('M_brass')
    gl = glass.mi('M_glass_window')
    it = interior.mi('M_interior')
    itw = interior.mi('M_interior_warm')
    rc = roofm.mi('M_roof_canvas')
    cr = roofm.mi('M_tram_cream')

    L, W = 8.3, 2.14
    half = W / 2
    zfloor, zwin0, zwin1, ztop = 0.80, 1.42, 2.50, 2.98

    interior.box((0, -1.55, zfloor + 0.005), (1.78, 7.2, 0.02), wd)
    panels.box((0, 0, zfloor - 0.07), (1.98, L - 0.15, 0.10), burg)
    win_holes = []
    wy = -3.72
    while wy + 0.62 < 0.52:
        win_holes.append((wy + 0.31, 0.62, 1.48, 0.95))
        wy += 0.68
    for s in (-1, 1):
        tb(panels, s, 0, 0.05, -3.75, 0.55, zfloor - 0.05, zwin0, burg)
        wall_run(panels, s, 0, 0.05, -3.75, 0.55, zwin0, zwin1, win_holes, 'M_tram_cream', xoff=XO)
        tb(panels, s, 0, 0.05, -3.75, 0.55, zwin1, ztop, cream)
        tb(panels, s, 0, 0.05, 0.55, 3.05, zfloor - 0.05, 1.24, burg)
        tb(panels, s, 0, 0.05, 3.05, 4.15, zfloor - 0.05, zwin0, burg)
        tb(panels, s, 0, 0.05, 3.05, 4.15, zwin0, ztop, cream)
        tb(panels, s, 0, 0.05, -4.15, -3.75, zfloor - 0.05, zwin0, burg)
        tb(panels, s, 0, 0.05, -4.15, -3.75, zwin0, ztop, cream)
        for (uc, ww, zs, zh) in win_holes:
            tb(wood, s, -0.01, 0.02, uc - ww / 2 - 0.03, uc - ww / 2, zs, zs + zh, cream)
            tb(wood, s, -0.01, 0.02, uc + ww / 2, uc + ww / 2 + 0.03, zs, zs + zh, cream)
            tb(wood, s, -0.01, 0.02, uc - ww / 2 - 0.03, uc + ww / 2 + 0.03, zs + zh, zs + zh + 0.05, cream)
            tb(wood, s, -0.01, 0.02, uc - ww / 2 - 0.03, uc + ww / 2 + 0.03, zs - 0.05, zs, cream)
            if rng.random() < 0.3:
                tb(glass, s, 0.055, 0.07, uc - ww / 2 + 0.02, uc + ww / 2 - 0.02, zs + 0.02, zs + 0.42, gl)
                tb(wood, s, 0.05, 0.075, uc - ww / 2 + 0.02, uc + ww / 2 - 0.02, zs + 0.42, zs + zh - 0.02, wdk)
            else:
                tb(glass, s, 0.055, 0.07, uc - ww / 2 + 0.02, uc + ww / 2 - 0.02, zs + 0.02, zs + zh - 0.02, gl)
        tb(interior, s, 0.09, 0.115, -3.7, 0.5, zwin0, zwin1, it)
        tb(wood, s, 0.02, 0.09, 0.55, 3.05, 1.24, 1.30, wdk)
        tb(wood, s, 0.02, 0.06, 0.55, 3.05, 1.9, 1.96, wd)
    for s in (-1, 1):
        for yy in (-3.7, -3.05, -2.4, -1.75, -1.1, -0.45, 0.2):
            metal.box((s * (half - 0.10), yy + 0.25, 1.05), (0.035, 0.035, 0.55), st)
    panels.box((0, 4.13, (zfloor - 0.05 + zwin0) / 2), (1.98, 0.05, zwin0 - zfloor + 0.05), burg)
    tb(panels, 1, 0, 0.05, 4.105, 4.15, zwin0, ztop, cream)
    panels.box((0, -4.13, (zfloor - 0.05 + zwin0) / 2), (1.98, 0.05, zwin0 - zfloor + 0.05), burg)
    tb(panels, -1, 0, 0.05, -4.15, -4.105, zwin0, ztop, cream)
    tb(glass, 1, 0.05, 0.07, -0.5, 0.5, zwin0 + 0.05, zwin0 + 0.75, gl)
    tb(glass, -1, 0.05, 0.07, -0.4, 0.4, zwin0 + 0.05, zwin1 - 0.1, gl)
    for cor in ((half - 0.05, 0.55), (-(half - 0.05), 0.55), (half - 0.05, 3.05),
                (-(half - 0.05), 3.05), (half - 0.05, -3.75), (-(half - 0.05), -3.75)):
        wood.box((cor[0], cor[1], (zfloor + ztop) / 2), (0.09, 0.09, ztop - zfloor), wdk)
    for s in (-1, 1):
        tb(wood, s, half - 0.19, half - 0.03, -4.05, 4.05, zfloor, zfloor + 0.055, wd)
        for yy in range(-8, 9):
            tb(wood, s, half - 0.19, half - 0.03, yy * 0.48, yy * 0.48 + 0.4, zfloor, zfloor + 0.06, wdk)
    tb(roofm, 1, half - 0.20, half + 0.10, -3.75, 3.15, ztop, ztop + 0.09, cr)
    tb(roofm, -1, half - 0.20, half + 0.10, -3.75, 3.15, ztop, ztop + 0.09, cr)
    prof = []
    n = 15
    for i in range(n + 1):
        x = -1.09 + 2.18 * i / n
        z = 0.26 * (1.0 - (x / 1.14) ** 2)
        prof.append((x, z))
    roofm.prism_y(prof, -3.72, 3.12, rc, zoff=ztop + 0.02)
    roofm.box((0, 1.2, ztop + 0.30), (0.52, 0.42, 0.05), st)
    for s in (-1, 1):
        brass.tube([Vector((s * (half + 0.12), -3.6, ztop + 0.10)),
                    Vector((s * (half + 0.12), 3.0, ztop + 0.10))], 0.021, br, seg=6)
        for yy in (-3.5, -2.0, -0.5, 1.0, 2.5):
            brass.tube([Vector((s * (half - 0.03), yy, ztop - 0.02)),
                        Vector((s * (half + 0.12), yy, ztop + 0.10))], 0.017, br, seg=6)
    for yy in (0.9, -0.6, -2.1):
        brass.tube([Vector((0, yy, zfloor + 0.02)), Vector((0, yy, 2.82))], 0.024, br, seg=8)
    interior.box((0, -1.5, 2.84), (1.9, 5.2, 0.04), it)
    for yy in (1.4, -0.1, -1.6):
        brass.uv_sphere((0, yy, 2.76), 0.075, seg=8, rings=5, mi=br)
        interior.box((0, yy, 2.72), (0.22, 0.22, 0.015), itw)
    for s in (-1, 1):
        for yy in (-3.0, -1.7, -0.4, 0.9):
            wood.box((s * 0.62, yy, 0.99), (1.2, 0.55, 0.10), wd)
            tb(wood, s, 0.30, 0.36, yy - 0.27, yy + 0.27, 1.09, 1.79, wd)
    metal.box((0, 2.6, 0.52), (0.34, 0.6, 0.26), st)
    metal.tube([Vector((0, 2.6, 0.60)), Vector((0, 2.6, zfloor - 0.02))], 0.045, st, seg=8)
    metal.tube([Vector((0.30, 3.55, 0.95)), Vector((0.10, 3.15, 1.80))], 0.028, st, seg=8)
    wood.uv_sphere((0.09, 3.13, 1.83), 0.045, seg=8, rings=5, mi=wdk)
    metal.tube([Vector((-0.30, 3.45, 0.95)), Vector((-0.16, 3.30, 1.55))], 0.026, st, seg=8)
    brass.uv_sphere((0, 3.98, ztop + 0.28), 0.145, seg=12, rings=7, mi=br)
    metal.box((0, 3.98, ztop + 0.06), (0.10, 0.10, 0.28), st)
    brass.tube([Vector((-0.32, 3.92, ztop + 0.30)), Vector((-0.05, 3.98, ztop + 0.28))], 0.018, br, seg=6)
    for s in (-1, 1):
        for e in (3.0, 4.15):
            metal.box((s * 0.80, e, 0.34), (0.55, 0.42, 0.06), st)
            metal.box((s * 0.80, e, 0.60), (0.55, 0.42, 0.06), st)
    for wy in (1.065, -1.065):
        for wx in (GAUGE_HALF, -GAUGE_HALF):
            metal.cyl((wx, wy, RAIL_TOP + 0.35), 0.35, 0.10, seg=20, mi=st, axis='X')
            metal.cyl((wx - 0.05, wy, RAIL_TOP + 0.35), 0.375, 0.02, seg=20, mi=st, axis='X')
        metal.cyl((0, wy, RAIL_TOP + 0.35), 0.06, 1.55, seg=10, mi=st, axis='X')
    metal.box((0, 1.065, 0.62), (1.30, 2.30, 0.12), st)
    metal.box((0, -1.065, 0.62), (1.30, 2.30, 0.12), st)
    metal.box((0, 0.75, 0.45), (1.55, 0.10, 0.10), st)
    metal.box((0, -0.75, 0.45), (1.55, 0.10, 0.10), st)
    metal.box((0, 2.9, 0.30), (0.55, 0.40, 0.24), st)

    panels.box((0, 4.17, 2.83), (1.30, 0.04, 0.24), cream)
    panels.box((0, -4.17, 2.83), (1.30, 0.04, 0.24), cream)

    obj_specs = [
        ('Tram_Panels', panels, False, 0.004, None),
        ('Tram_Woodwork', wood, False, 0.006, None),
        ('Tram_Metal', metal, False, None, None),
        ('Tram_Brass', brass, True, None, None),
        ('Tram_Glass', glass, True, None, None),
        ('Tram_Interior', interior, False, None, None),
        ('Tram_Roof', roofm, True, None, None),
    ]
    for name, mb, sm, bv, ss in obj_specs:
        ob = mb.to_object(name, COLL['tram'], smooth=sm, bevel=bv, subsurf=ss)
        ob.parent = root

    add_text('TramSide_R', 'POWELL AND MARKET', 0.115, COLL['tram'], 'M_letter_gold',
             (half + 0.015, -1.35, 2.56), (1, 0, 0), (0, 1, 0), extrude=0.004).parent = root
    add_text('TramSide_L', 'POWELL AND MARKET', 0.115, COLL['tram'], 'M_letter_gold',
             (-(half + 0.015), -1.35, 2.56), (-1, 0, 0), (0, -1, 0), extrude=0.004).parent = root
    add_text('TramSmall_R', 'SAN FRANCISCO MUNICIPAL RAILWAY', 0.048, COLL['tram'], 'M_tram_cream',
             (half + 0.015, -1.55, 1.06), (1, 0, 0), (0, 1, 0), extrude=0.003).parent = root
    add_text('TramSmall_L', 'SAN FRANCISCO MUNICIPAL RAILWAY', 0.048, COLL['tram'], 'M_tram_cream',
             (-(half + 0.015), -1.55, 1.06), (-1, 0, 0), (0, -1, 0), extrude=0.003).parent = root
    add_text('TramDest_F', 'POWELL AND MARKET', 0.075, COLL['tram'], 'M_tram_cream',
             (0, 4.21, 2.83), (0, 1, 0), (-1, 0, 0), extrude=0.003).parent = root
    add_text('TramDest_R', 'HYDE AND BEACH', 0.075, COLL['tram'], 'M_tram_cream',
             (0, -4.21, 2.83), (0, -1, 0), (1, 0, 0), extrude=0.003).parent = root


def cam_and_bounds():
    cam = scene.camera
    root = bpy.data.objects['TramRoot']
    mesh_children = [ch for ch in bpy.data.objects if ch.parent == root]
    for f in (1, 229, 307):
        scene.frame_set(f)
        mn = Vector((1e9,) * 3)
        mx = Vector((-1e9,) * 3)
        for ch in mesh_children:
            if ch.type != 'MESH':
                continue
            for corner in ch.bound_box:
                p = ch.matrix_world @ Vector(corner)
                for i in range(3):
                    mn[i] = min(mn[i], p[i])
                    mx[i] = max(mx[i], p[i])
        ndc = []
        for corner in [Vector((mn.x, mn.y, mn.z)), Vector((mx.x, mx.y, mx.z)),
                       Vector((mn.x, mn.y, mx.z)), Vector((mx.x, mn.y, mn.z)),
                       Vector((mn.x, mx.y, mn.z)), Vector((mx.x, mx.y, mn.z)),
                       Vector((mn.x, mx.y, mx.z)), Vector((mx.x, mn.y, mx.z))]:
            v = world_to_camera_view(scene, cam, corner)
            ndc.append((round(v.x, 3), round(v.y, 3), round(v.z, 3)))
        xs = [c[0] for c in ndc]
        ys = [c[1] for c in ndc]
        zs = [c[2] for c in ndc]
        ok = min(xs) > -0.02 and max(xs) < 1.02 and min(ys) > -0.02 and max(ys) < 1.02 and min(zs) > 0
        print('FRAME %d tram bounds min %s max %s size %s' %
              (f, tuple(round(v, 3) for v in mn), tuple(round(v, 3) for v in mx),
               tuple(round(mx[i] - mn[i], 3) for i in range(3))))
        print('FRAME %d tram NDC %s framing_ok=%s' % (f, ndc, ok))
    metal_min = 1e9
    for ch in mesh_children:
        if ch.name.startswith('Tram_Metal'):
            for corner in ch.bound_box:
                p = ch.matrix_world @ Vector(corner)
                metal_min = min(metal_min, p.z)
    print('lowest metal point (wheel contact): %.4f (rail top %.3f)' % (metal_min, RAIL_TOP))


def render_frame(f, path):
    scene.frame_set(f)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def image_stats(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[..., :3]
    bpy.data.images.remove(img)
    lum = 0.2126 * px[..., 0] + 0.7152 * px[..., 1] + 0.0722 * px[..., 2]
    return {
        'mean': round(float(lum.mean()), 4),
        'p50': round(float(np.percentile(lum, 50)), 4),
        'p99': round(float(np.percentile(lum, 99)), 4),
        'p999': round(float(np.percentile(lum, 99.9)), 4),
        'max': round(float(lum.max()), 4),
        'clip_frac': round(float((lum > 0.99).mean()), 6),
        'sky_mean': round(float(lum[int(h * 0.8):, :].mean()), 4),
        'sky_clip': round(float((lum[int(h * 0.8):, :] > 0.99).mean()), 6),
        'street_mean': round(float(lum[:int(h * 0.15), :].mean()), 4),
        'nan': bool(np.isnan(px).any()),
    }


def main():
    print('=== BUILD START ===')
    setup_render()
    setup_world_sun()
    build_materials()
    cam = setup_camera()
    root = setup_tramroot()
    build_street()
    build_buildings()
    build_trees()
    build_cars()
    build_overhead()
    build_far()
    build_props()
    build_tram(root)
    print('=== GEOMETRY CHECK ===')
    cam_and_bounds()
    print('=== RENDER CALIBRATION (frame 229) ===')
    preview_path = os.path.join(OUT, 'preview.png')
    stats = None
    for attempt in range(3):
        sunlamp.energy = SUN_ENERGY[0]
        world_bg.inputs['Strength'].default_value = SKY_STRENGTH[0]
        render_frame(229, preview_path)
        stats = image_stats(preview_path)
        print('attempt %d: %s' % (attempt, stats))
        if stats['nan']:
            print('NaN in render!')
            break
        if stats['clip_frac'] > 0.004 or stats['sky_clip'] > 0.02:
            SUN_ENERGY[0] *= 0.82
            SKY_STRENGTH[0] = max(SKY_STRENGTH[0] * 0.93, 0.6)
        elif stats['street_mean'] < 0.012 or stats['mean'] < 0.10:
            SUN_ENERGY[0] *= 1.25
            SKY_STRENGTH[0] = min(SKY_STRENGTH[0] * 1.08, 1.8)
        else:
            break
    print('=== CHECK FRAMES 1 AND 307 ===')
    render_frame(1, os.path.join(OUT, 'check_frame_0001.png'))
    render_frame(307, os.path.join(OUT, 'check_frame_0307.png'))
    print('frame 1:', image_stats(os.path.join(OUT, 'check_frame_0001.png')))
    print('frame 307:', image_stats(os.path.join(OUT, 'check_frame_0307.png')))
    print('=== SAVE ===')
    scene.frame_set(229)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'scene.blend'))
    print('FINAL sun energy:', SUN_ENERGY[0], 'sky strength:', SKY_STRENGTH[0])
    print('objects:', len(bpy.data.objects), 'materials:', len(bpy.data.materials))
    tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
    print('base face count:', tris)
    print('=== BUILD DONE ===')


main()
