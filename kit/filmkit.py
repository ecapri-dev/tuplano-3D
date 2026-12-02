"""SIMULAB ARQUI, the film of any design built with kit/arqui.py (the same film as casas/casa1/film.py, driven by the
design's plan.py FILM block). It opens straight down on the hand-drawn colour sketch (plano_dibujo.png from
kit/plan_render.py) lying on a desk; the parts land on their own lines already in their final materials while the camera
spirals down; at 10.2 s a wave runs out from the building: the paper becomes the site, the cool studio becomes a
golden-hour sky and the lights come on. Last, a walk at eye height along FILM["route"], in through the door and on
to the last view. timeline.json records every landing, every step and the floor under each step (for kit/audio.py).

A design's film.py runs this file with HOUSE set to its folder. Run (from the project folder):
  blender -b --factory-startup -P casas/<name>/film.py -- --res 1920x1080 --samples 96 --strict [--from 0 --to 30]
          [--step 3] [--stills 0.4,6,11.8,21] [--no-render] [--sky hdri] [--sun_el 17] [--sun 5.6]
"""
import json
import math
import os
import random
import sys
import time

import bpy
from mathutils import Matrix, Quaternion, Vector

BUILD = os.path.join(HOUSE, "build.py")  # noqa: F821  (HOUSE: set by the design's film.py)
if "--" not in sys.argv:
    sys.argv.append("--")
if "--film" not in sys.argv:
    sys.argv.append("--film")
G = {"__file__": BUILD, "__name__": os.path.basename(HOUSE) + "_build"}  # noqa: F821
exec(compile(open(BUILD, encoding="utf-8").read(), BUILD, "exec"), G)
K = G["K"]
scene, OPTS, M, P = G["scene"], G["OPTS"], G["M"], G["PLAN"]
Z0, H, LOT, NAME = G["Z0"], G["H"], G["LOT"], G["NAME"]
FC = P.get("FILM", {})
t_start = time.time()

FPS = 30
OUTDIR = str(OPTS.get("out", os.path.join(os.environ.get("SIMULAB_ARQUI_OUT") or "simulab-arqui-out", NAME, "film")))
os.makedirs(OUTDIR, exist_ok=True)


def F(t):
    return 1 + int(round(t * FPS))


def T(f):
    return (f - 1) / FPS


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smoother(x):
    x = clamp(x)
    return x * x * x * (x * (6 * x - 15) + 10)


def pchip(keys, t):
    ts = [k[0] for k in keys]
    vs = [k[1] for k in keys]
    if t <= ts[0]:
        return vs[0]
    if t >= ts[-1]:
        return vs[-1]
    n = len(ts)
    d = [(vs[j + 1] - vs[j]) / (ts[j + 1] - ts[j]) for j in range(n - 1)]
    m = [0.0] * n
    for j in range(1, n - 1):
        if d[j - 1] * d[j] > 0:
            w1 = 2 * (ts[j + 1] - ts[j]) + (ts[j] - ts[j - 1])
            w2 = (ts[j + 1] - ts[j]) + 2 * (ts[j] - ts[j - 1])
            m[j] = (w1 + w2) / (w1 / d[j - 1] + w2 / d[j])
    i = max(j for j in range(n - 1) if ts[j] <= t)
    h = ts[i + 1] - ts[i]
    s = (t - ts[i]) / h
    h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
    return h00 * vs[i] + h10 * h * m[i] + h01 * vs[i + 1] + h11 * h * m[i + 1]


def look(loc, tgt, up=Vector((0, 0, 1)), roll=0.0):
    f = (tgt - loc).normalized()
    r = f.cross(up)
    if r.length < 1e-6:
        r = f.cross(Vector((0, 1, 0)))
    r.normalize()
    u = r.cross(f).normalized()
    q = Matrix((r, u, -f)).transposed().to_quaternion()
    if roll:
        q = q @ Quaternion((0, 0, 1), roll)
    return q


# ---------------------------------------------------------------- the timeline (seconds)
T_HOLD, T_DESC, T_ORBIT, T_WAVE = 0.4, 2.8, 10.0, 10.2
T_DIVE = FC.get("dive", 13.4)
# when each stage launches its first and last part: the whole building lands between 0.3 and 9.4 s
WINDOWS = {
    "footings": (0.30, 1.17), "plinth": (0.79, 1.77), "slab_floor": (1.47, 2.07), "castillos": (1.85, 2.30), "barda": (1.2, 3.0),
    "blocks": (2.15, 4.57), "lintels": (4.19, 4.72), "cadena": (4.57, 5.10), "street": (2.6, 4.2), "sidewalk": (3.4, 5.0),
    "parking": (2.4, 4.0), "stalls": (4.0, 5.2), "portal": (4.6, 5.6), "portal_floor": (4.2, 5.6), "plaster": (5.02, 6.0),
    "veneer": (5.2, 6.1), "cladding": (5.9, 7.3), "floor": (4.42, 6.0), "deck_frame": (4.72, 5.32), "deck": (5.32, 6.53),
    "pavers": (5.17, 6.68), "windows": (5.70, 6.45), "doors": (6.15, 6.60), "steps": (6.30, 6.68), "railing": (6.7, 7.4),
    "builtin": (6.45, 7.06), "rug": (6.60, 6.76), "furniture": (6.68, 7.66), "decor": (7.29, 7.81), "ceiling": (7.44, 7.74),
    "ceiling_skin": (7.66, 7.96), "planters": (6.6, 7.6), "outdoor": (7.2, 8.0), "umbrellas": (7.8, 8.4), "firepit": (7.6, 8.3),
    "awning": (8.2, 8.7), "rafters": (7.5, 8.2), "gable": (7.8, 8.5), "roof_deck": (8.0, 8.7), "portal_roof": (7.8, 8.6),
    "roof": (7.89, 8.80), "parapet": (8.50, 9.03), "roof_items": (8.88, 9.25), "signs": (8.7, 9.4), "lights_ext": (8.4, 9.2),
    "path": (8.65, 9.1), "fence": (6.38, 9.4),
}
WINDOWS.update({k: tuple(v) for k, v in FC.get("windows", {}).items()})
SITE_STAGES = {"garden", "context", "site"}
for st in sorted({st for o, st in K.PARTS} - set(WINDOWS) - SITE_STAGES):
    print("stage without a window, given 6.5-8.0 s:", st)
    WINDOWS[st] = (6.5, 8.0)
