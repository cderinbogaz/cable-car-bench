# build.py — Photorealistic San Francisco cable-car flyover, fully procedural.
#
# Reproduce:  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python build.py
#   optional: -- --render-frame 229 --out preview.png
#             --draft  (half resolution, 32 samples — for fast checks only)
#
# Builds the entire scene (world, street, buildings, trees, cars, wires,
# detailed cable car, camera + 307-frame animation) from code only and saves
# scene.blend next to this script. Units: meters, Z up. Street runs along +Y.

import bpy
import bmesh
import math
import random
import sys
import os
from math import radians, pi, sin, cos, tan
from mathutils import Vector, Matrix
from collections import OrderedDict

# ----------------------------------------------------------------------------
# arguments
# ----------------------------------------------------------------------------
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ARGS = {"--render-frame": None, "--out": None, "--draft": False}


def _args():
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--render-frame", "--out"):
            ARGS[a] = argv[i + 1]
            i += 2
        elif a == "--draft":
            ARGS["--draft"] = True
            i += 1
        else:
            i += 1


_args()

DIR = os.path.dirname(os.path.abspath(__file__))
R = random.Random(1123581321)


def rr(a, b):
    return R.uniform(a, b)


def ri(a, b):
    return R.randint(a, b)


def rc(seq):
    return R.choice(seq)


def chance(p):
    return R.random() < p


# ----------------------------------------------------------------------------
# scene reset
# ----------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0

# ----------------------------------------------------------------------------
# geometry soup helpers (collect verts/faces per material, then emit meshes)
# ----------------------------------------------------------------------------
class Soup:
    """Accumulates triangles/quads grouped by material name; emits one object."""

    def __init__(self, name):
        self.name = name
        self.verts = OrderedDict()
        self.faces = OrderedDict()
        self.smooth = OrderedDict()

    def add(self, mat, verts, faces, smooth=False):
        if mat not in self.verts:
            self.verts[mat] = []
            self.faces[mat] = []
            self.smooth[mat] = smooth
        vs = self.verts[mat]
        fs = self.faces[mat]
        base = len(vs)
        vs.extend(verts)
        for f in faces:
            fs.append(tuple(i + base for i in f))

    # ---------------- primitives ----------------
    def box(self, mat, cx, cy, cz, sx, sy, sz, ch=0.012, yaw=0.0, pitch=0.0,
            smooth=False):
        if ch <= 1e-6:
            hx, hy, hz = sx / 2, sy / 2, sz / 2
            v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
                 (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
            f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2),
                 (2, 6, 7, 3), (3, 7, 4, 0)]
            self._xform(v, yaw, pitch)
            for i in range(8):
                v[i] = (v[i][0] + cx, v[i][1] + cy, v[i][2] + cz)
            self.add(mat, v, f, smooth)
            return
        c = min(ch, sx / 2 - 1e-4, sy / 2 - 1e-4, sz / 2 - 1e-4)
        hx, hy, hz = sx / 2, sy / 2, sz / 2
        h = (hx, hy, hz)
        verts = []
        vmap = {}

        def fvert(axis, s, other):
            """vert on face 'axis'/'s' with inset offsets 'other' {axis:sign}"""
            key = (axis, s, tuple(sorted(other.items())))
            if key in vmap:
                return vmap[key]
            p = [0.0, 0.0, 0.0]
            p[axis] = s * h[axis]
            for ax, sgn in other.items():
                p[ax] = sgn * (h[ax] - c)
            verts.append(tuple(p))
            vmap[key] = len(verts) - 1
            return vmap[key]

        faces = []
        # 6 face squares
        for axis in range(3):
            for s in (-1, 1):
                others = [ax for ax in range(3) if ax != axis]
                o1, o2 = others
                a = fvert(axis, s, {o1: -1, o2: -1})
                b = fvert(axis, s, {o1: 1, o2: -1})
                cq = fvert(axis, s, {o1: 1, o2: 1})
                d = fvert(axis, s, {o1: -1, o2: 1})
                faces.append((a, b, cq, d))
        # 12 edge quads
        for axis in range(3):
            other = [ax for ax in range(3) if ax != axis]
            for sa in (-1, 1):
                for sb in (-1, 1):
                    ax2 = other[0]
                    ax3 = other[1]
                    for sc in (-1, 1):
                        A = fvert(axis, sa, {ax2: sb, ax3: sc})
                        B = fvert(ax2, sb, {axis: sa, ax3: sc})
                        B2 = fvert(ax2, sb, {axis: sa, ax3: -sc})
                        A2 = fvert(axis, sa, {ax2: sb, ax3: -sc})
                        faces.append((A, B, B2, A2))
        # 8 corner triangles
        for sa in (-1, 1):
            for sb in (-1, 1):
                for sc in (-1, 1):
                    A = fvert(0, sa, {1: sb, 2: sc})
                    B = fvert(1, sb, {0: sa, 2: sc})
                    C = fvert(2, sc, {0: sa, 1: sb})
                    faces.append((A, B, C))
        self._xform(verts, yaw, pitch)
        for i in range(len(verts)):
            p = verts[i]
            verts[i] = (p[0] + cx, p[1] + cy, p[2] + cz)
        self.add(mat, verts, faces, smooth)

    @staticmethod
    def _xform(verts, yaw, pitch):
        if yaw != 0.0:
            cy_, sy_ = cos(yaw), sin(yaw)
            for i, p in enumerate(verts):
                x, y, z = p
                verts[i] = (x * cy_ - y * sy_, x * sy_ + y * cy_, z)
        if pitch != 0.0:
            cp, sp = cos(pitch), sin(pitch)
            for i, p in enumerate(verts):
                x, y, z = p
                verts[i] = (x, y * cp - z * sp, y * sp + z * cp)

    def tube(self, mat, pts, r0, r1=None, sides=6, caps=True, smooth=True,
             phase=0.0):
        """tube/lathe along polyline pts [(x,y,z)...] radius r0 (->r1 at end)."""
        r1 = r0 if r1 is None else r1
        clean = [Vector(pts[0])]
        for p in pts[1:]:
            if (Vector(p) - clean[-1]).length > 1e-6:
                clean.append(Vector(p))
        pts = clean
        n = len(pts)
        if n < 2:
            return
        n = len(pts)
        if n < 2:
            return
        up = Vector((0, 0, 1))
        rings = []
        for i, p in enumerate(pts):
            if i == 0:
                t = (Vector(pts[1]) - Vector(pts[0]))
            elif i == n - 1:
                t = (Vector(pts[-1]) - Vector(pts[-2]))
            else:
                t = (Vector(pts[i + 1]) - Vector(pts[i - 1]))
            t = t.normalized()
            ref = up if abs(t.dot(up)) < 0.95 else Vector((1, 0, 0))
            nrm = t.cross(ref).normalized()
            b = t.cross(nrm).normalized()
            r = r0 + (r1 - r0) * (i / (n - 1))
            ring = []
            for k in range(sides):
                a = phase + 2 * pi * k / sides
                off = nrm * (cos(a) * r) + b * (sin(a) * r)
                q = Vector(p) + off
                ring.append((q.x, q.y, q.z))
            rings.append(ring)
        verts = []
        faces = []
        for ring in rings:
            verts.extend(ring)
        for i in range(n - 1):
            for k in range(sides):
                k2 = (k + 1) % sides
                faces.append((i * sides + k, (i + 1) * sides + k,
                              (i + 1) * sides + k2, i * sides + k2))
        if caps:
            for i, ring in enumerate(rings):
                if i in (0, n - 1):
                    base = i * sides
                    for k in range(1, sides - 1):
                        if i == 0:
                            faces.append((base, base + k, base + k + 1))
                        else:
                            faces.append((base, base + k + 1, base + k))
        self.add(mat, verts, faces, smooth)

    def sphere_blob(self, mat, center, r, wobble=0.45, rings=9, segs=14,
                    seed=0.0, smooth=True):
        """deformed UV sphere used for leaf clusters."""
        def h(i, j):
            v = sin(i * 12.9898 + j * 78.233 + seed * 37.7) * 43758.5453
            return v - math.floor(v)

        verts = []
        top = len(verts)
        verts.append((center[0], center[1], center[2] + r))
        faces = []
        for i in range(1, rings):
            th = pi * i / rings
            for j in range(segs):
                ph = 2 * pi * j / segs
                rad = r * (1 - wobble + 2 * wobble * h(i, j))
                x = center[0] + rad * sin(th) * cos(ph)
                y = center[1] + rad * sin(th) * sin(ph)
                z = center[2] + rad * cos(th)
                verts.append((x, y, z))
        bot = len(verts)
        verts.append((center[0], center[1], center[2] - r))
        for j in range(segs):
            j2 = (j + 1) % segs
            faces.append((top, 1 + j, 1 + j2))
        for i in range(1, rings - 1):
            row = 1 + (i - 1) * segs
            row2 = row + segs
            for j in range(segs):
                j2 = (j + 1) % segs
                faces.append((row + j, row2 + j, row2 + j2, row + j2))
        for j in range(segs):
            j2 = (j + 1) % segs
            faces.append((bot, (rings - 2) * segs + 1 + j2,
                          (rings - 2) * segs + 1 + j))
        self.add(mat, verts, faces, smooth)

    def loft(self, mat, sections, close=True, smooth=True):
        """sections: list of equal-length point lists [(x,y,z)...] along axis."""
        n = len(sections)
        m = len(sections[0])
        verts = []
        for s in sections:
            verts.extend(s)
        faces = []
        for i in range(n - 1):
            for k in range(m):
                k2 = (k + 1) % m
                faces.append((i * m + k, (i + 1) * m + k,
                              (i + 1) * m + k2, i * m + k2))
        if close:
            for i in (0, n - 1):
                base = i * m
                for k in range(1, m - 1):
                    if i == 0:
                        faces.append((base, base + k + 1, base + k))
                    else:
                        faces.append((base, base + k, base + k + 1))
        self.add(mat, verts, faces, smooth)

    def add_text(self, mat, body, size, pos, cols, extrude=0.005,
                 spacing=1.0, align="CENTER"):
        """Convert a 3D text object into soup geometry.
        cols: 3x3 column images (glyph X, glyph Y up, glyph Z extrusion)."""
        cu = bpy.data.curves.new(self.name + "_t", "FONT")
        cu.body = body
        cu.size = size
        cu.extrude = extrude
        cu.align_x = align
        cu.align_y = "CENTER"
        cu.space_character = spacing
        ob = bpy.data.objects.new(self.name + "_t", cu)
        scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        R3 = Matrix(((cols[0][0], cols[1][0], cols[2][0]),
                     (cols[0][1], cols[1][1], cols[2][1]),
                     (cols[0][2], cols[1][2], cols[2][2])))
        verts = []
        for v in me.vertices:
            p = R3 @ Vector(v.co)
            verts.append((p.x + pos[0], p.y + pos[1], p.z + pos[2]))
        faces = [tuple(p.vertices) for p in me.polygons]
        ev.to_mesh_clear()
        self.add(mat, verts, faces, smooth=False)
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)

    # ---------------- emit ----------------
    def obj(self, name, loc=(0, 0, 0)):
        mesh = bpy.data.meshes.new(name)
        verts_all = []
        faces_all = []
        face_mat = []
        any_smooth = False
        dropped = 0
        for i, mn in enumerate(self.mat_order()):
            base = len(verts_all)
            verts_all.extend(self.verts[mn])
            sm = self.smooth[mn]
            any_smooth = any_smooth or sm
            for f in self.faces[mn]:
                if len(set(f)) < len(f) or len(f) < 3:
                    dropped += 1
                    continue
                faces_all.append(tuple(i2 + base for i2 in f))
                face_mat.append(i)
        if dropped:
            print("WARN %s: %d invalid faces dropped" % (name, dropped))
        mesh.from_pydata(verts_all, [], faces_all)
        mesh.validate()
        for mn in self.mat_order():
            mesh.materials.append(MATS[mn])
        for k in range(len(mesh.polygons)):
            mesh.polygons[k].material_index = face_mat[k]
            mesh.polygons[k].use_smooth = any_smooth and self.smooth[
                self.mat_order()[face_mat[k]]]
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        ob = bpy.data.objects.new(name, mesh)
        ob.location = loc
        scene.collection.objects.link(ob)
        if any_smooth:
            mod = ob.modifiers.new("EdgeSplit", "EDGE_SPLIT")
            mod.split_angle = radians(55)
            mod.use_edge_angle = True
        return ob

    def mat_order(self):
        return list(self.verts.keys())


