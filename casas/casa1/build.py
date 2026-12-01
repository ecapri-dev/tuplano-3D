"""CASA 1 + patio: the Lab 26 floor plan (12 x 10 m, 2 bedrooms, 1 bath) built as a real house, part by part, in Cycles.

Every piece is its own object with a build stage (K.PARTS), so film.py can fly them in: footings, castillos, 1,772
concrete blocks course by course, lintels and the bond beam, the slab in panels, plaster, floor tiles and planks,
windows, doors, furniture, the deck board by board, the pool, the lawn, the picket fence picket by picket, the trees.

Plan coordinates are metres: x along the street front (0 -> 12), y from the front wall (0) to the back wall (10),
z up from the lawn. The finished floor sits 0.40 m above the lawn (F in the plan).

Run (stills, from the skill folder):
  blender -b --factory-startup -P casas/casa1/build.py -- hero dollhouse patio living --samples 128 --res 1920x1080 --strict
Assets: casas/casa1/fetch_assets.py (Poly Haven and ambientCG, CC0). --strict stops on any missing file instead of
falling back to a flat colour.
This is the template of SIMULAB ARQUI: copy this folder for a new design and change this file.
"""
import math
import os
import random
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))


def _find_kit():  # SIMULAB ARQUI's kit: $SIMULAB_ARQUI_KIT, the skill this design sits in, or the installed skill
    for p in (os.environ.get("SIMULAB_ARQUI_KIT"), os.path.join(HERE, "..", "..", "kit"),
              os.path.join(os.path.expanduser("~"), ".claude", "skills", "simulab-arqui", "kit")):
        if p and os.path.exists(os.path.join(p, "bkit.py")):
            return os.path.normpath(p)
    return None


KIT = _find_kit()
if KIT is None:
    raise SystemExit("No encontré kit/bkit.py de SIMULAB ARQUI: instala el skill o pon SIMULAB_ARQUI_KIT=<carpeta del skill>/kit")
sys.path.insert(0, KIT)
import bkit as K  # noqa: E402
from bkit import box, cyl, obox, light, place, place_variant, textured, principled, glass, fabric, inp, math_node, mix_rgb, noise_tex, ocoord, bump_into  # noqa: E402

OPTS, SHOTS = K.args(("hero", "dollhouse", "patio", "living"))
scene = K.setup(OPTS, samples=128)
FILM = K.FILM
OUT = str(OPTS.get("out", os.path.join(os.environ.get("SIMULAB_ARQUI_OUT") or os.environ.get("BLUEPRINT_OUT") or "simulab-arqui-out", "casa1")))
os.makedirs(OUT, exist_ok=True)
random.seed(26)
t0 = time.time()

# ---------------------------------------------------------------- the plan (same numbers as demos/lab26-casa/plan.js)
SX, SY = 12.0, 10.0
Z0 = 0.40  # finished floor above the lawn
H = 2.40  # floor to the underside of the slab
SLAB = 0.12
WALLS = [  # a, b, thickness, trim at a, trim at b, exterior
    ((0, 0), (12, 0), 0.15, -0.075, -0.075, True),
    ((12, 0), (12, 10), 0.15, 0.075, 0.075, True),
    ((12, 10), (0, 10), 0.15, -0.075, -0.075, True),
    ((0, 10), (0, 0), 0.15, 0.075, 0.075, True),
    ((0, 5), (12, 5), 0.12, 0.075, 0.075, False),
    ((7.5, 0), (7.5, 5), 0.12, 0.075, 0.06, False),
    ((4, 6.2), (12, 6.2), 0.12, 0.06, 0.075, False),
    ((4, 5), (4, 10), 0.12, 0.06, 0.075, False),
    ((6.5, 6.2), (6.5, 10), 0.12, 0.06, 0.075, False),
]
OPENINGS = [  # wall, distance from a, width, sill, height, type, extra
    (0, 1.0, 3.0, 0.4, 1.8, "window", {}), (0, 5.6, 1.0, 0.0, 2.2, "door", {"main": True}), (0, 8.5, 2.5, 1.0, 1.2, "window", {}),
    (1, 1.5, 2.0, 1.0, 1.2, "window", {}), (1, 5.2, 0.8, 1.4, 0.8, "window", {}), (1, 7.2, 2.0, 1.0, 1.2, "window", {}),
    (2, 1.0, 3.0, 0.0, 2.2, "slide", {}), (2, 6.4, 0.8, 1.6, 0.6, "window", {}), (2, 8.6, 2.4, 1.2, 1.0, "window", {}),
    (3, 1.5, 2.0, 1.2, 1.0, "window", {}), (3, 6.5, 2.0, 1.0, 1.2, "window", {}),
    (4, 0.8, 2.4, 0.0, 2.2, "gap", {}), (4, 4.6, 2.4, 0.0, 2.2, "gap", {}), (4, 8.2, 0.9, 0.0, 2.2, "door", {"swing": -1}),
    (6, 0.6, 0.8, 0.0, 2.2, "door", {"swing": 1}), (6, 3.0, 0.9, 0.0, 2.2, "door", {"swing": 1}),
    (7, 0.15, 0.95, 0.0, 2.2, "gap", {}),
]
COLUMNS = [(0, 0), (12, 0), (12, 10), (0, 10), (0, 5), (12, 5), (7.5, 0), (7.5, 5), (4, 5), (4, 10), (4, 6.2), (12, 6.2), (6.5, 6.2), (6.5, 10)]
ROOMS = {  # name: (x0, y0, x1, y1, floor)
    "sala": (0, 0, 7.5, 5, "tile"), "rec2": (7.5, 0, 12, 5, "wood"), "cocina": (0, 5, 4, 10, "tile"),
    "pasillo": (4, 5, 12, 6.2, "tile"), "bano": (4, 6.2, 6.5, 10, "small"), "rec1": (6.5, 6.2, 12, 10, "wood"),
}
FURN = [
    ("rug", (1.9, 2.5), 90, {}), ("sofa", (0.55, 2.5), 90, {}), ("coffee", (1.75, 2.5), 90, {}), ("armchair", (3.05, 2.5), -90, {}),
    ("dining", (5.6, 3.3), 0, {}), ("chair", (5.0, 4.0), 0, {}), ("chair", (5.6, 4.0), 0, {}), ("chair", (6.2, 4.0), 0, {}),
    ("chair", (5.0, 2.6), 180, {}), ("chair", (5.6, 2.6), 180, {}), ("chair", (6.2, 2.6), 180, {}),
    ("plant", (7.1, 0.45), 0, {}), ("plant", (0.45, 4.5), 0, {}),
    ("bed", (10.3, 3.94), 0, {}), ("night", (9.3, 4.7), 0, {}), ("night", (11.3, 4.7), 0, {}), ("wardrobe", (7.9, 2.6), 90, {}),
    ("desk", (9.9, 0.42), 180, {}), ("chair", (9.9, 0.98), 0, {}),
    ("counter", (1.62, 9.61), 0, {"w": 3.05, "sink": 0.7}), ("counter", (0.39, 7.35), 90, {"w": 2.4, "stove": 0.2}), ("fridge", (3.55, 9.6), 0, {}),
    ("island", (2.2, 7.3), 0, {}), ("stool", (1.8, 6.6), 0, {}), ("stool", (2.6, 6.6), 0, {}),
    ("toilet", (4.5, 9.58), 0, {}), ("sink", (6.2, 7.3), -90, {}), ("shower", (5.95, 9.45), 0, {}),
    ("bedQ", (7.6, 8.2), 90, {}), ("night", (6.8, 9.3), 0, {}), ("wardrobe", (10.4, 6.56), 180, {}), ("armchair", (11.2, 9.25), -140, {}),
    ("console", (10.8, 5.25), 180, {}),
]
ACCENT = (0, 4.0, 7.0)  # wall 0 between 4.0 and 7.0 (inside the living room): the accent colour
TANK = (10.0, 8.6)

# ---------------------------------------------------------------- the patio (the site around the house)
LOT = (-3.5, -5.0, 15.5, 24.5)  # x0, y0, x1, y1: the picket fence runs round it
GATE = (5.35, 6.85)  # the front gate over the path to the door
DECK = (6.2, 10.075, 12.6, 13.0)  # off the main bedroom's sliding door
PAVERS = (-0.5, 13.0, 11.0, 20.4)
POOL = (1.0, 14.6, 8.0, 18.8)  # the water's inside edge
BEDS = [(-2.9, 16.0), (-2.9, 18.2), (-2.9, 20.4)]  # vegetable beds (x0, y0), 1.3 x 1.9 m
SWING = (13.2, 20.6)
DOGHOUSE = (13.6, 15.4)

# ---------------------------------------------------------------- materials
K.FALLBACK.update({
    "concrete_wall_008": (0.55, 0.54, 0.52), "brushed_concrete": (0.62, 0.61, 0.58), "white_plaster_02": (0.86, 0.84, 0.8),
    "marble_01": (0.86, 0.84, 0.8), "oak_veneer_01": (0.55, 0.38, 0.24), "wood_floor_deck": (0.42, 0.3, 0.2),
    "aerial_grass_rock": (0.2, 0.32, 0.1), "rough_linen": (0.8, 0.78, 0.74), "wool_boucle": (0.86, 0.84, 0.8),
    "herringbone_parquet": (0.5, 0.35, 0.22), "large_sandstone_blocks_01": (0.7, 0.66, 0.58), "brown_mud_leaves_01": (0.18, 0.12, 0.08),
    "concrete_tiles": (0.7, 0.69, 0.66), "acg_grass": (0.16, 0.26, 0.08), "acg_soil": (0.16, 0.11, 0.07), "acg_stones": (0.6, 0.57, 0.52),
})


def paint(name, color, rough=0.78, grain=0.25):
    """Wall paint: a flat colour with a faint roller texture (noise bump), matte."""
    m, N, L, b = K.new_mat(name)
    inp(b, "Base Color", (*color, 1))
    inp(b, "Roughness", rough)
    tc = N.new("ShaderNodeTexCoord")
    n = noise_tex(N, L, ocoord(N, L, tc), 90.0, 6.0, 0.6)
    bump_into(N, L, b, n, grain, 0.0015)
    v = noise_tex(N, L, ocoord(N, L, tc), 1.3, 3.0, 0.5)
    L.new(mix_rgb(N, L, math_node(N, L, "MULTIPLY", v, 0.08), (*color, 1), (color[0] * 0.9, color[1] * 0.9, color[2] * 0.88, 1)), b.inputs["Base Color"])
    return m


def stucco(name, color, tex="white_plaster_02", size=1.6, relief=0.55, grime=0.0):
    """Painted render: a flat paint colour, the plaster texture only as a gentle light-dark variation and its relief."""
    if tex not in K.ASSETS:
        return textured(name, tex, size)
    m, N, L, b = K.new_mat(name)
    tc = N.new("ShaderNodeTexCoord")
    col, ro, nor = K.tex_maps(N, L, tex, size, ocoord(N, L, tc))
    bw = N.new("ShaderNodeRGBToBW")
    L.new(col, bw.inputs[0])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.15, 0.85
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.86, 1.04
    L.new(bw.outputs[0], mr.inputs["Value"])
    L.new(mix_rgb(N, L, 1.0, (*color, 1), mr.outputs[0], "MULTIPLY"), b.inputs["Base Color"])
    inp(b, "Roughness", 0.85)
    if grime:  # weathering: the bottom 60 cm of an outside wall picks up dust and splash, patchy, never a stripe
        geo = N.new("ShaderNodeNewGeometry")
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])
        hgt = N.new("ShaderNodeMapRange")
        hgt.inputs["From Min"].default_value, hgt.inputs["From Max"].default_value = Z0 + 0.05, Z0 + 0.65
        hgt.inputs["To Min"].default_value, hgt.inputs["To Max"].default_value = 1.0, 0.0
        L.new(sep.outputs["Z"], hgt.inputs["Value"])
        patch = noise_tex(N, L, ocoord(N, L, tc), 2.2, 4.0, 0.6)
        amt = math_node(N, L, "MULTIPLY", math_node(N, L, "MULTIPLY", hgt.outputs[0], patch), grime * 1.6)
        base = b.inputs["Base Color"].links[0].from_socket
        L.new(mix_rgb(N, L, amt, base, (0.42, 0.37, 0.3, 1), "MIX"), b.inputs["Base Color"])
        # a broad tonal drift across the wall, so a large facade never reads as one flat colour
        drift = noise_tex(N, L, ocoord(N, L, tc), 0.35, 2.0, 0.5)
        base2 = b.inputs["Base Color"].links[0].from_socket
        L.new(mix_rgb(N, L, math_node(N, L, "MULTIPLY", drift, 0.12), base2, (color[0] * 0.86, color[1] * 0.84, color[2] * 0.8, 1), "MIX"), b.inputs["Base Color"])
    if nor is not None:
        nm = N.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 1.0
        L.new(nor, nm.inputs["Color"])
        L.new(nm.outputs["Normal"], b.inputs["Normal"])
    if K.LAST_DISP is not None:
        bump_into(N, L, b, K.LAST_DISP, relief, 0.004 * size)
    return m