SYS = {  # the colour of each system (the counter overlay and the sound rows)
    "structure": (0.45, 0.55, 0.7), "frame": (1.0, 0.55, 0.12), "blocks": (0.95, 0.45, 0.3), "skin": (0.25, 0.85, 0.5),
    "floor": (1.0, 0.82, 0.18), "openings": (0.25, 0.75, 1.0), "furniture": (0.62, 0.42, 1.0), "roof": (0.2, 0.5, 1.0),
    "site": (1.0, 0.36, 0.55), "signs": (1.0, 0.9, 0.5),
}
STAGE_ROWS = [("cimentación", "structure", ["footings", "plinth", "slab_floor"]), ("castillos y cadenas", "frame", ["castillos", "lintels", "cadena"]),
              ("blocks", "blocks", ["blocks", "barda"]), ("aplanados y fachada", "skin", ["plaster", "ceiling_skin", "veneer", "cladding"]),
              ("pisos", "floor", ["floor"]), ("ventanas y puertas", "openings", ["windows", "doors", "steps"]),
              ("muebles", "furniture", ["builtin", "rug", "furniture", "decor", "ceiling"]),
              ("techo", "roof", ["roof", "parapet", "roof_items", "rafters", "roof_deck", "gable", "portal_roof"]),
              ("letreros", "signs", ["signs", "awning", "lights_ext"])]
_listed = {s for _, _, sts in STAGE_ROWS for s in sts}
STAGE_ROWS.append(("exterior", "site", sorted(set(WINDOWS) - _listed)))
COLORS = {st: SYS[sy] for _, sy, sts in STAGE_ROWS for st in sts}
COLORS["misc"] = (0.8, 0.8, 0.8)
SX, SY = G["SX"], G["SY"]
CEN = Vector(FC.get("cen", (SX / 2, SY / 2, 1.0)))

# ---------------------------------------------------------------- the plan on the desk (1 px = 1 cm), the building grows out of it
PLAN_IMG = str(OPTS.get("plan", "")) or next((p for p in [os.path.join(os.path.dirname(OUTDIR), "plano_dibujo.png")] +
                                               [os.path.join(HOUSE, n) for n in ("plano_dibujo.png", "plano_render.png", "plano_lote.png")] if os.path.exists(p)), None)  # noqa: F821
print("sketch:", PLAN_IMG, flush=True)
MARGIN = 2.0
PX0, PY0, PX1, PY1 = LOT[0] - MARGIN, LOT[1] - MARGIN, LOT[2] + MARGIN, LOT[3] + MARGIN
PHOTO_C = Vector(((PX0 + PX1) / 2, (PY0 + PY1) / 2, 0.0))


def sheet_mat():
    m, N, L, b = K.new_mat("plan_sheet")
    if PLAN_IMG:
        tex = N.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(PLAN_IMG, check_existing=True)
        tex.interpolation = "Cubic"
        uv = N.new("ShaderNodeTexCoord")
        L.new(uv.outputs["UV"], tex.inputs["Vector"])
        L.new(tex.outputs["Color"], b.inputs["Base Color"])
    else:
        print("no sketch yet: a blank sheet (run kit/plan_render.py first)")
        K.inp(b, "Base Color", (0.93, 0.9, 0.84, 1))
    K.inp(b, "Roughness", 0.9)
    K.inp(b, ["Specular IOR Level", "Specular"], 0.1)
    return m


Z_PAPER = 0.004 if FC.get("paper_z") is None else FC["paper_z"]
me = bpy.data.meshes.new("plan_sheet")
me.from_pydata([(PX0, PY0, Z_PAPER), (PX1, PY0, Z_PAPER), (PX1, PY1, Z_PAPER), (PX0, PY1, Z_PAPER)], [], [(0, 1, 2, 3)])
uvl = me.uv_layers.new(name="UVMap")
for poly in me.polygons:
    for li in poly.loop_indices:
        x, y, _ = me.vertices[me.loops[li].vertex_index].co
        uvl.data[li].uv = ((x - PX0) / (PX1 - PX0), (y - PY0) / (PY1 - PY0))
me.materials.append(sheet_mat())
SHEET = bpy.data.objects.new("plan_sheet", me)
scene.collection.objects.link(SHEET)
DESK_M = K.textured("desk_wood", "oak_veneer_01", 6.0, value=0.55, sat=0.8, rough=(0.4, 0.3))
K.box("desk", PHOTO_C.x - 400, PHOTO_C.x + 400, PHOTO_C.y - 400, PHOTO_C.y + 400, Z_PAPER - 0.018, Z_PAPER - 0.012, DESK_M, bevel=0)
K.PARTS.pop()
# the paper lies on the ground (FILM paper_z: just under a street that sits below the sidewalk, so the street lands on it)

# ---------------------------------------------------------------- the wave: one node group every material reads
WG = bpy.data.node_groups.new("wave", "ShaderNodeTree")
WG.interface.new_socket("alive", in_out="OUTPUT", socket_type="NodeSocketFloat")
WG.interface.new_socket("edge", in_out="OUTPUT", socket_type="NodeSocketFloat")
gn, gl = WG.nodes, WG.links
g_out = gn.new("NodeGroupOutput")
geo = gn.new("ShaderNodeNewGeometry")
dist = gn.new("ShaderNodeVectorMath")
dist.operation = "DISTANCE"
gl.new(geo.outputs["Position"], dist.inputs[0])
dist.inputs[1].default_value = CEN
R = gn.new("ShaderNodeValue")
R.outputs[0].default_value = -10.0
BAND = gn.new("ShaderNodeValue")
BAND.outputs[0].default_value = 1.6
d_r = K.math_node(gn, gl, "SUBTRACT", R.outputs[0], dist.outputs["Value"])
alive_c = gn.new("ShaderNodeMapRange")
alive_c.interpolation_type = "SMOOTHERSTEP"
gl.new(K.math_node(gn, gl, "DIVIDE", d_r, BAND.outputs[0]), alive_c.inputs["Value"])
gl.new(alive_c.outputs[0], g_out.inputs["alive"])
edge = gn.new("ShaderNodeMapRange")
edge.inputs["From Min"].default_value = 0.0
edge.inputs["From Max"].default_value = 0.35
edge.inputs["To Min"].default_value = 1.0
edge.inputs["To Max"].default_value = 0.0
gl.new(K.math_node(gn, gl, "ABSOLUTE", K.math_node(gn, gl, "DIVIDE", d_r, BAND.outputs[0])), edge.inputs["Value"])
gl.new(edge.outputs[0], g_out.inputs["edge"])
WAVE_KEYS = [(T_WAVE, -2.0), (T_WAVE + 0.7, 6.0), (T_WAVE + 1.8, 20.0), (T_WAVE + 2.8, 60.0), (T_WAVE + 4.0, 900.0)]