# ----------------------------------------------------------------------------
# materials
# ----------------------------------------------------------------------------
MATS = {}


def new_mat(name):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    MATS[name] = m
    return m


def pnode(m):
    return m.node_tree.nodes["Principled BSDF"]


def sset(p, key, val):
    if key in p.inputs:
        if isinstance(val, (tuple, list)) and len(val) == 3:
            val = (val[0], val[1], val[2], 1.0)
        p.inputs[key].default_value = val


def noise_tex(nt, coord, scale, detail=8.0, rough=0.55, dist=0.0):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.noise_dimensions = "3D"
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    if dist > 0:
        try:
            n.inputs["Distortion"].default_value = dist
        except Exception:
            pass
    if coord is not None:
        nt.links.new(coord.outputs["Object"], n.inputs["Vector"])
    return n


def bumpify(nt, height_socket, p, strength=0.3, normal_in=None):
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    nt.links.new(height_socket, b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], p.inputs["Normal"] if normal_in is None else normal_in)
    return b


def obj_coord(nt):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    return tc


def simple_mat(name, col, rough=0.6, metal=0.0, bump_s=0.0, bump_sc=18.0,
               spec=0.5, coat=0.0, sheen=0.0):
    m = new_mat(name)
    nt = m.node_tree
    p = pnode(m)
    sset(p, "Base Color", col)
    sset(p, "Roughness", rough)
    sset(p, "Metallic", metal)
    sset(p, "Specular IOR Level", spec)
    if coat:
        sset(p, "Coat Weight", coat)
    if sheen:
        sset(p, "Sheen Weight", sheen)
    if bump_s > 0:
        tc = obj_coord(nt)
        n = noise_tex(nt, tc, bump_sc)
        bumpify(nt, n.outputs["Fac"], p, bump_s)
    return m


def facade_mat(name, col, dirt=(0.30, 0.26, 0.22), wear=0.22, rough=0.68):
    m = new_mat(name)
    nt = m.node_tree
    p = pnode(m)
    tc = obj_coord(nt)
    # fine grain + bump
    n1 = noise_tex(nt, tc, 30.0, detail=8)
    n1.inputs["Roughness"].default_value = 0.6
    bumpify(nt, n1.outputs["Fac"], p, 0.14)
    # large weather variation
    n2 = noise_tex(nt, tc, 1.2, detail=6)
    mixv = nt.nodes.new("ShaderNodeMixRGB")
    mixv.blend_type = "MULTIPLY"
    mixv.inputs["Fac"].default_value = 0.25
    mixv.inputs["Color1"].default_value = (col[0], col[1], col[2], 1)
    mixv.inputs["Color2"].default_value = (col[0] * 0.82, col[1] * 0.82, col[2] * 0.82, 1)
    nt.links.new(n2.outputs["Fac"], mixv.inputs["Fac"])
    nt.links.new(mixv.outputs["Color"], p.inputs["Base Color"])
    # vertical dirt streaks concentrated near the bottom + under windows
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 3.2
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    mr.clamp = True
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    streak = noise_tex(nt, tc, 2.4, detail=6)
    st_map = nt.nodes.new("ShaderNodeMapping")
    st_map.inputs["Scale"].default_value = (7.0, 7.0, 0.35)
    nt.links.new(tc.outputs["Object"], st_map.inputs["Vector"])
    nt.links.new(st_map.outputs["Vector"], streak.inputs["Vector"])
    mixd = nt.nodes.new("ShaderNodeMixRGB")
    mixd.blend_type = "MIX"
    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"
    nt.links.new(mr.outputs["Result"], fac.inputs[0])
    nt.links.new(streak.outputs["Fac"], fac.inputs[1])
    fac.inputs[1].default_value = 1.0
    nt.links.new(fac.outputs[0], mixd.inputs["Fac"])
    mixd.inputs["Fac"].default_value = wear
    mixd.inputs["Color1"].default_value = (0, 0, 0, 1)
    mixd.inputs["Color2"].default_value = (dirt[0], dirt[1], dirt[2], 1)
    mixv2 = nt.nodes.new("ShaderNodeMixRGB")
    mixv2.blend_type = "OVERLAY"
    nt.links.new(mixv.outputs["Color"], mixv2.inputs["Color1"])
    nt.links.new(mixd.outputs["Color"], mixv2.inputs["Color2"])
    nt.links.new(mixv2.outputs["Color"], p.inputs["Base Color"])
    sset(p, "Roughness", rough)
    return m


def glass_mat(name, tint=(0.92, 0.96, 1.0), rough=0.03, thin=True, ior=1.45):
    m = new_mat(name)
    m.use_backface_culling = False
    p = pnode(m)
    sset(p, "Base Color", tint)
    sset(p, "Roughness", rough)
    sset(p, "Transmission Weight", 1.0)
    sset(p, "IOR", ior)
    try:
        sset(p, "Thin Wall", thin)
    except Exception:
        pass
    return m