def pool_water():
    m, N, L, b = K.new_mat("pool_water")
    inp(b, "Base Color", (1, 1, 1, 1))
    inp(b, "Roughness", 0.0)
    inp(b, "IOR", 1.333)
    inp(b, ["Transmission Weight", "Transmission"], 1.0)
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.6
    nz.inputs["Detail"].default_value = 6.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.05
    L.new(nz.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], b.inputs["Normal"])
    va = N.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (0.12, 0.8, 0.82, 1)
    va.inputs["Density"].default_value = 0.25
    L.new(va.outputs[0], N["Material Output"].inputs["Volume"])
    return m


def mosaic(name, c1, c2, grout, cell=0.05, rough=0.15):
    """Small square tiles (pool, shower): a brick texture with no offset, in object space."""
    m, N, L, b = K.new_mat(name)
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(ocoord(N, L, tc), sep.inputs[0])
    comb = N.new("ShaderNodeCombineXYZ")
    L.new(math_node(N, L, "ADD", sep.outputs[0], sep.outputs[1]), comb.inputs[0])
    L.new(math_node(N, L, "ADD", sep.outputs[2], sep.outputs[1]), comb.inputs[1])
    br = N.new("ShaderNodeTexBrick")
    br.offset = 0.0
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = cell
    br.inputs["Row Height"].default_value = cell
    br.inputs["Mortar Size"].default_value = cell * 0.05
    br.inputs["Color1"].default_value = (*c1, 1)
    br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (*grout, 1)
    L.new(comb.outputs[0], br.inputs["Vector"])
    L.new(br.outputs["Color"], b.inputs["Base Color"])
    inp(b, "Roughness", rough)
    bump_into(N, L, b, br.outputs["Fac"], 0.3, 0.002)
    return m


def soil():
    for tex in ("acg_soil", "brown_mud_leaves_01"):
        if tex in K.ASSETS:
            return textured("soil", tex, 1.2, value=0.7, rough=(0.3, 0.7), relief=0.8)
    m, N, L, b = K.new_mat("soil")
    tc = N.new("ShaderNodeTexCoord")
    n = noise_tex(N, L, tc.outputs["Object"], 18.0, 8.0, 0.7)
    L.new(K.ramp(N, L, n, [(0.3, (0.07, 0.045, 0.03)), (0.7, (0.2, 0.13, 0.08))]), b.inputs["Base Color"])
    inp(b, "Roughness", 0.95)
    bump_into(N, L, b, n, 0.8, 0.01)
    return m


def grass_ground(name="lawn", tex=None, value=0.62, sat=0.62):
    """The lawn seen from above: Poly Haven grass, with a large slow noise so it is not one flat green."""
    tex = tex or ("acg_grass" if "acg_grass" in K.ASSETS else "aerial_grass_rock")
    m = textured(name, tex, 2.0 if tex == "acg_grass" else 4.0, value=value, sat=sat, hue=0.49, rough=(0.3, 0.7), relief=0.6)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    if b.inputs["Base Color"].links:  # large slow patches: greener and drier ground, so it never reads as one flat green
        src = b.inputs["Base Color"].links[0].from_socket
        tc = N.new("ShaderNodeTexCoord")
        v = noise_tex(N, L, tc.outputs["Object"], 0.09, 4.0, 0.55)
        dry = K.ramp(N, L, v, [(0.35, (1.0, 1.0, 1.0)), (0.7, (1.25, 1.05, 0.62))])
        L.new(mix_rgb(N, L, 1.0, src, dry, "MULTIPLY"), b.inputs["Base Color"])
    return m


M = {
    "block": textured("block", "concrete_wall_008", 1.2, value=0.85, sat=0.4, rough=(0.3, 0.6), relief=0.5),
    "concrete": textured("concrete", "brushed_concrete", 2.0, value=0.9, sat=0.5, rough=(0.4, 0.5)),
    "footing": textured("footing", "brushed_concrete", 2.0, value=0.7, sat=0.4, rough=(0.3, 0.6)),
    "stucco": stucco("stucco", (0.84, 0.8, 0.72), grime=0.35),
    "paint": paint("paint_white", (0.86, 0.84, 0.8)),
    "accent": paint("paint_accent", (0.56, 0.6, 0.5)),
    "ceiling": paint("paint_ceiling", (0.9, 0.89, 0.86), grain=0.1),
    "plinth": textured("plinth", "large_sandstone_blocks_01", 1.4, value=0.85, sat=0.6, rough=(0.3, 0.6), relief=0.6),
    "tile": textured("tile", "marble_01", 1.2, value=0.92, sat=0.4, tint=(1.0, 0.96, 0.9), rough=(0.25, 0.15)),
    "small": textured("tile_bath", "marble_01", 0.7, value=0.8, sat=0.2, tint=(0.92, 0.94, 0.96), rough=(0.25, 0.12)),
    "wood": textured("plank", "oak_veneer_01", 1.6, value=0.9, sat=0.9, rough=(0.4, 0.25)),
    "firme": principled("firme", (0.32, 0.31, 0.3), 0.9),
    "frame": principled("aluminium", (0.06, 0.06, 0.065), 0.35, 0.6),
    "glass": glass("glass"),
    "door": textured("door", "oak_veneer_01", 1.0, value=0.6, sat=1.0, rough=(0.4, 0.3)),
    "handle": principled("handle", (0.8, 0.79, 0.76), 0.25, 1.0),
    "oak": textured("oak", "oak_veneer_01", 1.0, value=1.0, rough=(0.4, 0.3)),
    "walnut": textured("walnut", "oak_veneer_01", 1.0, value=0.45, sat=1.1, rough=(0.4, 0.25)),
    "black": principled("black", (0.025, 0.025, 0.027), 0.45, 0.3),
    "steel": principled("steel", (0.75, 0.74, 0.72), 0.22, 1.0),
    "white": principled("white_lacquer", (0.86, 0.85, 0.82), 0.35),
    "sage": principled("sage", (0.42, 0.47, 0.4), 0.5),
    "marble": textured("marble", "marble_01", 1.0, value=1.0, rough=(0.2, 0.08)),
    "ceramic": principled("ceramic", (0.92, 0.92, 0.9), 0.08),
    "mirror": principled("mirror", (0.95, 0.95, 0.95), 0.0, 1.0),
    "boucle": fabric("boucle", (0.8, 0.77, 0.71), bump=0.7, size=0.18, nmap="wool_boucle"),
    "linen": fabric("linen", (0.88, 0.86, 0.82)),
    "linen_greige": fabric("linen_greige", (0.62, 0.56, 0.48)),
    "rust": fabric("rust", (0.55, 0.24, 0.12)),
    "olive": fabric("olive", (0.36, 0.38, 0.22)),
    "rug": fabric("rug", (0.74, 0.69, 0.6), bump=0.8, size=0.2),
    "shade": K.paper("shade", (0.95, 0.9, 0.82), strength=0.0),
    "deck": textured("deck", "wood_floor_deck", 1.6, rot=math.pi / 2, value=0.8, sat=0.9, rough=(1.0, 0.05), relief=0.4),
    "joist": textured("joist", "oak_veneer_01", 1.0, value=0.5, sat=0.8, rough=(0.3, 0.6)),
    "paver": textured("paver", "concrete_tiles", 1.2, value=0.95, sat=0.4, rough=(0.3, 0.55), relief=0.3),
    "coping": textured("coping", "large_sandstone_blocks_01", 1.0, value=1.05, sat=0.5, rough=(0.3, 0.5), relief=0.4),
    "laja": textured("laja", "acg_stones" if "acg_stones" in K.ASSETS else "large_sandstone_blocks_01", 1.0, value=1.0, sat=0.7, rough=(0.3, 0.5), relief=0.6),
    "pool_tile": mosaic("pool_tile", (0.42, 0.78, 0.82), (0.36, 0.72, 0.8), (0.8, 0.86, 0.86)),
    "water": pool_water(),
    "lawn": grass_ground(),
    "field": grass_ground("field", "aerial_grass_rock", value=0.55, sat=0.55),
    "roof_coat": textured("roof_coat", "brushed_concrete", 2.0, value=0.85, sat=0.3, tint=(0.66, 0.25, 0.16), rough=(0.3, 0.55), relief=0.4),
    "soil": soil(),
    "fence": paint("fence_white", (0.88, 0.87, 0.84), rough=0.55, grain=0.4),
    "cedar": textured("cedar", "oak_veneer_01", 1.0, value=0.7, sat=1.1, tint=(1.0, 0.85, 0.7), rough=(0.3, 0.5)),
    "dog_roof": principled("dog_roof", (0.5, 0.17, 0.1), 0.6),
    "swing_steel": principled("swing_steel", (0.12, 0.25, 0.32), 0.4, 0.7),
    "chain": principled("chain", (0.7, 0.7, 0.68), 0.3, 1.0),
    "seat": principled("seat", (0.85, 0.42, 0.1), 0.45),
    "tank": principled("tinaco", (0.05, 0.05, 0.055), 0.4),
    "leaf": principled("leaf", (0.12, 0.3, 0.06), 0.6),
    "leaf2": principled("leaf2", (0.2, 0.38, 0.08), 0.6),
    "tomato": principled("tomato", (0.7, 0.07, 0.03), 0.3),
    "cushion": fabric("cushion", (0.9, 0.88, 0.84)),
    "downlight": K.emissive("downlight", (1.0, 0.86, 0.68), 12.0),
}
M["deck"] and K.boards(M["deck"], 0.14, 2.4, axis="y", shade=0.85) if "wood_floor_deck" in K.ASSETS else None
INTERIOR = bpy.data.collections.new("interior_lights")
scene.collection.children.link(INTERIOR)


def tag(o, **kw):
    for k_, v in kw.items():
        o[k_] = v
    return o


# ---------------------------------------------------------------- walls: centrelines -> runs, openings and columns cut out
def wall_frame(w):
    (ax, ay), (bx, by), t, s0, s1, ext = WALLS[w]
    d = Vector((bx - ax, by - ay))
    ln = d.length
    d.normalize()
    return Vector((ax, ay)), d, ln, t, s0, s1, ext


def wall_rect(w, s_a, s_b, grow=0.0):
    """The footprint of wall w between distances s_a and s_b from its point a (rect x0, x1, y0, y1)."""
    a, d, ln, t, *_ = wall_frame(w)
    p, q = a + d * s_a, a + d * s_b
    hw = t / 2 + grow
    n = Vector((-d.y, d.x))
    pts = [p + n * hw, p - n * hw, q + n * hw, q - n * hw]
    return min(v.x for v in pts), max(v.x for v in pts), min(v.y for v in pts), max(v.y for v in pts)


def subtract(iv, cuts):
    out = [iv]
    for c0, c1 in cuts:
        nxt = []
        for a_, b_ in out:
            if c1 <= a_ or c0 >= b_:
                nxt.append((a_, b_))
                continue
            if c0 > a_:
                nxt.append((a_, c0))
            if c1 < b_:
                nxt.append((c1, b_))
        out = nxt
    return [(a_, b_) for a_, b_ in out if b_ - a_ > 0.01]


COL = 0.15  # castillo 15 x 15 cm