def R_at(t):
    ks = WAVE_KEYS
    if t <= ks[0][0]:
        return ks[0][1]
    if t >= ks[-1][0]:
        return ks[-1][1]
    i = max(j for j in range(len(ks) - 1) if ks[j][0] <= t)
    u = (t - ks[i][0]) / (ks[i + 1][0] - ks[i][0])
    a, b = ks[i][1], ks[i + 1][1]
    if i == 0:
        return a + (b - a) * smoother(u)
    return a * (b / a) ** u


def reach(dist_m):
    f = F(T_WAVE)
    while R_at(T(f)) < dist_m and f < F(T_WAVE + 4.0):
        f += 1
    return T(f)


def mats_of(objs):
    out = set()
    for o in objs:
        if o.type == "MESH":
            out |= {s.material.name for s in o.material_slots if s.material}
        if o.instance_type == "COLLECTION" and o.instance_collection:
            out |= mats_of(o.instance_collection.all_objects)
    return out


SITE_OBJS = list(G["LAWN"]) + [o for o, st in K.PARTS if st in ("garden", "context")]
SITE_MATS = {m.name for m in (M["lawn"],)} | mats_of(SITE_OBJS)
if G.get("GRASS"):
    for c in bpy.data.collections["grass_set"].children:
        SITE_MATS |= mats_of(c.all_objects)
# a material used by both a built part and the site would vanish with the site: built parts win
BUILT_MATS = mats_of([o for o, st in K.PARTS if st not in ("garden", "context") and o.type == "MESH"])
SITE_MATS -= BUILT_MATS - mats_of(list(G["LAWN"]))
PAPER_MATS = {"plan_sheet", "desk_wood"}


def output_src(m):
    out = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or next(
        (n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if not out or not out.inputs["Surface"].links:
        return None, None
    return out, out.inputs["Surface"].links[0].from_socket


def wrap(m):
    """The paper and the desk fade out with the wave; the site (ground, trees, the neighbours) fades in."""
    if not m or not m.use_nodes or m.get("wrapped"):
        return
    out, src = output_src(m)
    if src is None or (m.name not in PAPER_MATS and m.name not in SITE_MATS):
        return
    N, L = m.node_tree.nodes, m.node_tree.links
    g = N.new("ShaderNodeGroup")
    g.node_tree = WG
    mix = N.new("ShaderNodeMixShader")
    L.new(g.outputs["alive"], mix.inputs[0])
    tr = N.new("ShaderNodeBsdfTransparent")
    if m.name in PAPER_MATS:
        L.new(src, mix.inputs[1])
        L.new(tr.outputs[0], mix.inputs[2])
    else:
        L.new(tr.outputs[0], mix.inputs[1])
        L.new(src, mix.inputs[2])
    L.new(mix.outputs[0], out.inputs["Surface"])
    m["wrapped"] = True


for m in list(bpy.data.materials):
    wrap(m)
for f in range(1, F(T_WAVE + 4.3)):
    if f == 1 or F(T_WAVE - 0.2) <= f:
        R.outputs[0].default_value = R_at(T(f))
        R.outputs[0].keyframe_insert("default_value", frame=f)
BAND.outputs[0].default_value = 1.6
BAND.outputs[0].keyframe_insert("default_value", frame=F(T_WAVE + 1.8))
BAND.outputs[0].default_value = 20.0
BAND.outputs[0].keyframe_insert("default_value", frame=F(T_WAVE + 3.4))
print("materials wrapped; site materials:", len(SITE_MATS))

# ---------------------------------------------------------------- the camera: the orbit down from the sketch, then the walk
HERO_L, HERO_T, HERO_LENS = Vector(G["SHOT"]["hero"]["loc"]), Vector(G["SHOT"]["hero"]["target"]), G["SHOT"]["hero"]["lens"]
LENS0 = 50.0
H0 = max((PY1 - PY0) / 2 * LENS0 / (36.0 * 9 / 16 / 2), (PX1 - PX0) / 2 * LENS0 / (36.0 / 2)) * 1.03  # the whole sheet in frame
h_off = HERO_L - HERO_T
HERO_AZ = math.degrees(math.atan2(h_off.y, h_off.x)) % 360
HERO_D = h_off.length
HERO_EL = math.degrees(math.asin(h_off.z / HERO_D))
SC = HERO_D / 33.9  # casa1's distances, scaled to this site
AZ_END = HERO_AZ if HERO_AZ > 150 else HERO_AZ + 360
ORB = {
    "az": [(T_HOLD + 0.3, 270.0), (T_DESC, 270.0 + (AZ_END - 270.0) * 0.25), (6.0, 270.0 + (AZ_END - 270.0) * 0.6), (8.3, 270.0 + (AZ_END - 270.0) * 0.85), (T_ORBIT, AZ_END)],
    "el": [(T_HOLD + 0.2, 90.0), (T_DESC, 58.0), (6.0, 48.0), (8.3, 42.0 if HERO_EL < 42 else HERO_EL + 2), (T_ORBIT, HERO_EL)],
    "logd": [(T_HOLD, math.log(H0)), (T_DESC, math.log(42.0 * SC)), (6.0, math.log(36.0 * SC)), (8.3, math.log(33.0 * SC)), (T_ORBIT, math.log(HERO_D))],
    "loglens": [(T_HOLD, math.log(LENS0)), (T_DESC, math.log(32.0)), (T_ORBIT, math.log(HERO_LENS))],
}


def orbit(t):
    if t <= T_DESC:
        tgt = PHOTO_C.lerp(CEN, smoother((t - T_HOLD) / (T_DESC - T_HOLD)))
    else:
        tgt = CEN.lerp(HERO_T, smoother((t - T_DESC) / (T_ORBIT - T_DESC)))
    d_, lens = math.exp(pchip(ORB["logd"], t)), math.exp(pchip(ORB["loglens"], t))
    el, az = pchip(ORB["el"], t), pchip(ORB["az"], t)
    a, e = math.radians(az), math.radians(el)
    if el > 89.95:
        loc = Vector((tgt.x, tgt.y, tgt.z + d_))
        return loc, look(loc, tgt, Vector((0, 1, 0))), lens
    loc = tgt + Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))) * d_
    up = Vector((0, 1, 0)).lerp(Vector((0, 0, 1)), smoother(clamp((90.0 - el) / 25.0)))
    return loc, look(loc, tgt, up), lens