def transl_leaf(name, col):
    m = new_mat(name)
    nt = m.node_tree
    p = pnode(m)
    sset(p, "Base Color", col)
    sset(p, "Roughness", 0.55)
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = (col[0] * 1.25, col[1] * 1.3, col[2] * 1.1, 1)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.32
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(p.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    tc = obj_coord(nt)
    n1 = noise_tex(nt, tc, 8.0)
    bumpify(nt, n1.outputs["Fac"], p, 0.35)
    return m


# --- palette -----------------------------------------------------------------
facade_cols = [
    (0.66, 0.52, 0.28), (0.72, 0.60, 0.36), (0.76, 0.68, 0.44),
    (0.62, 0.46, 0.36), (0.60, 0.38, 0.32), (0.44, 0.55, 0.38),
    (0.38, 0.52, 0.62), (0.44, 0.26, 0.20), (0.58, 0.52, 0.40),
    (0.74, 0.70, 0.55),
]
for i, c in enumerate(facade_cols):
    facade_mat("facade%d" % i, c)

simple_mat("trim_white", (0.72, 0.70, 0.62), rough=0.55, bump_s=0.08, bump_sc=40)
simple_mat("trim_dark", (0.10, 0.12, 0.10), rough=0.5)
simple_mat("roof_dark", (0.075, 0.075, 0.08), rough=0.85, bump_s=0.25, bump_sc=30)
simple_mat("roof_mid", (0.13, 0.12, 0.11), rough=0.8, bump_s=0.2, bump_sc=24)
simple_mat("fire_escape", (0.16, 0.18, 0.15), rough=0.5, metal=0.4)
simple_mat("sign_red", (0.35, 0.04, 0.03), rough=0.4, coat=0.2)
simple_mat("sign_navy", (0.03, 0.05, 0.16), rough=0.4)
simple_mat("sign_green", (0.02, 0.14, 0.06), rough=0.4)
simple_mat("sign_white", (0.78, 0.77, 0.72), rough=0.4)
simple_mat("awning_g", (0.05, 0.16, 0.08), rough=0.7, sheen=0.4)
simple_mat("awning_m", (0.28, 0.05, 0.05), rough=0.7, sheen=0.4)
simple_mat("awning_b", (0.05, 0.07, 0.20), rough=0.7, sheen=0.4)
simple_mat("awning_t", (0.55, 0.52, 0.42), rough=0.7, sheen=0.4)
simple_mat("store_int", (0.28, 0.24, 0.20), rough=0.8)
simple_mat("win_int_a", (0.42, 0.38, 0.32), rough=0.85)
simple_mat("win_int_b", (0.33, 0.28, 0.25), rough=0.85)
simple_mat("win_int_c", (0.50, 0.46, 0.38), rough=0.85)
simple_mat("curtain", (0.60, 0.55, 0.45), rough=0.9)
simple_mat("door_glass", (0.10, 0.10, 0.11), rough=0.1, metal=0.6)

simple_mat("asphalt", (0.033, 0.033, 0.036), rough=0.86, bump_s=0.5, bump_sc=2.2)
simple_mat("patch", (0.021, 0.021, 0.023), rough=0.9, bump_s=0.55, bump_sc=3.5)
simple_mat("concrete", (0.30, 0.30, 0.29), rough=0.8, bump_s=0.3, bump_sc=60)
simple_mat("concrete2", (0.26, 0.25, 0.24), rough=0.82, bump_s=0.3, bump_sc=60)
simple_mat("steel_rail", (0.22, 0.21, 0.20), rough=0.34, metal=1.0)
simple_mat("slot_dark", (0.012, 0.012, 0.012), rough=0.92)
simple_mat("paint_white", (0.65, 0.64, 0.60), rough=0.6, bump_s=0.4, bump_sc=30)
simple_mat("paint_yellow", (0.44, 0.30, 0.05), rough=0.6, bump_s=0.4, bump_sc=30)
simple_mat("hydrant", (0.35, 0.03, 0.02), rough=0.35, coat=0.3)
simple_mat("pole_green", (0.045, 0.05, 0.04), rough=0.55, metal=0.5)
simple_mat("wire_steel", (0.04, 0.04, 0.042), rough=0.45, metal=0.9)
simple_mat("manhole", (0.05, 0.05, 0.05), rough=0.7, metal=0.4)
simple_mat("ground_far", (0.10, 0.10, 0.105), rough=0.9)

# red transit lanes: worn oxide red with directional wear
m = new_mat("red_lane")
nt = m.node_tree
p = pnode(m)
tc = obj_coord(nt)
n1 = noise_tex(nt, tc, 0.9, detail=8)
st = nt.nodes.new("ShaderNodeMapping")
st.inputs["Scale"].default_value = (5.0, 0.35, 5.0)
nt.links.new(tc.outputs["Object"], st.inputs["Vector"])
n2 = noise_tex(nt, None, 3.0, detail=8)
nt.links.new(st.outputs["Vector"], n2.inputs["Vector"])
mixw = nt.nodes.new("ShaderNodeMixRGB")
mixw.blend_type = "MIX"
mixw.inputs["Color1"].default_value = (0.055, 0.012, 0.008, 1)
mixw.inputs["Color2"].default_value = (0.018, 0.016, 0.017, 1)
nt.links.new(n2.outputs["Fac"], mixw.inputs["Fac"])
mixf = nt.nodes.new("ShaderNodeMixRGB")
mixf.blend_type = "MIX"
mixf.inputs["Fac"].default_value = 0.35
nt.links.new(n1.outputs["Fac"], mixf.inputs["Fac"])
nt.links.new(mixw.outputs["Color"], mixf.inputs["Color1"])
mixf.inputs["Color2"].default_value = (0.045, 0.011, 0.008, 1)
nt.links.new(mixf.outputs["Color"], p.inputs["Base Color"])
bumpify(nt, n2.outputs["Fac"], p, 0.35)
sset(p, "Roughness", 0.75)

# tram materials --------------------------------------------------------------
simple_mat("tram_burgundy", (0.22, 0.035, 0.045), rough=0.24, coat=0.4,
           bump_s=0.05, bump_sc=90)
simple_mat("tram_cream", (0.78, 0.70, 0.52), rough=0.30, coat=0.3,
           bump_s=0.05, bump_sc=90)
simple_mat("tram_wood", (0.36, 0.20, 0.09), rough=0.42, bump_s=0.3, bump_sc=120)
simple_mat("tram_bench", (0.30, 0.10, 0.07), rough=0.4, bump_s=0.2, bump_sc=140)
simple_mat("tram_ceiling", (0.66, 0.62, 0.52), rough=0.6)
simple_mat("tram_floor", (0.20, 0.13, 0.08), rough=0.5, bump_s=0.2, bump_sc=80)
simple_mat("brass", (0.80, 0.53, 0.22), rough=0.2, metal=1.0)
simple_mat("brass_worn", (0.68, 0.47, 0.22), rough=0.3, metal=1.0)
simple_mat("tram_steel", (0.05, 0.05, 0.055), rough=0.5, metal=0.9)
simple_mat("tram_roof", (0.048, 0.046, 0.043), rough=0.8, bump_s=0.3, bump_sc=40)
simple_mat("letter_cream", (0.80, 0.76, 0.62), rough=0.35)
simple_mat("letter_white", (0.85, 0.85, 0.82), rough=0.3)
simple_mat("headlight_chrome", (0.55, 0.55, 0.55), rough=0.12, metal=1.0)
simple_mat("lens_glass", (0.95, 0.95, 0.9), rough=0.05, metal=0.0)
glass_mat("tram_glass", tint=(0.9, 0.95, 1.0), rough=0.02)
glass_mat("bldg_glass", tint=(0.55, 0.62, 0.68), rough=0.05)
glass_mat("store_glass", tint=(0.75, 0.80, 0.85), rough=0.06)
glass_mat("car_glass", tint=(0.65, 0.72, 0.80), rough=0.05)
glass_mat("lamp_glass", tint=(0.9, 0.92, 0.95), rough=0.05)

car_paints = {}
for nm, c in [("cp_gray", (0.22, 0.23, 0.24)), ("cp_white", (0.60, 0.60, 0.58)),
              ("cp_black", (0.025, 0.025, 0.028)),
              ("cp_red", (0.32, 0.03, 0.03)), ("cp_blue", (0.05, 0.09, 0.25)),
              ("cp_beige", (0.48, 0.42, 0.32)), ("cp_green", (0.05, 0.12, 0.07)),
              ("cp_silver", (0.38, 0.38, 0.40))]:
    car_paints[nm] = simple_mat(nm, c, rough=0.28, coat=0.5, spec=0.6)
simple_mat("tire_rub", (0.018, 0.018, 0.019), rough=0.88, bump_s=0.25, bump_sc=200)
simple_mat("chrome", (0.62, 0.63, 0.65), rough=0.1, metal=1.0)
simple_mat("rim_al", (0.35, 0.35, 0.36), rough=0.3, metal=1.0)
simple_mat("car_dark_pl", (0.02, 0.02, 0.022), rough=0.6)
simple_mat("tail_red", (0.35, 0.02, 0.01), rough=0.15, coat=0.6)
simple_mat("head_wht", (0.7, 0.7, 0.68), rough=0.1, coat=0.6)

bark = new_mat("bark")
nt = bark.node_tree
p = pnode(bark)
tc = obj_coord(nt)
sset(p, "Base Color", (0.115, 0.082, 0.055))
sset(p, "Roughness", 0.85)
nb = noise_tex(nt, tc, 6.0, detail=9)
bm2 = nt.nodes.new("ShaderNodeMapping")
bm2.inputs["Scale"].default_value = (1.0, 1.0, 0.25)
nt.links.new(tc.outputs["Object"], bm2.inputs["Vector"])
nt.links.new(bm2.outputs["Vector"], nb.inputs["Vector"])
bumpify(nt, nb.outputs["Fac"], p, 0.7)

transl_leaf("leaf_a", (0.030, 0.055, 0.014))
transl_leaf("leaf_b", (0.042, 0.058, 0.018))
transl_leaf("leaf_c", (0.024, 0.042, 0.012))

# tower materials with atmospheric haze mixes
horizon_haze = (0.60, 0.68, 0.82)


def tower_mat(name, col, haze):
    m = new_mat(name)
    nt = m.node_tree
    p = pnode(m)
    mixv = nt.nodes.new("ShaderNodeMixRGB")
    mixv.blend_type = "MIX"
    mixv.inputs["Fac"].default_value = haze
    mixv.inputs["Color1"].default_value = (col[0], col[1], col[2], 1)
    mixv.inputs["Color2"].default_value = (horizon_haze[0], horizon_haze[1], horizon_haze[2], 1)
    nt.links.new(mixv.outputs["Color"], p.inputs["Base Color"])
    sset(p, "Roughness", 0.75)
    tc = obj_coord(nt)
    n1 = noise_tex(nt, tc, 60.0)
    bumpify(nt, n1.outputs["Fac"], p, 0.05)
    return m


tower_mat("tower_near", (0.20, 0.21, 0.24), 0.14)
tower_mat("tower_mid", (0.25, 0.28, 0.34), 0.30)
tower_mat("tower_far", (0.32, 0.37, 0.48), 0.50)
tower_mat("tower_glass_near", (0.16, 0.20, 0.27), 0.14)
tower_mat("tower_glass_mid", (0.20, 0.24, 0.33), 0.30)
tower_mat("row_back", (0.30, 0.30, 0.33), 0.12)

# ----------------------------------------------------------------------------
# world: physical sky with multiple scattering
# ----------------------------------------------------------------------------
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
wnt = world.node_tree
bg = wnt.nodes["Background"]
sky = wnt.nodes.new("ShaderNodeTexSky")
sky.sky_type = "MULTIPLE_SCATTERING"
sky.sun_elevation = radians(34)
sky.sun_rotation = radians(245)   # sun toward -X/-Y (behind-left of camera)
if hasattr(sky, "turbidity"):
    sky.turbidity = 2.1
if hasattr(sky, "aerosol_density"):
    sky.aerosol_density = 1.35
if hasattr(sky, "dust_density"):
    sky.dust_density = 1.35
sky.air_density = 1.0
if hasattr(sky, "ozone_density"):
    sky.ozone_density = 1.0
sky.altitude = 30
sky.sun_intensity = 1.0
sky.sun_disc = True
sky.sun_size = 0.00951
if hasattr(sky, "ground_albedo"):
    sky.ground_albedo = 0.30
wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
SKY_BG = bg
bg.inputs["Strength"].default_value = 0.085

# direct sun lamp aligned with the sky sun (calibrated to avoid clipping)
sun_data = bpy.data.lights.new("Sun", "SUN")
sun_data.energy = 4.2
sun_data.angle = 0.00951
sun = bpy.data.objects.new("Sun", sun_data)
scene.collection.objects.link(sun)
el = radians(34)
rot = radians(245)
sun_dir = Vector((-cos(el) * cos(rot), -cos(el) * sin(rot), -sin(el)))
sun.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()

# ----------------------------------------------------------------------------
# render settings
# ----------------------------------------------------------------------------
def cset(obj, key, val):
    try:
        setattr(obj, key, val)
    except AttributeError:
        print("WARN: setting %s not supported" % key)


scene.render.engine = "CYCLES"
scene.cycles.device = "GPU"
cset(scene.cycles, "feature_set", "SUPPORTED")
cset(scene.cycles, "samples", 256)
cset(scene.cycles, "use_adaptive_sampling", True)
cset(scene.cycles, "adaptive_threshold", 0.01)
cset(scene.cycles, "adaptive_min_samples", 16)
cset(scene.cycles, "use_denoising", True)
cset(scene.cycles, "denoiser", "OPENIMAGEDENOISE")
cset(scene.cycles, "denoising_use_gpu", True)
cset(scene.cycles, "denoising_input_passes", "RGB_ALBEDO_NORMAL")
cset(scene.cycles, "max_bounces", 12)
cset(scene.cycles, "diffuse_bounces", 12)
cset(scene.cycles, "glossy_bounces", 12)
cset(scene.cycles, "transmission_bounces", 12)
cset(scene.cycles, "transparent_max_bounces", 12)
cset(scene.cycles, "volume_bounces", 0)
cset(scene.cycles, "use_fast_gi", False)
cset(scene.render, "use_motion_blur", True)
cset(scene.render, "motion_blur_shutter", 0.5)
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.pixel_aspect_x = 1.0
scene.render.pixel_aspect_y = 1.0
scene.render.fps = 30
scene.render.fps_base = 1.0
scene.render.film_transparent = False
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.color_depth = "8"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.0
scene.view_settings.gamma = 1.0
scene.frame_start = 1
scene.frame_end = 307

prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == "METAL")
except Exception as e:
    print("WARN metal setup:", e)

# ----------------------------------------------------------------------------
# street
# ----------------------------------------------------------------------------
Y0, Y1 = -70.0, 210.0
ROAD_HW = 6.0
SW_OUT = 9.5
SW_H = 0.14
TRACK_X = 1.06
GAUGE = 1.524
CROSS_Y0, CROSS_Y1 = 148.0, 157.0   # cross street gap

street = Soup("Street")
# ground far plane
street.box("ground_far", 0, (Y0 + Y1) / 2, -0.06, 900, 900, 0.05, ch=0)
# asphalt slab
street.box("asphalt", 0, (Y0 + Y1) / 2, -0.05, ROAD_HW * 2, Y1 - Y0, 0.1, ch=0)
# cross street asphalt
street.box("asphalt", -12, (CROSS_Y0 + CROSS_Y1) / 2, -0.05, 36,
           CROSS_Y1 - CROSS_Y0, 0.1, ch=0)
# red transit lane band around track
lane_w = 3.0
street.box("red_lane", TRACK_X, (Y0 + Y1) / 2, -0.02, lane_w, Y1 - Y0, 0.045,
           ch=0)
# patch rectangles
for i in range(10):
    py = rr(Y0 + 10, Y1 - 10)
    px = rr(-5.2, 5.2)
    pw, ph = rr(1.0, 3.0), rr(1.2, 4.5)
    if abs(px - TRACK_X) < 1.8:
        px += 3.0
    street.box("patch", px, py, -0.038, pw, ph, 0.05, ch=0, yaw=rr(-0.1, 0.1))
# lane markings: double yellow center + white dashes
n_d = int((Y1 - Y0) / 9.0)
for i in range(n_d):
    yy = Y0 + 4.5 + i * 9.0
    if CROSS_Y0 - 3 < yy < CROSS_Y1 + 3:
        continue
    street.box("paint_white", -3.55, yy + 1.5, -0.044, 0.12, 3.0, 0.05, ch=0)
n_d = int((Y1 - Y0) / 12.0)
for i in range(n_d):
    yy = Y0 + 6 + i * 12.0
    if CROSS_Y0 - 3 < yy < CROSS_Y1 + 3:
        continue
    street.box("paint_white", 3.9, yy + 1.5, -0.044, 0.10, 3.0, 0.05, ch=0)
# crosswalk at the far cross street
for k in range(9):
    bx = -5.0 + k * 1.25
    street.box("paint_white", bx, CROSS_Y0 - 1.6, -0.045, 0.65, 2.6, 0.05, ch=0)
    street.box("paint_white", bx, CROSS_Y1 + 1.6, -0.045, 0.65, 2.6, 0.05, ch=0)
# stop line
street.box("paint_white", -3.0, CROSS_Y0 - 3.2, -0.045, 5.5, 0.35, 0.05, ch=0)
# rails + slots
rail_top = 0.012
for sgn in (-1, 1):
    rx = TRACK_X + sgn * GAUGE / 2
    street.box("steel_rail", rx, (Y0 + Y1) / 2, 0.0, 0.067, Y1 - Y0, rail_top,
               ch=0.004)
    for so in (-1, 1):
        sx = rx + so * 0.0485
        street.box("slot_dark", sx, (Y0 + Y1) / 2, -0.03, 0.028, Y1 - Y0, 0.0415,
                   ch=0)