def col_cuts(w):
    a, d, ln, t, *_ = wall_frame(w)
    cuts = []
    for cx, cy in COLUMNS:
        v = Vector((cx, cy)) - a
        s = v.dot(d)
        off = abs(v.x * d.y - v.y * d.x)
        if off < 0.01 and -0.2 <= s <= ln + 0.2:
            cuts.append((s - COL / 2, s + COL / 2))
    return cuts


def wall_runs():
    """Per wall: the solid runs (full height), and per opening the sill and head pieces."""
    runs, pieces = [], []
    for w in range(len(WALLS)):
        a, d, ln, t, s0, s1, ext = wall_frame(w)
        ops = [o for o in OPENINGS if o[0] == w]
        solid = subtract((s0, ln - s1), [(o[1], o[1] + o[2]) for o in ops])
        for s_a, s_b in solid:
            runs.append((w, s_a, s_b, 0.0, H))
        for o in ops:
            _, s, wd, sill, hh, kind, ex = o
            if sill > 0:
                pieces.append((w, s, s + wd, 0.0, sill, "sill", o))
            pieces.append((w, s, s + wd, sill + hh, H, "head", o))
    return runs, pieces


RUNS, PIECES = wall_runs()

# ---------------------------------------------------------------- 1. the site: lawn, footings
K.STAGE[0] = "site"
# the ground, with a hole where the pool goes (the coping ring)
hx0_, hy0_, hx1_, hy1_ = POOL[0] - 0.4, POOL[1] - 0.4, POOL[2] + 0.4, POOL[3] + 0.4
GX0, GY0, GX1, GY1 = LOT[0] - 600, LOT[1] - 600, LOT[2] + 600, LOT[3] + 600  # to the horizon: the sky never shows below it
LAWN = []
for (a0, a1, b0, b1) in ((LOT[0], LOT[2], LOT[1], hy0_), (LOT[0], LOT[2], hy1_, LOT[3]), (LOT[0], hx0_, hy0_, hy1_), (hx1_, LOT[2], hy0_, hy1_)):
    LAWN.append(box("lawn", a0, a1, b0, b1, -2.0, 0.0, M["lawn"], bevel=0.0))
    K.PARTS.pop()  # the ground is not a part
for (a0, a1, b0, b1) in ((GX0, GX1, GY0, LOT[1]), (GX0, GX1, LOT[3], GY1), (GX0, LOT[0], LOT[1], LOT[3]), (LOT[2], GX1, LOT[1], LOT[3])):
    LAWN.append(box("campo", a0, a1, b0, b1, -2.0, -0.005, M["field"], bevel=0.0))  # the neighbours' ground, a coarser texture
    K.PARTS.pop()

K.STAGE[0] = "footings"  # concrete strip footings under every wall, in 1.2 m pours
for w in range(len(WALLS)):
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    n = max(1, round((ln - s0 - s1) / 1.2))
    for k in range(n):
        s_a = s0 + (ln - s0 - s1) * k / n
        s_b = s0 + (ln - s0 - s1) * (k + 1) / n
        x0, x1, y0, y1 = wall_rect(w, s_a, s_b, 0.1)
        box("footing", x0, x1, y0, y1, -0.3, 0.05, M["footing"], bevel=0.01)
K.STAGE[0] = "plinth"  # the stem wall that lifts the floor 40 cm, block on the footings, stone-faced outside
for w in range(len(WALLS)):
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    n = max(1, round((ln - s0 - s1) / 0.4))
    for k in range(n):
        s_a = s0 + (ln - s0 - s1) * k / n
        s_b = s0 + (ln - s0 - s1) * (k + 1) / n
        x0, x1, y0, y1 = wall_rect(w, s_a, s_b, 0.01 if ext else 0.0)
        for c in range(2):
            box("plinth_block", x0, x1, y0, y1, 0.05 + 0.175 * c, 0.05 + 0.175 * (c + 1), M["plinth"] if ext else M["block"], bevel=0.006, seg=1)
K.STAGE[0] = "slab_floor"  # the floor slab (firme) over the compacted fill, cast in panels
for nm, (x0, y0, x1, y1, fl) in ROOMS.items():
    nx, ny = max(1, round((x1 - x0) / 2.0)), max(1, round((y1 - y0) / 2.0))
    for i in range(nx):
        for j in range(ny):
            box("firme", x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny,
                Z0 - 0.12, Z0 - 0.02, M["firme"], bevel=0.0)

# ---------------------------------------------------------------- 2. castillos, blocks course by course, lintels, the bond beam
K.STAGE[0] = "castillos"
for cx, cy in COLUMNS:
    box("castillo", cx - COL / 2, cx + COL / 2, cy - COL / 2, cy + COL / 2, Z0 - 0.02, Z0 + H, M["concrete"], bevel=0.004)

BL, BH = 0.40, 0.20  # block length, course height
K.STAGE[0] = "blocks"
n_blocks = 0


def lay_blocks(w, s_a, s_b, z0, z1):
    global n_blocks
    a, d, ln, t, *_ = wall_frame(w)
    courses = max(1, round((z1 - z0) / BH))
    for c in range(courses):
        za, zb = z0 + (z1 - z0) * c / courses, z0 + (z1 - z0) * (c + 1) / courses
        off = (BL / 2) if (c % 2) else 0.0
        edges = [s_a]
        s = math.floor((s_a - off) / BL) * BL + off + BL
        while s < s_b - 0.05:
            if s > s_a + 0.05:
                edges.append(s)
            s += BL
        edges.append(s_b)
        for e0, e1 in zip(edges, edges[1:]):
            x0, x1, y0, y1 = wall_rect(w, e0 + 0.004, e1 - 0.004)
            o = box("block", x0, x1, y0, y1, Z0 + za + 0.004, Z0 + zb - 0.004, M["block"], bevel=0.008, seg=1)
            o["course"] = c
            n_blocks += 1


TOP = H - 0.20  # the bond beam (cadena) takes the top 20 cm
for w, s_a, s_b, z0, z1 in RUNS:
    for c0, c1 in subtract((s_a, s_b), col_cuts(w)):
        lay_blocks(w, c0, c1, 0.0, TOP)
for w, s_a, s_b, z0, z1, kind, o in PIECES:
    if kind == "sill":
        lay_blocks(w, s_a, s_b, z0, z1)
K.STAGE[0] = "lintels"
for w, s_a, s_b, z0, z1, kind, o in PIECES:
    if kind == "head" and z0 < TOP:
        x0, x1, y0, y1 = wall_rect(w, s_a - 0.15, s_b + 0.15)
        box("lintel", x0, x1, y0, y1, Z0 + z0, Z0 + TOP, M["concrete"], bevel=0.004)
K.STAGE[0] = "cadena"
for w in range(len(WALLS)):
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    n = max(1, round((ln - s0 - s1) / 2.0))
    for k in range(n):
        x0, x1, y0, y1 = wall_rect(w, s0 + (ln - s0 - s1) * k / n, s0 + (ln - s0 - s1) * (k + 1) / n)
        box("cadena", x0, x1, y0, y1, Z0 + TOP, Z0 + H, M["concrete"], bevel=0.004)
print(f"blocks: {n_blocks}")

# ---------------------------------------------------------------- 3. the roof slab in panels, the parapet, the water tank
K.STAGE[0] = "roof"
RX0, RX1, RY0, RY1 = -0.075 - 0.25, 12.075 + 0.25, -0.075 - 0.25, 10.075 + 0.25  # a 25 cm drip edge all round
nx, ny = 8, 7
for i in range(nx):
    for j in range(ny):
        box("losa", RX0 + (RX1 - RX0) * i / nx, RX0 + (RX1 - RX0) * (i + 1) / nx, RY0 + (RY1 - RY0) * j / ny, RY0 + (RY1 - RY0) * (j + 1) / ny,
            Z0 + H, Z0 + H + SLAB, M["stucco"], bevel=0.0, mats=[M["roof_coat"], M["stucco"], M["ceiling"]])
K.STAGE[0] = "parapet"
PT, PH = 0.12, 0.35
for (x0, x1, y0, y1) in ((RX0, RX1, RY0, RY0 + PT), (RX0, RX1, RY1 - PT, RY1), (RX0, RX0 + PT, RY0 + PT, RY1 - PT), (RX1 - PT, RX1, RY0 + PT, RY1 - PT)):
    ln = max(x1 - x0, y1 - y0)
    n = max(1, round(ln / 2.0))
    for k in range(n):
        if x1 - x0 > y1 - y0:
            a0, a1 = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
            box("pretil", a0, a1, y0, y1, Z0 + H + SLAB, Z0 + H + SLAB + PH, M["stucco"], bevel=0.006)
        else:
            a0, a1 = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n
            box("pretil", x0, x1, a0, a1, Z0 + H + SLAB, Z0 + H + SLAB + PH, M["stucco"], bevel=0.006)
ZR = Z0 + H + SLAB
K.STAGE[0] = "roof_items"
box("tank_base", TANK[0] - 0.7, TANK[0] + 0.7, TANK[1] - 0.7, TANK[1] + 0.7, ZR, ZR + 0.3, M["concrete"], bevel=0.01)
cyl("tinaco", TANK[0], TANK[1], 0.55, ZR + 0.3, ZR + 1.7, M["tank"], bevel=0.05, seg=4)
cyl("tinaco_lid", TANK[0], TANK[1], 0.25, ZR + 1.7, ZR + 1.78, M["tank"], bevel=0.02)
for x, y in ((3.0, 2.0), (9.0, 2.5), (5.5, 8.0)):  # vent caps and the rain spouts
    cyl("vent", x, y, 0.06, ZR, ZR + 0.45, M["concrete"], bevel=0.01)
for x, y, dx, dy in ((RX0, 2.0, -1, 0), (RX1, 8.0, 1, 0)):
    box("gargola", x - (0.4 if dx < 0 else 0.0), x + (0.4 if dx > 0 else 0.0), y - 0.07, y + 0.07, ZR + 0.02, ZR + 0.14, M["concrete"], bevel=0.01)

# ---------------------------------------------------------------- 4. plaster: the walls' two faces (stucco outside, paint in)
K.STAGE[0] = "plaster"
SK = 0.015


def skin(w, s_a, s_b, z0, z1):
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    n = Vector((-d.y, d.x))  # left of the run
    for side in (1, -1):
        if ext:
            # exterior walls run counter-clockwise: the right side (-n) is the street side
            mat = M["stucco"] if side == -1 else M["paint"]
        else:
            mat = M["paint"]
        if w == ACCENT[0] and side == 1 and s_a < ACCENT[2] and s_b > ACCENT[1]:
            for a0, a1, mm in ((s_a, max(s_a, ACCENT[1]), mat), (max(s_a, ACCENT[1]), min(s_b, ACCENT[2]), M["accent"]), (min(s_b, ACCENT[2]), s_b, mat)):
                if a1 - a0 > 0.01:
                    _skin_piece(w, a0, a1, z0, z1, side, mm)
            continue
        _skin_piece(w, s_a, s_b, z0, z1, side, mat)


def _skin_piece(w, s_a, s_b, z0, z1, side, mat):
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    n = Vector((-d.y, d.x)) * side
    p, q = a + d * s_a, a + d * s_b
    off0, off1 = t / 2 + 0.0005, t / 2 + SK
    pts = [p + n * off0, p + n * off1, q + n * off0, q + n * off1]
    zz0 = (0.0 if ext and side == -1 and mat is M["stucco"] else Z0) + z0 if z0 == 0.0 else Z0 + z0
    if ext and mat is M["stucco"] and z0 == 0.0:
        zz0 = Z0 - 0.02  # the stucco starts above the stone plinth
    box("aplanado", min(v.x for v in pts), max(v.x for v in pts), min(v.y for v in pts), max(v.y for v in pts), zz0, Z0 + z1, mat, bevel=0.002)


for w, s_a, s_b, z0, z1 in RUNS:
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    # interior faces stop at the walls they meet; exterior faces wrap the corners
    if ext:
        skin(w, s_a - (0.015 if s_a <= s0 + 0.001 else 0.0), s_b + (0.015 if s_b >= ln - s1 - 0.001 else 0.0), 0.0, H)
    else:
        skin(w, s_a, s_b, 0.0, H)