def catmull(pts, n=40):
    P_ = [Vector(p) for p in pts]
    P_ = [P_[0] * 2 - P_[1]] + P_ + [P_[-1] * 2 - P_[-2]]
    out = []
    for i in range(1, len(P_) - 2):
        p0, p1, p2, p3 = P_[i - 1], P_[i], P_[i + 1], P_[i + 2]
        t0 = 0.0
        t1 = t0 + max((p1 - p0).length ** 0.5, 1e-4)
        t2 = t1 + max((p2 - p1).length ** 0.5, 1e-4)
        t3 = t2 + max((p3 - p2).length ** 0.5, 1e-4)
        for k in range(n):
            t = t1 + (t2 - t1) * k / n
            a1 = p0 * ((t1 - t) / (t1 - t0)) + p1 * ((t - t0) / (t1 - t0))
            a2 = p1 * ((t2 - t) / (t2 - t1)) + p2 * ((t - t1) / (t2 - t1))
            a3 = p2 * ((t3 - t) / (t3 - t2)) + p3 * ((t - t2) / (t3 - t2))
            b1 = a1 * ((t2 - t) / (t2 - t0)) + a2 * ((t - t0) / (t2 - t0))
            b2 = a2 * ((t3 - t) / (t3 - t1)) + a3 * ((t - t1) / (t3 - t1))
            out.append(b1 * ((t2 - t) / (t2 - t1)) + b2 * ((t - t1) / (t2 - t1)))
    out.append(P_[-2])
    return out


class Path:
    def __init__(self, pts):
        self.p = catmull(pts)
        self.c = [0.0]
        for a, b in zip(self.p, self.p[1:]):
            self.c.append(self.c[-1] + (b - a).length)
        self.L = self.c[-1]

    def at(self, s):
        s = clamp(s, 0.0, self.L)
        lo, hi = 0, len(self.c) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if self.c[mid] <= s:
                lo = mid
            else:
                hi = mid
        seg = self.c[hi] - self.c[lo]
        return self.p[lo].lerp(self.p[hi], (s - self.c[lo]) / seg if seg > 0 else 0.0)

    def nearest(self, xy):
        i = min(range(len(self.p)), key=lambda i: (self.p[i].xy - Vector(xy)).length)
        return self.c[i]


SKIP_MATS = {"glass", "water", "hoja_vidrio"}


def ground_at(x, y, z_from=None):
    """The floor under (x, y): a ray down from just under any ceiling (glass and the paper ignored)."""
    dgv = bpy.context.evaluated_depsgraph_get()
    o_ = Vector((x, y, (Z0 + 1.3) if z_from is None else z_from))
    for _ in range(6):
        ok, p_, _n, _i, ob, _m = scene.ray_cast(dgv, o_, Vector((0, 0, -1)), distance=8.0)
        if not ok:
            return 0.0
        mat = ob.active_material.name if ob and ob.active_material else ""
        if mat not in SKIP_MATS and ob is not SHEET:
            return p_.z
        o_ = p_ - Vector((0, 0, 0.01))
    return 0.0


EYE = 1.6
DRIFT_L = HERO_L + (HERO_T - HERO_L).normalized() * 3.0
ROUTE = [DRIFT_L]
for p in FC["route"]:
    ROUTE.append(Vector(p) if len(p) == 3 else Vector((p[0], p[1], ground_at(p[0], p[1]) + EYE)))
ROUTE_PATH = Path(ROUTE)
DOOR = Vector(FC["door"])
S_DOOR = ROUTE_PATH.nearest(DOOR)
# the dive ends where the walk starts on foot (the door, or FILM walk_from: a sidewalk before an arcade)
S_W0 = ROUTE_PATH.nearest(FC["walk_from"]) if FC.get("walk_from") else S_DOOR
WALK_V = float(OPTS.get("walk_v", FC.get("walk_v", 1.3)))
T_W0 = FC.get("t_door", T_DIVE + max(3.2, min(4.6, (S_W0 - 3.4) / 6.0 + 1.4)))
S_KEYS = [(T_DIVE, 0.0), (T_W0 - 1.4, S_W0 - 3.4), (T_W0, S_W0)]
_walk_t = (ROUTE_PATH.L - S_W0 - 1.0) / WALK_V
for _k in range(1, 6):
    S_KEYS.append((T_W0 + _walk_t * _k / 5, S_W0 + (ROUTE_PATH.L - S_W0 - 1.0) * _k / 5))
S_KEYS.append((S_KEYS[-1][0] + 1.6, ROUTE_PATH.L))
T_WALK_END = S_KEYS[-1][0]
T_DOOR = T_W0 + max(0.0, S_DOOR - S_W0) / WALK_V  # crossing the threshold
T_END = float(OPTS.get("end", T_WALK_END + FC.get("tail", 2.2)))
NF = int(round(T_END * FPS))
END_LOOK = Vector(FC["end_look"])
DOOR_LOOK = Vector(FC.get("door_look", (DOOR.x, DOOR.y + 1.5, Z0 + 1.3)))
LENS_IN = float(OPTS.get("lens_in", FC.get("lens_in", 20.0)))
STEP_LEN = 0.68