# manholes
for my in (12.0, 74.0, 130.0):
    street.tube("manhole", [(3.1, my, 0.0), (3.1, my, 0.006)], 0.42, sides=20)
# sidewalks (slabs with joints, skipping the cross street)
def sidewalk(side):
    x_in = side * ROAD_HW
    x_out = side * SW_OUT
    y = Y0
    while y < Y1:
        seg = 1.5
        if y < CROSS_Y1 and y + seg > CROSS_Y0:
            y = CROSS_Y1
            continue
        cx = (x_in + x_out) / 2
        w = abs(x_out - x_in)
        mat = "concrete" if (int(y * 10) % 2 == 0) else "concrete2"
        street.box(mat, cx, y + seg / 2, SW_H / 2 - 0.02, w, seg - 0.008, SW_H,
                   ch=0.008)
        y += seg


sidewalk(1)
sidewalk(-1)
# curb edge strips
for side in (1, -1):
    street.box("concrete", side * (ROAD_HW + 0.12), (Y0 + Y1) / 2, SW_H / 2 - 0.02,
               0.24, Y1 - Y0, SW_H, ch=0.008)
street_obj = street.obj("Street")
print("STREET built")

# ----------------------------------------------------------------------------
# buildings
# ----------------------------------------------------------------------------
WINDOW_MATS = ("win_int_a", "win_int_b", "win_int_c")


def window_unit(soup, face, px, py, zc, w, h, u_along_y, interior_mat,
                glass="bldg_glass", frame_mat="trim_white", recess=0.12,
                sill=True, crown=False):
    """One recessed window with frame, glass and a shallow interior."""
    # orient: (du,dv,dn) unit vectors along wall-horizontal, vertical, outward normal
    if face == "+x":
        du, dn = Vector((0, 1, 0)), Vector((1, 0, 0))
        base = Vector((px, py, 0))
    elif face == "-x":
        du, dn = Vector((0, 1, 0)), Vector((-1, 0, 0))
        base = Vector((px, py, 0))
    elif face == "+y":
        du, dn = Vector((1, 0, 0)), Vector((0, 1, 0))
        base = Vector((px, py, 0))
    else:
        du, dn = Vector((1, 0, 0)), Vector((0, -1, 0))
        base = Vector((px, py, 0))
    dvv = Vector((0, 0, 1))

    def P(uu, vv, nn):
        return base + du * uu + dvv * vv + dn * nn

    cx, cy, cz = P(0, zc, -recess / 2)
    # frame ring (proud)
    fd = 0.09
    fw = 0.055
    if u_along_y:
        soup.box(frame_mat, cx, cy - w / 2 - fw / 2, cz, fd, fw, h + 2 * fw, ch=0.006)
        soup.box(frame_mat, cx, cy + w / 2 + fw / 2, cz, fd, fw, h + 2 * fw, ch=0.006)
        soup.box(frame_mat, cx, cy, cz + h / 2 + fw / 2, fd, w + 2 * fw, fw, ch=0.006)
        soup.box(frame_mat, cx, cy, cz - h / 2 - fw / 2, fd, w + 2 * fw, fw, ch=0.006)
        # glass at back of recess
        gx, gy, gz = P(0, zc, -recess + 0.015)
        soup.box(glass, gx, gy, gz, 0.012, w, h, ch=0)
        # interior box
        ix, iy, iz = P(0, zc, -recess - 0.16)
        soup.box(interior_mat, ix, iy, iz, 0.30, w - 0.02, h - 0.02, ch=0)
        # mullion cross bars
        soup.box(frame_mat, P(0, zc, -recess + 0.015)[0],
                 P(0, zc, -recess + 0.015)[1], zc, 0.014, w, 0.03, ch=0)
        if sill:
            soup.box(frame_mat, cx, cy, cz - h / 2 - fw - 0.03, fd + 0.08,
                     w + 2 * fw, 0.05, ch=0.008)
        if crown:
            soup.box(frame_mat, cx, cy, cz + h / 2 + fw + 0.09, fd + 0.05,
                     w + 2 * fw, 0.12, ch=0.01)
    else:
        soup.box(frame_mat, cx - w / 2 - fw / 2, cy, cz, fw, fd, h + 2 * fw, ch=0.006)
        soup.box(frame_mat, cx + w / 2 + fw / 2, cy, cz, fw, fd, h + 2 * fw, ch=0.006)
        soup.box(frame_mat, cx, cy, cz + h / 2 + fw / 2, w + 2 * fw, fd, fw, ch=0.006)
        soup.box(frame_mat, cx, cy, cz - h / 2 - fw / 2, w + 2 * fw, fd, fw, ch=0.006)
        gx, gy, gz = P(0, zc, -recess + 0.015)
        soup.box(glass, gx, gy, gz, w, 0.012, h, ch=0)
        ix, iy, iz = P(0, zc, -recess - 0.16)
        soup.box(interior_mat, ix, iy, iz, w - 0.02, 0.30, h - 0.02, ch=0)
        soup.box(frame_mat, cx, cy, zc, w, 0.014, 0.03, ch=0)
        if sill:
            soup.box(frame_mat, cx, cy, cz - h / 2 - fw - 0.03, w + 2 * fw,
                     fd + 0.08, 0.05, ch=0.008)
        if crown:
            soup.box(frame_mat, cx, cy, cz + h / 2 + fw + 0.09, w + 2 * fw,
                     fd + 0.05, 0.12, ch=0.01)


def storefront(soup, face, px, py, width, side):
    """Ground floor shop: big glass, door, sign band."""
    if face == "+x" or face == "-x":
        gy = py
        gz = 1.25
        # sign band
        soup.box("trim_dark", px, gy, 2.6, 0.10, width - 0.6, 0.62, ch=0.01)
        # big window
        soup.box("store_glass", px - side * 0.06, gy, gz, 0.05, width - 2.2, 1.7, ch=0)
        soup.box("store_int", px - side * 0.30, gy, gz, 0.4, width - 2.2, 1.7, ch=0)
        # door
        soup.box("door_glass", px - side * 0.06, gy + width / 2 - 0.75, 1.0, 0.05,
                 0.95, 2.0, ch=0)
        soup.box("trim_dark", px - side * 0.10, gy + width / 2 - 0.75, 1.0, 0.06,
                 1.0, 2.06, ch=0.005)
        # pillars
        soup.box("trim_dark", px, gy - width / 2 + 0.35, 1.6, 0.22, 0.7, 3.2, ch=0.01)
        soup.box("trim_dark", px, gy + width / 2 - 0.35, 1.6, 0.22, 0.7, 3.2, ch=0.01)
    else:
        gx = px
        gz = 1.25
        soup.box("trim_dark", gx, py, 2.6, width - 0.6, 0.10, 0.62, ch=0.01)
        soup.box("store_glass", gx, py - side * 0.06, gz, width - 2.2, 0.05, 1.7, ch=0)
        soup.box("store_int", gx, py - side * 0.30, gz, width - 2.2, 0.4, 1.7, ch=0)
        soup.box("door_glass", gx + width / 2 - 0.75, py - side * 0.06, 1.0, 0.95,
                 0.05, 2.0, ch=0)
        soup.box("trim_dark", gx, py - width / 2 + 0.35, 1.6, 0.7, 0.22, 3.2, ch=0.01)
        soup.box("trim_dark", gx, py + width / 2 - 0.35, 1.6, 0.7, 0.22, 3.2, ch=0.01)


def cornice(soup, face, px, py, w, top_z, side, color="trim_white"):
    """Cornice with dentils along the street face."""
    if face in ("+x", "-x"):
        soup.box(color, px, py, top_z - 0.18, 0.26, w, 0.30, ch=0.015)
        soup.box(color, px, py, top_z - 0.04, 0.34, w, 0.08, ch=0.012)
        nd = int(w / 0.42)
        for k in range(nd):
            dy = py - w / 2 + 0.21 + k * 0.42
            soup.box(color, px - side * 0.10, dy, top_z - 0.38, 0.12, 0.22, 0.16,
                     ch=0.008)
        soup.box(color, px, py, top_z + 0.02, 0.30, w, 0.10, ch=0.012)
    else:
        soup.box(color, px, py, top_z - 0.18, w, 0.26, 0.30, ch=0.015)
        soup.box(color, px, py, top_z - 0.04, w, 0.34, 0.08, ch=0.012)
        nd = int(w / 0.42)
        for k in range(nd):
            dx = px - w / 2 + 0.21 + k * 0.42
            soup.box(color, dx, py - side * 0.10, top_z - 0.38, 0.22, 0.12, 0.16,
                     ch=0.008)
        soup.box(color, px, py, top_z + 0.02, w, 0.30, 0.10, ch=0.012)


def fire_escape(soup, face, px, py, floors, fh, side):
    """Zig-zag fire escape on street face."""
    w = 2.1
    for fl in range(floors):
        z = fl * fh + 0.55
        if face in ("+x", "-x"):
            soup.box("fire_escape", px + side * 0.16, py, z, 0.7, w, 0.05, ch=0.006)
            for k in (-1, 1):
                soup.tube("fire_escape",
                          [(px + side * 0.5, py + k * w / 2, z),
                           (px + side * 0.5, py + k * w / 2, z + 0.95)], 0.018,
                          sides=5)
            soup.tube("fire_escape",
                      [(px + side * 0.5, py - w / 2, z + 0.95),
                       (px + side * 0.5, py + w / 2, z + 0.95)], 0.018, sides=5)
            # diagonal stair to next floor
            if fl < floors - 1:
                z2 = (fl + 1) * fh + 0.55
                y1 = py + w / 2 - 0.1 if fl % 2 == 0 else py - w / 2 + 0.1
                y2 = py - w / 2 + 0.1 if fl % 2 == 0 else py + w / 2 - 0.1
                midy = (y1 + y2) / 2
                midz = (z + z2) / 2
                midx = px + side * 0.33
                dy = y2 - y1
                dz = z2 - z
                ang = math.atan2(dz, dy)
                L = math.sqrt(dy * dy + dz * dz)
                soup.box("fire_escape", midx, midy, midz, 0.55, L, 0.04,
                         ch=0.005, pitch=-ang if face == "+x" else ang,
                         yaw=0 if face == "+x" else 0)
        # railing at platform already added