for w, s_a, s_b, z0, z1, kind, o in PIECES:
    skin(w, s_a, s_b, z0, z1)
# the reveals: plaster on the jambs and soffits of every opening
for o in OPENINGS:
    w, s, wd, sill, hh, kind, ex = o
    a, d, ln, t, *_ = wall_frame(w)
    for e in (s, s + wd):
        x0, x1, y0, y1 = wall_rect(w, e - 0.006, e + 0.006)
        box("jamb", x0, x1, y0, y1, Z0 + sill, Z0 + sill + hh, M["paint"], bevel=0.0)
    x0, x1, y0, y1 = wall_rect(w, s, s + wd)
    box("soffit", x0, x1, y0, y1, Z0 + sill + hh - 0.006, Z0 + sill + hh, M["paint"], bevel=0.0)
K.STAGE[0] = "ceiling_skin"
for nm, (x0, y0, x1, y1, fl) in ROOMS.items():
    box("plafon", x0, x1, y0, y1, Z0 + H - 0.012, Z0 + H, M["ceiling"], bevel=0.0)

# ---------------------------------------------------------------- 5. floors: porcelain tiles, oak planks, the bath's small tiles
K.STAGE[0] = "floor"
n_tiles = 0
for nm, (x0, y0, x1, y1, fl) in ROOMS.items():
    hx0, hx1, hy0, hy1 = x0 + (0.06 if x0 > 0 else 0.075), x1 - (0.06 if x1 < 12 else 0.075), y0 + (0.06 if y0 > 0 else 0.075), y1 - (0.06 if y1 < 10 else 0.075)
    if fl == "wood":  # planks 0.19 x 1.2 m along x, staggered
        pw, pl = 0.19, 1.2
        j = 0
        y = hy0
        while y < hy1 - 0.01:
            yb = min(hy1, y + pw)
            off = (j * 0.37 % 1.0) * pl
            x = hx0 - off
            while x < hx1 - 0.01:
                xa, xb = max(hx0, x), min(hx1, x + pl)
                if xb - xa > 0.05:
                    box("duela", xa + 0.0015, xb - 0.0015, y + 0.0015, yb - 0.0015, Z0 - 0.02, Z0, M["wood"], bevel=0.0025, seg=1)
                    n_tiles += 1
                x += pl
            y = yb
            j += 1
    else:
        st = 0.6 if fl == "tile" else 0.3
        mat = M["tile"] if fl == "tile" else M["small"]
        gx = hx0
        while gx < hx1 - 0.01:
            gy = hy0
            xb = min(hx1, gx + st)
            while gy < hy1 - 0.01:
                yb = min(hy1, gy + st)
                box("loseta", gx + 0.0015, xb - 0.0015, gy + 0.0015, yb - 0.0015, Z0 - 0.02, Z0, mat, bevel=0.002, seg=1)
                n_tiles += 1
                gy = yb
            gx = xb
# thresholds under the doors and gaps
for o in OPENINGS:
    w, s, wd, sill, hh, kind, ex = o
    if sill == 0:
        x0, x1, y0, y1 = wall_rect(w, s, s + wd)
        box("umbral", x0, x1, y0, y1, Z0 - 0.02, Z0 + 0.002, M["marble"], bevel=0.002)
print(f"floor pieces: {n_tiles}")

# ---------------------------------------------------------------- 6. windows and doors
K.STAGE[0] = "windows"


def bar(w, s_a, s_b, z0, z1, c=0.0, depth=0.05, mat=None):
    a, d, ln, t, *_ = wall_frame(w)
    n = Vector((-d.y, d.x))
    p, q = a + d * s_a + n * c, a + d * s_b + n * c
    hd = depth / 2
    pts = [p + n * hd, p - n * hd, q + n * hd, q - n * hd]
    return box("perfil", min(v.x for v in pts), max(v.x for v in pts), min(v.y for v in pts), max(v.y for v in pts), z0, z1, mat or M["frame"], bevel=0.003)


def pane(w, s_a, s_b, z0, z1, c=0.0):
    a, d, ln, t, *_ = wall_frame(w)
    n = Vector((-d.y, d.x))
    p, q = a + d * s_a + n * c, a + d * s_b + n * c
    pts = [p + n * 0.004, p - n * 0.004, q + n * 0.004, q - n * 0.004]
    return box("vidrio", min(v.x for v in pts), max(v.x for v in pts), min(v.y for v in pts), max(v.y for v in pts), z0, z1, M["glass"], bevel=0.0)


for o in OPENINGS:
    w, s, wd, sill, hh, kind, ex = o
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    z0, z1 = Z0 + sill, Z0 + sill + hh
    if kind == "window":
        F_ = 0.045
        for e0, e1 in ((s, s + F_), (s + wd - F_, s + wd)):
            bar(w, e0, e1, z0, z1)
        bar(w, s, s + wd, z0, z0 + F_)
        bar(w, s, s + wd, z1 - F_, z1)
        n = max(1, round(wd / 1.0))
        for k in range(1, n):  # sliding sashes: the mullions, the two tracks
            m_ = s + wd * k / n
            bar(w, m_ - 0.025, m_ + 0.025, z0, z1, c=0.012)
        pane(w, s + F_, s + wd - F_, z0 + F_, z1 - F_, c=-0.012)
        pane(w, s + F_, s + wd - F_, z0 + F_, z1 - F_, c=0.012)
        # the outside sill: a marble drip ledge
        side = -1 if ext else 1
        nn = Vector((-d.y, d.x)) * side
        p, q = a + d * (s - 0.03), a + d * (s + wd + 0.03)
        pts = [p + nn * (t / 2 - 0.02), p + nn * (t / 2 + 0.05), q + nn * (t / 2 - 0.02), q + nn * (t / 2 + 0.05)]
        box("repisa", min(v.x for v in pts), max(v.x for v in pts), min(v.y for v in pts), max(v.y for v in pts), z0 - 0.03, z0, M["marble"], bevel=0.003)
    elif kind == "slide":  # the main bedroom's glass doors to the deck: one leaf parked open
        F_ = 0.05
        bar(w, s, s + F_, z0, z1, depth=0.1)
        bar(w, s + wd - F_, s + wd, z0, z1, depth=0.1)
        bar(w, s, s + wd, z1 - F_, z1, depth=0.1)
        bar(w, s, s + wd, z0, z0 + 0.02, depth=0.1)
        half = wd / 2
        for (e0, c_) in ((s + F_, -0.025), (s + F_ + 0.02, 0.025)):  # both leaves on the left half: open
            bar(w, e0, e0 + 0.05, z0 + 0.02, z1 - F_, c=c_, depth=0.035)
            bar(w, e0 + half - 0.05, e0 + half, z0 + 0.02, z1 - F_, c=c_, depth=0.035)
            bar(w, e0, e0 + half, z0 + 0.02, z0 + 0.09, c=c_, depth=0.035)
            bar(w, e0, e0 + half, z1 - F_ - 0.05, z1 - F_, c=c_, depth=0.035)
            pane(w, e0 + 0.05, e0 + half - 0.05, z0 + 0.09, z1 - F_ - 0.05, c=c_)
K.STAGE[0] = "doors"
for o in OPENINGS:
    w, s, wd, sill, hh, kind, ex = o
    if kind != "door":
        continue
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    n = Vector((-d.y, d.x))
    z0, z1 = Z0, Z0 + hh
    for e0, e1 in ((s, s + 0.04), (s + wd - 0.04, s + wd)):  # the frame (chambrana)
        bar(w, e0, e1, z0, z1, depth=t + 0.04, mat=M["door"])
    bar(w, s, s + wd, z1 - 0.04, z1, depth=t + 0.04, mat=M["door"])
    # the leaf stands open about 85 degrees into the room it serves
    if ex.get("main"):  # hinged at the right jamb, opens into the living room (+n)
        sw, ang = 1, math.radians(85)
        hinge = a + d * (s + wd - 0.04) + n * (t / 2 - 0.02)
        dirv = -d * math.cos(ang) + n * math.sin(ang)
    else:
        sw, ang = ex.get("swing", 1), math.radians(85)
        hinge = a + d * (s + 0.04) + n * sw * (t / 2 - 0.02)
        dirv = d * math.cos(ang) + n * sw * math.sin(ang)
    lw = wd - 0.08
    c = hinge + dirv * (lw / 2)
    yaw = math.atan2(dirv.y, dirv.x)
    leaf = obox("hoja", (c.x, c.y, (z0 + 0.01 + z1 - 0.005) / 2), (lw, 0.04, z1 - z0 - 0.015), (0, 0, yaw), M["door"], bevel=0.004)
    hp = hinge + dirv * (lw - 0.07)
    for sgn in (1, -1):
        hn = Vector((-dirv.y, dirv.x)) * sgn
        obox("manija", (hp.x + hn.x * 0.035, hp.y + hn.y * 0.035, Z0 + 1.0), (0.12, 0.018, 0.018), (0, 0, yaw), M["handle"], bevel=0.006)
    if ex.get("main"):  # the front door: two tall panels routed into the leaf
        for k in (-1, 1):
            pc = hinge + dirv * (lw / 2 + k * 0.2)
            obox("tablero", (pc.x, pc.y, Z0 + 1.1), (0.28, 0.046, 1.7), (0, 0, yaw), M["walnut"], bevel=0.01)

# front steps and the step down from the slide to the deck
K.STAGE[0] = "steps"
box("escalon_1", 5.2, 7.0, -0.95, -0.075, 0.0, 0.2, M["concrete"], bevel=0.01)
box("escalon_2", 5.2, 7.0, -0.55, -0.075, 0.2, Z0 - 0.0, M["concrete"], bevel=0.01)
box("tejaban", 5.0, 7.2, -1.2, -0.075, Z0 + 2.35, Z0 + 2.43, M["concrete"], bevel=0.01)  # a small canopy over the door

# ---------------------------------------------------------------- 7. furniture (plan positions; each piece faces -y, turned by r)


class Fr:
    def __init__(self, p, r):
        self.p, self.r = Vector(p), math.radians(r)

    def at(self, lx, ly):
        c, s = math.cos(self.r), math.sin(self.r)
        return self.p + Vector((lx * c - ly * s, lx * s + ly * c))


def lb(fr, name, lx0, lx1, ly0, ly1, z0, z1, mat, bevel=0.004, seg=2):
    c = fr.at((lx0 + lx1) / 2, (ly0 + ly1) / 2)
    return obox(name, (c.x, c.y, Z0 + (z0 + z1) / 2), (lx1 - lx0, ly1 - ly0, z1 - z0), (0, 0, fr.r), mat, bevel=bevel, seg=seg)


def lcyl(fr, name, lx, ly, r, z0, z1, mat, bevel=0.003):
    c = fr.at(lx, ly)
    return cyl(name, c.x, c.y, r, Z0 + z0, Z0 + z1, mat, bevel=bevel)


def legs(fr, w, d, h, mat, r=0.018, inset=0.05):
    for sx in (-1, 1):
        for sy in (-1, 1):
            lcyl(fr, "pata", sx * (w / 2 - inset), sy * (d / 2 - inset), r, 0.0, h, mat, bevel=0.002)