def walk(t):
    s = pchip(S_KEYS, t)
    loc = ROUTE_PATH.at(s)
    ahead = ROUTE_PATH.at(s + 2.2) if s + 2.2 <= ROUTE_PATH.L else ROUTE_PATH.at(ROUTE_PATH.L) + (ROUTE_PATH.at(ROUTE_PATH.L) - ROUTE_PATH.at(ROUTE_PATH.L - 0.5)).normalized() * (s + 2.2 - ROUTE_PATH.L)
    ahead.z = loc.z - 0.25
    x = (t - T_DIVE) / (T_W0 - T_DIVE)
    door_view = HERO_T.lerp(DOOR_LOOK, smoother(x / 0.7))
    tgt = door_view.lerp(ahead, smoother((x - 0.75) / 0.25))
    tgt = tgt.lerp(END_LOOK, smoother((t - (T_WALK_END - FC.get("turn", 2.6))) / FC.get("turn", 2.6) * 0.92))
    lens = HERO_LENS + (LENS_IN - HERO_LENS) * smoother(x * 1.3)
    return loc, tgt, lens


def gait(t):
    s = pchip(S_KEYS, min(t, T_WALK_END))
    v = (pchip(S_KEYS, min(t + 0.05, T_WALK_END)) - pchip(S_KEYS, min(t - 0.05, T_WALK_END))) / 0.1
    on_foot = smoother((s - (S_W0 - 3.2)) / 1.2)
    return on_foot * clamp(v / 0.9), s / STEP_LEN * math.pi, v


def wobble(t, seed):
    return sum(math.sin(t * f + seed * p) * a for f, p, a in ((0.71, 1.3, 0.5), (1.37, 2.9, 0.3), (2.3, 4.1, 0.2)))


def cam_at(t):
    if t <= T_ORBIT:
        return orbit(t)
    if t <= T_DIVE:
        k = smoother((t - T_ORBIT) / (T_DIVE - T_ORBIT))
        loc = HERO_L.lerp(DRIFT_L, k)
        return loc, look(loc, HERO_T), HERO_LENS
    loc, tgt, lens = walk(min(t, T_WALK_END))
    w, ph, _ = gait(t)
    fwd = (tgt - loc)
    fwd.z = 0
    fwd = fwd.normalized() if fwd.length > 1e-4 else Vector((0, 1, 0))
    right = fwd.cross(Vector((0, 0, 1)))
    bob = Vector((0, 0, 0.02 * (0.5 - 0.5 * math.cos(2 * ph)) - 0.01)) + right * (0.012 * math.sin(ph))
    hand = Vector((wobble(t, 1), wobble(t, 2), wobble(t, 3) * 0.6)) * 0.006 * smoother((t - T_DIVE) / 2.0)
    loc = loc + bob * w + hand
    tgt = tgt + bob * w * 0.4 + Vector((0, 0, 0.012 * math.sin(2 * ph + 0.6))) * w
    roll = math.radians(0.45 * math.sin(ph) * w + 0.15 * wobble(t, 4))
    return loc, look(loc, tgt, roll=roll), lens


cd = bpy.data.cameras.new("film_cam")
cd.sensor_width = 36
cd.clip_start = 0.04
cd.clip_end = 3000
cam = bpy.data.objects.new("film_cam", cd)
scene.collection.objects.link(cam)
cam.rotation_mode = "QUATERNION"
scene.camera = cam
prev = None
for f in range(1, NF + 1):
    loc, q, lens = cam_at(T(f))
    if prev is not None and prev.dot(q) < 0:
        q = -q
    prev = q
    cam.location = loc
    cam.rotation_quaternion = q
    cd.lens = lens
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_quaternion", frame=f)
    cd.keyframe_insert("lens", frame=f)
print(f"camera: sheet {PX1 - PX0:.1f} x {PY1 - PY0:.1f} m, route {ROUTE_PATH.L:.1f} m, door at {S_DOOR:.1f} m, film {T_END:.1f} s")


def hit_dist(loc, q):
    dgv = bpy.context.evaluated_depsgraph_get()
    d = (q @ Vector((0, 0, -1))).normalized()
    o_, travelled = loc.copy(), 0.0
    for _ in range(4):
        ok, p_, _n, _i, ob, _m = scene.ray_cast(dgv, o_, d, distance=60.0)
        if not ok:
            return 25.0
        travelled += (p_ - o_).length
        mat = ob.active_material.name if ob and ob.active_material else ""
        if mat not in SKIP_MATS:
            return travelled
        o_ = p_ + d * 0.01
    return travelled


cd.dof.use_dof = not OPTS.get("nodof")
F_IN = float(OPTS.get("fstop", 2.4))
raw = {}
for f in range(F(T_DIVE), NF + 1):
    cam.location, cam.rotation_quaternion = cam_at(T(f))[:2]
    raw[f] = hit_dist(cam.location.copy(), cam.rotation_quaternion.copy())