def building(front_x, side, y0, w, depth, floors, style, fi):
    soup = Soup("Bldg")
    fx = front_x
    fh = 3.15
    H = floors * fh + rr(0.6, 1.4)
    fmat = "facade%d" % R.randint(0, 9)
    cx_mass = fx + side * depth / 2
    soup.box(fmat, cx_mass, y0 + w / 2, H / 2, depth, w, H, ch=0.03)
    # roof cap + parapet + clutter
    roofz = H + 0.06
    soup.box("roof_dark", cx_mass, y0 + w / 2, roofz, depth * 0.98, w * 0.98, 0.12,
             ch=0.01)
    if chance(0.5):
        soup.box("roof_mid", cx_mass + side * rr(-3, 3), y0 + rr(1, w - 1),
                 roofz + 0.35, rr(1.2, 2.4), rr(1.2, 2.4), 0.7, ch=0.02)
    if chance(0.3):
        soup.box("roof_mid", cx_mass + side * rr(-3, 3), y0 + rr(1, w - 1),
                 roofz + 0.6, rr(0.8, 1.4), rr(0.8, 1.4), 1.2, ch=0.02)
    cornice(soup, "-x" if side > 0 else "+x", fx, y0 + w / 2, w, H, side)
    face = "-x" if side > 0 else "+x"
    face_x = fx
    # window grid
    margin = 0.7
    cols = max(2, int((w - 2 * margin) / 2.35) + 1)
    span = w - 2 * margin
    step = span / (cols - 1) if cols > 1 else 0
    wwin = min(1.25, step - 0.85)
    intmat = rc(WINDOW_MATS)
    vict = style == "victorian"
    for fl in range(1, floors + 1):
        zc = fl * fh - fh / 2 + 0.12
        for c in range(cols):
            uu = y0 + margin + c * step
            if vict and fl >= 1 and chance(0.22):
                # bay window on random subset
                bay_w = 2.0
                if face == "-x":
                    soup.box(fmat, face_x - side * 0.22, uu, zc - 0.1, 0.5, bay_w,
                             fh - 0.7, ch=0.03)
                    window_unit(soup, face, face_x - side * 0.47, uu, zc + 0.15,
                                1.35, 1.35, True, intmat, recess=0.10,
                                crown=True, sill=True)
                    for dy in (-1, 1):
                        window_unit(soup, face, face_x - side * 0.10, uu + dy * bay_w / 2.05,
                                    zc + 0.15, 0.42, 1.35, True, intmat,
                                    recess=0.10, crown=True, sill=False)
                continue
            window_unit(soup, face, face_x, uu, zc, wwin, 1.42, True, intmat,
                        recess=0.13, crown=vict, sill=True)
        # belt course between floors
        if vict and fl < floors:
            soup.box("trim_white", face_x, y0 + w / 2, fl * fh + 0.02, side * 0.09,
                     w, 0.10, ch=0.01)
    # corner pilasters for victorian
    if vict:
        for yy in (y0 + 0.12, y0 + w - 0.12):
            soup.box("trim_white", face_x, yy, H / 2, side * 0.22, 0.26, H - 0.4,
                     ch=0.015)
    # ground floor
    gs = rr(0.4, 0.6)
    if chance(0.72):
        storefront(soup, face, face_x, y0 + w / 2, w, side)
        # awning
        if chance(0.4):
            amat = rc(["awning_g", "awning_m", "awning_b", "awning_t"])
            if face == "-x":
                soup.box(amat, face_x - side * 0.75, y0 + w / 2, 2.85, 1.5,
                         w - 1.2, 0.05, ch=0.01, pitch=radians(-14))
                soup.box("trim_dark", face_x - side * 1.45, y0 + w / 2, 2.62, 0.12,
                         w - 1.2, 0.05, ch=0.005)
        # sign text sometimes
        if chance(0.5) and -35 < y0 < 150:
            txt = rc(["PHARMACY", "HOTEL", "MARKET", "LIQUOR", "BAKERY",
                      "CIGARS", "GRILL", "SHOES"])
            smat = rc(["sign_white", "sign_red", "sign_navy", "sign_green"])
            # sign board
            soup.box(smat, face_x - side * 0.08, y0 + w / 2, 2.6, 0.10, w - 1.0,
                     0.55, ch=0.01)
            cols_t = {"-x": ((0, -1, 0), (0, 0, 1), (side, 0, 0))}
            # orient text facing the street
            if side > 0:   # face -x, outward normal -x
                c1 = (0, -1, 0)
                c3 = (-1, 0, 0)
            else:          # face +x
                c1 = (0, 1, 0)
                c3 = (1, 0, 0)
            try:
                soup.add_text("letter_white", txt, 0.20,
                              (face_x - side * 0.16, y0 + w / 2, 2.6),
                              (c1, (0, 0, 1), c3), extrude=0.008)
            except Exception as e:
                print("text fail", e)
    else:
        # plain apartments: tall windows
        for c in range(cols):
            window_unit(soup, face, face_x, y0 + margin + c * step, 1.55, wwin,
                        2.1, True, rc(WINDOW_MATS), recess=0.15, crown=vict)
        soup.box(fmat, face_x, y0 + w / 2, 0.9, side * 0.1, w, 1.8, ch=0.01)
    # fire escape
    if chance(0.25) and floors >= 3:
        fire_escape(soup, face, face_x, y0 + w * 0.5, floors - 1, fh, side)
    soup.obj("Bldg_%d" % fi)


def build_rows():
    fi = 0
    for side in (1, -1):
        y = -64
        while y < 198:
            w = rr(7.5, 14.0)
            if chance(0.08):
                y += rr(2.2, 3.4)
                continue
            if CROSS_Y0 < y + w and y < CROSS_Y1:
                y = CROSS_Y1 + 1.0
                continue
            depth = rr(11, 18)
            floors = R.choices([2, 3, 3, 4, 4, 5], weights=[2, 3, 3, 2, 1.4, 0.7])[0]
            style = "victorian" if chance(0.45) else "early"
            front_x = side * rr(9.55, 10.1)
            building(front_x, side, y, w, depth, floors, style, fi)
            fi += 1
            y += w + rr(0.15, 0.6)
    print("front rows:", fi)


def build_second_row():
    fi = 9000
    for side in (1, -1):
        y = -60
        while y < 200:
            w = rr(9, 16)
            depth = rr(9, 14)
            floors = ri(3, 6)
            H = floors * 3.05 + rr(0.5, 1.2)
            x0 = side * (rr(24, 27))
            fx = x0 + side * depth / 2
            soup = Soup("B2")
            soup.box("facade%d" % ri(0, 9), fx, y + w / 2, H / 2, depth, w, H,
                     ch=0.03)
            cornice(soup, "-x" if side > 0 else "+x", x0, y + w / 2, w, H, side)
            # simple dark window strips
            nf = max(2, int(H / 3.2))
            for fl in range(1, nf + 1):
                zc = fl * (H / (nf + 0.6))
                ncols = max(2, int(w / 2.6))
                for c in range(ncols):
                    uu = y + w * (c + 0.5) / ncols
                    if side > 0:
                        soup.box("door_glass", x0 - 0.06, uu, zc, 0.05, 1.1, 1.5,
                                 ch=0)
                    else:
                        soup.box("door_glass", x0 + 0.06, uu, zc, 0.05, 1.1, 1.5,
                                 ch=0)
            soup.obj("B2_%d" % fi)
            fi += 1
            y += w + rr(0.3, 1.2)


build_rows()
build_second_row()

# downtown towers (atmospheric perspective)
towers = Soup("Towers")
for i in range(30):
    dist_band = rc(["near", "mid", "far"])
    if dist_band == "near":
        yy, hh, mat = rr(215, 330), rr(28, 70), "tower_near"
    elif dist_band == "mid":
        yy, hh, mat = rr(320, 540), rr(55, 110), "tower_mid"
    else:
        yy, hh, mat = rr(520, 800), rr(80, 150), "tower_far"
    xx = rr(-280, 280)
    if abs(xx) < 40 and yy < 400:
        xx += 60 * (1 if xx >= 0 else -1)
    fw, fd = rr(16, 42), rr(16, 42)
    towers.box(mat, xx, yy, hh / 2, fw, fd, hh, ch=0.4)
    # setbacks
    if chance(0.6):
        towers.box(mat, xx, yy, hh + rr(4, 14) / 2 + hh * 0, fw * rr(0.4, 0.7),
                   fd * rr(0.4, 0.7), rr(8, 22), ch=0.3)
# closer mid-rise rows at the sides
for i in range(16):
    side = 1 if i % 2 == 0 else -1
    yy = rr(200, 420)
    hh = rr(16, 38)
    xx = side * rr(30, 90)
    towers.box("row_back", xx, yy, hh / 2, rr(14, 30), rr(14, 26), hh, ch=0.2)
towers.obj("Towers")
print("TOWERS built")

# ----------------------------------------------------------------------------
# trees
# ----------------------------------------------------------------------------
def tree(soup, x, y, s):
    h = rr(5.5, 8.5) * s
    lean = Vector((rr(-0.25, 0.25), rr(-0.25, 0.25), 1.0))
    p0 = Vector((x, y, 0))
    p1 = p0 + lean * (h * 0.42)
    p1 = Vector((p1.x + rr(-0.2, 0.2), p1.y + rr(-0.2, 0.2), h * 0.42))
    p2 = Vector((p1.x + rr(-0.35, 0.35) * s, p1.y + rr(-0.35, 0.35) * s, h * 0.78))
    p3 = Vector((p2.x + rr(-0.4, 0.4) * s, p2.y + rr(-0.4, 0.4) * s, h))
    trunk_pts = [p0, (p0 * 0.5 + p1 * 0.5), p1, (p1 + p2) / 2, p2, (p2 + p3) / 2, p3]
    soup.tube("bark", trunk_pts, 0.16 * s, 0.075 * s, sides=7)
    lmat = rc(["leaf_a", "leaf_b", "leaf_c"])
    nbranch = ri(3, 5)
    tips = []
    for bi in range(nbranch):
        a = rr(0, 2 * pi)
        el = rr(0.5, 1.1)
        blen = rr(1.1, 2.3) * s
        d = Vector((cos(a) * cos(el), sin(a) * cos(el), sin(el))).normalized()
        b0 = p3 if chance(0.6) else p2
        b1 = b0 + d * (blen * 0.55)
        b1 = Vector((b1.x, b1.y, b1.z + blen * 0.18))
        b2 = b1 + d * (blen * 0.45) + Vector((rr(-0.3, 0.3), rr(-0.3, 0.3), blen * 0.3))
        soup.tube("bark", [b0, b1, b2], 0.055 * s, 0.022 * s, sides=5)
        tips.append(b2)
        if chance(0.7):
            a2 = a + rr(-0.9, 0.9)
            c1 = b1 + Vector((cos(a2), sin(a2), rr(0.4, 1.0))).normalized() * rr(0.6, 1.2)
            soup.tube("bark", [b1, c1], 0.03 * s, 0.014 * s, sides=4)
            tips.append(c1)
    # leaf clusters
    for t in tips:
        nc = ri(2, 3)
        for k in range(nc):
            off = Vector((rr(-0.35, 0.35), rr(-0.35, 0.35), rr(-0.2, 0.45))) * s
            soup.sphere_blob(lmat, Vector(t) + off, rr(0.62, 1.15) * s,
                             wobble=0.32, rings=16, segs=26, seed=R.random())


trees = Soup("Trees")
ty = -52
while ty < 195:
    for side in (1, -1):
        if chance(0.16):
            continue
        if CROSS_Y0 - 4 < ty < CROSS_Y1 + 4:
            continue
        tree(trees, side * rr(7.2, 7.8), ty + rr(-1.5, 1.5), rr(0.85, 1.2))
    ty += rr(10.5, 16.5)
trees.obj("Trees")
print("TREES built")

# ----------------------------------------------------------------------------
# parked + one moving car
# ----------------------------------------------------------------------------
def add_wheel(soup, cx, cy, cz, radius, width, n=18, tire="tire_rub",
              rim="rim_al", rim_r=0.56, smooth=True):
    """Cylinder wheel with axis along X at (cx,cy,cz): tire + rim + hub."""
    verts = []
    faces = []
    half = width / 2
    # tire: two side discs + tread band
    for side_w in (-1, 1):
        wxx = cx + side_w * half
        base = len(verts)
        for k in range(n):
            a = 2 * pi * k / n
            verts.append((wxx, cy + radius * cos(a), cz + radius * sin(a)))
        if side_w < 0:
            for k in range(1, n - 1):
                faces.append((base, base + k + 1, base + k))
        else:
            for k in range(1, n - 1):
                faces.append((base, base + k, base + k + 1))
    tb = len(verts)
    for side_w in (-1, 1):
        wxx = cx + side_w * half
        for k in range(n):
            a = 2 * pi * k / n
            verts.append((wxx, cy + radius * cos(a), cz + radius * sin(a)))
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((tb + k, tb + k2, tb + n + k2, tb + n + k))
    soup.add(tire, verts, faces, smooth)
    # rim: shorter cylinder + hub cap
    verts = []
    faces = []
    rr_ = radius * rim_r
    for side_w in (-1, 1):
        wxx = cx + side_w * (half + 0.006)
        base = len(verts)
        for k in range(n):
            a = 2 * pi * k / n
            verts.append((wxx, cy + rr_ * cos(a), cz + rr_ * sin(a)))
        hubc = len(verts)
        verts.append((wxx + side_w * 0.012, cy, cz))
        for k in range(n):
            k2 = (k + 1) % n
            faces.append((hubc, base + k2, base + k))
    rb = len(verts)
    for side_w in (-1, 1):
        wxx = cx + side_w * (half + 0.006)
        for k in range(n):
            a = 2 * pi * k / n
            verts.append((wxx, cy + rr_ * cos(a), cz + rr_ * sin(a)))
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((rb + k, rb + k2, rb + n + k2, rb + n + k))
    soup.add(rim, verts, faces, smooth)