def f_sofa(fr, ex):
    W, D = 2.2, 0.9
    legs(fr, W, D, 0.08, M["walnut"], 0.02, 0.08)
    lb(fr, "sofa_base", -W / 2, W / 2, -D / 2, D / 2, 0.08, 0.38, M["boucle"], 0.04, 4)
    lb(fr, "sofa_back", -W / 2, W / 2, D / 2 - 0.2, D / 2, 0.38, 0.8, M["boucle"], 0.06, 5)
    for s_ in (-1, 1):
        lb(fr, "sofa_arm", s_ * W / 2 - (0.2 if s_ > 0 else 0), s_ * W / 2 + (0.2 if s_ < 0 else 0), -D / 2, D / 2, 0.38, 0.62, M["boucle"], 0.06, 5)
    for k in range(2):
        a0 = -W / 2 + 0.2 + (W - 0.4) * k / 2 + 0.008
        a1 = -W / 2 + 0.2 + (W - 0.4) * (k + 1) / 2 - 0.008
        lb(fr, "sofa_seat", a0, a1, -D / 2 + 0.01, D / 2 - 0.2, 0.38, 0.54, M["boucle"], 0.07, 6)
        lb(fr, "sofa_cushion", a0, a1, D / 2 - 0.42, D / 2 - 0.18, 0.52, 0.9, M["boucle"], 0.09, 6)
    lb(fr, "pillow", -W / 2 + 0.26, -W / 2 + 0.7, D / 2 - 0.52, D / 2 - 0.38, 0.54, 0.94, M["rust"], 0.06, 5)
    lb(fr, "pillow", W / 2 - 0.7, W / 2 - 0.26, D / 2 - 0.52, D / 2 - 0.38, 0.54, 0.94, M["olive"], 0.06, 5)
    lb(fr, "throw", -W / 2 + 0.2, -W / 2 + 0.75, -D / 2 - 0.02, D / 2 - 0.25, 0.53, 0.56, M["linen_greige"], 0.015, 3)


def f_coffee(fr, ex):
    if place("coffee_table_round_01", fr.p.x, fr.p.y, z=Z0, height=0.4):
        return
    lb(fr, "coffee_top", -0.55, 0.55, -0.3, 0.3, 0.36, 0.4, M["oak"], 0.008)
    legs(fr, 1.1, 0.6, 0.36, M["black"], 0.015)


def f_rug(fr, ex):
    lb(fr, "rug", -1.2, 1.2, -0.85, 0.85, 0.0, 0.015, M["rug"], 0.006, 2)


def f_armchair(fr, ex):
    if place("modern_arm_chair_01", fr.p.x, fr.p.y, z=Z0, yaw=math.degrees(fr.r) + 180, height=0.82):
        return
    legs(fr, 0.76, 0.7, 0.16, M["walnut"])
    lb(fr, "arm_seat", -0.38, 0.38, -0.35, 0.35, 0.16, 0.42, M["rust"], 0.05, 4)
    lb(fr, "arm_back", -0.38, 0.38, 0.17, 0.35, 0.42, 0.85, M["rust"], 0.06, 4)
    for s_ in (-1, 1):
        lb(fr, "arm_arm", s_ * 0.38 - 0.07, s_ * 0.38 + 0.07, -0.35, 0.35, 0.42, 0.62, M["rust"], 0.05, 4)


