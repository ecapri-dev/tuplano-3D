"""The sketch the film opens on: a hand-drawn colour plan (ink and watercolour on paper) of the finished house.
It is drawn from the same 3D scene as the film, so every wall, tile and tree on the paper is exactly where its 3D part
lands, but it does not look like a render: it is a floor plan cut at 1.2 m (walls in solid ink, door and window
openings visible), ink outlines with a slight hand wobble, flat watercolour washes with pooled edges and paper grain,
cool washes and light hatching in the shadows, the trees on top as rendered (--trees drawn paints them), and hand-lettered labels.
Same frame as the sheet in film.py: the lot plus 2 m of margin.

How it works: two quick Cycles renders straight down (a section cut at 1.2 m with data passes, then the trees alone),
then numpy turns the passes into the drawing (object and material ids -> ink lines, the cut -> wall poché,
albedo -> washes, light / albedo -> shadows).
Run (from the skill folder):
  blender -b --factory-startup -P kit/plan_render.py -- --house casas/casa1 [--ppm 100] [--samples 48] [--keep_passes 1]
  The drawing goes to simulab-arqui-out/<house>/plano_dibujo.png (where film.py looks first) unless --plan_out says otherwise.
  Redraw from kept passes (seconds, no render): ... -- --redraw [--plan_out ...] [--wash 0.62] [--sat 1.3] [--shadow 0.7]
  --ppm: pixels per metre (100 = 1 px per cm). --cut 1.2: height of the cut above the floor.
  The labels come from <house>/plano_etiquetas.png (made by <house>/plan_labels.py).
"""
import glob
import math
import os
import re
import shutil
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return ARGV[ARGV.index(name) + 1] if name in ARGV and ARGV.index(name) + 1 < len(ARGV) else default


HOUSE = os.path.abspath(arg("--house", os.path.join(HERE, "..", "casas", "casa1")))  # the design folder: build.py and its labels
DEFAULT_OUT = os.path.join(os.environ.get("SIMULAB_ARQUI_OUT") or "simulab-arqui-out",
                           os.path.basename(HOUSE), "plano_dibujo.png")  # where the film looks for it first


REDRAW = "--redraw" in ARGV  # draw again from the passes kept by --keep_passes 1 (seconds, no render)
if REDRAW:
    OUT = str(arg("--plan_out", DEFAULT_OUT))
    PASSDIR = os.path.splitext(OUT)[0] + "_passes"
    meta = np.load(os.path.join(PASSDIR, "meta.npz"))
    MAT_CAT, CATS = meta["mat_cat"], tuple(str(c) for c in meta["cats"])
    W, H, PPM, CUT, Z0, CAM_Z = int(meta["W"]), int(meta["H"]), float(meta["PPM"]), float(meta["CUT"]), float(meta["Z0"]), float(meta["CAM_Z"])
    LOT, X0, Y0 = tuple(meta["LOT"]), float(meta["X0"]), float(meta["Y0"])
    HOUSE_BOX = tuple(meta["HOUSE"])
    S = PPM / 100.0
    LABELS = str(arg("--labels", os.path.join(HOUSE, "plano_etiquetas.png")))
    OPTS = {"keep_passes": True}
    t0 = time.time()