def car(soup, mat, yaw=0.0, kind="sedan"):
    """Lofted car body in local coords (front +Y), origin at ground center."""
    if kind == "sedan":
        L, W, Hh, Hr = 4.55, 1.82, 0.98, 1.44
        hood_f, trunk_r = 1.05, 0.95
    elif kind == "suv":
        L, W, Hh, Hr = 4.75, 1.90, 1.10, 1.72
        hood_f, trunk_r = 0.85, 0.55
    elif kind == "van":
        L, W, Hh, Hr = 5.2, 1.95, 1.25, 2.05
        hood_f, trunk_r = 0.7, 0.35
    else:  # hatch
        L, W, Hh, Hr = 4.1, 1.76, 0.95, 1.45
        hood_f, trunk_r = 0.85, 0.45
    secs = []
    n_sec = 26
    for i in range(n_sec):
        u = i / (n_sec - 1)
        y = -L / 2 + u * L
        # width profile
        wq = W * (0.86 + 0.14 * sin(pi * min(1.0, u * 1.25)) ** 0.5)
        if u < 0.12:
            wq = W * (0.62 + 0.38 * (u / 0.12) ** 0.7)
        if u > 0.88:
            wq = W * (0.68 + 0.32 * ((1 - u) / 0.12) ** 0.7)
        # top height
        if u < hood_f / L:
            t = u / max(0.01, hood_f / L)
            ht = Hh * (0.55 + 0.45 * t ** 0.8)
        elif u > 1 - trunk_r / L:
            t = (1 - u) / max(0.01, trunk_r / L)
            ht = Hh * (0.72 + 0.28 * t ** 0.9)
        else:
            ht = Hh
        # greenhouse/roof height
        gr0, gr1 = (hood_f + 0.35) / L, 1 - (trunk_r + 0.25) / L
        if gr0 < u < gr1:
            gt = 0.35 + 0.65 * sin(pi * min(1, (u - gr0) / max(1e-4, gr1 - gr0))) ** 0.35
            ht = ht + (Hr - Hh) * gt
        z0 = 0.34
        if abs(y - (-L * 0.31)) < 0.62 or abs(y - L * 0.31) < 0.62:
            z0 = 0.62
        zt = max(ht, z0 + 0.15)
        # rounded-rect section
        rad = W * 0.18
        sec = []
        ns = 18
        for k in range(ns):
            a = 2 * pi * k / ns
            px = (wq / 2 - rad) * (1 if cos(a) >= 0 else -1) + cos(a) * rad
            pz = z0 + rad + (zt - z0 - 2 * rad) * (sin(a) * 0.5 + 0.5)
            if sin(a) < -0.3:
                pz = z0 + rad * (1 + sin(a) * 0.15)
            sec.append((px, y, pz))
        secs.append(sec)
    soup.loft(mat, secs, close=True, smooth=True)
    # greenhouse glass
    glass_secs = []
    for i in range(12):
        u = 0.30 + i / 11 * 0.42
        y = -L / 2 + u * L
        wq = W * (0.86 + 0.14 * sin(pi * min(1.0, u * 1.25)) ** 0.5)
        base_h = Hh * (0.72 + 0.28 * min(1.0, u * 2.4))
        gh = (Hr - Hh) * (0.3 + 0.7 * sin(pi * (u - 0.30) / 0.42) ** 0.35)
        sec = []
        ns = 10
        for k in range(ns):
            a = 2 * pi * k / ns
            px = (wq / 2 - 0.16) * (1 if cos(a) >= 0 else -1) + cos(a) * 0.16
            pz = base_h + 0.12 + gh * (sin(a) * 0.5 + 0.5)
            sec.append((px, y, pz))
        glass_secs.append(sec)
    soup.loft("car_glass", glass_secs, close=True, smooth=True)
    # wheels
    for wy in (-L * 0.31, L * 0.31):
        for wx in (-W / 2 + 0.05, W / 2 - 0.05):
            add_wheel(soup, wx, wy, 0.335, 0.335, 0.18)
    # bumpers, lights, grille
    soup.box("chrome", 0, L / 2 + 0.02, 0.48, W * 0.88, 0.16, 0.14, ch=0.05)
    soup.box("chrome", 0, -L / 2 - 0.02, 0.48, W * 0.88, 0.16, 0.14, ch=0.05)
    for sx in (-1, 1):
        soup.box("head_wht", sx * W * 0.32, L / 2 + 0.03, Hh * 0.62, 0.22, 0.10,
                 0.14, ch=0.04)
        soup.box("tail_red", sx * W * 0.32, -L / 2 - 0.03, Hh * 0.66, 0.24, 0.08,
                 0.14, ch=0.04)
    soup.box("car_dark_pl", 0, L / 2 - 0.02, Hh * 0.45, W * 0.55, 0.10, 0.22, ch=0.02)
    for sx in (-1, 1):
        soup.box("car_dark_pl", sx * (W / 2 + 0.06), L * 0.22, Hr - 0.12, 0.05,
                 0.10, 0.18, ch=0.02)


cars = Soup("Cars")
park_right = [-34, -21.5, -3.5, 9.0, 26.5, 44.0, 60.0, 75.5, 92.0, 110.0,
              128.0, 143.0, 166.0, 184.0]
park_left = [-28.0, 14.5, 55.0, 99.0, 139.0, 178.0]
car_i = 0
for py in park_right:
    if chance(0.14):
        continue
    if CROSS_Y0 - 3 < py < CROSS_Y1 + 3:
        continue
    kind = rc(["sedan", "sedan", "suv", "hatch", "van"])
    mat = rc(list(car_paints.keys()))
    soup = Soup("Car%d" % car_i)
    car(soup, mat, kind=kind)
    ob = soup.obj("Car%d" % car_i)
    ob.location = (rr(4.65, 5.0), py + rr(-0.4, 0.4), 0)
    ob.rotation_euler = (0, 0, pi + rr(-0.04, 0.04))
    car_i += 1
for py in park_left:
    if chance(0.3):
        continue
    kind = rc(["sedan", "suv", "hatch"])
    mat = rc(list(car_paints.keys()))
    soup = Soup("Car%d" % car_i)
    car(soup, mat, kind=kind)
    ob = soup.obj("Car%d" % car_i)
    ob.location = (rr(-4.95, -4.7), py + rr(-0.4, 0.4), 0)
    ob.rotation_euler = (0, 0, rr(-0.04, 0.04))
    car_i += 1
print("CARS parked:", car_i)

# moving oncoming car (parented to empty, animated)
mc_root = bpy.data.objects.new("MovingCar", None)
scene.collection.objects.link(mc_root)
mc = Soup("MovingCarMesh")
car(mc, "cp_red", kind="sedan")
mc_ob = mc.obj("MovingCarMesh")
mc_ob.parent = mc_root
mc_root.rotation_euler = (0, 0, pi)
try:
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
except Exception:
    pass
y_start = 172.0
speed = 8.4
for f in range(1, 308):
    t = (f - 1) / 306.0
    yy = y_start - speed * (306.0 / 30.0) * t
    mc_root.location = (-1.85, yy, 0)
    mc_root.keyframe_insert("location", frame=f)

# ----------------------------------------------------------------------------
# overhead trolley wires, poles, streetlights, props
# ----------------------------------------------------------------------------
wires = Soup("Wires")
pole_ys = list(range(-48, 200, 24))
wire_pairs = [(-4.3, -3.7), (3.7, 4.3)]
for (xa, xb) in wire_pairs:
    for xx in (xa, xb):
        pts = []
        prev_y = Y0
        for py in pole_ys + [Y1]:
            span = py - prev_y
            steps = max(2, int(span / 1.5))
            for k in range(steps):
                u = k / steps
                yy = prev_y + span * u
                zz = 6.02 - 0.22 * 4 * u * (1 - u)
                pts.append((xx, yy, zz))
            prev_y = py
        wires.tube("wire_steel", pts, 0.017, sides=5)
# span wires + hangers
for py in pole_ys:
    pts = []
    for k in range(37):
        u = k / 36
        xx = -SW_OUT + u * 2 * SW_OUT
        zz = 6.75 - 0.5 * 4 * u * (1 - u)
        pts.append((xx, py, zz))
    wires.tube("wire_steel", pts, 0.012, sides=4)
    for (xa, xb) in wire_pairs:
        for xx in (xa, xb):
            # hanger from span wire down to contact wire
            uu = (xx + SW_OUT) / (2 * SW_OUT)
            zsp = 6.75 - 0.5 * 4 * uu * (1 - uu)
            wires.tube("wire_steel", [(xx, py, zsp), (xx, py, 6.02)], 0.008,
                       sides=4)
wires_obj = wires.obj("Wires")

poles = Soup("Poles")
for py in pole_ys:
    for side in (-1, 1):
        px = side * (SW_OUT - 0.35)
        poles.tube("pole_green", [(px, py, 0.1), (px, py, 6.9)], 0.09, 0.06,
                   sides=8)
        poles.tube("pole_green", [(px, py, 6.75), (px - side * 0.1, py, 7.1)],
                   0.05, 0.03, sides=6)
poles_obj = poles.obj("Poles")

lights = Soup("Lights")
ly = -44
li = 0
while ly < 200:
    side = 1 if li % 2 == 0 else -1
    px = side * 9.0
    pts = [(px, ly, 0.1), (px, ly, 5.6)]
    lights.tube("pole_green", pts, 0.075, 0.05, sides=8)
    # gooseneck arm toward street
    arm = []
    for k in range(9):
        u = k / 8
        a = radians(90 * u)
        arm.append((px - side * (0.9 - 0.9 * cos(a)), ly,
                    5.6 + 1.15 * sin(a) - 0.0))
    lights.tube("pole_green", arm, 0.045, 0.035, sides=6)
    hx = px - side * 1.75
    lights.sphere_blob("lamp_glass", (hx, ly, 6.62), 0.16, wobble=0.03,
                       rings=8, segs=12)
    lights.tube("pole_green", [(hx, ly, 6.70), (hx, ly, 6.78)], 0.10, 0.10,
                sides=10)
    ly += rr(24, 29)
    li += 1
lights_obj = lights.obj("Lights")

props = Soup("Props")
# hydrant
hy_y = 16.0
props.tube("hydrant", [(8.9, hy_y, 0.14), (8.9, hy_y, 0.62)], 0.11, 0.09, sides=10)
props.sphere_blob("hydrant", (8.9, hy_y, 0.66), 0.10, wobble=0.05, rings=6, segs=8)
props.tube("hydrant", [(8.62, hy_y, 0.42), (9.18, hy_y, 0.42)], 0.045, sides=6)
# trash cans
for ty_, side in [(34.0, 1), (76.0, -1), (122.0, 1)]:
    props.tube("pole_green", [(side * 8.8, ty_, 0.14), (side * 8.8, ty_, 0.78)],
               0.30, 0.28, sides=12)
props_obj = props.obj("Props")
print("WIRES/PROPS built")