def f_dining(fr, ex):
    lb(fr, "dining_top", -0.9, 0.9, -0.475, 0.475, 0.72, 0.76, M["oak"], 0.008, 3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            lb(fr, "dining_leg", sx * 0.8 - 0.025, sx * 0.8 + 0.025, sy * 0.375 - 0.025, sy * 0.375 + 0.025, 0.0, 0.72, M["walnut"], 0.006)
    c_ = fr.at(0.2, 0.0)
    if not place("ceramic_vase_01", c_.x, c_.y, z=Z0 + 0.76, height=0.24):
        lcyl(fr, "vase", 0.2, 0.0, 0.06, 0.76, 0.98, M["ceramic"], 0.02)
    lb(fr, "runner", -0.6, 0.6, -0.15, 0.15, 0.76, 0.765, M["linen_greige"], 0.002)


def f_chair(fr, ex):
    for sx in (-1, 1):
        for sy in (-1, 1):
            lb(fr, "chair_leg", sx * 0.18 - 0.016, sx * 0.18 + 0.016, sy * 0.19 - 0.016, sy * 0.19 + 0.016, 0.0, 0.44, M["walnut"], 0.005)
    lb(fr, "chair_seat", -0.22, 0.22, -0.22, 0.22, 0.43, 0.49, M["linen_greige"], 0.025, 4)
    for sx in (-1, 1):
        lb(fr, "chair_post", sx * 0.19 - 0.016, sx * 0.19 + 0.016, 0.2, 0.235, 0.44, 0.86, M["walnut"], 0.005)
    lb(fr, "chair_back", -0.21, 0.21, 0.205, 0.24, 0.62, 0.86, M["walnut"], 0.012, 3)


def f_plant(fr, ex):
    k = int(fr.p.x * 7 + fr.p.y * 3) % 2
    if place(("potted_plant_01", "potted_plant_02")[k], fr.p.x, fr.p.y, z=Z0, yaw=fr.p.x * 53 % 360, height=1.1):
        return
    lcyl(fr, "pot", 0, 0, 0.18, 0.0, 0.42, M["ceramic"], 0.02)
    for i in range(9):
        a = i / 9 * math.pi * 2
        c = fr.at(math.cos(a) * 0.12, math.sin(a) * 0.12)
        K.sphere("leaf", c.x, c.y, Z0 + 0.6 + (i % 4) * 0.14, 0.15 + (i % 3) * 0.03, M["leaf"] if i % 2 else M["leaf2"], squash=0.7, seg=12)


def f_bed(fr, ex, W=1.4, Lb=2.0, throw="rust"):
    hd, ft = Lb / 2, -Lb / 2  # local +y is the head
    lb(fr, "bed_frame", -W / 2, W / 2, ft, hd - 0.06, 0.08, 0.34, M["oak"], 0.02, 3)
    lb(fr, "bed_plinth", -W / 2 + 0.08, W / 2 - 0.08, ft + 0.08, hd - 0.14, 0.0, 0.09, M["black"], 0.004)
    lb(fr, "headboard", -W / 2 - 0.04, W / 2 + 0.04, hd - 0.08, hd, 0.08, 1.1, M["linen_greige"], 0.05, 5)
    lb(fr, "mattress", -W / 2 + 0.03, W / 2 - 0.03, ft + 0.03, hd - 0.1, 0.34, 0.58, M["linen"], 0.05, 5)
    lb(fr, "duvet", -W / 2 - 0.02, W / 2 + 0.02, ft - 0.02, hd - 0.66, 0.3, 0.64, M["linen"], 0.06, 6)
    lb(fr, "duvet_fold", -W / 2 - 0.02, W / 2 + 0.02, hd - 0.8, hd - 0.6, 0.6, 0.67, M["linen"], 0.035, 5)
    lb(fr, "throw", -W / 2 - 0.035, W / 2 + 0.035, ft + 0.1, ft + 0.6, 0.62, 0.66, M[throw], 0.02, 4)
    pw = (W - 0.2) / 2
    for s_ in (-1, 1):
        a0 = 0.02 if s_ > 0 else -0.02 - pw
        lb(fr, "pillow", a0, a0 + pw, hd - 0.56, hd - 0.12, 0.58, 0.76, M["linen"], 0.07, 6)
    lb(fr, "pillow_front", -0.3, 0.3, hd - 0.64, hd - 0.46, 0.58, 0.88, M["linen_greige"], 0.07, 6)


def f_night(fr, ex):
    lb(fr, "buro", -0.22, 0.22, -0.2, 0.2, 0.14, 0.52, M["oak"], 0.006)
    legs(fr, 0.44, 0.4, 0.14, M["black"], 0.012)
    lb(fr, "buro_seam", -0.2, 0.2, -0.205, -0.19, 0.33, 0.335, M["black"], 0.0)
    lcyl(fr, "lamp_base", 0.0, 0.05, 0.065, 0.52, 0.7, M["ceramic"], 0.02)
    lcyl(fr, "lamp_shade", 0.0, 0.05, 0.14, 0.68, 0.88, M["shade"], 0.004)
    c = fr.at(0.0, 0.05)
    lo = bpy.data.objects.new("lamp_light", bpy.data.lights.new("lamp_light", "POINT"))
    lo.data.energy, lo.data.color, lo.data.shadow_soft_size = 18, (1.0, 0.75, 0.5), 0.06
    INTERIOR.objects.link(lo)
    lo.location = (c.x, c.y, Z0 + 0.8)


def f_wardrobe(fr, ex):
    lb(fr, "closet", -0.9, 0.9, -0.3, 0.3, 0.0, 2.3, M["white"], 0.004)
    for k in (-0.45, 0.0, 0.45):
        lb(fr, "closet_seam", k - 0.002, k + 0.002, -0.305, -0.295, 0.06, 2.26, M["black"], 0.0)
    for k in (-0.05, 0.05):
        lb(fr, "closet_pull", k - 0.006, k + 0.006, -0.33, -0.305, 0.9, 1.3, M["oak"], 0.003)


def f_desk(fr, ex):
    lb(fr, "desk_top", -0.6, 0.6, -0.3, 0.3, 0.72, 0.75, M["oak"], 0.006)
    for s_ in (-1, 1):
        lb(fr, "desk_side", s_ * 0.57 - 0.02, s_ * 0.57 + 0.02, -0.28, 0.28, 0.0, 0.72, M["black"], 0.004)
    lb(fr, "monitor", -0.28, 0.28, 0.1, 0.12, 0.92, 1.24, M["black"], 0.006)
    lb(fr, "monitor_stand", -0.04, 0.04, 0.12, 0.16, 0.75, 0.92, M["black"], 0.004)
    lb(fr, "laptop", -0.17, 0.17, -0.12, 0.12, 0.75, 0.765, M["steel"], 0.004)
    lcyl(fr, "desk_lamp", 0.45, 0.15, 0.05, 0.75, 1.15, M["black"], 0.01)


def f_counter(fr, ex):
    W = ex["w"]
    lb(fr, "zoclo", -W / 2, W / 2, -0.26, 0.31, 0.0, 0.1, M["black"], 0.002)
    lb(fr, "gabinete", -W / 2, W / 2, -0.29, 0.31, 0.1, 0.86, M["sage"], 0.004)
    n = max(1, round(W / 0.6))
    for k in range(1, n):
        x = -W / 2 + W * k / n
        lb(fr, "seam", x - 0.002, x + 0.002, -0.3, -0.29, 0.12, 0.84, M["black"], 0.0)
    for k in range(n):
        x = -W / 2 + W * (k + 0.5) / n
        lb(fr, "jaladera", x - 0.1, x + 0.1, -0.31, -0.29, 0.78, 0.79, M["steel"], 0.003)
    lb(fr, "cubierta", -W / 2, W / 2, -0.31, 0.31, 0.86, 0.9, M["marble"], 0.004)
    lb(fr, "salpicadero", -W / 2, W / 2, 0.29, 0.31, 0.9, 1.45, M["marble"], 0.002)
    lb(fr, "alacena", -W / 2, W / 2, -0.04, 0.31, 1.5, 2.25, M["white"], 0.004)
    lb(fr, "repisa", -W / 2, W / 2, -0.05, 0.31, 1.49, 1.51, M["oak"], 0.002)
    if "sink" in ex:
        x = -W / 2 + ex["sink"] * W / 1.0 * 0.33 + 0.25
        lb(fr, "tarja", x - 0.27, x + 0.27, -0.22, 0.2, 0.86, 0.905, M["steel"], 0.01)
        lb(fr, "tarja_hueco", x - 0.24, x + 0.24, -0.19, 0.17, 0.76, 0.906, M["black"], 0.0)
        lcyl(fr, "llave", x, 0.24, 0.016, 0.9, 1.25, M["steel"], 0.004)
        lb(fr, "llave_cuello", x - 0.012, x + 0.012, 0.03, 0.24, 1.22, 1.245, M["steel"], 0.005)
    if "stove" in ex:
        x = -W / 2 + W * 0.5 + ex["stove"] * W * 0.5
        lb(fr, "parrilla", x - 0.3, x + 0.3, -0.25, 0.25, 0.9, 0.906, M["black"], 0.002)
        for a_, b_ in ((-0.14, -0.12), (0.14, -0.12), (-0.14, 0.12), (0.14, 0.12)):
            lcyl(fr, "quemador", x + a_, b_, 0.06, 0.906, 0.92, M["steel"], 0.003)
        lb(fr, "campana", x - 0.35, x + 0.35, -0.04, 0.31, 1.5, 1.62, M["steel"], 0.006)


def f_fridge(fr, ex):
    lb(fr, "refri", -0.37, 0.37, -0.35, 0.35, 0.0, 1.8, M["steel"], 0.015, 3)
    lb(fr, "refri_seam", -0.36, 0.36, -0.352, -0.348, 1.2, 1.205, M["black"], 0.0)
    for z0, z1 in ((0.6, 1.05), (1.3, 1.7)):
        lb(fr, "refri_jaladera", 0.29, 0.31, -0.38, -0.352, z0, z1, M["black"], 0.004)


def f_island(fr, ex):
    lb(fr, "isla", -0.78, 0.78, -0.38, 0.38, 0.0, 0.86, M["walnut"], 0.004)
    lb(fr, "isla_cubierta", -0.83, 0.83, -0.43, 0.43, 0.86, 0.9, M["marble"], 0.004)
    lb(fr, "frutero", -0.15, 0.15, -0.1, 0.1, 0.9, 0.96, M["ceramic"], 0.02)
    for i, (dx, dy) in enumerate(((-0.06, 0.0), (0.04, 0.03), (0.0, -0.05))):
        c = fr.at(dx, dy)
        K.sphere("fruta", c.x, c.y, Z0 + 0.99, 0.04, M["tomato"] if i % 2 else M["leaf2"], seg=16)
    # pendants over the island
    for k in (-0.45, 0.45):
        c = fr.at(k, 0.0)
        cyl("pendant_cord", c.x, c.y, 0.004, Z0 + 1.75, Z0 + H, M["black"], bevel=0.0)
        cyl("pendant", c.x, c.y, 0.13, Z0 + 1.6, Z0 + 1.75, M["black"], bevel=0.01, r2=0.03)
        lo = bpy.data.objects.new("pendant_light", bpy.data.lights.new("pendant_light", "POINT"))
        lo.data.energy, lo.data.color, lo.data.shadow_soft_size = 30, (1.0, 0.8, 0.58), 0.06
        INTERIOR.objects.link(lo)
        lo.location = (c.x, c.y, Z0 + 1.55)


def f_stool(fr, ex):
    if place("bar_chair_round_01", fr.p.x, fr.p.y, z=Z0, yaw=0, height=0.75):
        return
    lcyl(fr, "banco", 0, 0, 0.18, 0.62, 0.68, M["walnut"], 0.01)
    legs(fr, 0.3, 0.3, 0.62, M["black"], 0.012)


def f_toilet(fr, ex):
    lb(fr, "wc_tanque", -0.19, 0.19, 0.12, 0.3, 0.38, 0.78, M["ceramic"], 0.03, 3)
    lb(fr, "wc_taza", -0.18, 0.18, -0.36, 0.2, 0.0, 0.4, M["ceramic"], 0.08, 5)
    lb(fr, "wc_asiento", -0.18, 0.18, -0.36, 0.14, 0.4, 0.42, M["ceramic"], 0.03, 3)


def f_sink(fr, ex):
    lb(fr, "mueble", -0.3, 0.3, -0.22, 0.24, 0.3, 0.82, M["walnut"], 0.005)
    lb(fr, "lavabo_cubierta", -0.3, 0.3, -0.24, 0.24, 0.82, 0.85, M["marble"], 0.003)
    lb(fr, "lavabo", -0.2, 0.2, -0.16, 0.12, 0.85, 0.97, M["ceramic"], 0.04, 4)
    lcyl(fr, "monomando", 0.0, 0.17, 0.014, 0.85, 1.05, M["steel"], 0.004)
    lb(fr, "espejo", -0.27, 0.27, 0.235, 0.245, 1.1, 1.85, M["mirror"], 0.002)


def f_shower(fr, ex):
    lb(fr, "regadera_piso", -0.47, 0.47, -0.47, 0.47, -0.01, 0.03, M["small"], 0.004)
    lb(fr, "cancel", -0.47, 0.47, -0.48, -0.47, 0.03, 2.0, M["glass"], 0.0)
    lb(fr, "cancel_perfil", 0.44, 0.47, -0.49, -0.46, 0.03, 2.0, M["steel"], 0.003)
    lcyl(fr, "regadera", 0.0, 0.25, 0.1, 2.02, 2.04, M["steel"], 0.003)
    lb(fr, "regadera_brazo", -0.01, 0.01, 0.25, 0.47, 2.04, 2.06, M["steel"], 0.003)


def f_console(fr, ex):
    lb(fr, "consola", -0.55, 0.55, -0.17, 0.17, 0.78, 0.82, M["oak"], 0.004)
    for s_ in (-1, 1):
        lb(fr, "consola_pata", s_ * 0.5 - 0.02, s_ * 0.5 + 0.02, -0.15, 0.15, 0.0, 0.78, M["black"], 0.004)
    if not place("ceramic_vase_01", fr.at(0.3, 0).x, fr.at(0.3, 0).y, z=Z0 + 0.82, height=0.3):
        lcyl(fr, "jarron", 0.3, 0.0, 0.07, 0.82, 1.12, M["rust"], 0.03)
    for k_, (h_, mat_) in enumerate(((0.04, M["rust"]), (0.035, M["linen_greige"]), (0.045, M["olive"]))):  # a stack of books
        zb_ = 0.82 + sum((0.04, 0.035, 0.045)[:k_])
        lb(fr, "libro", -0.4 + 0.01 * k_, -0.12 - 0.01 * k_, -0.12, 0.12, zb_, zb_ + h_, mat_, 0.003)


BUILD = {"sofa": f_sofa, "coffee": f_coffee, "rug": f_rug, "armchair": f_armchair, "dining": f_dining, "chair": f_chair, "plant": f_plant,
         "bed": f_bed, "bedQ": lambda fr, ex: f_bed(fr, ex, 1.6, 2.05, "olive"), "night": f_night, "wardrobe": f_wardrobe, "desk": f_desk,
         "counter": f_counter, "fridge": f_fridge, "island": f_island, "stool": f_stool, "toilet": f_toilet, "sink": f_sink, "shower": f_shower,
         "console": f_console}
STAGE_OF = {"counter": "builtin", "fridge": "builtin", "island": "builtin", "wardrobe": "builtin", "toilet": "builtin", "sink": "builtin",
            "shower": "builtin", "rug": "rug", "plant": "decor"}
for k_, p, r, ex in FURN:
    K.STAGE[0] = STAGE_OF.get(k_, "furniture")
    BUILD[k_](Fr(p, r), ex)

# art and curtains
K.STAGE[0] = "decor"
# downlights (interior shots light the rooms; the dollhouse sees them off)
K.STAGE[0] = "ceiling"
for x, y in ((1.8, 1.5), (1.8, 3.5), (5.5, 1.5), (5.6, 3.3), (2.0, 7.3), (2.0, 9.0), (6.0, 5.6), (9.0, 5.6), (11.0, 5.6), (5.2, 8.0), (9.8, 2.5), (9.2, 8.1)):
    cyl("downlight_aro", x, y, 0.055, Z0 + H - 0.022, Z0 + H - 0.012, M["white"], bevel=0.002)
    cyl("downlight", x, y, 0.038, Z0 + H - 0.024, Z0 + H - 0.02, M["downlight"], bevel=0.0)
    sl = bpy.data.lights.new("downlight_spot", "SPOT")
    sl.energy, sl.color, sl.spot_size, sl.spot_blend, sl.shadow_soft_size = float(OPTS.get("down", 55)), (1.0, 0.84, 0.64), math.radians(110), 0.7, 0.04
    so = bpy.data.objects.new("downlight_spot", sl)
    INTERIOR.objects.link(so)
    so.location = (x, y, Z0 + H - 0.04)

# ---------------------------------------------------------------- 8. the patio: deck, pavers, pool, beds, swing, dog house
K.STAGE[0] = "deck_frame"
DZ = Z0 - 0.05
dx0, dy0, dx1, dy1 = DECK
for x in [dx0 + 0.1 + k * (dx1 - dx0 - 0.2) / 5 for k in range(6)]:
    for y in (dy0 + 0.3, (dy0 + dy1) / 2, dy1 - 0.15):
        box("poste_deck", x - 0.05, x + 0.05, y - 0.05, y + 0.05, 0.0, DZ - 0.19, M["joist"], bevel=0.004)
for k in range(int((dx1 - dx0) / 0.4) + 1):
    x = dx0 + 0.05 + k * 0.4
    if x > dx1 - 0.04:
        break
    box("viga_deck", x - 0.025, x + 0.025, dy0, dy1, DZ - 0.19, DZ - 0.03, M["joist"], bevel=0.003)
K.STAGE[0] = "deck"
y = dy0 + 0.002
while y < dy1 - 0.01:
    yb = min(dy1, y + 0.14)
    box("tabla", dx0, dx1, y + 0.003, yb - 0.003, DZ - 0.03, DZ, M["deck"], bevel=0.004, seg=1)
    y = yb
for x, y0_, y1_ in ((dx0, dy0, dy1), (dx1, dy0, dy1)):
    box("fascia", x - 0.02, x + 0.02, y0_, y1_, DZ - 0.22, DZ, M["deck"], bevel=0.003)
box("fascia", dx0, dx1, dy1 - 0.02, dy1 + 0.02, DZ - 0.22, DZ, M["deck"], bevel=0.003)
for k in range(3):  # three steps down from the deck to the pavers
    box("escalon_deck", 8.0, 10.6, dy1 + 0.02 + k * 0.3, dy1 + 0.02 + (k + 1) * 0.3, 0.0, DZ - 0.12 * (k + 1), M["deck"], bevel=0.004, seg=1)

K.STAGE[0] = "pavers"
px0, py0, px1, py1 = PAVERS
ix0, iy0, ix1, iy1 = POOL[0] - 0.4, POOL[1] - 0.4, POOL[2] + 0.4, POOL[3] + 0.4  # the coping ring
st = 0.6
gx = px0
while gx < px1 - 0.01:
    xb = min(px1, gx + st)
    gy = py0
    while gy < py1 - 0.01:
        yb = min(py1, gy + st)
        if not (xb > ix0 and gx < ix1 and yb > iy0 and gy < iy1):
            box("adoquin", gx + 0.006, xb - 0.006, gy + 0.006, yb - 0.006, -0.03, 0.03, M["paver"], bevel=0.006, seg=1)
        gy = yb
    gx = xb

K.STAGE[0] = "pool"
PB = -1.4  # depth
wx0, wy0, wx1, wy1 = POOL
box("alberca_fondo", wx0 - 0.2, wx1 + 0.2, wy0 - 0.2, wy1 + 0.2, PB - 0.2, PB, M["concrete"], bevel=0.0)
for a in ((wx0 - 0.2, wx0, wy0 - 0.2, wy1 + 0.2), (wx1, wx1 + 0.2, wy0 - 0.2, wy1 + 0.2), (wx0, wx1, wy0 - 0.2, wy0), (wx0, wx1, wy1, wy1 + 0.2)):
    box("alberca_muro", *a, PB, -0.05, M["concrete"], bevel=0.0)
box("alberca_piso", wx0, wx1, wy0, wy1, PB, PB + 0.01, M["pool_tile"], bevel=0.0)
for a in ((wx0, wx0 + 0.01, wy0, wy1), (wx1 - 0.01, wx1, wy0, wy1), (wx0, wx1, wy0, wy0 + 0.01), (wx0, wx1, wy1 - 0.01, wy1)):
    box("alberca_mosaico", *a, PB, -0.06, M["pool_tile"], bevel=0.0)
for k in range(3):  # the steps in at the deck end
    box("alberca_escalon", wx1 - 0.01 - 0.35 * (k + 1), wx1 - 0.01 - 0.35 * k, wy0 + 0.01, wy0 + 1.4, PB, -0.36 - 0.35 * k, M["pool_tile"], bevel=0.0)
K.STAGE[0] = "coping"
CW = 0.4
n_cp = 0
for (x0, x1, y0, y1) in ((wx0 - CW, wx1 + CW, wy0 - CW, wy0), (wx0 - CW, wx1 + CW, wy1, wy1 + CW), (wx0 - CW, wx0, wy0, wy1), (wx1, wx1 + CW, wy0, wy1)):
    ln = max(x1 - x0, y1 - y0)
    n = max(1, round(ln / 0.6))
    for k in range(n):
        if x1 - x0 > y1 - y0:
            box("remate", x0 + (x1 - x0) * k / n + 0.004, x0 + (x1 - x0) * (k + 1) / n - 0.004, y0, y1, -0.05, 0.04, M["coping"], bevel=0.012)
        else:
            box("remate", x0, x1, y0 + (y1 - y0) * k / n + 0.004, y0 + (y1 - y0) * (k + 1) / n - 0.004, -0.05, 0.04, M["coping"], bevel=0.012)
K.STAGE[0] = "water"
WATER = box("agua", wx0 + 0.01, wx1 - 0.01, wy0 + 0.01, wy1 - 0.01, PB + 0.01, -0.12, M["water"], bevel=0.0)
for x in (wx0 + 1.5, (wx0 + wx1) / 2, wx1 - 1.5):
    lo = light("pool_light", "AREA", (x, wy1 - 0.03, -0.7), float(OPTS.get("pool", 120)), (0.55, 1.0, 0.95), 0.16, rot=(-math.pi / 2, 0, 0))

K.STAGE[0] = "loungers"


def lounger(x, y, yaw):
    fr = Fr((x, y), yaw)
    zb = -Z0  # lb() adds Z0: these stand on the pavers
    for sx in (-1, 1):
        lb(fr, "camastro_lado", sx * 0.33 - 0.025, sx * 0.33 + 0.025, -0.95, 0.95, zb + 0.03, zb + 0.32, M["cedar"], 0.01)
    for k in range(10):
        y0 = -0.95 + k * 0.13
        lb(fr, "camastro_tabla", -0.31, 0.31, y0 + 0.01, y0 + 0.11, zb + 0.28, zb + 0.31, M["cedar"], 0.006)
    lb(fr, "camastro_colchon", -0.3, 0.3, -0.95, 0.4, zb + 0.31, zb + 0.39, M["cushion"], 0.03, 4)
    back = obox("camastro_respaldo", tuple(fr.at(0, 0.68)) + (0.6,), (0.6, 0.6, 0.06), (math.radians(-55), 0, fr.r), M["cushion"], bevel=0.025, seg=3)
    back.location.z = 0.62


lounger(9.9, 15.9, -90)
lounger(9.9, 17.4, -90)
cyl("sombrilla_poste", 9.9, 19.0, 0.02, 0.03, 2.3, M["steel"], bevel=0.003)
cyl("sombrilla", 9.9, 19.0, 1.25, 2.05, 2.5, M["cushion"], bevel=0.02, r2=0.03, verts=8)  # an eight-panel canopy

K.STAGE[0] = "outdoor"
if not place("outdoor_table_chair_set_01", 10.9, 11.6, z=DZ, yaw=0, height=0.95):
    cyl("mesa_ext", 10.9, 11.6, 0.45, DZ + 0.72, DZ + 0.75, M["cedar"], bevel=0.005)
    cyl("mesa_ext_pie", 10.9, 11.6, 0.04, DZ, DZ + 0.72, M["black"], bevel=0.003)
for x, y in ((6.6, 12.6), (12.2, 10.5)):
    place("potted_plant_04", x, y, z=DZ, yaw=x * 40 % 360, height=0.9) or cyl("maceta", x, y, 0.22, DZ, DZ + 0.5, M["ceramic"], bevel=0.02)

K.STAGE[0] = "beds"
for bx, by in BEDS:
    x0, x1, y0, y1 = bx, bx + 1.3, by, by + 1.9
    for (a0, a1, b0, b1) in ((x0, x1, y0, y0 + 0.05), (x0, x1, y1 - 0.05, y1), (x0, x0 + 0.05, y0 + 0.05, y1 - 0.05), (x1 - 0.05, x1, y0 + 0.05, y1 - 0.05)):
        for c in range(3):
            box("huerto_tabla", a0, a1, b0, b1, 0.005 + c * 0.15, 0.145 + c * 0.15, M["cedar"], bevel=0.005, seg=1)
    box("huerto_tierra", x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, 0.0, 0.4, M["soil"], bevel=0.0)
K.STAGE[0] = "veggies"
for i, (bx, by) in enumerate(BEDS):
    for r_ in range(2):
        for c_ in range(4):
            x, y = bx + 0.35 + r_ * 0.6, by + 0.3 + c_ * 0.43
            if i == 1:  # tomato cages
                cyl("tutor", x, y, 0.008, 0.4, 1.2, M["cedar"], bevel=0.0)
                for z in (0.6, 0.8, 1.0):
                    K.sphere("jitomate", x + 0.06, y + (z - 0.8) * 0.2, z, 0.035, M["tomato"], seg=12)
                place_variant("shrub_04", x, y, z=0.38, yaw=(x * 53 + y * 19) % 360, height=0.55, k=c_) or K.sphere("mata", x, y, 0.75, 0.18, M["leaf"], squash=1.8, seg=16)
            elif not place_variant("shrub_04", x, y, z=0.38, yaw=(x * 97 + y * 31) % 360, height=0.32, k=r_ * 4 + c_):
                K.sphere("lechuga", x, y, 0.47, 0.14, M["leaf2"] if (r_ + c_) % 2 else M["leaf"], squash=0.6, seg=16)

K.STAGE[0] = "swing"
sx, sy = SWING
for xx in (sx - 1.2, sx + 1.2):
    for dy in (-0.7, 0.7):
        K.tube("columpio_pata", (xx, sy + dy, 0.0), (xx, sy, 2.2), 0.035, M["swing_steel"])
K.tube("columpio_viga", (sx - 1.3, sy, 2.2), (sx + 1.3, sy, 2.2), 0.045, M["swing_steel"])
for k, xx in enumerate((sx - 0.55, sx + 0.55)):
    for d_ in (-0.2, 0.2):
        K.tube("cadena", (xx + d_, sy, 2.17), (xx + d_, sy, 0.5), 0.008, M["chain"])
    box("asiento", xx - 0.25, xx + 0.25, sy - 0.1, sy + 0.1, 0.46, 0.5, M["seat"], bevel=0.015)
box("arenero", sx - 1.5, sx + 1.5, sy - 1.0, sy + 1.0, -0.02, 0.02, principled("arena", (0.75, 0.65, 0.48), 0.95), bevel=0.0)

K.STAGE[0] = "doghouse"
hx, hy = DOGHOUSE
box("casita_base", hx - 0.45, hx + 0.45, hy - 0.55, hy + 0.55, 0.0, 0.06, M["cedar"], bevel=0.005)
for (a0, a1, b0, b1) in ((hx - 0.45, hx - 0.41, hy - 0.55, hy + 0.55), (hx + 0.41, hx + 0.45, hy - 0.55, hy + 0.55), (hx - 0.41, hx + 0.41, hy + 0.51, hy + 0.55)):
    box("casita_muro", a0, a1, b0, b1, 0.06, 0.7, M["cedar"], bevel=0.005)
for a0, a1 in ((hx - 0.41, hx - 0.15), (hx + 0.15, hx + 0.41)):
    box("casita_frente", a0, a1, hy - 0.55, hy - 0.51, 0.06, 0.7, M["cedar"], bevel=0.005)
box("casita_dintel", hx - 0.15, hx + 0.15, hy - 0.55, hy - 0.51, 0.5, 0.7, M["cedar"], bevel=0.005)
for s_ in (-1, 1):
    obox("casita_techo", (hx + s_ * 0.27, hy, 0.86), (0.66, 1.25, 0.04), (0, s_ * math.radians(38), 0), M["dog_roof"], bevel=0.008)
cyl("plato", hx - 0.1, hy - 0.85, 0.12, 0.0, 0.06, M["steel"], bevel=0.01)

# ---------------------------------------------------------------- 9. the fence, picket by picket; the gate; the path
K.STAGE[0] = "fence"
FH = 1.05
x0, y0, x1, y1 = LOT
runs = [((x0, y0), (GATE[0], y0)), ((GATE[1], y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
n_pick = 0
for (ax_, ay_), (bx_, by_) in runs:
    a, b = Vector((ax_, ay_)), Vector((bx_, by_))
    d = (b - a)
    ln = d.length
    d.normalize()
    nposts = max(1, round(ln / 2.4))
    for k in range(nposts + 1):
        p = a + d * (ln * k / nposts)
        box("poste", p.x - 0.045, p.x + 0.045, p.y - 0.045, p.y + 0.045, 0.0, FH + 0.12, M["fence"], bevel=0.01)
        box("poste_tapa", p.x - 0.06, p.x + 0.06, p.y - 0.06, p.y + 0.06, FH + 0.12, FH + 0.16, M["fence"], bevel=0.01)
    for z in (0.25, FH - 0.25):
        q0, q1 = a, b
        n_ = Vector((-d.y, d.x)) * 0.05
        pts = [q0 + n_ - n_ * 0.5, q0 + n_ + n_ * 0.3, q1 + n_ - n_ * 0.5, q1 + n_ + n_ * 0.3]
        box("riel", min(v.x for v in pts), max(v.x for v in pts), min(v.y for v in pts), max(v.y for v in pts), z, z + 0.08, M["fence"], bevel=0.006)
    k = 0
    s = 0.07
    while s < ln - 0.05:
        p = a + d * s + Vector((-d.y, d.x)) * 0.075
        bm = bmesh.new()
        w2, th = 0.04, 0.011  # a picket 8 x 2.2 cm with a pointed top
        prof = [(-w2, 0.0), (w2, 0.0), (w2, FH - 0.06), (0.0, FH), (-w2, FH - 0.06)]
        fv = [bm.verts.new((u, -th, v)) for u, v in prof]
        bv = [bm.verts.new((u, th, v)) for u, v in prof]
        bm.faces.new(fv)
        bm.faces.new(list(reversed(bv)))
        for i in range(5):
            bm.faces.new((fv[i], fv[(i + 1) % 5], bv[(i + 1) % 5], bv[i]))
        bm.normal_update()
        o = K._obj("picket", bm, [M["fence"]])
        o.location = (p.x, p.y, 0.02)
        o.rotation_euler = (0, 0, math.atan2(d.y, d.x))
        K._finish(o, 0.004, 1)
        n_pick += 1
        s += 0.13
print(f"pickets: {n_pick}")
# the gate stands open
gp = Vector((GATE[1], y0))
for k in range(11):
    p = gp + Vector((-0.13 * k * math.cos(math.radians(70)), 0.13 * k * math.sin(math.radians(70)) * -1))
    box("reja_tabla", p.x - 0.04, p.x + 0.04, p.y - 0.011, p.y + 0.011, 0.05, FH - 0.02, M["fence"], bevel=0.004)
K.STAGE[0] = "path"
y = y0 + 0.2
k = 0
while y < -1.1:
    w_ = 0.55 + 0.1 * math.sin(k * 1.7)
    obox("laja", (6.1 + 0.1 * math.sin(k * 2.3), y + 0.25, 0.0), (w_, 0.45, 0.06), (0, 0, math.radians(8 * math.sin(k * 3.1))), M["laja"], bevel=0.015, seg=2)
    y += 0.62
    k += 1

# ---------------------------------------------------------------- 10. planting: trees, shrubs along the front, grass clumps on the lawn
K.STAGE[0] = "garden"
TREES = [("island_tree_01", -2.2, 23.0, 6.0), ("island_tree_02", 14.3, 12.5, 5.2), ("island_tree_03", 13.8, -3.6, 4.6), ("tree_small_02", -2.4, -2.6, 4.2),
         ("island_tree_02", 4.0, 23.2, 5.5)]
for mid, x, y, h in TREES:
    if not place(mid, x, y, z=-0.05, yaw=(x * 37 + y * 11) % 360, height=h):
        cyl("tronco", x, y, 0.12, 0.0, h * 0.45, M["joist"], bevel=0.01)
        K.sphere("copa", x, y, h * 0.65, h * 0.32, M["leaf"], squash=0.9, seg=24)
for i, (x, y) in enumerate(((8.6, -0.75), (9.9, -0.75), (11.2, -0.75), (0.6, -0.75), (2.0, -0.8), (3.4, -0.8))):
    if not place_variant("shrub_01", x, y, z=0.0, yaw=i * 61, height=0.85, k=i):
        K.sphere("arbusto", x, y, 0.4, 0.45, M["leaf2"], squash=0.85, seg=18)
for i, (x, y) in enumerate(((-0.8, 11.0), (-0.8, 12.4), (12.9, 23.0), (8.0, 23.6), (13.0, 7.0), (13.0, 2.0))):
    if not place_variant("shrub_04", x, y, z=0.0, yaw=i * 77, height=1.0, k=i):
        K.sphere("arbusto", x, y, 0.45, 0.5, M["leaf"], squash=0.85, seg=18)
# grass clumps scattered on the lawn, kept off the hard surfaces (instances: cheap)


def hard(x, y):
    m_ = 0.35
    for (a0, b0, a1, b1) in ((-0.5, -0.5, 12.5, 10.5), (DECK[0] - m_, DECK[1] - m_, DECK[2] + m_, DECK[3] + 1.0), (PAVERS[0] - m_, PAVERS[1] - m_, PAVERS[2] + m_, PAVERS[3] + m_),
                             (5.2, -5.0, 7.0, 0.2), (SWING[0] - 1.6, SWING[1] - 1.1, SWING[0] + 1.6, SWING[1] + 1.1), (DOGHOUSE[0] - 0.7, DOGHOUSE[1] - 1.1, DOGHOUSE[0] + 0.7, DOGHOUSE[1] + 0.8),
                             (-3.0, 15.8, -1.4, 22.5)):
        if a0 <= x <= a1 and b0 <= y <= b1:
            return True
    return False


def grass_field(density):
    """A real lawn: thousands of Poly Haven grass clumps scattered by geometry nodes over every lawn cell (0.5 m grid,
    the hard surfaces left out). Instances, so Cycles keeps one copy of each clump in memory."""
    vs = K.model_variants("grass_medium_01")
    hs = [mx.z - mn.z for _, mn, mx in vs]
    base = float(OPTS.get("grass_h", 0.14)) / (sum(hs) / len(hs))  # short lawn clumps
    gset = bpy.data.collections.new("grass_set")
    for coll, mn, mx in vs:
        coll.instance_offset = ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)
        gset.children.link(coll)
    bm = bmesh.new()
    cell = 0.5
    nx, ny = int((LOT[2] - LOT[0]) / cell), int((LOT[3] - LOT[1]) / cell)
    for i in range(nx):
        for j in range(ny):
            x0_, y0_ = LOT[0] + i * cell, LOT[1] + j * cell
            if hard(x0_ + cell / 2, y0_ + cell / 2):
                continue
            v = [bm.verts.new((x0_ + a_, y0_ + b_, 0.0)) for a_, b_ in ((0, 0), (cell, 0), (cell, cell), (0, cell))]
            bm.faces.new(v)
    me = bpy.data.meshes.new("lawn_cells")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("grass_field", me)
    scene.collection.objects.link(ob)
    ng = bpy.data.node_groups.new("grass_scatter", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N_, L_ = ng.nodes, ng.links
    gi, go = N_.new("NodeGroupInput"), N_.new("NodeGroupOutput")
    dist = N_.new("GeometryNodeDistributePointsOnFaces")
    dist.distribute_method = "POISSON"
    dist.inputs["Distance Min"].default_value = 0.06
    dist.inputs["Density Max"].default_value = density
    dist.inputs["Seed"].default_value = 26
    L_.new(gi.outputs[0], dist.inputs["Mesh"])
    ci = N_.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = gset
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    iop = N_.new("GeometryNodeInstanceOnPoints")
    L_.new(dist.outputs["Points"], iop.inputs["Points"])
    L_.new(ci.outputs[0], iop.inputs["Instance"])
    iop.inputs["Pick Instance"].default_value = True
    ri = N_.new("FunctionNodeRandomValue")
    ri.data_type = "INT"
    ri.inputs["Min"].default_value = 0
    ri.inputs["Max"].default_value = len(vs) - 1
    ri.inputs["Seed"].default_value = 3
    L_.new(ri.outputs["Value"], iop.inputs["Instance Index"])
    rr = N_.new("FunctionNodeRandomValue")
    rr.data_type = "FLOAT_VECTOR"
    rr.inputs["Min"].default_value = (0, 0, 0)
    rr.inputs["Max"].default_value = (0.12, 0.12, 6.283)
    rr.inputs["Seed"].default_value = 5
    L_.new(rr.outputs["Value"], iop.inputs["Rotation"])
    rs = N_.new("FunctionNodeRandomValue")
    rs.data_type = "FLOAT"
    rs.inputs["Min"].default_value = base * 0.6
    rs.inputs["Max"].default_value = base * 1.4
    rs.inputs["Seed"].default_value = 9
    L_.new(rs.outputs["Value"], iop.inputs["Scale"])
    L_.new(iop.outputs["Instances"], go.inputs[0])
    mod = ob.modifiers.new("grass", "NODES")
    mod.node_group = ng
    return ob, len(me.polygons) * cell * cell * density


GRASS = None
n_grass = 0
if "grass_medium_01" in K.ASSETS:
    GRASS, n_grass = grass_field(float(OPTS.get("grass", 90)))
# trees beyond the fence: the neighbours' gardens, so the lot does not float in a flat green
for i, (mid, x, y, h) in enumerate((("island_tree_01", -9.0, 4.0, 7.0), ("island_tree_03", -8.0, 16.0, 6.0), ("island_tree_02", -10.0, 27.0, 7.5),
                                     ("island_tree_01", 21.0, 6.0, 6.5), ("island_tree_02", 22.0, 19.0, 7.0), ("island_tree_03", 6.0, 30.0, 6.5),
                                     ("tree_small_02", 14.0, 29.0, 5.0), ("tree_small_02", 20.5, -2.0, 4.5), ("island_tree_02", -15.0, -3.0, 8.0),
                                     ("island_tree_03", -16.0, 10.0, 7.0), ("island_tree_01", -14.0, 22.0, 7.5), ("tree_small_02", -6.5, 30.5, 5.0),
                                     ("island_tree_02", 0.0, 33.0, 8.0), ("island_tree_01", 12.0, 35.0, 7.0), ("island_tree_03", 27.0, 28.0, 8.0),
                                     ("island_tree_02", 28.0, 10.0, 7.5), ("island_tree_01", 26.0, -4.0, 7.0), ("tree_small_02", -9.0, -9.5, 5.0),
                                     ("tree_small_02", 22.0, -9.5, 5.5))):
    place(mid, x, y, z=-0.05, yaw=i * 47, height=h)
print(f"grass clumps: about {int(n_grass)}")

rng_far = random.Random(99)
for i in range(int(OPTS.get("far_trees", 90))):
    a_ = rng_far.uniform(0, 2 * math.pi)
    r_ = rng_far.uniform(30, 90)
    x_, y_ = 6.0 + r_ * math.cos(a_), 9.75 + r_ * math.sin(a_) * 1.2
    place(("island_tree_01", "island_tree_02", "island_tree_03", "tree_small_02")[i % 4], x_, y_, z=-0.1, yaw=rng_far.uniform(0, 360), height=rng_far.uniform(6, 11))
    K.PARTS[-1] = (K.PARTS[-1][0], "context") if K.PARTS and K.PARTS[-1][0].name.startswith(("island", "tree")) else K.PARTS[-1]

# ---------------------------------------------------------------- the neighbourhood beyond the fence: a street, two neighbours' walls
K.STAGE[0] = "context"
CTX_CONCRETE = M["concrete"].copy()  # their own materials: the film treats the context as site
CTX_CONCRETE.name = "ctx_concrete"
CTX_STUCCO = stucco("ctx_stucco", (0.74, 0.68, 0.58))
box("banqueta", LOT[0] - 30, LOT[2] + 30, -7.0, -5.2, -0.3, 0.12, CTX_CONCRETE, bevel=0.01)
box("calle", LOT[0] - 30, LOT[2] + 30, -14.0, -7.0, -0.3, 0.0, textured("asfalto", "brushed_concrete", 3.0, value=0.3, sat=0.2, rough=(0.3, 0.6)), bevel=0.0)
for x_ in (LOT[0] - 0.45, LOT[2] + 0.45):  # the neighbours' block walls just past the side fences
    box("barda_vecino", x_ - 0.08, x_ + 0.08, LOT[1] + 0.2, LOT[3] + 0.45, 0.0, 2.2, CTX_STUCCO, bevel=0.01)
box("barda_fondo", LOT[0] - 0.53, LOT[2] + 0.53, LOT[3] + 0.37, LOT[3] + 0.53, 0.0, 2.2, CTX_STUCCO, bevel=0.01)
context_parts = [o for o, st in K.PARTS if st == "context"]

# ---------------------------------------------------------------- light: sky HDRI and the sun at 225 degrees (south-west)
world = bpy.data.worlds.new("sky")
scene.world = world
world.use_nodes = True
WN, WL = world.node_tree.nodes, world.node_tree.links
bg = WN["Background"]
HDRI = "kloofendal_48d_partly_cloudy_puresky"
if HDRI in K.ASSETS:
    env = WN.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(K.ASSETS[HDRI])
    WL.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = float(OPTS.get("sky", 1.1))
else:
    sky = WN.new("ShaderNodeTexSky")
    try:
        sky.sky_type = "NISHITA"
    except TypeError:
        pass
    WL.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = float(OPTS.get("sky", 0.25))
SUN_AZ, SUN_EL = math.radians(float(OPTS.get("sun_az", 225))), math.radians(float(OPTS.get("sun_el", 38)))
sun_d = bpy.data.lights.new("sun", "SUN")
sun_d.energy = float(OPTS.get("sun", 4.2))
sun_d.angle = math.radians(1.2)
sun_d.color = (1.0, 0.92, 0.8)
SUN = bpy.data.objects.new("sun", sun_d)
scene.collection.objects.link(SUN)
to_sun = Vector((math.cos(SUN_EL) * math.cos(SUN_AZ), math.cos(SUN_EL) * math.sin(SUN_AZ), math.sin(SUN_EL)))
SUN.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()

# roof parts: the dollhouse hides them
ROOF_STAGES = {"roof", "parapet", "roof_items", "ceiling_skin"}
ROOF = [o for o, st in K.PARTS if st in ROOF_STAGES]


def show_roof(on):
    for o in ROOF:
        o.hide_render = not on


SHOT = {
    # high over the street's south-west corner: the whole lot, the house, the pool behind
    "hero": dict(loc=(-11.0, -16.0, 15.0), target=(6.0, 9.5, 0.5), lens=30, roof=True, lights=False, ev=0.0),
    # the dollhouse: no roof, looking down into the rooms
    "dollhouse": dict(loc=(-6.5, -10.5, 17.5), target=(6.0, 5.0, 0.6), lens=30, roof=False, lights=False, ev=0.0),
    # on the pavers past the pool, looking back at the deck and the open glass of the bedroom
    "patio": dict(loc=(3.0, 21.5, 1.6), target=(8.5, 10.5, 1.2), lens=22, roof=True, lights=True, ev=0.2),
    # from the dining table corner into the living room
    "living": dict(loc=(7.0, 4.4, Z0 + 1.35), target=(0.5, 1.2, Z0 + 1.0), lens=18, roof=True, lights=True, ev=0.6),
    # the kitchen from the hall
    "kitchen": dict(loc=(4.6, 5.6, Z0 + 1.45), target=(0.8, 9.0, Z0 + 1.0), lens=18, roof=True, lights=True, ev=0.6),
    # the main bedroom out through the slide to the deck and the pool
    "bedroom": dict(loc=(11.6, 6.6, Z0 + 1.4), target=(8.5, 14.0, Z0 + 0.6), lens=18, roof=True, lights=True, ev=0.6),
}
print(f"built in {time.time() - t0:.1f} s, {len(K.PARTS)} parts")
if OPTS.get("blend"):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "casa1.blend"))
for s in ([] if FILM else SHOTS):
    c = SHOT[s]
    show_roof(c["roof"])
    INTERIOR.hide_render = not c["lights"]
    scene.camera = K.camera("cam_" + s, c["loc"], c["target"], c["lens"])
    scene.view_settings.exposure = float(OPTS.get(f"{s}_ev", c["ev"]))
    scene.render.filepath = os.path.join(OUT, f"render_{s}{OPTS.get('tag', '')}.png")
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"{s}: rendered in {time.time() - t1:.1f} s -> {scene.render.filepath}", flush=True)