for f in range(1, NF + 1):
    if f < F(T_DIVE):
        dist_, fs = 40.0, 22.0
    else:
        win = sorted(raw[g] for g in range(max(F(T_DIVE), f - 5), min(NF, f + 5) + 1))
        mid = win[len(win) // 4: 3 * len(win) // 4 + 1]
        dist_ = math.exp(sum(math.log(max(0.6, x)) for x in mid) / len(mid))
        fs = 22.0 + (F_IN - 22.0) * smoother((T(f) - (min(T_DOOR, T_W0 + 1.0) - 1.6)) / 1.4)
    cd.dof.focus_distance = dist_
    cd.dof.aperture_fstop = fs
    cd.dof.keyframe_insert("focus_distance", frame=f)
    cd.dof.keyframe_insert("aperture_fstop", frame=f)

# the footsteps for the score, and what each step lands on (the floor material under the camera)
FLOOR_SOUND = {"tile": "tile", "tile_bath": "tile", "tile_white": "tile", "tile_black": "tile", "marble": "tile", "polished_concrete": "tile",
               "plank": "wood", "deck": "wood", "pine": "wood", "paver": "stone", "sidewalk": "stone", "curb": "stone", "asphalt": "stone",
               "laja": "stone", "gravel": "gravel", "lawn": "grass", "terrain": "grass"}


def floor_sound(x, y, z):
    dgv = bpy.context.evaluated_depsgraph_get()
    o_ = Vector((x, y, z - 1.0))
    for _ in range(6):
        ok, p_, _n, _i, ob, _m = scene.ray_cast(dgv, o_, Vector((0, 0, -1)), distance=3.0)
        if not ok:
            return "stone"
        mat = ob.active_material.name if ob and ob.active_material else ""
        if mat in FLOOR_SOUND:
            return FLOOR_SOUND[mat]
        if mat.startswith("ground"):
            return "stone"
        if mat not in SKIP_MATS and ob is not SHEET and not mat.startswith(("rug", "plan_sheet")):
            return "tile"
        o_ = p_ - Vector((0, 0, 0.01))
    return "stone"


STEPS, SURF, k_prev = [], [], None
for f in range(F(T_DIVE), F(T_WALK_END) + 1):
    w_, ph_, _ = gait(T(f))
    k_ = int(ph_ // math.pi)
    if k_prev is not None and k_ != k_prev and w_ > 0.3:
        STEPS.append(round(T(f), 3))
        loc_ = cam_at(T(f))[0]
        SURF.append(floor_sound(loc_.x, loc_.y, loc_.z))
    k_prev = k_
inside = [t for t, s in zip(STEPS, SURF) if t >= T_DOOR]
T_DECK = FC.get("t_deck", T_WALK_END + 5.0)
print(f"walk: {len(STEPS)} steps on {sorted(set(SURF))}, door at {T_DOOR:.2f} s, walk ends {T_WALK_END:.2f} s")

# ---------------------------------------------------------------- the build
rng = random.Random(26)
PARTS = [(o, st) for o, st in K.PARTS if o.type != "LIGHT" and o.name in bpy.data.objects and st in WINDOWS]
t_bake = time.time()
dg = bpy.context.evaluated_depsgraph_get()
n_baked = 0
for o, st in PARTS:
    if o.type == "MESH" and o.modifiers:
        me_new = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        old = o.data
        o.modifiers.clear()
        o.data = me_new
        if old.users == 0:
            bpy.data.meshes.remove(old)
        n_baked += 1
print(f"baked {n_baked} bevels in {time.time() - t_bake:.1f} s")
groups = {}
for o, st in PARTS:
    groups.setdefault(st, []).append(o)
print({k: len(v) for k, v in groups.items()})


def ang(o, c=None):
    c = c or CEN
    return math.atan2(o.location.y - c.y, o.location.x - c.x)


def order_key(st):
    if st in ("blocks", "plinth", "barda"):
        return lambda o: round(o.location.z / 0.2) * 10.0 + (ang(o) + math.pi) * 1.2 + rng.uniform(-0.15, 0.15)
    if st in ("fence", "cladding", "signs"):
        return lambda o: o.location.x * 0.5 + (ang(o) + math.pi) * 0.3 + rng.uniform(-0.01, 0.01) if st == "signs" else (ang(o) + math.pi * 0.5) % (2 * math.pi) + rng.uniform(-0.01, 0.01)
    if st in ("deck", "floor", "pavers", "portal_floor", "sidewalk", "street", "parking", "roof_deck"):
        return lambda o: o.location.y * 1.0 + o.location.x * 0.15 + rng.uniform(-0.4, 0.4)
    if st in ("footings", "castillos", "cadena", "roof", "parapet", "plaster", "rafters", "veneer"):
        return lambda o: (ang(o) + math.pi) + o.location.z * 0.5 + rng.uniform(-0.25, 0.25)
    return lambda o: o.location.x + o.location.y + rng.uniform(-2.0, 2.0)


def offset_for(st, o):
    if st in ("footings", "slab_floor"):
        return Vector((0, 0, -2.0)) + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * 0.3, 0.05
    if st in ("blocks", "plinth", "barda"):
        return Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), rng.uniform(1.2, 2.2))), 0.04
    if st in ("plaster", "veneer", "cladding"):
        r = Vector((o.location.x - CEN.x, o.location.y - CEN.y, 0))
        r = r.normalized() if r.length > 0.1 else Vector((1, 0, 0))
        return r * rng.uniform(3, 6) + Vector((0, 0, rng.uniform(1, 3))), 0.06
    if st in ("street", "parking", "sidewalk", "stalls"):
        return Vector((0, 0, rng.uniform(2.0, 3.5))), 0.03
    if st in ("fence", "signs"):
        return Vector((0, -rng.uniform(1.0, 2.0) if st == "signs" else 0, rng.uniform(2.5, 4.0))), 0.15
    h = rng.uniform(5, 10) if st not in ("roof", "parapet", "roof_deck", "rafters") else rng.uniform(4, 7)
    side = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * rng.uniform(0.3, 2.0)
    return Vector((0, 0, h)) + side, (0.25 if st in ("furniture", "decor", "outdoor", "umbrellas") else 0.08)


def back(u, s=1.2):
    return 1 + (s + 1) * (u - 1) ** 3 + s * (u - 1) ** 2


def pop(o, t0, dur, base=None):
    rest_l, rest_s = o.location.copy(), o.scale.copy()
    b = Vector(base) if base is not None else rest_l
    off = rest_l - b
    o.scale = (0, 0, 0)
    o.location = b
    o.keyframe_insert("scale", frame=max(1, F(t0) - 1))
    o.keyframe_insert("location", frame=max(1, F(t0) - 1))
    for f in range(F(t0), F(t0 + dur) + 1):
        k = back(clamp((T(f) - t0) / dur), 0.9)
        o.scale = (rest_s.x * k, rest_s.y * k, rest_s.z * k)
        o.location = b + off * k
        o.keyframe_insert("scale", frame=f)
        o.keyframe_insert("location", frame=f)
    o.location, o.scale = rest_l, rest_s