# ----------------------------------------------------------------------------
# cable car (hero) — local coords, front +Y, origin at track center on ground
# ----------------------------------------------------------------------------
tram_root = bpy.data.objects.new("TramRoot", None)
scene.collection.objects.link(tram_root)

BL, BW = 8.2, 2.44          # body length / width
FL = 0.62                    # deck height
EAVE = 3.20                  # eaves height
CROWN = 3.60                 # roof crown
WAIST = 1.28                 # window sill
WHEAD = 2.36                 # window head
CLOSED_Y0, CLOSED_Y1 = -1.35, 3.05   # closed section extent
OPEN_Y0, OPEN_Y1 = -3.72, CLOSED_Y0  # open section
FRONT_PLAT = (CLOSED_Y1, BL / 2)     # front platform
REAR_PLAT = (-BL / 2, OPEN_Y0)
TRUCK_YS = (1.85, -1.85)
WHEEL_R = 0.38
WHEEL_Z = rail_top + WHEEL_R

ts = Soup("TramBody")       # flat painted panels etc
tsm = Soup("TramSmooth")    # smooth lofted parts (roof)
tgl = Soup("TramGlass")
tuc = Soup("TramUnder")
ttx = Soup("TramText")

# --- undercarriage ---
for ty_ in TRUCK_YS:
    # wheels at gauge
    for wx in (-GAUGE / 2, GAUGE / 2):
        add_wheel(tuc, wx, ty_, WHEEL_Z, WHEEL_R, 0.125, n=20,
                  tire="tram_steel", rim="tram_steel", rim_r=0.42)
    # axle
    tuc.tube("tram_steel", [(-GAUGE / 2, ty_, WHEEL_Z), (GAUGE / 2, ty_, WHEEL_Z)],
             0.055, sides=8)
    # truck bolster
    tuc.box("tram_steel", 0, ty_, 0.40, 1.55, 1.35, 0.20, ch=0.02)
    tuc.box("tram_steel", 0, ty_, 0.29, 1.7, 1.6, 0.10, ch=0.015)
    # brake shoe
    tuc.box("tram_steel", 0, ty_ + 0.55, 0.20, 0.5, 0.16, 0.22, ch=0.02)
# central sill
tuc.box("tram_steel", 0, 0, 0.45, 0.42, BL - 0.3, 0.28, ch=0.02)
# grip apparatus (front)
tuc.box("tram_steel", 0, 2.45, 0.18, 0.36, 1.1, 0.30, ch=0.02)
# end sills
tuc.box("tram_steel", 0, BL / 2 - 0.35, 0.45, 2.0, 0.6, 0.26, ch=0.02)
tuc.box("tram_steel", 0, -BL / 2 + 0.35, 0.45, 2.0, 0.6, 0.26, ch=0.02)

# --- deck floors ---
def deck(mat, y0, y1):
    n = int((y1 - y0) / 0.30)
    for k in range(n):
        yy = y0 + (y1 - y0) * (k + 0.5) / n
        ts.box(mat, 0, yy, FL - 0.025, BW - 0.06, (y1 - y0) / n - 0.012, 0.05,
               ch=0.006)


deck("tram_floor", REAR_PLAT[0], OPEN_Y0)
deck("tram_floor", OPEN_Y0, CLOSED_Y1)
deck("tram_floor", CLOSED_Y1, FRONT_PLAT[1])

# --- lower body panels (burgundy) + skirt ---
for sx in (-1, 1):
    ts.box("tram_burgundy", sx * (BW / 2 - 0.025), (OPEN_Y1 + CLOSED_Y1) / 2,
           (FL + 1.30) / 2 - 0.01, 0.05, CLOSED_Y1 - OPEN_Y1, 1.30 - FL + 0.02,
           ch=0.008)
    ts.box("tram_burgundy", sx * (BW / 2 - 0.025), (OPEN_Y0 + OPEN_Y1) / 2,
           (FL + 1.06) / 2, 0.05, OPEN_Y1 - OPEN_Y0, 1.06 - FL, ch=0.008)
# skirts
ts.box("tram_burgundy", BW / 2 - 0.02, (CLOSED_Y1 + BL / 2) / 2, (0.40 + FL) / 2,
       0.03, BL / 2 - CLOSED_Y1, FL - 0.40, ch=0.006)
ts.box("tram_burgundy", -BW / 2 + 0.02, (CLOSED_Y1 + BL / 2) / 2, (0.40 + FL) / 2,
       0.03, BL / 2 - CLOSED_Y1, FL - 0.40, ch=0.006)
ts.box("tram_burgundy", BW / 2 - 0.02, (REAR_PLAT[0] + OPEN_Y0) / 2, (0.40 + FL) / 2,
       0.03, OPEN_Y0 - REAR_PLAT[0], FL - 0.40, ch=0.006)
ts.box("tram_burgundy", -BW / 2 + 0.02, (REAR_PLAT[0] + OPEN_Y0) / 2, (0.40 + FL) / 2,
       0.03, OPEN_Y0 - REAR_PLAT[0], FL - 0.40, ch=0.006)
ts.box("tram_burgundy", BW / 2 - 0.02, (OPEN_Y0 + OPEN_Y1) / 2 + 0.0, 0.51, 0.03,
       OPEN_Y1 - OPEN_Y0, 0.22, ch=0.006)
ts.box("tram_burgundy", -BW / 2 + 0.02, (OPEN_Y0 + OPEN_Y1) / 2 + 0.0, 0.51, 0.03,
       OPEN_Y1 - OPEN_Y0, 0.22, ch=0.006)

# --- waist rail / lower panel band across closed section ---
ts.box("tram_cream", BW / 2 - 0.03, (OPEN_Y1 + CLOSED_Y1) / 2, WAIST - 0.03, 0.06,
       CLOSED_Y1 - OPEN_Y1, 0.08, ch=0.006)
ts.box("tram_cream", -BW / 2 + 0.03, (OPEN_Y1 + CLOSED_Y1) / 2, WAIST - 0.03, 0.06,
       CLOSED_Y1 - OPEN_Y1, 0.08, ch=0.006)
ts.box("tram_burgundy", BW / 2 - 0.025, (OPEN_Y1 + CLOSED_Y1) / 2, WAIST - 0.10,
       0.05, CLOSED_Y1 - OPEN_Y1, 0.06, ch=0.005)
ts.box("tram_burgundy", -BW / 2 + 0.025, (OPEN_Y1 + CLOSED_Y1) / 2, WAIST - 0.10,
       0.05, CLOSED_Y1 - OPEN_Y1, 0.06, ch=0.005)

# --- upper panels with windows (closed section) ---
def side_upper(sx):
    """upper cream panel with window holes on side sx"""
    y0, y1 = OPEN_Y1, CLOSED_Y1
    panel_h = EAVE - WHEAD
    # strips: above windows (WHEAD..EAVE), below handled by waist already; mullions
    ts.box("tram_cream", sx * (BW / 2 - 0.03), (y0 + y1) / 2, (WHEAD + EAVE) / 2,
           0.06, y1 - y0, panel_h, ch=0.006)
    # windows: 4 per side
    n_w = 4
    margin = 0.30
    span = (y1 - y0) - 2 * margin
    step = span / n_w
    ww = step - 0.24
    for k in range(n_w):
        yy = y0 + margin + step * (k + 0.5)
        yc0, yc1 = yy - ww / 2, yy + ww / 2
        wh = WHEAD - WAIST
        # glass
        tgl.box("tram_glass", sx * (BW / 2 - 0.055), yy, (WAIST + WHEAD) / 2, 0.012,
                ww, wh, ch=0)
        # sash frame (cream)
        for sgn in (-1, 1):
            ts.box("tram_cream", sx * (BW / 2 - 0.045), yy + sgn * (ww / 2 + 0.03),
                   (WAIST + WHEAD) / 2, 0.04, 0.06, wh + 0.06, ch=0.004)
        ts.box("tram_cream", sx * (BW / 2 - 0.045), yy, WHEAD + 0.03, 0.04,
               ww + 0.12, 0.06, ch=0.004)
        ts.box("tram_cream", sx * (BW / 2 - 0.045), yy, WAIST - 0.03, 0.04,
               ww + 0.12, 0.06, ch=0.004)
        ts.box("tram_cream", sx * (BW / 2 - 0.045), yy, (WAIST + WHEAD) / 2, 0.04,
               0.035, wh, ch=0.004)
        ts.box("tram_cream", sx * (BW / 2 - 0.045), yy, (WAIST + WHEAD) / 2 + wh * 0.28,
               0.042, ww, 0.045, ch=0.003)
        # interior wall behind window
        tgl.box("tram_ceiling", sx * (BW / 2 - 0.16), yy, (WAIST + WHEAD) / 2, 0.02,
                ww + 0.1, wh + 0.1, ch=0)


side_upper(1)
side_upper(-1)

# --- open section grab rail + stanchions ---
rail_z = 1.22
for sx in (-1, 1):
    ts.box("tram_burgundy", sx * (BW / 2 - 0.05), (OPEN_Y0 + OPEN_Y1) / 2,
           (FL + 1.06) / 2, 0.10, OPEN_Y1 - OPEN_Y0, 1.06 - FL, ch=0.008)
    # brass top rail
    ts.tube("brass", [(sx * (BW / 2 - 0.05), OPEN_Y0, rail_z),
                      (sx * (BW / 2 - 0.05), OPEN_Y1, rail_z)], 0.026, sides=8)
    ts.tube("brass", [(sx * (BW / 2 - 0.05), OPEN_Y0, rail_z),
                      (sx * (BW / 2 - 0.02), REAR_PLAT[0] + 0.25, rail_z)], 0.026,
            sides=8)
    # stanchions
    for yy in (OPEN_Y0 + 0.25, (OPEN_Y0 + OPEN_Y1) / 2, OPEN_Y1 - 0.25):
        ts.tube("brass", [(sx * (BW / 2 - 0.07), yy, FL),
                          (sx * (BW / 2 - 0.07), yy, EAVE - 0.12)], 0.024, sides=8)
# benches in open section
def bench(y0, y1, sx):
    n = int((y1 - y0) / 0.55)
    for k in range(n):
        yy = y0 + (y1 - y0) * (k + 0.5) / n
        ts.box("tram_bench", sx * (BW / 2 - 0.30), yy, 0.90, 0.40,
               (y1 - y0) / n - 0.02, 0.06, ch=0.008)
        ts.box("tram_bench", sx * (BW / 2 - 0.16), yy, 1.16, 0.07,
               (y1 - y0) / n - 0.02, 0.42, ch=0.008,
               pitch=-radians(8) * sx)


bench(OPEN_Y0 + 0.15, OPEN_Y1 - 0.15, 1)
bench(OPEN_Y0 + 0.15, OPEN_Y1 - 0.15, -1)

# --- rear platform wall + trail brake ---
ts.box("tram_burgundy", -0.85, REAR_PLAT[0] + 0.08, 1.55, 0.7, 0.06, 1.6, ch=0.008)
ts.box("tram_burgundy", 0.85, REAR_PLAT[0] + 0.08, 1.55, 0.7, 0.06, 1.6, ch=0.008)
ts.box("tram_cream", 0, REAR_PLAT[0] + 0.08, 2.42, BW - 0.3, 0.06, 0.36, ch=0.008)
# trail brake lever
ts.tube("tram_wood", [(-0.55, REAR_PLAT[0] + 0.25, FL),
                      (-0.62, REAR_PLAT[0] - 0.18, 1.35)], 0.045, 0.035, sides=8)
ts.tube("brass", [(-0.62, REAR_PLAT[0] - 0.18, 1.35),
                  (-0.65, REAR_PLAT[0] - 0.52, 1.98)], 0.026, 0.022, sides=8)