else:
    BUILD = os.path.join(HOUSE, "build.py")
    if "--" not in sys.argv:
        sys.argv.append("--")
    if "--film" not in sys.argv:
        sys.argv.append("--film")
    if "--far_trees" not in sys.argv:  # nothing past the lot is in the plan: skip the ring of far trees (memory)
        sys.argv += ["--far_trees", "0"]
    G = {"__file__": BUILD, "__name__": "casa1_build"}
    exec(compile(open(BUILD, encoding="utf-8").read(), BUILD, "exec"), G)
    K, scene, OPTS, LOT, Z0 = G["K"], G["scene"], G["OPTS"], G["LOT"], G["Z0"]
    t0 = time.time()
    PPM = float(OPTS.get("ppm", 100))
    S = PPM / 100.0  # every size below is in pixels at 100 px/m
    OUT = str(OPTS.get("plan_out", DEFAULT_OUT))
    LABELS = str(OPTS.get("labels", os.path.join(HOUSE, "plano_etiquetas.png")))
    CUT = Z0 + float(OPTS.get("cut", 1.2))
    MARGIN = 2.0
    X0, Y0, X1, Y1 = LOT[0] - MARGIN, LOT[1] - MARGIN, LOT[2] + MARGIN, LOT[3] + MARGIN
    W, H = int(round((X1 - X0) * PPM)), int(round((Y1 - Y0) * PPM))
    PASSDIR = os.path.splitext(OUT)[0] + "_passes"
    CAM_Z = 60.0

    # ---------------------------------------------------------------- what a plan shows: no roof, no ceilings, nothing past the lot
    HIDE_STAGES = {"roof", "parapet", "roof_items", "ceiling_skin", "ceiling", "context"}
    for o, st in K.PARTS:
        if st in HIDE_STAGES:
            o.hide_render = True
    for o in bpy.data.objects:
        if o.name.startswith(("campo", "barda", "banqueta", "calle", "terreno")):
            o.hide_render = True
    G["INTERIOR"].hide_render = True
    SUN = G["SUN"]  # a high sun from the south-west: short, readable shadows
    az, el = math.radians(225), math.radians(float(OPTS.get("plan_sun_el", 48)))
    to_sun = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    SUN.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    SUN.data.energy = float(OPTS.get("plan_sun", 4.0))
    if OPTS.get("lite"):  # a small machine (tests): textures capped at 1K, the scanned trees thinned to a tenth
        scene.cycles.texture_limit_render = "1024"
        for o in bpy.data.objects:
            if o.type == "MESH" and len(o.data.polygons) > 200000:
                m_ = o.modifiers.new("lite", "DECIMATE")
                m_.ratio = 0.1

    # ---------------------------------------------------------------- what each material is on paper
    CATS = ("other", "wall", "glass", "water", "veg", "metal")
    VEG_RE = re.compile(r"leaf|leaves|tree|shrub|grass|lawn|field|foliage|bark|hedge|moss|tomato|potted_plant_04")
    WALL_RE = re.compile(r"^(block|stucco|paint_white|paint_accent|concrete|ctx_stucco|plinth|firme)$")


    def category(name):
        n = name.lower()
        if re.search(r"(^|_)pot$|vase", n):
            return "other"
        if WALL_RE.match(n):
            return "wall"
        if n in ("glass", "mirror"):
            return "glass"
        if "water" in n:
            return "water"
        if VEG_RE.search(n):
            return "veg"
        if n in ("aluminium", "steel", "swing_steel", "chain", "handle", "black"):
            return "metal"
        return "other"


    MAT_CAT = np.zeros(len(bpy.data.materials) + 2, dtype=np.int32)
    for i, m in enumerate(bpy.data.materials):
        m.pass_index = i + 1
        MAT_CAT[i + 1] = CATS.index(m.get("plan_cat") or category(m.name))  # a design can tag a material (brick: wall)
        if not m.use_nodes or m.node_tree is None:
            continue
        N, L = m.node_tree.nodes, m.node_tree.links
        ao = N.new("ShaderNodeOutputAOV")  # 1 where the camera ray starts inside a solid: the section cut
        ao.aov_name = "cut"
        geo = N.new("ShaderNodeNewGeometry")
        L.new(geo.outputs["Backfacing"], ao.inputs["Value"])
    for i, o in enumerate(bpy.data.objects):
        o.pass_index = i + 1


    def mats_of(o, depth=0):
        out = set()
        if o.type == "MESH":
            out |= {s.material.name for s in o.material_slots if s.material}
        if o.instance_type == "COLLECTION" and o.instance_collection and depth < 3:
            for c in o.instance_collection.all_objects:
                out |= mats_of(c, depth + 1)
        return out


    # ---------------------------------------------------------------- the camera, the passes and the two renders
    cd = bpy.data.cameras.new("plan_cam")
    cd.type = "ORTHO"
    cd.ortho_scale = max(X1 - X0, Y1 - Y0)
    cd.sensor_fit = "AUTO"
    cam = bpy.data.objects.new("plan_cam", cd)
    scene.collection.objects.link(cam)
    cam.location = ((X0 + X1) / 2, (Y0 + Y1) / 2, CAM_Z)
    cam.rotation_euler = (0, 0, 0)  # straight down, north up
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = W, H
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.use_motion_blur = False
    scene.view_settings.exposure = 0.0
    vl = scene.view_layers[0]
    vl.use_pass_diffuse_color = vl.use_pass_object_index = vl.use_pass_material_index = vl.use_pass_z = True
    if "cut" not in [a.name for a in vl.aovs]:
        a_ = vl.aovs.add()
        a_.name, a_.type = "cut", "VALUE"
    ng = bpy.data.node_groups.new("plan_passes", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers")
    fo = ng.nodes.new("CompositorNodeOutputFile")
    fo.format.media_type = "IMAGE"
    fo.format.file_format = "OPEN_EXR"
    fo.format.color_depth = "32"
    PASSES = {"Image": "RGBA", "Diffuse Color": "RGBA", "Object Index": "FLOAT", "Material Index": "FLOAT", "Depth": "FLOAT", "cut": "FLOAT"}
    for nm, ty in PASSES.items():
        fo.file_output_items.new(ty, nm)
        ng.links.new(rl.outputs[nm], fo.inputs[nm])
    go = ng.nodes.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], go.inputs[0])
    scene.compositing_node_group = ng
    scene.render.use_compositing = True
    os.makedirs(PASSDIR, exist_ok=True)


    def render(tag, clip, samples):
        for f in glob.glob(os.path.join(PASSDIR, tag + "_*")):
            os.remove(f)
        cd.clip_start, cd.clip_end = clip, CAM_Z + 20.0
        fo.directory = PASSDIR + os.sep
        fo.file_name = tag + "_"
        scene.cycles.samples = samples
        scene.render.filepath = os.path.join(PASSDIR, tag + "_preview.png")
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"{tag}: {W} x {H} px, {samples} samples, {time.time() - t1:.1f} s", flush=True)


    print(f"plan: {W} x {H} px ({PPM:.0f} px/m), cut at {CUT - Z0:.2f} m over the floor", flush=True)
    SAMPLES = int(OPTS.get("samples", 48))
    render("cut", CAM_Z - CUT, SAMPLES)  # 1. the section: everything above the cut height is sliced off
    veg_objs = [o for o in scene.objects if not o.hide_render and (lambda ms: ms and all(MAT_CAT[bpy.data.materials[m].pass_index] == CATS.index("veg") for m in ms))(mats_of(o))]
    keep = set(veg_objs)
    for o in scene.objects:
        if o.type in ("MESH", "EMPTY", "CURVE") and o not in keep and o is not cam:
            o.hide_render = True
    render("veg", 1.0, max(16, SAMPLES // 3))  # 2. the trees alone, whole, for the canopies drawn over the cut
    rooms = G.get("ROOMS", {})
    HOUSE_BOX = (min(r[0] for r in rooms.values()), min(r[1] for r in rooms.values()), max(r[2] for r in rooms.values()), max(r[3] for r in rooms.values())) if rooms else LOT
    np.savez(os.path.join(PASSDIR, "meta.npz"), mat_cat=MAT_CAT, cats=np.array(CATS), W=W, H=H, PPM=PPM, CUT=CUT, Z0=Z0, CAM_Z=CAM_Z,
             LOT=np.array(LOT), X0=X0, Y0=Y0, HOUSE=np.array(HOUSE_BOX))


# ---------------------------------------------------------------- numpy helpers
def load(tag, nm, ch=None):
    f = next(iter(sorted(glob.glob(os.path.join(PASSDIR, f"{tag}_{nm}*.exr")))))
    im = bpy.data.images.load(f, check_existing=False)
    im.colorspace_settings.name = "Non-Color"
    a = np.empty(im.size[0] * im.size[1] * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    a = a.reshape(H, W, 4)  # rows run bottom-up (Blender's order); everything below stays bottom-up
    return a if ch is None else a[..., ch]


rng = np.random.default_rng(7)


def blur(a, r):
    r = max(1, int(round(r)))
    for _ in range(3):  # three box passes ~ a gaussian
        c = np.cumsum(np.pad(a, ((r + 1, r),) + ((0, 0),) * (a.ndim - 1), mode="edge"), axis=0, dtype=np.float32)
        a = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
        c = np.cumsum(np.pad(a, ((0, 0), (r + 1, r)) + ((0, 0),) * (a.ndim - 2), mode="edge"), axis=1, dtype=np.float32)
        a = (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)
    return a.astype(np.float32)


def noise(r, seed):
    n = blur(np.random.default_rng(seed).standard_normal((H, W)).astype(np.float32), r)
    return (n - n.mean()) / (n.std() + 1e-6)


def srgb(x):
    x = np.clip(x, 0, None)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055).astype(np.float32)


def lum(c):
    return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def warp(a, amp, seed, r=40):
    """the hand: shift every pixel by a slow, smooth offset of up to ~amp px."""
    dx = np.rint(noise(r * S, seed) * amp).astype(np.int32)
    dy = np.rint(noise(r * S, seed + 1) * amp).astype(np.int32)
    yy, xx = np.mgrid[0:H, 0:W]
    return a[np.clip(yy + dy, 0, H - 1), np.clip(xx + dx, 0, W - 1)]


def dilate(m, r):
    out = m.copy()
    for _ in range(max(0, int(round(r)))):
        o2 = out.copy()
        o2[1:] |= out[:-1]
        o2[:-1] |= out[1:]
        o2[:, 1:] |= out[:, :-1]
        o2[:, :-1] |= out[:, 1:]
        out = o2
    return out


def edges(idm):
    """pixels on either side of a change in the id map."""
    e = np.zeros(idm.shape, dtype=bool)
    d = idm[:, 1:] != idm[:, :-1]
    e[:, 1:] |= d
    e[:, :-1] |= d
    d = idm[1:] != idm[:-1]
    e[1:] |= d
    e[:-1] |= d
    return e


# ---------------------------------------------------------------- the passes
t2 = time.time()
img = load("cut", "Image")
alpha = img[..., 3]
lin = img[..., :3] / np.maximum(alpha[..., None], 1e-4)  # unpremultiply
alb_lin = load("cut", "Diffuse Color")[..., :3]
obj = np.rint(load("cut", "Object Index", 0)).astype(np.int64)
mat = np.rint(load("cut", "Material Index", 0)).astype(np.int64)
hgt = CAM_Z - load("cut", "Depth", 0)
cut = (load("cut", "cut", 0) > 0.5) & (alpha > 0.5)
del img
cat = MAT_CAT[np.clip(mat, 0, len(MAT_CAT) - 1)]
solid = alpha > 0.5
veg = (cat == CATS.index("veg")) & solid
water = (cat == CATS.index("water")) & solid
wall = cut & (cat == CATS.index("wall"))
col = srgb(lin)
alb = srgb(alb_lin)
dark_alb = lum(alb_lin) < 0.03  # glass, mirrors, water: no diffuse colour, take what the render saw
alb[dark_alb] = col[dark_alb]

# shadows: how much light reached each pixel compared to full sun
ratio = lum(lin) / np.maximum(lum(alb_lin), 0.02)
ref = np.percentile(ratio[solid & ~dark_alb & ~cut & (lum(alb_lin) > 0.08)], 92) if np.any(solid) else 1.0
shade = np.clip(ratio / max(ref, 1e-3), 0, 1.2)
shade_v = blur(shade, 7 * S)  # on grass every blade shades the next: keep only the big cast shadows there
shade = np.where(blur(((MAT_CAT[np.clip(mat, 0, len(MAT_CAT) - 1)] == CATS.index("veg")) & solid).astype(np.float32), 2 * S) > 0.5, shade_v, shade)
shadow = blur(smooth(0.75, 0.3, shade) * solid, 1.2 * S)

# ---------------------------------------------------------------- washes: flat local colour per region, pooled edges, grain
reg = obj * 4096 + mat
reg[veg] = -1  # all the grass and low plants are one wash
uniq, inv = np.unique(reg.ravel(), return_inverse=True)
cnt = np.bincount(inv).astype(np.float32)
mean = np.stack([np.bincount(inv, weights=alb[..., k].ravel()) / cnt for k in range(3)], axis=1).astype(np.float32)
flat = mean[inv].reshape(H, W, 3)
wash = 0.86 * flat + 0.14 * blur(alb, 3.0 * S)  # mostly one flat colour per piece, a hint of grain or tile left in
if np.any(veg):  # grass and low plants: one light green wash for all of them (a drawing does not paint every blade)
    vmean = alb[veg].mean(axis=0)
    vtone = 0.45 * vmean + 0.55 * np.array([0.56, 0.70, 0.40], np.float32)
    wash[veg] = vtone * (1.0 + 0.1 * (alb[veg] - vmean))
wash[water] = 0.7 * np.array([0.40, 0.76, 0.86], np.float32) + 0.3 * wash[water]
g_ = lum(wash)[..., None]
wash = np.clip(g_ + (wash - g_) * float(arg("--sat", 1.3)), 0, 1)  # watercolour is more saturated than a photo ...
dens = (1.0 - wash) * float(arg("--wash", 0.62))  # ... and lighter: the paper shows through
id_edges = edges(reg) & solid
pool = np.clip(blur(id_edges.astype(np.float32), 2.0 * S) * 2.5, 0, 1)  # pigment collects at the edge of each wash
dens *= (1.0 + 0.2 * noise(45 * S, 11) + 0.08 * noise(9 * S, 12) + 0.08 * noise(1.2 * S, 13))[..., None]
dens *= (1.0 + 0.6 * pool)[..., None]
cover = blur(solid.astype(np.float32), 1.6 * S)  # the wash spills a hair past the ink
dens = blur(dens * solid[..., None], 1.0 * S) / np.maximum(cover[..., None], 1e-3) * cover[..., None]
dens = warp(dens, 2.2 * S, 21)  # and sits slightly off the line, as if painted after the ink
shadow_w = warp(shadow, 2.2 * S, 21)

paper = np.empty((H, W, 3), dtype=np.float32)
paper[:] = np.array([247, 243, 233], dtype=np.float32) / 255.0
paper *= (1.0 + 0.018 * noise(1.0, 3) + 0.012 * noise(30 * S, 4))[..., None]
out = paper * (1.0 - np.clip(dens, 0, 0.97))
# shadows: a cool violet glaze, light pencil hatching where they are deep
out *= 1.0 - shadow_w[..., None] * (1.0 - np.array([0.62, 0.64, 0.84], np.float32)) * float(arg("--shadow", 0.7))
yy, xx = np.mgrid[0:H, 0:W]
hatch = (((xx + yy) % max(3, int(7 * S))) < max(1, int(1.2 * S))).astype(np.float32)
hatch = warp(hatch, 1.2 * S, 31, 25) * smooth(0.45, 0.85, shadow_w) * (0.55 + 0.45 * smooth(-0.3, 0.6, noise(20 * S, 32)))
out *= 1.0 - 0.16 * hatch[..., None]
# grass in a drawing: a light stipple of darker green dots
if np.any(veg):
    dots = (rng.random((H, W)) < 0.006 / S) & veg & ~dilate(edges(veg), 2 * S)
    dots = warp(blur(dilate(dots, 0.5 * S).astype(np.float32), 0.5 * S), 1.0 * S, 35) * 0.5
    out = out * (1 - dots[..., None]) + np.array([0.28, 0.42, 0.22], np.float32) * dots[..., None]

# the cut: walls in solid ink-wash, the other cut things (glass, doors, cabinets) in a darker tone of their colour
poche = np.where(wall[..., None], np.array([0.24, 0.23, 0.25], np.float32), np.clip(wash * 0.55, 0, 1))
poche = poche * (1.0 + 0.06 * noise(6 * S, 41))[..., None]
glass_cut = cut & (cat == CATS.index("glass"))
poche[glass_cut] = np.array([0.58, 0.76, 0.84], np.float32)
cut_w = warp(blur(cut.astype(np.float32), 0.7 * S), 1.0 * S, 51)
out = out * (1 - cut_w[..., None]) + poche * cut_w[..., None]
print(f"washes in {time.time() - t2:.1f} s", flush=True)

# ---------------------------------------------------------------- ink: strong lines where materials, heights or the cut change; light ones between tiles
vegS = blur(veg.astype(np.float32), 3 * S) > 0.5
both_veg = np.zeros_like(veg)
strong = np.zeros_like(veg)
light_ = np.zeros_like(veg)
for ax in (0, 1):
    sl_a = (slice(None), slice(1, None)) if ax == 1 else (slice(1, None), slice(None))
    sl_b = (slice(None), slice(None, -1)) if ax == 1 else (slice(None, -1), slice(None))
    v = veg[sl_a] | veg[sl_b]
    s_ = ((mat[sl_a] != mat[sl_b]) | (np.abs(hgt[sl_a] - hgt[sl_b]) > 0.25) | (solid[sl_a] != solid[sl_b])) & ~v & ~(cut[sl_a] & cut[sl_b])
    s_ |= cut[sl_a] != cut[sl_b]
    l_ = (obj[sl_a] != obj[sl_b]) & ~s_ & ~v & ~(cut[sl_a] & cut[sl_b]) & solid[sl_a] & solid[sl_b]
    for sl in (sl_a, sl_b):
        strong[sl] |= s_
        light_[sl] |= l_
strong |= edges(vegS) & ~cut
cut_edge = edges(cut)
ink = np.zeros((H, W), np.float32)
ink = np.maximum(ink, np.clip(blur(dilate(strong, 0.8 * S).astype(np.float32), 0.5 * S) * 1.3, 0, 0.95))
ink = np.maximum(ink, np.clip(blur(dilate(cut_edge, 1.2 * S).astype(np.float32), 0.5 * S) * 1.3, 0, 0.97))
ink = np.maximum(ink, blur(light_.astype(np.float32), 0.5 * S) * 0.28)
ink *= np.clip(0.82 + 0.18 * noise(14 * S, 61), 0.5, 1.0)  # the nib loads and runs dry
ink = warp(ink, 1.3 * S, 71)
INK = np.array([0.12, 0.11, 0.14], np.float32)
out = out * (1 - ink[..., None]) + INK * ink[..., None]

# ---------------------------------------------------------------- the tree canopies over the cut, in their own washes with a loose outline
vimg = load("veg", "Image")
va = vimg[..., 3]
vh = CAM_Z - load("veg", "Depth", 0)
canopy = (va > 0.3) & (vh > CUT + 0.05)
TREES = str(arg("--trees", "real"))  # real: the trees as rendered (like the v2 plan); drawn: watercolour canopies
if np.any(canopy) and TREES == "real":
    vcol = srgb(vimg[..., :3] / np.maximum(va[..., None], 1e-4))
    a_ = np.where(canopy, np.clip(va, 0, 1), 0.0)[..., None]
    out = out * (1 - a_) + vcol * a_
elif np.any(canopy):
        vlin = vimg[..., :3] / np.maximum(va[..., None], 1e-4)
        valb_lin = load("veg", "Diffuse Color")[..., :3]
        vcol = blur(srgb(valb_lin), 4 * S)
        vg = lum(vcol)[..., None]
        vcol = np.clip(vg + (vcol - vg) * 1.25, 0, 1)
        vsh = np.clip(lum(vlin) / np.maximum(lum(valb_lin), 0.02), 0, 2)
        vsh = blur(vsh / max(np.percentile(vsh[canopy], 90), 1e-3), 3 * S)
        vd = (1 - vcol) * (0.55 + 0.45 * np.clip(1.15 - vsh, 0, 1))[..., None]
        vd *= (1 + 0.25 * noise(25 * S, 81) + 0.1 * noise(3 * S, 82))[..., None]
        cm = blur(canopy.astype(np.float32), 3 * S)
        cmask = smooth(0.35, 0.6, cm)
        cmask = warp(cmask, 3 * S, 83, 30)
        rim = np.clip(blur(edges(cm > 0.47).astype(np.float32), 2 * S) * 2, 0, 1)
        vd *= (1 + 0.5 * rim)[..., None]
        vd = warp(vd, 3 * S, 83, 30)
        canopy_col = paper * (1 - np.clip(vd, 0, 0.95))
        a_ = (cmask * 0.88)[..., None]
        out = out * (1 - a_) + canopy_col * a_
        vline = warp(blur(dilate(edges(cm > 0.5), 0.5 * S).astype(np.float32), 0.7 * S), 1.6 * S, 91, 18) * 0.7
        out = out * (1 - vline[..., None]) + np.array([0.16, 0.22, 0.15], np.float32) * vline[..., None]
del vimg

# ---------------------------------------------------------------- pencil: the construction lines of the lot and the house overshoot their corners
def px(x, y):
    return int(round((x - X0) * PPM)), int(round((y - Y0) * PPM))  # bottom-up rows


pencil = np.zeros((H, W), np.float32)
boxes = [LOT, HOUSE_BOX]
over = 0.7
for (bx0, by0, bx1, by1) in boxes:
    for yv in (by0, by1):
        a0, r0 = px(bx0 - over, yv)
        a1, _ = px(bx1 + over, yv)
        pencil[np.clip(r0, 0, H - 1), max(0, a0):min(W, a1)] = 1
    for xv in (bx0, bx1):
        c0, b0 = px(xv, by0 - over)
        _, b1 = px(xv, by1 + over)
        pencil[max(0, b0):min(H, b1), np.clip(c0, 0, W - 1)] = 1
pencil = warp(blur(dilate(pencil > 0, 0.4 * S).astype(np.float32), 0.6 * S), 1.0 * S, 101) * (0.75 + 0.25 * noise(30 * S, 102))
out = out * (1 - 0.28 * np.clip(pencil, 0, 1)[..., None]) + np.array([0.3, 0.3, 0.36], np.float32) * 0.28 * np.clip(pencil, 0, 1)[..., None]

# ---------------------------------------------------------------- the labels on top, then save
if os.path.exists(LABELS):
    lab_im = bpy.data.images.load(LABELS, check_existing=False)
    if (lab_im.size[0], lab_im.size[1]) != (W, H):
        lab_im.scale(W, H)
    lab = np.empty(W * H * 4, dtype=np.float32)
    lab_im.pixels.foreach_get(lab)
    lab = lab.reshape(H, W, 4)
    out = out * (1 - lab[..., 3:4]) + lab[..., :3] * lab[..., 3:4]
else:
    print("no labels at", LABELS)
im = bpy.data.images.new("plano_render", W, H, alpha=False)
px_ = np.concatenate([np.clip(out, 0, 1), np.ones((H, W, 1), dtype=np.float32)], axis=2)
im.pixels.foreach_set(px_.ravel())
im.filepath_raw = OUT
im.file_format = "PNG"
im.save()
if not OPTS.get("keep_passes"):
    shutil.rmtree(PASSDIR, ignore_errors=True)
print(f"drawn plan -> {OUT} in {time.time() - t0:.1f} s", flush=True)