events = []
t_key = time.time()
for st, objs in groups.items():
    a, b = WINDOWS[st]
    flyers = [o for o in objs if o.type == "MESH"]
    growers = [o for o in objs if o not in flyers]
    flyers.sort(key=order_key(st))
    n = len(flyers)
    fast = st in ("blocks", "fence", "floor", "pavers", "deck", "plinth", "cladding", "barda", "portal_floor", "sidewalk", "roof_deck")
    for i, o in enumerate(flyers):
        ts = a + (b - a) * i / max(1, n - 1) + rng.uniform(-0.03, 0.03)
        small = max(o.dimensions) < 0.45
        dur = (0.32 if fast else 0.45 if small else 0.7) + rng.random() * (0.12 if fast else 0.25)
        off, tumble = offset_for(st, o)
        rest_l, rest_r, rest_s = o.location.copy(), o.rotation_euler.copy(), o.scale.copy()
        land = ts + dur
        axis = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
        spin = axis * tumble * rng.uniform(1.0, 6.0)
        f0, f1 = F(ts), F(land)
        o.scale = (0, 0, 0)
        o.location = rest_l + off
        o.keyframe_insert("scale", frame=max(1, f0 - 1))
        o.keyframe_insert("location", frame=max(1, f0 - 1))
        o.rotation_mode = "XYZ" if o.rotation_mode == "QUATERNION" else o.rotation_mode
        for f in range(f0, f1 + 1):
            u = clamp((T(f) - ts) / dur)
            w = 1 - back(u, 0.6 if fast else 0.9)
            o.location = rest_l + off * w
            o.rotation_euler = (rest_r.x + spin.x * w, rest_r.y + spin.y * w, rest_r.z + spin.z * w)
            k = 0.4 + 0.6 * clamp(u * 3)
            o.scale = (rest_s.x * k, rest_s.y * k, rest_s.z * k)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
            o.keyframe_insert("scale", frame=f)
        o.location, o.rotation_euler, o.scale = rest_l, rest_r, rest_s
        events.append({"t": round(land, 3), "launch": round(ts, 3), "stage": st, "name": o.name.split(".")[0], "size": round(max(o.dimensions), 3)})
    for j, o in enumerate(growers):  # Poly Haven models: they grow from where they stand
        t0 = a + (b - a) * (j + 0.5) / max(1, len(growers))
        pop(o, t0, 0.6, o.get("base"))
        events.append({"t": round(t0 + 0.4, 3), "launch": round(t0, 3), "stage": st, "name": o.name.split(".")[0], "size": 1.0})
print(f"keyed {len(events)} parts in {time.time() - t_key:.1f} s")

n_site = 0
for o, st in K.PARTS:
    if st != "garden" or o.name not in bpy.data.objects or o.type == "LIGHT":
        continue
    b = Vector(o.get("base", tuple(o.location)))
    t0 = reach((b - CEN).length) + rng.uniform(0.0, 0.25)
    pop(o, t0, 1.0 if o.type == "EMPTY" else 0.6, b)
    n_site += 1
if G.get("GRASS"):
    gr = G["GRASS"]
    for f in (1, F(T_WAVE + 0.6), F(T_WAVE + 2.6)):
        gr.scale = (1, 1, 0.001 if f < F(T_WAVE + 2.6) else 1.0)
        gr.keyframe_insert("scale", frame=f)
print(f"garden pieces timed to the wave: {n_site}")

# ---------------------------------------------------------------- the world: a soft studio while it is built, golden hour once alive
WN, WL = scene.world.node_tree.nodes, scene.world.node_tree.links
bg = WN["Background"]
sky_src = bg.inputs["Color"].links[0].from_socket
sky_strength = bg.inputs["Strength"].default_value
SUN = G["SUN"]
GOLDEN = str(OPTS.get("sky", "golden")) != "hdri"
G_AZ, G_EL = float(OPTS.get("sun_az", FC.get("sun_az", 165))), float(OPTS.get("sun_el", FC.get("sun_el", 17)))
if GOLDEN:
    gsky = WN.new("ShaderNodeTexSky")
    gsky.sky_type = "MULTIPLE_SCATTERING"
    gsky.sun_disc = False
    gsky.sun_elevation = math.radians(G_EL)
    gsky.sun_rotation = math.radians(90.0 - G_AZ)
    gsky.aerosol_density = float(OPTS.get("haze", FC.get("haze", 2.2)))
    sky_src = gsky.outputs["Color"]
    sky_strength = float(OPTS.get("sky_strength", 0.12))
    az_, el_ = math.radians(G_AZ), math.radians(G_EL)
    SUN.rotation_euler = (-Vector((math.cos(el_) * math.cos(az_), math.cos(el_) * math.sin(az_), math.sin(el_)))).to_track_quat("-Z", "Y").to_euler()
    SUN.data.energy = float(OPTS.get("sun", FC.get("sun", 5.6)))
    SUN.data.color = (1.0, 0.63, 0.37)
    SUN.data.angle = math.radians(1.0)
wmix = WN.new("ShaderNodeMix")
wmix.data_type = "RGBA"
WL.new(sky_src, K.sock(wmix, "B_Color"))
K.sock(wmix, "A_Color").default_value = (0.44, 0.51, 0.68, 1) if GOLDEN else (0.8, 0.8, 0.82, 1)
WL.new(K.sock(wmix, "Result_Color", out=True), bg.inputs["Color"])
SUN_E = SUN.data.energy
STUDIO_E = float(OPTS.get("studio", 5.0 if GOLDEN else 3.0))
STUDIO = K.light("studio_sun", "SUN", (0, 0, 30), STUDIO_E, (1.0, 0.76, 0.52) if GOLDEN else (1.0, 0.96, 0.9), size=0.0)
STUDIO.data.angle = math.radians(3.5 if GOLDEN else 5)
az_, el_ = math.radians(G_AZ), math.radians(float(OPTS.get("studio_el", 32)))
STUDIO.rotation_euler = (-Vector((math.cos(el_) * math.cos(az_), math.cos(el_) * math.sin(az_), math.sin(el_)))).to_track_quat("-Z", "Y").to_euler()
K.PARTS.pop()
EV_BUILD = float(OPTS.get("build_ev", -0.15 if GOLDEN else -0.3))
EV_DAY = float(OPTS.get("day_ev", FC.get("day_ev", 0.35 if GOLDEN else 0.0)))
EV_IN = float(OPTS.get("in_ev", FC.get("in_ev", 1.1 if GOLDEN else 0.9)))
STUDIO_BG = float(OPTS.get("studio_bg", 0.6 if GOLDEN else 1.0))
LIGHTS = [o for o in bpy.data.objects if o.type == "LIGHT" and o not in (SUN, STUDIO)]
for o in LIGHTS:
    t_on = max(T_WAVE + 1.0, reach((o.location - CEN).length) + 0.2) + rng.uniform(0.0, 0.3)
    e = o.data.energy
    o.data.energy = 0.0
    o.data.keyframe_insert("energy", frame=1)
    o.data.keyframe_insert("energy", frame=F(t_on) - 1)
    o.data.energy = e
    o.data.keyframe_insert("energy", frame=F(t_on + 0.5))