# --- front platform: bulkhead door, headlight, bell, grip lever, fender ---
# bulkhead with door opening
ts.box("tram_cream", -0.90, CLOSED_Y1, 1.6, 0.55, 0.06, 1.9, ch=0.008)
ts.box("tram_cream", 0.90, CLOSED_Y1, 1.6, 0.55, 0.06, 1.9, ch=0.008)
ts.box("tram_cream", 0, CLOSED_Y1, 2.42, BW - 0.3, 0.06, 0.36, ch=0.008)
# front wall below windshield
ts.box("tram_burgundy", 0, BL / 2 - 0.03, (FL + WAIST - 0.1) / 2, BW - 0.08, 0.06,
       WAIST - 0.1 - FL, ch=0.008)
ts.box("tram_cream", 0, BL / 2 - 0.03, WAIST - 0.06, BW - 0.08, 0.07, 0.09,
       ch=0.006)
# windshield + frame
tgl.box("tram_glass", 0, BL / 2 - 0.05, (WAIST + WHEAD) / 2 + 0.05, BW - 0.5, 0.012,
        WHEAD - WAIST, ch=0)
ts.box("tram_cream", 0, BL / 2 - 0.045, WHEAD + 0.09, BW - 0.35, 0.06, 0.10,
       ch=0.006)
for sx in (-1, 1):
    ts.box("tram_cream", sx * (BW / 2 - 0.31), BL / 2 - 0.045,
           (WAIST + WHEAD) / 2 + 0.05, 0.06, 0.05, WHEAD - WAIST, ch=0.005)
# front gable above windshield + route board
ts.box("tram_cream", 0, BL / 2 - 0.03, (WHEAD + 0.14 + EAVE) / 2, BW - 0.35, 0.06,
       EAVE - WHEAD - 0.14, ch=0.008)
ts.box("tram_burgundy", 0, BL / 2 - 0.05, 2.62, 1.7, 0.05, 0.34, ch=0.006)
ttx.add_text("letter_cream", "POWELL & MARKET", 0.135,
             (0, BL / 2 - 0.085, 2.62), ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
             extrude=0.006)
# number boards front corners
for sx in (-1, 1):
    ts.box("tram_burgundy", sx * 0.72, BL / 2 - 0.05, 1.86, 0.34, 0.05, 0.24,
           ch=0.005)
ttx.add_text("letter_cream", "21", 0.15, (0.72, BL / 2 - 0.085, 1.86),
             ((-1, 0, 0), (0, 0, 1), (0, 1, 0)), extrude=0.006)
ttx.add_text("letter_cream", "21", 0.15, (-0.72, BL / 2 - 0.085, 1.86),
             ((-1, 0, 0), (0, 0, 1), (0, 1, 0)), extrude=0.006)
# side lettering on cream band
for sx, c1, c3 in ((1, (0, 1, 0), (1, 0, 0)), (-1, (0, -1, 0), (-1, 0, 0))):
    ttx.add_text("letter_cream", "SAN FRANCISCO MUNICIPAL RAILWAY", 0.072,
                 (sx * (BW / 2 - 0.035), (OPEN_Y1 + CLOSED_Y1) / 2, 2.42),
                 (c1, (0, 0, 1), c3), extrude=0.004)
# number on rear panel
ttx.add_text("letter_cream", "21", 0.13, (0, REAR_PLAT[0] + 0.02, 2.42),
             ((1, 0, 0), (0, 0, 1), (0, -1, 0)), extrude=0.006)
# headlight
ts.tube("headlight_chrome", [(0, BL / 2 + 0.02, 1.98), (0, BL / 2 + 0.12, 1.98)],
        0.155, 0.145, sides=14)
tgl.sphere_blob("lens_glass", (0, BL / 2 + 0.115, 1.98), 0.135, wobble=0.02,
                rings=7, segs=12)
ts.tube("brass", [(0, BL / 2 + 0.11, 1.98), (0, BL / 2 + 0.115, 1.98)], 0.15,
        0.15, sides=14)
# bell
ts.tube("brass", [(-0.55, 3.35, FL + 0.005), (-0.55, 3.35, FL + 0.02)], 0.145,
        0.145, sides=14)
ts.sphere_blob("brass", (-0.55, 3.35, FL + 0.10), 0.145, wobble=0.0, rings=6,
               segs=14)
# grip lever
ts.tube("tram_wood", [(0.15, 3.25, FL + 0.02), (0.10, 2.95, 1.85)], 0.035, 0.028,
        sides=8)
ts.sphere_blob("brass", (0.10, 2.95, 1.90), 0.045, wobble=0.0, rings=5, segs=8)
# fender (slatted, sloped)
for k in range(5):
    zz = 0.16 + k * 0.085
    yy = BL / 2 + 0.10 + k * 0.055
    ts.box("tram_wood", 0, yy, zz, BW - 0.24, 0.075, 0.055, ch=0.008,
           pitch=radians(-38))
ts.box("tram_steel", 0, BL / 2 + 0.28, 0.42, BW - 0.20, 0.05, 0.34, ch=0.01,
       pitch=radians(-38))
# rear bumper
ts.box("tram_steel", 0, REAR_PLAT[0] - 0.06, 0.42, BW - 0.24, 0.10, 0.16, ch=0.02)

# --- roof (lofted arch, full length) ---
def roof_sections():
    secs = []
    L = BL + 0.36
    n_s = 34
    n_a = 15
    for i in range(n_s):
        u = i / (n_s - 1)
        yy = -L / 2 + u * L
        endf = 1.0
        edge_drop = 0.0
        d0 = min(abs(yy - L / 2), abs(yy + L / 2))
        if d0 < 0.55:
            k = 1 - d0 / 0.55
            endf = 1 - 0.32 * k * k
            edge_drop = 0.42 * k * k
        sec = []
        for j in range(n_a):
            v = -1 + 2 * j / (n_a - 1)
            xx = (BW / 2 + 0.10) * v * endf
            zz = EAVE - edge_drop + (CROWN - EAVE) * (1 - v * v) * endf
            sec.append((xx, yy, zz))
        # return underside (thickness)
        for j in range(n_a - 1, -1, -1):
            v = -1 + 2 * j / (n_a - 1)
            xx = (BW / 2 + 0.10) * v * endf * 0.995
            zz = EAVE - edge_drop + (CROWN - EAVE) * (1 - v * v) * endf - 0.055
            sec.append((xx, yy, max(zz, WHEAD + 0.18)))
        secs.append(sec)
    return secs


tsm.loft("tram_roof", roof_sections(), close=True, smooth=True)
# roof seam strips
for k in range(1, 8):
    yy = -BL / 2 + k * (BL / 8)
    tsm.box("tram_roof", 0, yy, CROWN + 0.012, BW + 0.05, 0.05, 0.02, ch=0.004)
# eaves molding
for sx in (-1, 1):
    ts.box("tram_cream", sx * (BW / 2 + 0.06), 0, EAVE - 0.04, 0.10, BL + 0.3,
           0.09, ch=0.01)

# --- interior of closed section ---
ts.box("tram_floor", 0, (OPEN_Y1 + CLOSED_Y1) / 2, FL - 0.02, BW - 0.35,
       CLOSED_Y1 - OPEN_Y1, 0.04, ch=0)
# transverse benches
for yy in ((OPEN_Y1 + CLOSED_Y1) / 2 - 1.05, (OPEN_Y1 + CLOSED_Y1) / 2 + 1.05):
    ts.box("tram_bench", 0, yy, 0.92, BW - 0.75, 0.42, 0.06, ch=0.01)
    ts.box("tram_bench", 0, yy + 0.26, 1.22, BW - 0.75, 0.08, 0.45, ch=0.01)
# ceiling panel
ts.box("tram_ceiling", 0, (OPEN_Y1 + CLOSED_Y1) / 2, 2.48, BW - 0.45,
       CLOSED_Y1 - OPEN_Y1, 0.04, ch=0)
# interior poles
for yy in ((OPEN_Y1 + CLOSED_Y1) / 2 - 0.5, (OPEN_Y1 + CLOSED_Y1) / 2 + 0.5):
    for sx in (-1, 1):
        ts.tube("brass_worn", [(sx * 0.55, yy, FL), (sx * 0.55, yy, 2.48)], 0.02,
                sides=6)

# emit tram objects
tb = ts.obj("TramBody")
tsm_ob = tsm.obj("TramSmooth")
tg = tgl.obj("TramGlass")
tu = tuc.obj("TramUnder")
tt = ttx.obj("TramText")
for ob in (tb, tsm_ob, tg, tu, tt):
    ob.parent = tram_root

# warm interior lamps so the open rear platform glows instead of reading as a hole
for ly, lx in ((-0.4, 0.0), (4.6, 0.0)):
    int_data = bpy.data.lights.new("TramInterior", "POINT")
    int_data.energy = 22.0
    int_data.color = (1.0, 0.72, 0.42)
    int_data.shadow_soft_size = 0.45
    int_l = bpy.data.objects.new("TramInterior", int_data)
    scene.collection.objects.link(int_l)
    int_l.parent = tram_root
    int_l.location = (lx, ly, 2.35)

print("TRAM built")

# ----------------------------------------------------------------------------
# camera + animation
# ----------------------------------------------------------------------------
cam_data = bpy.data.cameras.new("Camera")
cam_data.sensor_fit = "HORIZONTAL"
cam_data.sensor_width = 36.0
cam_data.clip_start = 0.1
cam_data.clip_end = 2000.0
cam = bpy.data.objects.new("Camera", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

tram_root.location = (1.06, 35.0, 0.0)


def cam_lens(t):
    vfov = radians(52.0 - 8.0 * t)
    return 10.125 / tan(vfov / 2)


for f in range(1, 308):
    t = (f - 1) / 306.0
    loc = Vector((0.2, -2.0 + 64.0 * t, 16.0 - 7.4 * t))
    tgt = Vector((1.0, 40.0 + 64.0 * t, 6.0 - 8.0 * t))
    d = tgt - loc
    cam.location = loc
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler("XYZ")
    cam_data.lens = cam_lens(t)
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)
    cam_data.keyframe_insert("lens", frame=f)
    tram_root.location = (1.06, 35.0 + 43.0 * t, 0.0)
    tram_root.keyframe_insert("location", frame=f)

# ----------------------------------------------------------------------------
# sanity prints
# ----------------------------------------------------------------------------
def bbox_of(ob):
    import itertools
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


bpy.context.view_layer.update()
mn, mx = bbox_of(tb)
print("TRAM BODY dims: %.2f x %.2f x %.2f" % (mx.x - mn.x, mx.y - mn.y, mx.z - mn.z))
nm, nx_ = bbox_of(tu)
print("TRAM UNDER dims: %.2f x %.2f x %.2f  zmin=%.3f" % (
    nx_.x - nm.x, nx_.y - nm.y, nx_.z - nm.z, nm.z))
print("Camera lens t=0: %.2f  t=1: %.2f" % (cam_lens(0.0), cam_lens(1.0)))
print("Objects:", len(bpy.data.objects))
tot = sum(len(o.data.vertices) for o in bpy.data.objects if o.type == "MESH")
print("Total verts:", tot)

# ----------------------------------------------------------------------------
# save + optional render
# ----------------------------------------------------------------------------
scene.frame_set(1)
out_blend = os.path.join(DIR, "scene.blend")
bpy.ops.wm.save_as_mainfile(filepath=out_blend, compress=True)
print("SAVED", out_blend)

if ARGS["--render-frame"] is not None:
    fr = int(ARGS["--render-frame"])
    out = ARGS["--out"] or ("render_%d.png" % fr)
    if ARGS["--draft"]:
        scene.render.resolution_percentage = 50
        scene.cycles.samples = 32
        scene.cycles.adaptive_threshold = 0.05
        scene.cycles.adaptive_min_samples = 8
    scene.frame_set(fr)
    scene.render.filepath = os.path.abspath(out)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)
print("BUILD DONE")