G["INTERIOR"].hide_render = False
T_OUT = FC.get("t_out", T_WALK_END + 9.0)  # when the walk leaves the building again (the exposure eases back)
for f in (1, F(T_WAVE), F(T_WAVE + 0.8), F(T_WAVE + 2.0), NF):
    k = smoother((T(f) - T_WAVE) / 2.0)
    SUN.data.energy = SUN_E * k
    SUN.data.keyframe_insert("energy", frame=f)
    STUDIO.data.energy = STUDIO_E * (1 - k)
    STUDIO.data.keyframe_insert("energy", frame=f)
    wmix.inputs[0].default_value = k
    wmix.inputs[0].keyframe_insert("default_value", frame=f)
    bg.inputs["Strength"].default_value = STUDIO_BG + (sky_strength - STUDIO_BG) * k
    bg.inputs["Strength"].keyframe_insert("default_value", frame=f)
for f in range(1, NF + 1, 3):
    t = T(f)
    k = smoother((t - T_WAVE) / 2.0)
    kin = smoother((t - (T_DOOR - 0.8)) / 1.4) - smoother((t - (T_OUT - 1.0)) / 1.4)
    scene.view_settings.exposure = EV_BUILD * (1 - k) + EV_DAY * k + (EV_IN - EV_DAY) * clamp(kin)
    scene.view_settings.keyframe_insert("exposure", frame=f)

# ---------------------------------------------------------------- timeline for the sound
TL = {"duration": T_END, "fps": FPS, "steps": STEPS, "surfaces": SURF,
      "T": {"hold": T_HOLD, "descent": T_DESC, "orbit_end": T_ORBIT, "wave": T_WAVE, "dive": T_DIVE, "door": T_DOOR, "walk_end": T_WALK_END,
            "deck": T_DECK, "out": T_OUT},
      "rows": [{"label": lab, "stages": sts, "color": SYS[sy]} for lab, sy, sts in STAGE_ROWS],
      "parts": sorted(events, key=lambda e: e["t"])}
json.dump(TL, open(os.path.join(OUTDIR, "timeline.json"), "w"), indent=0)
print(f"timeline: {len(events)} landings")

if not OPTS.get("nocomp"):
    ng = bpy.data.node_groups.new("lens", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers")
    gl_ = ng.nodes.new("CompositorNodeGlare")
    gl_.inputs["Type"].default_value = "Bloom"
    gl_.inputs["Quality"].default_value = "High"
    gl_.inputs["Threshold"].default_value = 1.3
    gl_.inputs["Strength"].default_value = 0.45
    gl_.inputs["Size"].default_value = 0.6
    cv = ng.nodes.new("CompositorNodeCurveRGB")
    c0 = cv.mapping.curves[3]
    c0.points[0].location = (0.0, 0.0)
    c0.points[1].location = (1.0, 1.0)
    c0.points.new(0.25, 0.215)
    c0.points.new(0.75, 0.79)
    cv.mapping.update()
    go = ng.nodes.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], gl_.inputs["Image"])
    ng.links.new(gl_.outputs["Image"], cv.inputs["Image"])
    ng.links.new(cv.outputs["Image"], go.inputs[0])
    scene.compositing_node_group = ng
    scene.render.use_compositing = True

# ---------------------------------------------------------------- render
scene.render.fps = FPS
if OPTS.get("preview"):
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
scene.frame_start = 1
scene.frame_end = NF
if "from" in OPTS:
    scene.frame_start = F(float(OPTS["from"]))
if "to" in OPTS:
    scene.frame_end = min(NF, F(float(OPTS["to"])))
scene.frame_step = int(OPTS.get("step", 1))
scene.render.use_motion_blur = not OPTS.get("noblur")
scene.render.motion_blur_shutter = 0.5
scene.render.use_persistent_data = True
if OPTS.get("fast"):
    c_ = scene.cycles
    c_.max_bounces, c_.diffuse_bounces, c_.glossy_bounces, c_.transmission_bounces, c_.transparent_max_bounces = 8, 3, 3, 6, 16
    if hasattr(c_, "use_fast_gi"):
        c_.use_fast_gi = True
    if hasattr(c_, "adaptive_min_samples"):
        c_.adaptive_min_samples = 8
scene.cycles.adaptive_threshold = float(OPTS.get("adaptive", 0.03))
scene.render.use_overwrite = bool(OPTS.get("overwrite"))
scene.render.use_placeholder = not OPTS.get("overwrite")
scene.render.filepath = os.path.join(OUTDIR, "f_")
scene.render.image_settings.file_format = "PNG"
print(f"set up in {time.time() - t_start:.1f} s; frames {scene.frame_start}-{scene.frame_end} step {scene.frame_step}", flush=True)
if OPTS.get("stills"):
    for tt in str(OPTS["stills"]).split(","):
        scene.frame_set(F(float(tt)))
        scene.render.filepath = os.path.join(OUTDIR, f"still_{float(tt):05.2f}{OPTS.get('tag', '')}.png")
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"still {tt}: {time.time() - t1:.1f} s", flush=True)
elif not OPTS.get("no-render"):
    if sys.platform == "darwin" and not OPTS.get("let-sleep"):
        import subprocess
        subprocess.Popen(["caffeinate", "-i", "-s", "-m", "-w", str(os.getppid())], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("caffeinate: the Mac stays awake until the job ends", flush=True)
    bpy.ops.render.render(animation=True)
    print(f"rendered in {time.time() - t_start:.1f} s")
