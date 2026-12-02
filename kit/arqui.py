"""SIMULAB ARQUI, the shared builder: a design written as numbers (casas/<name>/plan.py) becomes the whole scene, every
part its own object with its build stage, the same way casas/casa1/build.py builds Casa 1 by hand.

What it builds, in order: footings, the plinth, the floor slab, castillos, block walls course by course, lintels and the
bond beam, the roof (a flat slab with its parapet, tinaco and condensers, or a gable roof: rafters, tongue-and-groove
boards, standing-seam sheets), plaster and paint, stone veneer and timber cladding, floors tile by tile (tile, wood,
small, checker, polished concrete), windows, shop fronts, glass and timber doors, the furniture (a library of pieces,
from a barber chair to an espresso machine), ceiling lights, 3D letters for the signs, and the site: street, sidewalk
and curb, pavers, a deck, planters, umbrellas, string lights, street lamps, a portal, parking, a fire pit, rocks,
trees, a mountain terrain, and the neighbours as context.

It is not imported: a design's build.py reads its plan.py into PLAN and runs this file in its own namespace, so the
film (kit/filmkit.py) and the sketch (kit/plan_render.py) find every name they need (K, scene, M, Z0, H, LOT, ROOMS,
LAWN, GRASS, INTERIOR, SUN, SHOT, POOL, DZ) in the build. Then build.py calls finish() for the stills.
"""
import math
import os
import random
import time

import bmesh
import bpy
from mathutils import Matrix, Vector

import bkit as K
from bkit import box, cyl, obox, light, place, place_variant, textured, principled, glass, fabric, inp, math_node, mix_rgb, noise_tex, ocoord, bump_into

KIT_DIR = os.path.dirname(os.path.abspath(K.__file__))
P = PLAN  # noqa: F821  (set by the design's build.py)
NAME = P["NAME"]
OPTS, SHOTS = K.args(tuple(P.get("STILLS", ("hero", "dollhouse", "inside"))))
scene = K.setup(OPTS, samples=128)
FILM = K.FILM
OUT = str(OPTS.get("out", os.path.join(os.environ.get("SIMULAB_ARQUI_OUT") or "simulab-arqui-out", NAME)))
os.makedirs(OUT, exist_ok=True)
random.seed(P.get("SEED", 26))
t0 = time.time()

# ---------------------------------------------------------------- the plan
SX, SY = P["SX"], P["SY"]
Z0 = P.get("Z0", 0.40)  # finished floor over the ground
H = P.get("H", 2.40)  # floor to the underside of the slab (or to the wall plate under a gable roof)
SLAB = 0.12
WALLS, OPENINGS, ROOMS, FURN = P["WALLS"], P["OPENINGS"], P["ROOMS"], P.get("FURN", [])
LOT = P["LOT"]
SITE = P.get("SITE", [])
FIN = P.get("FINISH", {})
ROOF = P.get("ROOF", {"kind": "flat"})
POOL = None  # the film digs a hole through the paper only for a pool
DZ = Z0 - 0.05  # deck level
HARD = []  # rectangles the grass stays off (x0, y0, x1, y1)
HOUSE_RECT = (-0.4, -0.4, SX + 0.4, SY + 0.4)
HARD.append(HOUSE_RECT)

K.FALLBACK.update({
    "concrete_wall_008": (0.55, 0.54, 0.52), "brushed_concrete": (0.62, 0.61, 0.58), "white_plaster_02": (0.86, 0.84, 0.8),
    "marble_01": (0.86, 0.84, 0.8), "oak_veneer_01": (0.55, 0.38, 0.24), "wood_floor_deck": (0.42, 0.3, 0.2),
    "aerial_grass_rock": (0.2, 0.32, 0.1), "rough_linen": (0.8, 0.78, 0.74), "wool_boucle": (0.86, 0.84, 0.8),
    "large_sandstone_blocks_01": (0.7, 0.66, 0.58), "brown_mud_leaves_01": (0.18, 0.12, 0.08), "concrete_tiles": (0.7, 0.69, 0.66),
    "acg_grass": (0.16, 0.26, 0.08), "acg_soil": (0.16, 0.11, 0.07), "acg_stones": (0.6, 0.57, 0.52),
    "red_brick_03": (0.5, 0.26, 0.18), "castle_wall_slates": (0.36, 0.35, 0.33), "asphalt_02": (0.13, 0.13, 0.13),
})


# ---------------------------------------------------------------- materials (made on first use: a design only needs the textures it uses)
def paint(name, color, rough=0.78, grain=0.25):
    """Wall paint: a flat colour with a faint roller texture, matte."""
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
    """Painted render: the paint colour, the plaster scan as a gentle light-dark variation and its relief, dust at the foot."""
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
    if grime:
        geo = N.new("ShaderNodeNewGeometry")
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])
        hgt = N.new("ShaderNodeMapRange")
        hgt.inputs["From Min"].default_value, hgt.inputs["From Max"].default_value = 0.05, 0.65
        hgt.inputs["To Min"].default_value, hgt.inputs["To Max"].default_value = 1.0, 0.0
        L.new(sep.outputs["Z"], hgt.inputs["Value"])
        patch = noise_tex(N, L, ocoord(N, L, tc), 2.2, 4.0, 0.6)
        amt = math_node(N, L, "MULTIPLY", math_node(N, L, "MULTIPLY", hgt.outputs[0], patch), grime * 1.6)
        base = b.inputs["Base Color"].links[0].from_socket
        L.new(mix_rgb(N, L, amt, base, (0.42, 0.37, 0.3, 1), "MIX"), b.inputs["Base Color"])
        drift = noise_tex(N, L, ocoord(N, L, tc), 0.35, 2.0, 0.5)
        base2 = b.inputs["Base Color"].links[0].from_socket
        L.new(mix_rgb(N, L, math_node(N, L, "MULTIPLY", drift, 0.12), base2, (color[0] * 0.86, color[1] * 0.84, color[2] * 0.8, 1), "MIX"), b.inputs["Base Color"])
    if nor is not None:
        nm = N.new("ShaderNodeNormalMap")
        L.new(nor, nm.inputs["Color"])
        L.new(nm.outputs["Normal"], b.inputs["Normal"])
    if K.LAST_DISP is not None:
        bump_into(N, L, b, K.LAST_DISP, relief, 0.004 * size)
    return m


def soil():
    for tex in ("acg_soil", "brown_mud_leaves_01"):
        if tex in K.ASSETS:
            return textured("soil", tex, 1.2, value=0.7, rough=(0.3, 0.7), relief=0.8)
    return principled("soil", (0.16, 0.11, 0.07), 0.95)


def grass_ground(name="lawn", tex=None, value=0.62, sat=0.62):
    tex = tex or ("acg_grass" if "acg_grass" in K.ASSETS else "aerial_grass_rock")
    m = textured(name, tex, 2.0 if tex == "acg_grass" else 4.0, value=value, sat=sat, hue=0.49, rough=(0.3, 0.7), relief=0.6)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    if b.inputs["Base Color"].links:
        src = b.inputs["Base Color"].links[0].from_socket
        tc = N.new("ShaderNodeTexCoord")
        v = noise_tex(N, L, tc.outputs["Object"], 0.09, 4.0, 0.55)
        dry = K.ramp(N, L, v, [(0.35, (1.0, 1.0, 1.0)), (0.7, (1.25, 1.05, 0.62))])
        L.new(mix_rgb(N, L, 1.0, src, dry, "MULTIPLY"), b.inputs["Base Color"])
    return m


def leather(name, color):
    m, N, L, b = K.new_mat(name)
    inp(b, "Base Color", (*color, 1))
    inp(b, "Roughness", 0.38)
    tc = N.new("ShaderNodeTexCoord")
    v = N.new("ShaderNodeTexVoronoi")
    v.inputs["Scale"].default_value = 260.0
    L.new(ocoord(N, L, tc), v.inputs["Vector"])
    bump_into(N, L, b, v.outputs["Distance"], 0.25, 0.0008)
    return m


def checker_tile(name, color, rough=0.12):
    m = principled(name, color, rough)
    m["plan_cat"] = "other"
    return m


def stripes(name, colors, turns=2.2):
    """The barber pole: a helix of colour bands round the z axis (object space)."""
    m, N, L, b = K.new_mat(name)
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    at = math_node(N, L, "ARCTAN2", sep.outputs[1], sep.outputs[0])
    u = math_node(N, L, "ADD", math_node(N, L, "DIVIDE", at, 2 * math.pi), math_node(N, L, "MULTIPLY", sep.outputs[2], turns))
    fr = math_node(N, L, "FRACT", u)
    stops = [(i / len(colors), c) for i, c in enumerate(colors)]
    L.new(K.ramp(N, L, fr, stops, "CONSTANT"), b.inputs["Base Color"])
    inp(b, "Roughness", 0.2)
    inp(b, ["Coat Weight", "Coat"], 1.0)
    return m


def corrugated(name, color, pitch=0.07, metal=0.6):
    """Corrugated metal (a rolling shutter, a roof sheet): sine ribs as a bump along z (object space)."""
    m, N, L, b = K.new_mat(name)
    inp(b, "Base Color", (*color, 1))
    inp(b, "Roughness", 0.45)
    inp(b, "Metallic", metal)
    tc = N.new("ShaderNodeTexCoord")
    w = N.new("ShaderNodeTexWave")
    w.wave_type = "BANDS"
    w.bands_direction = "Z"
    w.inputs["Scale"].default_value = 1.0 / pitch / 6.283 * 6.283
    L.new(tc.outputs["Object"], w.inputs["Vector"])
    bump_into(N, L, b, w.outputs["Fac"], 0.6, 0.004)
    return m


def seam_roof(name, color, pitch=0.5):
    """Standing-seam metal sheet: a fine rib every pitch metres along x, slightly glossy."""
    m, N, L, b = K.new_mat(name)
    inp(b, "Base Color", (*color, 1))
    inp(b, "Roughness", 0.42)
    inp(b, "Metallic", 0.7)
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    fr = math_node(N, L, "FRACT", math_node(N, L, "DIVIDE", sep.outputs[0], pitch))
    rib = K.ramp(N, L, fr, [(0.0, (1, 1, 1)), (0.03, (0, 0, 0)), (0.97, (0, 0, 0)), (1.0, (1, 1, 1))])
    bump_into(N, L, b, rib, 1.0, 0.006)
    v = noise_tex(N, L, ocoord(N, L, tc), 0.6, 3.0, 0.5)
    L.new(mix_rgb(N, L, math_node(N, L, "MULTIPLY", v, 0.15), (*color, 1), (color[0] * 1.3, color[1] * 1.3, color[2] * 1.3, 1)), b.inputs["Base Color"])
    return m


def chalk_board(name):
    m, N, L, b = K.new_mat(name)
    tc = N.new("ShaderNodeTexCoord")
    n = noise_tex(N, L, ocoord(N, L, tc), 4.0, 6.0, 0.6)
    L.new(K.ramp(N, L, n, [(0.3, (0.035, 0.045, 0.04)), (0.75, (0.09, 0.1, 0.095))]), b.inputs["Base Color"])
    inp(b, "Roughness", 0.92)
    return m


def asphalt(name):
    if "asphalt_02" in K.ASSETS:
        return textured(name, "asphalt_02", 3.0, value=0.75, sat=0.3, rough=(0.3, 0.6), relief=0.4)
    return textured(name, "brushed_concrete", 3.0, value=0.3, sat=0.2, rough=(0.3, 0.6))


def tag_cat(m, cat):
    m["plan_cat"] = cat
    return m


FC = FIN.get("colors", {})
RECIPES = {
    "block": lambda: textured("block", "concrete_wall_008", 1.2, value=0.85, sat=0.4, rough=(0.3, 0.6), relief=0.5),
    "concrete": lambda: textured("concrete", "brushed_concrete", 2.0, value=0.9, sat=0.5, rough=(0.4, 0.5)),
    "footing": lambda: textured("footing", "brushed_concrete", 2.0, value=0.7, sat=0.4, rough=(0.3, 0.6)),
    "stucco": lambda: stucco("stucco", FC.get("stucco", (0.84, 0.8, 0.72)), grime=0.35),
    "charcoal": lambda: tag_cat(stucco("charcoal", FC.get("charcoal", (0.085, 0.085, 0.09)), grime=0.15), "wall"),
    "paint": lambda: paint("paint_white", FC.get("paint", (0.86, 0.84, 0.8))),
    "accent": lambda: paint("paint_accent", FC.get("accent", (0.56, 0.6, 0.5))),
    "accent2": lambda: tag_cat(paint("paint_accent2", FC.get("accent2", (0.1, 0.2, 0.17))), "wall"),
    "ceiling": lambda: paint("paint_ceiling", FC.get("ceiling", (0.9, 0.89, 0.86)), grain=0.1),
    "plinth": lambda: textured("plinth", "large_sandstone_blocks_01", 1.4, value=0.85, sat=0.6, rough=(0.3, 0.6), relief=0.6),
    "brick": lambda: tag_cat(textured("brick", "red_brick_03", 1.4, value=0.95, sat=0.9, rough=(0.3, 0.6), relief=0.6), "wall"),
    "slate": lambda: tag_cat(textured("slate", "castle_wall_slates", 1.4, value=0.9, sat=0.7, rough=(0.3, 0.6), relief=0.8), "wall"),
    "tile": lambda: textured("tile", "marble_01", 1.2, value=0.92, sat=0.4, tint=(1.0, 0.96, 0.9), rough=(0.25, 0.15)),
    "small": lambda: textured("tile_bath", "marble_01", 0.7, value=0.8, sat=0.2, tint=(0.92, 0.94, 0.96), rough=(0.25, 0.12)),
    "wood": lambda: textured("plank", "oak_veneer_01", 1.6, value=0.9, sat=0.9, rough=(0.4, 0.25)),
    "polished": lambda: textured("polished_concrete", "brushed_concrete", 2.5, value=1.0, sat=0.4, rough=(0.25, 0.18)),
    "tile_white": lambda: checker_tile("tile_white", (0.84, 0.84, 0.82)),
    "tile_black": lambda: checker_tile("tile_black", (0.022, 0.022, 0.024), 0.14),
    "firme": lambda: principled("firme", (0.32, 0.31, 0.3), 0.9),
    "frame": lambda: principled("aluminium", (0.06, 0.06, 0.065), 0.35, 0.6),
    "frame_light": lambda: principled("aluminium_natural", (0.62, 0.63, 0.64), 0.3, 1.0),
    "glass": lambda: glass("glass"),
    "door": lambda: textured("door", "oak_veneer_01", 1.0, value=0.6, sat=1.0, rough=(0.4, 0.3)),
    "handle": lambda: principled("handle", (0.8, 0.79, 0.76), 0.25, 1.0),
    "oak": lambda: textured("oak", "oak_veneer_01", 1.0, value=1.0, rough=(0.4, 0.3)),
    "walnut": lambda: textured("walnut", "oak_veneer_01", 1.0, value=0.45, sat=1.1, rough=(0.4, 0.25)),
    "pine": lambda: textured("pine", "oak_veneer_01", 1.0, value=1.15, sat=0.7, tint=(1.0, 0.93, 0.8), rough=(0.4, 0.3)),
    "cladding": lambda: tag_cat(textured("cladding", "oak_veneer_01", 1.0, value=0.32, sat=0.9, tint=(0.9, 0.85, 0.8), rough=(0.4, 0.4)), "wall"),
    "beam": lambda: textured("beam", "oak_veneer_01", 1.2, value=0.55, sat=1.0, rough=(0.4, 0.35)),
    "black": lambda: principled("black", (0.025, 0.025, 0.027), 0.45, 0.3),
    "steel": lambda: principled("steel", (0.75, 0.74, 0.72), 0.22, 1.0),
    "chrome": lambda: principled("chrome", (0.92, 0.92, 0.92), 0.06, 1.0),
    "brass": lambda: principled("brass", (0.8, 0.6, 0.32), 0.25, 1.0),
    "white": lambda: principled("white_lacquer", (0.86, 0.85, 0.82), 0.35),
    "sage": lambda: principled("sage", FC.get("cabinet", (0.42, 0.47, 0.4)), 0.5),
    "marble": lambda: textured("marble", "marble_01", 1.0, value=1.0, rough=(0.2, 0.08)),
    "ceramic": lambda: principled("ceramic", (0.92, 0.92, 0.9), 0.08),
    "ceramic_black": lambda: principled("ceramic_black", (0.03, 0.03, 0.032), 0.1),
    "mirror": lambda: principled("mirror", (0.95, 0.95, 0.95), 0.0, 1.0),
    "boucle": lambda: fabric("boucle", (0.8, 0.77, 0.71), bump=0.7, size=0.18, nmap="wool_boucle"),
    "linen": lambda: fabric("linen", (0.88, 0.86, 0.82)),
    "linen_greige": lambda: fabric("linen_greige", (0.62, 0.56, 0.48)),
    "rust": lambda: fabric("rust", (0.55, 0.24, 0.12)),
    "olive": lambda: fabric("olive", (0.36, 0.38, 0.22)),
    "rug": lambda: fabric("rug", FC.get("rug", (0.74, 0.69, 0.6)), bump=0.8, size=0.2),
    "towel": lambda: fabric("towel", (0.92, 0.91, 0.88), bump=0.9, size=0.05),
    "canvas": lambda: fabric("canvas", FC.get("canvas", (0.06, 0.06, 0.065)), rough=0.85),
    "umbrella": lambda: fabric("umbrella_fabric", FC.get("umbrella", (0.86, 0.82, 0.72))),
    "leather": lambda: leather("leather_black", (0.028, 0.026, 0.025)),
    "leather_tan": lambda: leather("leather_tan", (0.36, 0.17, 0.07)),
    "shade": lambda: K.paper("shade", (0.95, 0.9, 0.82), strength=0.0),
    "deck": lambda: textured("deck", "wood_floor_deck", 1.6, rot=math.pi / 2, value=0.8, sat=0.9, rough=(1.0, 0.05), relief=0.4),
    "joist": lambda: textured("joist", "oak_veneer_01", 1.0, value=0.5, sat=0.8, rough=(0.3, 0.6)),
    "paver": lambda: textured("paver", "concrete_tiles", 1.2, value=0.95, sat=0.4, rough=(0.3, 0.55), relief=0.3),
    "sidewalk": lambda: textured("sidewalk", "brushed_concrete", 2.0, value=0.95, sat=0.35, rough=(0.3, 0.55), relief=0.3),
    "curb": lambda: textured("curb", "brushed_concrete", 1.5, value=0.8, sat=0.3, rough=(0.3, 0.6)),
    "asphalt": lambda: asphalt("asphalt"),
    "line_white": lambda: principled("road_white", (0.8, 0.8, 0.78), 0.6),
    "line_yellow": lambda: principled("road_yellow", (0.85, 0.62, 0.08), 0.6),
    "line_blue": lambda: principled("road_blue", (0.08, 0.25, 0.6), 0.6),
    "laja": lambda: textured("laja", "acg_stones" if "acg_stones" in K.ASSETS else "large_sandstone_blocks_01", 1.0, value=1.0, sat=0.7, rough=(0.3, 0.5), relief=0.6),
    "gravel": lambda: textured("gravel", "acg_stones" if "acg_stones" in K.ASSETS else "brushed_concrete", 0.45, value=0.8, sat=0.5, rough=(0.3, 0.6), relief=0.9),
    "lawn": lambda: grass_ground(),
    "field": lambda: grass_ground("field", "aerial_grass_rock", value=0.55, sat=0.55),
    "roof_coat": lambda: textured("roof_coat", "brushed_concrete", 2.0, value=0.85, sat=0.3, tint=(0.66, 0.25, 0.16), rough=(0.3, 0.55), relief=0.4),
    "metal_roof": lambda: seam_roof("metal_roof", FC.get("roof", (0.075, 0.08, 0.085))),
    "soil": soil,
    "cedar": lambda: textured("cedar", "oak_veneer_01", 1.0, value=0.7, sat=1.1, tint=(1.0, 0.85, 0.7), rough=(0.3, 0.5)),
    "tank": lambda: principled("tinaco", (0.05, 0.05, 0.055), 0.4),
    "leaf": lambda: principled("leaf", (0.12, 0.3, 0.06), 0.6),
    "leaf2": lambda: principled("leaf2", (0.2, 0.38, 0.08), 0.6),
    "tomato": lambda: principled("tomato", (0.7, 0.07, 0.03), 0.3),
    "cushion": lambda: fabric("cushion", (0.9, 0.88, 0.84)),
    "downlight": lambda: K.emissive("downlight", (1.0, 0.86, 0.68), 12.0),
    "sign": lambda: K.emissive("sign_light", FC.get("sign", (1.0, 0.86, 0.62)), 9.0),
    "sign_green": lambda: K.emissive("sign_green", (0.15, 1.0, 0.35), 7.0),
    "bulb": lambda: K.emissive("bulb", (1.0, 0.72, 0.4), 22.0),
    "led": lambda: K.emissive("led_strip", (1.0, 0.82, 0.6), 6.0),
    "neon": lambda: K.emissive("neon", FC.get("neon", (1.0, 0.18, 0.32)), 14.0),
    "fire": lambda: K.emissive("fire", (1.0, 0.42, 0.1), 28.0),
    "ember": lambda: K.emissive("ember", (1.0, 0.22, 0.04), 6.0),
    "screen": lambda: principled("screen", (0.01, 0.012, 0.016), 0.08, 0.0, (0.2, 0.32, 0.45), 0.6),
    "chalk_board": lambda: chalk_board("chalk_board"),
    "chalk": lambda: principled("chalk", (0.85, 0.85, 0.82), 0.95),
    "pole": lambda: stripes("barber_stripes", [(0.85, 0.84, 0.8), (0.6, 0.04, 0.04), (0.85, 0.84, 0.8), (0.04, 0.12, 0.45)]),
    "shutter": lambda: corrugated("shutter", (0.45, 0.46, 0.46)),
    "pastry": lambda: principled("pastry", (0.62, 0.34, 0.1), 0.55),
    "cream": lambda: principled("cream", (0.95, 0.9, 0.78), 0.5),
    "chocolate": lambda: principled("chocolate", (0.12, 0.06, 0.03), 0.4),
    "coffee": lambda: principled("coffee_bag", (0.32, 0.22, 0.14), 0.8),
    "paper": lambda: principled("paper_white", (0.92, 0.91, 0.88), 0.8),
    "fridge_glow": lambda: K.emissive("fridge_glow", (0.9, 0.95, 1.0), 2.5),
    "bark": lambda: textured("bark", "oak_veneer_01", 0.6, value=0.35, sat=0.6, rough=(0.3, 0.7), relief=0.8),
    "rock": lambda: textured("rock", "castle_wall_slates" if "castle_wall_slates" in K.ASSETS else "large_sandstone_blocks_01", 1.0, value=0.8, sat=0.4, rough=(0.3, 0.6), relief=0.9),
    "ctx_stucco": lambda: stucco("ctx_stucco", (0.74, 0.68, 0.58)),
    "ctx_concrete": lambda: textured("ctx_concrete", "brushed_concrete", 2.0, value=0.85, sat=0.4, rough=(0.4, 0.5)),
    "ctx_asphalt": lambda: asphalt("ctx_asphalt"),
    "ctx_glass": lambda: principled("ctx_glass", (0.03, 0.035, 0.04), 0.05, 0.0),
    "ctx_shutter": lambda: corrugated("ctx_shutter", (0.42, 0.43, 0.43)),
    "ctx_frame": lambda: principled("ctx_frame", (0.08, 0.08, 0.085), 0.4, 0.5),
    "ctx_tank": lambda: principled("ctx_tinaco", (0.05, 0.05, 0.055), 0.4),
    "terrain": lambda: grass_ground("terrain", "aerial_grass_rock", value=0.5, sat=0.6),
}
PALETTE = [(0.62, 0.08, 0.06), (0.06, 0.22, 0.5), (0.9, 0.72, 0.12), (0.1, 0.42, 0.2), (0.88, 0.86, 0.8), (0.75, 0.32, 0.08),
           (0.35, 0.12, 0.35), (0.1, 0.1, 0.1), (0.85, 0.5, 0.55), (0.3, 0.6, 0.75)]
FLOWERS = [(0.85, 0.08, 0.12), (0.95, 0.75, 0.1), (0.95, 0.4, 0.6), (0.9, 0.9, 0.88), (0.55, 0.2, 0.7), (0.98, 0.45, 0.08)]
for i, c in enumerate(PALETTE):
    RECIPES[f"p{i}"] = (lambda c=c, i=i: principled(f"product_{i}", c, 0.35))
for i, c in enumerate(FLOWERS):
    RECIPES[f"fl{i}"] = (lambda c=c, i=i: principled(f"flower_{i}", c, 0.55))
for nm, c in FIN.get("ctx_colors", {}).items():
    RECIPES["ctx_" + nm] = (lambda c=c, nm=nm: stucco("ctx_" + nm, c))
for nm, c in FIN.get("paints", {}).items():
    RECIPES[nm] = (lambda c=c, nm=nm: tag_cat(paint("paint_" + nm, c), "wall"))


class _Mats(dict):
    def __missing__(self, key):
        self[key] = RECIPES[key]()
        return self[key]


M = _Mats()
if "wood_floor_deck" in K.ASSETS:
    K.boards(M["deck"], 0.14, 2.4, axis="y", shade=0.85)
INTERIOR = bpy.data.collections.new("interior_lights")
scene.collection.children.link(INTERIOR)


def interior_light(name, kind, loc, energy, color=(1.0, 0.8, 0.58), size=0.06, rot=(0, 0, 0), spot=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy, ld.color, ld.shadow_soft_size = energy, color, size
    if spot:
        ld.spot_size, ld.spot_blend = math.radians(spot[0]), spot[1]
    lo = bpy.data.objects.new(name, ld)
    INTERIOR.objects.link(lo)
    lo.location, lo.rotation_euler = loc, rot
    return lo


# ---------------------------------------------------------------- walls: centrelines -> runs, openings and castillos cut out
def wall_frame(w):
    (ax, ay), (bx, by), t, s0, s1, ext = WALLS[w]
    d = Vector((bx - ax, by - ay))
    ln = d.length
    d.normalize()
    return Vector((ax, ay)), d, ln, t, s0, s1, ext


def wall_rect(w, s_a, s_b, grow=0.0, off=0.0):
    """The footprint of wall w between distances s_a and s_b from its point a, optionally offset sideways (x0, x1, y0, y1)."""
    a, d, ln, t, *_ = wall_frame(w)
    n = Vector((-d.y, d.x))
    p, q = a + d * s_a + n * off, a + d * s_b + n * off
    hw = t / 2 + grow
    pts = [p + n * hw, p - n * hw, q + n * hw, q - n * hw]
    return min(v.x for v in pts), max(v.x for v in pts), min(v.y for v in pts), max(v.y for v in pts)


def side_rect(w, s_a, s_b, side, d0, d1):
    """A strip parallel to wall w on one side (side=+1 left of a->b, -1 right), from d0 to d1 off its centreline."""
    a, d, ln, t, *_ = wall_frame(w)
    n = Vector((-d.y, d.x)) * side
    p, q = a + d * s_a, a + d * s_b
    pts = [p + n * d0, p + n * d1, q + n * d0, q + n * d1]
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


def auto_columns():
    """Castillos at every wall end and junction, and along the outside walls every 3.6 m or less, off the openings."""
    pts = {}
    for (a, b, *_r) in WALLS:
        for p in (a, b):
            pts[(round(p[0], 3), round(p[1], 3))] = True
    for w, (a, b, t, s0, s1, ext) in enumerate(WALLS):
        if not ext:
            continue
        A, d, ln, *_ = wall_frame(w)
        ops = [(o[1] - 0.15, o[1] + o[2] + 0.15) for o in OPENINGS if o[0] == w]
        n = max(1, math.ceil(ln / 3.6))
        for k in range(1, n):
            s = ln * k / n
            for c0, c1 in ops:
                if c0 < s < c1:
                    s = c0 if s - c0 < c1 - s else c1
            if any(c0 < s < c1 for c0, c1 in ops) or s < 0.6 or s > ln - 0.6:
                continue
            p = A + d * s
            pts[(round(p.x, 3), round(p.y, 3))] = True
    return list(pts)


COLUMNS = P.get("COLUMNS") or auto_columns()
COL = 0.15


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
    runs, pieces = [], []
    for w in range(len(WALLS)):
        a, d, ln, t, s0, s1, ext = wall_frame(w)
        ops = [o for o in OPENINGS if o[0] == w]
        for s_a, s_b in subtract((s0, ln - s1), [(o[1], o[1] + o[2]) for o in ops]):
            runs.append((w, s_a, s_b, 0.0, H))
        for o in ops:
            _, s, wd, sill, hh, kind, ex = o
            if sill > 0:
                pieces.append((w, s, s + wd, 0.0, sill, "sill", o))
            if sill + hh < H - 0.01:
                pieces.append((w, s, s + wd, sill + hh, H, "head", o))
    return runs, pieces


RUNS, PIECES = wall_runs()


def tag(o, **kw):
    for k_, v in kw.items():
        o[k_] = v
    return o


# ---------------------------------------------------------------- 1. the ground, footings, plinth, floor slab
K.STAGE[0] = "site"
GROUND = P.get("GROUND", {"lot": "lawn", "far": "field"})
GX0, GY0, GX1, GY1 = LOT[0] - 600, LOT[1] - 600, LOT[2] + 600, LOT[3] + 600
GROUND_M = M[GROUND.get("lot", "lawn")].copy()  # its own copy: the film fades the ground in with the wave, never a built part
GROUND_M.name = "ground_lot"
LAWN = [box("lawn", LOT[0], LOT[2], LOT[1], LOT[3], -2.0, GROUND.get("z", 0.0), GROUND_M, bevel=0.0)]
K.PARTS.pop()
if GROUND.get("far", "field") != "terrain":
    for (a0, a1, b0, b1) in ((GX0, GX1, GY0, LOT[1]), (GX0, GX1, LOT[3], GY1), (GX0, LOT[0], LOT[1], LOT[3]), (LOT[2], GX1, LOT[1], LOT[3])):
        LAWN.append(box("campo", a0, a1, b0, b1, -2.0, GROUND.get("z", 0.0) - 0.005, M[GROUND.get("far", "field")], bevel=0.0))
        K.PARTS.pop()

K.STAGE[0] = "footings"
for w in range(len(WALLS)):
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    n = max(1, round((ln - s0 - s1) / 1.2))
    for k in range(n):
        x0, x1, y0, y1 = wall_rect(w, s0 + (ln - s0 - s1) * k / n, s0 + (ln - s0 - s1) * (k + 1) / n, 0.1)
        box("footing", x0, x1, y0, y1, -0.3, 0.05, M["footing"], bevel=0.01)
K.STAGE[0] = "plinth"
PL_COURSES = max(1, round((Z0 - 0.05) / 0.175))
for w in range(len(WALLS)):
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    n = max(1, round((ln - s0 - s1) / 0.4))
    for k in range(n):
        x0, x1, y0, y1 = wall_rect(w, s0 + (ln - s0 - s1) * k / n, s0 + (ln - s0 - s1) * (k + 1) / n, 0.01 if ext else 0.0)
        for c in range(PL_COURSES):
            za, zb = 0.05 + (Z0 - 0.05) * c / PL_COURSES, 0.05 + (Z0 - 0.05) * (c + 1) / PL_COURSES
            box("plinth_block", x0, x1, y0, y1, za, zb, M[FIN.get("plinth", "plinth")] if ext else M["block"], bevel=0.006, seg=1)
K.STAGE[0] = "slab_floor"
for nm, (x0, y0, x1, y1, fl) in ROOMS.items():
    nx, ny = max(1, round((x1 - x0) / 2.0)), max(1, round((y1 - y0) / 2.0))
    for i in range(nx):
        for j in range(ny):
            box("firme", x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny,
                max(0.0, Z0 - 0.12), Z0 - 0.02, M["firme"], bevel=0.0)

# ---------------------------------------------------------------- 2. castillos, blocks course by course, lintels, the bond beam
K.STAGE[0] = "castillos"
for cx, cy in COLUMNS:
    box("castillo", cx - COL / 2, cx + COL / 2, cy - COL / 2, cy + COL / 2, Z0 - 0.02, Z0 + H, M["concrete"], bevel=0.004)
BL, BH = 0.40, 0.20
K.STAGE[0] = "blocks"
n_blocks = 0


def lay_blocks(w, s_a, s_b, z0, z1):
    global n_blocks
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


TOP = H - 0.20
for w, s_a, s_b, z0, z1 in RUNS:
    for c0, c1 in subtract((s_a, s_b), col_cuts(w)):
        lay_blocks(w, c0, c1, 0.0, TOP)
for w, s_a, s_b, z0, z1, kind, o in PIECES:
    if kind == "sill":
        lay_blocks(w, s_a, s_b, z0, z1)
    elif kind == "head" and z0 < TOP - 0.25:  # a tall head over a low opening: block up to the lintel
        pass
K.STAGE[0] = "lintels"
for w, s_a, s_b, z0, z1, kind, o in PIECES:
    if kind == "head" and z0 < TOP:
        x0, x1, y0, y1 = wall_rect(w, s_a - 0.15, s_b + 0.15)
        box("lintel", x0, x1, y0, y1, Z0 + z0, Z0 + min(TOP, z0 + 0.2), M["concrete"], bevel=0.004)
        if z0 + 0.2 < TOP - 0.05:
            lay_blocks(w, s_a, s_b, z0 + 0.2, TOP)
K.STAGE[0] = "cadena"
for w in range(len(WALLS)):
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    n = max(1, round((ln - s0 - s1) / 2.0))
    for k in range(n):
        x0, x1, y0, y1 = wall_rect(w, s0 + (ln - s0 - s1) * k / n, s0 + (ln - s0 - s1) * (k + 1) / n)
        box("cadena", x0, x1, y0, y1, Z0 + TOP, Z0 + H, M["concrete"], bevel=0.004)
print(f"blocks: {n_blocks}")

# ---------------------------------------------------------------- 3. the roof
ZR = Z0 + H + SLAB
RX0, RX1, RY0, RY1 = -0.075 - ROOF.get("drip", 0.25), SX + 0.075 + ROOF.get("drip", 0.25), -0.075 - ROOF.get("drip", 0.25), SY + 0.075 + ROOF.get("drip", 0.25)
VAULT = ROOF.get("vault")  # (x0, x1): rooms between these x have no flat ceiling, the roof boards show
GABLE = ROOF.get("kind") == "gable"
if GABLE:
    RIDGE_Y = ROOF.get("ridge_y", SY / 2)
    PITCH = ROOF.get("rise", 2.0) / (RIDGE_Y + 0.075)
    OVER, OVER_X = ROOF.get("over", 0.8), ROOF.get("over_x", 0.6)
    ZE = Z0 + H  # the wall plate


def roof_z(y):
    """The top of the rafters over plan point y (gable roofs): ZE at the outside face of the eave walls, up to the ridge."""
    if not GABLE:
        return ZR
    return ZE + 0.2 + PITCH * (min(y, 2 * RIDGE_Y - y) + 0.075)


def ceiling_z(x, y):
    """Where the room ends overhead at (x, y): the flat ceiling, or under a vault the underside of the roof boards."""
    if GABLE and VAULT and VAULT[0] <= x <= VAULT[1]:
        return roof_z(y)
    return Z0 + H


if not GABLE:
    K.STAGE[0] = "roof"
    nx, ny = max(1, round((RX1 - RX0) / 1.6)), max(1, round((RY1 - RY0) / 1.6))
    for i in range(nx):
        for j in range(ny):
            box("losa", RX0 + (RX1 - RX0) * i / nx, RX0 + (RX1 - RX0) * (i + 1) / nx, RY0 + (RY1 - RY0) * j / ny, RY0 + (RY1 - RY0) * (j + 1) / ny,
                Z0 + H, ZR, M[FIN.get("ext", "stucco")], bevel=0.0, mats=[M["roof_coat"], M[FIN.get("ext", "stucco")], M["ceiling"]])
    K.STAGE[0] = "parapet"
    PT, PH = 0.12, ROOF.get("parapet", 0.35)
    for side, (x0, x1, y0, y1) in enumerate(((RX0, RX1, RY0, RY0 + PT), (RX0, RX1, RY1 - PT, RY1), (RX0, RX0 + PT, RY0 + PT, RY1 - PT), (RX1 - PT, RX1, RY0 + PT, RY1 - PT))):
        mat = M[FIN.get("front", FIN.get("ext", "stucco"))] if side == 0 else M[FIN.get("ext", "stucco")]
        ph = PH + (ROOF.get("front_up", 0.0) if side == 0 else 0.0)
        ln = max(x1 - x0, y1 - y0)
        n = max(1, round(ln / 2.0))
        for k in range(n):
            if x1 - x0 > y1 - y0:
                box("pretil", x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n, y0, y1, ZR, ZR + ph, mat, bevel=0.006)
            else:
                box("pretil", x0, x1, y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n, ZR, ZR + ph, mat, bevel=0.006)
    K.STAGE[0] = "roof_items"
    for it in ROOF.get("items", [("tank", SX * 0.75, SY * 0.8)]):
        kind, x, y = it[0], it[1], it[2]
        if kind == "tank":
            box("tank_base", x - 0.7, x + 0.7, y - 0.7, y + 0.7, ZR, ZR + 0.3, M["concrete"], bevel=0.01)
            cyl("tinaco", x, y, 0.55, ZR + 0.3, ZR + 1.7, M["tank"], bevel=0.05, seg=4)
            cyl("tinaco_lid", x, y, 0.25, ZR + 1.7, ZR + 1.78, M["tank"], bevel=0.02)
        elif kind == "ac":  # a mini-split condenser on its stand
            for dx in (-0.35, 0.35):
                box("ac_pata", x + dx - 0.02, x + dx + 0.02, y - 0.18, y + 0.18, ZR, ZR + 0.25, M["steel"], bevel=0.003)
            box("ac_unidad", x - 0.45, x + 0.45, y - 0.17, y + 0.17, ZR + 0.25, ZR + 0.92, M["white"], bevel=0.015)
            cyl("ac_rejilla", x + 0.1, y - 0.175, 0.24, ZR + 0.36, ZR + 0.84, M["black"], bevel=0.0)
        elif kind == "solar":  # a solar water heater: tubes on a tilted frame and the tank on top
            for k in range(10):
                obox("tubo_solar", (x - 0.9 + k * 0.2, y, ZR + 0.65), (0.055, 1.6, 0.055), (math.radians(-35), 0, 0), M["glass"], bevel=0.02)
            cyl("termo", x, y + 0.75, 0.22, ZR + 1.05, ZR + 1.5, M["steel"], bevel=0.02)
            obox("termo_cuerpo", (x, y + 0.75, ZR + 1.25), (2.1, 0.44, 0.44), (0, 0, 0), M["steel"], bevel=0.05)
            for dx in (-0.95, 0.95):
                K.tube("solar_pata", (x + dx, y - 0.55, ZR), (x + dx, y + 0.8, ZR + 1.05), 0.02, M["steel"])
        elif kind == "vent":
            cyl("vent", x, y, 0.06, ZR, ZR + 0.45, M["concrete"], bevel=0.01)
        elif kind == "skylight":
            box("domo_base", x - 0.5, x + 0.5, y - 0.5, y + 0.5, ZR, ZR + 0.15, M["concrete"], bevel=0.01)
            K.sphere("domo", x, y, ZR + 0.15, 0.48, M["glass"], squash=0.35, seg=24)
else:
    # the gable: rafters every 0.6 m, a ridge beam, tongue-and-groove boards on top, standing-seam sheets on those
    K.STAGE[0] = "rafters"
    xs = []
    x = -OVER_X + 0.05
    while x <= SX + OVER_X - 0.04:
        xs.append(x)
        x += 0.6
    for x in xs:
        for (ya, yb) in ((-OVER - 0.075, RIDGE_Y), (2 * RIDGE_Y + OVER + 0.075, RIDGE_Y)):
            za, zb = roof_z(ya) - 0.1, roof_z(yb) - 0.1
            K.beam("viga", (x, ya, za), (x, yb, zb), 0.07, 0.2, M["beam"], bevel=0.004)
    K.beam("cumbrera", (-OVER_X, RIDGE_Y, roof_z(RIDGE_Y) - 0.15), (SX + OVER_X, RIDGE_Y, roof_z(RIDGE_Y) - 0.15), 0.18, 0.3, M["beam"], bevel=0.006)
    K.STAGE[0] = "roof_deck"  # 1x6 boards across the rafters (the vault's ceiling seen from inside)
    for (y_eave, sgn) in ((-OVER - 0.075, 1), (2 * RIDGE_Y + OVER + 0.075, -1)):
        run = abs(RIDGE_Y - y_eave)
        n = int(run / 0.145)
        for k in range(n):
            ya, yb = y_eave + sgn * k * 0.145, y_eave + sgn * (k + 1) * 0.145
            yc = (ya + yb) / 2
            z = roof_z(yc) + 0.011
            ang = math.atan(PITCH) * sgn
            obox("machimbre", ((SX) / 2, yc, z), (SX + 2 * OVER_X, 0.142 / math.cos(math.atan(PITCH)), 0.022), (ang, 0, 0), M["pine"], bevel=0.003, seg=1)
    K.STAGE[0] = "roof"  # standing-seam sheets, 1 m wide, eave to ridge
    xa = -OVER_X
    while xa < SX + OVER_X - 0.01:
        xb = min(SX + OVER_X, xa + 1.0)
        for (y_eave, sgn) in ((-OVER - 0.075, 1), (2 * RIDGE_Y + OVER + 0.075, -1)):
            yc = (y_eave + RIDGE_Y) / 2
            ln = abs(RIDGE_Y - y_eave) / math.cos(math.atan(PITCH))
            obox("lamina", ((xa + xb) / 2, yc, roof_z(yc) + 0.045), (xb - xa - 0.004, ln, 0.03), (math.atan(PITCH) * sgn, 0, 0), M["metal_roof"], bevel=0.004, seg=1)
        xa = xb
    obox("caballete", (SX / 2, RIDGE_Y, roof_z(RIDGE_Y) + 0.075), (SX + 2 * OVER_X, 0.36, 0.04), (0, 0, 0), M["metal_roof"], bevel=0.01)
    for (y_eave, sgn) in ((-OVER - 0.075, 1), (2 * RIDGE_Y + OVER + 0.075, -1)):  # fascia boards and the gutter
        z = roof_z(y_eave)
        box("fascia", -OVER_X, SX + OVER_X, y_eave - 0.03, y_eave + 0.03, z - 0.12, z + 0.06, M["beam"], bevel=0.004)
        K.tube("canal", (-OVER_X, y_eave - 0.09 * sgn, z - 0.05), (SX + OVER_X, y_eave - 0.09 * sgn, z - 0.05), 0.065, M["metal_roof"])
    K.STAGE[0] = "gable"  # the triangles over the end walls (and any wall listed in ROOF["gables"]): vertical boards up to the roof
    for gw in ROOF.get("gables", []):
        a, d, ln, t, s0, s1, ext = wall_frame(gw)
        s = -0.075 if ext else 0.0
        while s < ln + (0.075 if ext else 0.0) - 0.02:
            sb = min(ln + (0.075 if ext else 0.0), s + 0.145)
            pmid = a + d * ((s + sb) / 2)
            ztop = roof_z(pmid.y) - 0.02
            if ztop > ZE + 0.03:
                x0, x1, y0, y1 = wall_rect(gw, s + 0.003, sb - 0.003)
                box("tabla_gablete", x0, x1, y0, y1, ZE, ztop, M["pine"] if not ext else M["cladding"], bevel=0.003, seg=1)
                if ext and VAULT and VAULT[0] - 0.2 <= pmid.x <= VAULT[1] + 0.2 and 0.0 < s < ln:  # seen from the vault: pine inside
                    x0, x1, y0, y1 = side_rect(gw, s + 0.003, sb - 0.003, 1, t / 2, t / 2 + 0.02)
                    box("forro_gablete", x0, x1, y0, y1, ZE, ztop - 0.01, M["pine"], bevel=0.003, seg=1)
            s = sb
print(f"roof: {ROOF.get('kind', 'flat')}")

# ---------------------------------------------------------------- 4. plaster: the walls' two faces
K.STAGE[0] = "plaster"
SK = 0.015
WALL_FIN = FIN.get("walls", {})  # {wall: {"out": key, "in": key}}
ACCENTS = FIN.get("accents", [])  # (wall, side +1 left / -1 right, s0, s1, key)


def face_mat(w, side):
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    wf = WALL_FIN.get(w, {})
    if ext:
        return M[wf.get("out", FIN.get("ext", "stucco"))] if side == -1 else M[wf.get("in", FIN.get("int", "paint"))]
    return M[wf.get("left" if side == 1 else "right", FIN.get("int", "paint"))]


def skin(w, s_a, s_b, z0, z1):
    for side in (1, -1):
        mat = face_mat(w, side)
        cuts = [(max(s_a, a0), min(s_b, a1), key) for (ww, sd, a0, a1, key) in ACCENTS if ww == w and sd == side and a0 < s_b and a1 > s_a]
        pos = s_a
        for c0, c1, key in sorted(cuts):
            if c0 - pos > 0.01:
                _skin_piece(w, pos, c0, z0, z1, side, mat)
            _skin_piece(w, c0, c1, z0, z1, side, M[key])
            pos = c1
        if s_b - pos > 0.01:
            _skin_piece(w, pos, s_b, z0, z1, side, mat)


def _skin_piece(w, s_a, s_b, z0, z1, side, mat):
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    x0, x1, y0, y1 = side_rect(w, s_a, s_b, side, t / 2 + 0.0005, t / 2 + SK)
    zz0 = Z0 + z0
    if ext and side == -1 and z0 == 0.0:
        zz0 = Z0 - 0.02
    ztop = Z0 + z1
    if GABLE and VAULT and z1 >= H - 1e-6 and not ext:  # partitions under a vault stop at the plate; the gable boards go on up
        pass
    box("aplanado", x0, x1, y0, y1, zz0, ztop, mat, bevel=0.002)


for w, s_a, s_b, z0, z1 in RUNS:
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    if ext:
        skin(w, s_a - (0.015 if s_a <= s0 + 0.001 else 0.0), s_b + (0.015 if s_b >= ln - s1 - 0.001 else 0.0), 0.0, H)
    else:
        skin(w, s_a, s_b, 0.0, H)
for w, s_a, s_b, z0, z1, kind, o in PIECES:
    skin(w, s_a, s_b, z0, z1)
for o in OPENINGS:
    w, s, wd, sill, hh, kind, ex = o
    for e in (s, s + wd):
        x0, x1, y0, y1 = wall_rect(w, e - 0.006, e + 0.006)
        box("jamb", x0, x1, y0, y1, Z0 + sill, Z0 + min(H, sill + hh), M["paint"], bevel=0.0)
    if sill + hh < H - 0.01:
        x0, x1, y0, y1 = wall_rect(w, s, s + wd)
        box("soffit", x0, x1, y0, y1, Z0 + sill + hh - 0.006, Z0 + sill + hh, M["paint"], bevel=0.0)
K.STAGE[0] = "ceiling_skin"
for nm, (x0, y0, x1, y1, fl) in ROOMS.items():
    if GABLE and VAULT and VAULT[0] - 0.01 <= x0 and x1 <= VAULT[1] + 0.01:
        continue
    box("plafon", x0, x1, y0, y1, Z0 + H - 0.012, Z0 + H, M["ceiling"], bevel=0.0)

# stone veneer and timber cladding over the outside faces
VEN = FIN.get("veneer")  # (key, top over the ground)
CLAD = FIN.get("cladding")  # (key, from height over the ground, board width)


def ext_openings(w):
    return [o for o in OPENINGS if o[0] == w]


if VEN:
    K.STAGE[0] = "veneer"
    vkey, vtop = VEN
    for w in range(len(WALLS)):
        a, d, ln, t, s0, s1, ext = wall_frame(w)
        if not ext:
            continue
        cuts = [(o[1], o[1] + o[2]) for o in ext_openings(w) if o[3] < vtop - Z0]
        for s_a, s_b in subtract((-0.115, ln + 0.115), cuts):
            n = max(1, round((s_b - s_a) / 1.2))
            for k in range(n):
                sa, sb = s_a + (s_b - s_a) * k / n, s_a + (s_b - s_a) * (k + 1) / n
                x0, x1, y0, y1 = side_rect(w, sa, sb, -1, t / 2 + SK, t / 2 + SK + 0.04)
                box("piedra", x0, x1, y0, y1, 0.0, vtop, M[vkey], bevel=0.008, seg=1)
        for o in ext_openings(w):  # a stone sill under every window that sits in the stone band
            if 0 < o[3] and Z0 + o[3] < vtop + 0.02:
                pass
if CLAD:
    K.STAGE[0] = "cladding"
    ckey, cz0, cw = CLAD
    n_clad = 0
    for w in range(len(WALLS)):
        a, d, ln, t, s0, s1, ext = wall_frame(w)
        if not ext:
            continue
        ops = ext_openings(w)
        s = -0.13
        while s < ln + 0.13 - 0.02:
            sb = min(ln + 0.13, s + cw)
            sm = (s + sb) / 2
            pm = a + d * sm
            ztop = (roof_z(pm.y) - 0.04) if (GABLE and w in ROOF.get("gables", [])) else Z0 + H + (0.2 if GABLE else SLAB)
            spans = [(cz0, ztop)]
            for o in ops:
                if o[1] - 0.02 < sm < o[1] + o[2] + 0.02:
                    lo_, hi_ = Z0 + o[3] - (0.02 if o[3] > 0 else 1.0), Z0 + o[3] + o[4] + 0.02
                    spans = [(za, zb) for za, zb in [(sp[0], min(sp[1], lo_)) for sp in spans] + [(max(sp[0], hi_), sp[1]) for sp in spans] if zb - za > 0.05]
            for za, zb in spans:
                x0, x1, y0, y1 = side_rect(w, s + 0.004, sb - 0.004, -1, t / 2 + SK + 0.012, t / 2 + SK + 0.034)
                box("tabla", x0, x1, y0, y1, za, zb, M[ckey], bevel=0.003, seg=1)
                n_clad += 1
            s = sb
    print(f"cladding boards: {n_clad}")

# ---------------------------------------------------------------- 5. floors
K.STAGE[0] = "floor"
n_tiles = 0
FLOOR_MAT = {"tile": ("tile", 0.6), "small": ("small", 0.3), "polished": ("polished", 1.2), "paver": ("paver", 0.6)}
for nm, (x0, y0, x1, y1, fl) in ROOMS.items():
    hx0, hx1 = x0 + (0.06 if x0 > 0.01 else 0.075), x1 - (0.06 if x1 < SX - 0.01 else 0.075)
    hy0, hy1 = y0 + (0.06 if y0 > 0.01 else 0.075), y1 - (0.06 if y1 < SY - 0.01 else 0.075)
    if fl == "wood":
        pw, pl = 0.19, 1.2
        j, y = 0, hy0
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
        if fl == "checker":
            st, mats = 0.3, (M["tile_white"], M["tile_black"])
        else:
            key, st = FLOOR_MAT.get(fl, ("tile", 0.6))
            mats = (M[key], M[key])
        gx, ix = hx0, 0
        while gx < hx1 - 0.01:
            xb = min(hx1, gx + st)
            gy, iy = hy0, 0
            while gy < hy1 - 0.01:
                yb = min(hy1, gy + st)
                box("loseta", gx + 0.0015, xb - 0.0015, gy + 0.0015, yb - 0.0015, Z0 - 0.02, Z0, mats[(ix + iy) % 2], bevel=0.002, seg=1)
                n_tiles += 1
                gy, iy = yb, iy + 1
            gx, ix = xb, ix + 1
for o in OPENINGS:
    w, s, wd, sill, hh, kind, ex = o
    if sill == 0:
        x0, x1, y0, y1 = wall_rect(w, s, s + wd)
        box("umbral", x0, x1, y0, y1, Z0 - 0.02, Z0 + 0.002, M["marble"], bevel=0.002)
print(f"floor pieces: {n_tiles}")

# ---------------------------------------------------------------- 6. windows, shop fronts and doors
K.STAGE[0] = "windows"


def bar(w, s_a, s_b, z0, z1, c=0.0, depth=0.05, mat=None):
    x0, x1, y0, y1 = wall_rect(w, s_a, s_b, depth / 2 - wall_frame(w)[3] / 2, c)
    return box("perfil", x0, x1, y0, y1, z0, z1, mat or M["frame"], bevel=0.003)


def pane(w, s_a, s_b, z0, z1, c=0.0):
    x0, x1, y0, y1 = wall_rect(w, s_a, s_b, 0.004 - wall_frame(w)[3] / 2, c)
    return box("vidrio", x0, x1, y0, y1, z0, z1, M["glass"], bevel=0.0)


def ext_sill(w, s, wd, z0):
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    x0, x1, y0, y1 = side_rect(w, s - 0.03, s + wd + 0.03, -1 if ext else 1, t / 2 - 0.02, t / 2 + 0.05)
    box("repisa", x0, x1, y0, y1, z0 - 0.03, z0, M["marble"], bevel=0.003)


def door_leaf(w, s, wd, hh, ex, glazed=False):
    """A leaf standing open about 85 degrees into the room it serves (swing +1: to the left of the wall's a->b)."""
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    n = Vector((-d.y, d.x))
    z0, z1 = Z0, Z0 + hh
    sw = ex.get("swing", 1)
    ang = math.radians(ex.get("open", 85))
    if ex.get("hinge", "a") == "b":
        hinge = a + d * (s + wd - 0.04) + n * sw * (t / 2 - 0.02)
        dirv = -d * math.cos(ang) + n * sw * math.sin(ang)
    else:
        hinge = a + d * (s + 0.04) + n * sw * (t / 2 - 0.02)
        dirv = d * math.cos(ang) + n * sw * math.sin(ang)
    lw = wd - 0.08
    c = hinge + dirv * (lw / 2)
    yaw = math.atan2(dirv.y, dirv.x)
    if glazed:  # an aluminium frame round a glass leaf, a pull bar
        fm = M[ex.get("frame", "frame")]
        for k_ in (0.03, lw - 0.03):
            p = hinge + dirv * k_
            obox("hoja_perfil", (p.x, p.y, (z0 + z1) / 2), (0.06, 0.045, z1 - z0 - 0.02), (0, 0, yaw), fm, bevel=0.004)
        for zz, hz in ((z0 + 0.06, 0.12), (z1 - 0.04, 0.07)):
            obox("hoja_perfil", (c.x, c.y, zz), (lw, 0.045, hz), (0, 0, yaw), fm, bevel=0.004)
        obox("hoja_vidrio", (c.x, c.y, (z0 + 0.12 + z1 - 0.075) / 2), (lw - 0.1, 0.008, z1 - z0 - 0.2), (0, 0, yaw), M["glass"], bevel=0.0)
        hp = hinge + dirv * (lw - 0.1)
        for sgn in (1, -1):
            hn = Vector((-dirv.y, dirv.x)) * sgn
            K.tube("jaladera", (hp.x + hn.x * 0.06, hp.y + hn.y * 0.06, Z0 + 0.7), (hp.x + hn.x * 0.06, hp.y + hn.y * 0.06, Z0 + 1.5), 0.014, M["steel"])
        return
    obox("hoja", (c.x, c.y, (z0 + 0.01 + z1 - 0.005) / 2), (lw, 0.04, z1 - z0 - 0.015), (0, 0, yaw), M[ex.get("mat", "door")], bevel=0.004)
    hp = hinge + dirv * (lw - 0.07)
    for sgn in (1, -1):
        hn = Vector((-dirv.y, dirv.x)) * sgn
        obox("manija", (hp.x + hn.x * 0.035, hp.y + hn.y * 0.035, Z0 + 1.0), (0.12, 0.018, 0.018), (0, 0, yaw), M["handle"], bevel=0.006)
    if ex.get("main"):
        for k in (-1, 1):
            pc = hinge + dirv * (lw / 2 + k * 0.2)
            obox("tablero", (pc.x, pc.y, Z0 + 1.1), (0.28, 0.046, min(1.7, hh - 0.5)), (0, 0, yaw), M["walnut"], bevel=0.01)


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
        for k in range(1, n):
            m_ = s + wd * k / n
            bar(w, m_ - 0.025, m_ + 0.025, z0, z1, c=0.012)
        pane(w, s + F_, s + wd - F_, z0 + F_, z1 - F_, c=-0.012)
        pane(w, s + F_, s + wd - F_, z0 + F_, z1 - F_, c=0.012)
        ext_sill(w, s, wd, z0)
    elif kind in ("fixed", "store"):  # one big pane (fixed) or a shop front: black frame, mullions, a transom bar
        F_ = 0.06
        fm = ex.get("frame", "frame")
        for e0, e1 in ((s, s + F_), (s + wd - F_, s + wd)):
            bar(w, e0, e1, z0, z1, depth=0.1, mat=M[fm])
        bar(w, s, s + wd, z0, z0 + F_, depth=0.1, mat=M[fm])
        bar(w, s, s + wd, z1 - F_, z1, depth=0.1, mat=M[fm])
        n = max(1, round(wd / ex.get("module", 1.3))) if kind == "store" else 1
        for k in range(1, n):
            m_ = s + wd * k / n
            bar(w, m_ - 0.03, m_ + 0.03, z0, z1, depth=0.1, mat=M[fm])
        zt = ex.get("transom")
        if zt:
            bar(w, s, s + wd, Z0 + zt - 0.03, Z0 + zt + 0.03, depth=0.1, mat=M[fm])
        pane(w, s + F_, s + wd - F_, z0 + F_, z1 - F_)
        if sill > 0:
            ext_sill(w, s, wd, z0)
    elif kind == "slide":
        F_ = 0.05
        bar(w, s, s + F_, z0, z1, depth=0.1)
        bar(w, s + wd - F_, s + wd, z0, z1, depth=0.1)
        bar(w, s, s + wd, z1 - F_, z1, depth=0.1)
        bar(w, s, s + wd, z0, z0 + 0.02, depth=0.1)
        nl = ex.get("leaves", 2)
        lw = (wd - 2 * F_) / nl
        park = ex.get("park", "a")  # the open leaves slide over the fixed ones at this end
        for k in range(nl):
            if nl == 2:
                e0 = s + F_ + (0 if park == "a" else lw) + (0.02 if k else 0.0)
                c_ = 0.025 if k else -0.025
            else:  # four leaves: the middle two parked over the outer two, the middle open
                e0 = s + F_ + (0 if k in (0, 1) else 2 * lw) + (0.02 if k in (1, 2) else 0.0)
                c_ = 0.025 if k in (1, 2) else -0.025
            bar(w, e0, e0 + 0.05, z0 + 0.02, z1 - F_, c=c_, depth=0.035)
            bar(w, e0 + lw - 0.05, e0 + lw, z0 + 0.02, z1 - F_, c=c_, depth=0.035)
            bar(w, e0, e0 + lw, z0 + 0.02, z0 + 0.09, c=c_, depth=0.035)
            bar(w, e0, e0 + lw, z1 - F_ - 0.05, z1 - F_, c=c_, depth=0.035)
            pane(w, e0 + 0.05, e0 + lw - 0.05, z0 + 0.09, z1 - F_ - 0.05, c=c_)
    if ex.get("shutter"):  # the rolling shutter's box over a shop front, outside
        x0, x1, y0, y1 = side_rect(w, s - 0.05, s + wd + 0.05, -1, t / 2 + SK, t / 2 + SK + 0.32)
        box("cortina_caja", x0, x1, y0, y1, z1 + 0.04, z1 + 0.36, M["shutter"], bevel=0.01)
K.STAGE[0] = "doors"
for o in OPENINGS:
    w, s, wd, sill, hh, kind, ex = o
    if kind not in ("door", "glassdoor"):
        continue
    a, d, ln, t, s0, s1, ext = wall_frame(w)
    z0, z1 = Z0, Z0 + hh
    fm = M["frame" if kind == "glassdoor" else "door"]
    for e0, e1 in ((s, s + 0.04), (s + wd - 0.04, s + wd)):
        bar(w, e0, e1, z0, z1, depth=t + 0.04, mat=fm)
    bar(w, s, s + wd, z1 - 0.04, z1, depth=t + 0.04, mat=fm)
    if kind == "glassdoor" and ex.get("transom_to"):  # glass over the door up to the shop front's head
        zt = Z0 + ex["transom_to"]
        bar(w, s, s + wd, zt - 0.05, zt, depth=0.1, mat=fm)
        pane(w, s + 0.04, s + wd - 0.04, z1, zt - 0.05)
    if ex.get("double"):
        half = wd / 2
        door_leaf(w, s, half, hh, dict(ex, hinge="a"), kind == "glassdoor")
        door_leaf(w, s + half, half, hh, dict(ex, hinge="b"), kind == "glassdoor")
    else:
        door_leaf(w, s, wd, hh, ex, kind == "glassdoor")
K.STAGE[0] = "steps"
for st in P.get("STEPS", []):  # (x0, y0, x1, y1, z top) at the doors
    x0, y0, x1, y1, zt = st
    box("escalon", x0, x1, y0, y1, min(0.0, zt - 0.2), zt, M["concrete"], bevel=0.01)

# ---------------------------------------------------------------- 7. furniture (plan positions; each piece faces -y, turned by r)


class Batch:
    """Many small things as one part (the products on a shelf level, the pastries in a case): one mesh, one material
    slot per material, so a stocked shelf lands as one piece instead of a hundred."""

    def __init__(self, name):
        self.name, self.bm, self.mats, self.smooth = name, bmesh.new(), [], []

    def _mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _faces(self, verts, m, smooth=False):
        fs = {f for v in verts for f in v.link_faces}
        mi = self._mi(m)
        for f in fs:
            f.material_index = mi
            f.smooth = smooth

    def box(self, c, size, yaw, m):
        vs = bmesh.ops.create_cube(self.bm, size=1.0)["verts"]
        bmesh.ops.transform(self.bm, matrix=Matrix.Translation(Vector(c)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Diagonal((*size, 1.0)), verts=vs)
        self._faces(vs, m)

    def cyl(self, x, y, r, z0, z1, m, verts=12, r2=None):
        vs = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=z1 - z0)["verts"]
        bmesh.ops.translate(self.bm, vec=(x, y, (z0 + z1) / 2), verts=vs)
        self._faces(vs, m, True)

    def sphere(self, x, y, z, r, m, squash=1.0, seg=10):
        vs = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=max(3, seg // 2), radius=r)["verts"]
        bmesh.ops.transform(self.bm, matrix=Matrix.Translation(Vector((x, y, z))) @ Matrix.Diagonal((1.0, 1.0, squash, 1.0)), verts=vs)
        self._faces(vs, m, True)

    def tube(self, a, b, r, m, verts=6):
        a, b = Vector(a), Vector(b)
        vs = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=(b - a).length)["verts"]
        q = (b - a).to_track_quat("Z", "Y")
        bmesh.ops.transform(self.bm, matrix=Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4(), verts=vs)
        self._faces(vs, m, True)

    def done(self):
        if not self.bm.verts:
            self.bm.free()
            return None
        return K._obj(self.name, self.bm, self.mats)


class Fr:
    def __init__(self, p, r, z=None):
        self.p, self.r = Vector(p), math.radians(r)
        self.z = Z0 if z is None else z

    def at(self, lx, ly):
        c, s = math.cos(self.r), math.sin(self.r)
        return self.p + Vector((lx * c - ly * s, lx * s + ly * c))


def lb(fr, name, lx0, lx1, ly0, ly1, z0, z1, mat, bevel=0.004, seg=2):
    c = fr.at((lx0 + lx1) / 2, (ly0 + ly1) / 2)
    return obox(name, (c.x, c.y, fr.z + (z0 + z1) / 2), (lx1 - lx0, ly1 - ly0, z1 - z0), (0, 0, fr.r), mat, bevel=bevel, seg=seg)


def lcyl(fr, name, lx, ly, r, z0, z1, mat, bevel=0.003, verts=32, r2=None):
    c = fr.at(lx, ly)
    return cyl(name, c.x, c.y, r, fr.z + z0, fr.z + z1, mat, bevel=bevel, verts=verts, r2=r2)


def blb(B, fr, lx0, lx1, ly0, ly1, z0, z1, mat):
    c = fr.at((lx0 + lx1) / 2, (ly0 + ly1) / 2)
    B.box((c.x, c.y, fr.z + (z0 + z1) / 2), (lx1 - lx0, ly1 - ly0, z1 - z0), fr.r, mat)


def bcyl(B, fr, lx, ly, r, z0, z1, mat, verts=12, r2=None):
    c = fr.at(lx, ly)
    B.cyl(c.x, c.y, r, fr.z + z0, fr.z + z1, mat, verts, r2)


def legs(fr, w, d, h, mat, r=0.018, inset=0.05):
    for sx in (-1, 1):
        for sy in (-1, 1):
            lcyl(fr, "pata", sx * (w / 2 - inset), sy * (d / 2 - inset), r, 0.0, h, mat, bevel=0.002, verts=16)


def pendant_lamp(x, y, z_bottom, style="dome", energy=40, color=(1.0, 0.78, 0.52)):
    """A pendant from the ceiling: cord, shade, a warm bulb; the light only shows once the wave has passed (film)."""
    ztop = ceiling_z(x, y)
    cyl("cordon", x, y, 0.004, z_bottom + 0.2, ztop, M["black"], bevel=0.0, verts=8)
    if style == "dome":
        cyl("pantalla", x, y, 0.2, z_bottom, z_bottom + 0.2, M["black"], bevel=0.01, r2=0.04)
    elif style == "cage":
        cyl("pantalla", x, y, 0.09, z_bottom + 0.02, z_bottom + 0.22, M["brass"], bevel=0.004, r2=0.07, verts=10)
    else:
        cyl("pantalla", x, y, 0.11, z_bottom, z_bottom + 0.26, M["shade"], bevel=0.005, r2=0.11)
    K.sphere("foco", x, y, z_bottom + 0.06, 0.045, M["bulb"], seg=16)
    interior_light("pendant_light", "POINT", (x, y, z_bottom + 0.02), energy, color)


def f_sofa(fr, ex):
    W, D = ex.get("w", 2.2), 0.9
    fab = M[ex.get("mat", "boucle")]
    legs(fr, W, D, 0.08, M["walnut"], 0.02, 0.08)
    lb(fr, "sofa_base", -W / 2, W / 2, -D / 2, D / 2, 0.08, 0.38, fab, 0.04, 4)
    lb(fr, "sofa_back", -W / 2, W / 2, D / 2 - 0.2, D / 2, 0.38, 0.8, fab, 0.06, 5)
    for s_ in (-1, 1):
        lb(fr, "sofa_arm", s_ * W / 2 - (0.2 if s_ > 0 else 0), s_ * W / 2 + (0.2 if s_ < 0 else 0), -D / 2, D / 2, 0.38, 0.62, fab, 0.06, 5)
    for k in range(2):
        a0, a1 = -W / 2 + 0.2 + (W - 0.4) * k / 2 + 0.008, -W / 2 + 0.2 + (W - 0.4) * (k + 1) / 2 - 0.008
        lb(fr, "sofa_seat", a0, a1, -D / 2 + 0.01, D / 2 - 0.2, 0.38, 0.54, fab, 0.07, 6)
        lb(fr, "sofa_cushion", a0, a1, D / 2 - 0.42, D / 2 - 0.18, 0.52, 0.9, fab, 0.09, 6)
    lb(fr, "pillow", -W / 2 + 0.26, -W / 2 + 0.7, D / 2 - 0.52, D / 2 - 0.38, 0.54, 0.94, M["rust"], 0.06, 5)
    lb(fr, "pillow", W / 2 - 0.7, W / 2 - 0.26, D / 2 - 0.52, D / 2 - 0.38, 0.54, 0.94, M["olive"], 0.06, 5)
    lb(fr, "throw", -W / 2 + 0.2, -W / 2 + 0.75, -D / 2 - 0.02, D / 2 - 0.25, 0.53, 0.56, M["linen_greige"], 0.015, 3)


def f_coffee(fr, ex):
    if place("coffee_table_round_01", fr.p.x, fr.p.y, z=fr.z, height=0.4):
        return
    lb(fr, "coffee_top", -0.55, 0.55, -0.3, 0.3, 0.36, 0.4, M["oak"], 0.008)
    legs(fr, 1.1, 0.6, 0.36, M["black"], 0.015)


def f_rug(fr, ex):
    w, d = ex.get("size", (2.4, 1.7))
    lb(fr, "rug", -w / 2, w / 2, -d / 2, d / 2, 0.0, 0.015, M["rug"], 0.006, 2)


def f_armchair(fr, ex):
    if place("modern_arm_chair_01", fr.p.x, fr.p.y, z=fr.z, yaw=math.degrees(fr.r) + 180, height=0.82):
        return
    legs(fr, 0.76, 0.7, 0.16, M["walnut"])
    lb(fr, "arm_seat", -0.38, 0.38, -0.35, 0.35, 0.16, 0.42, M["rust"], 0.05, 4)
    lb(fr, "arm_back", -0.38, 0.38, 0.17, 0.35, 0.42, 0.85, M["rust"], 0.06, 4)


def f_dining(fr, ex):
    w = ex.get("w", 1.8)
    lb(fr, "dining_top", -w / 2, w / 2, -0.475, 0.475, 0.72, 0.76, M[ex.get("mat", "oak")], 0.008, 3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            lb(fr, "dining_leg", sx * (w / 2 - 0.1) - 0.025, sx * (w / 2 - 0.1) + 0.025, sy * 0.375 - 0.025, sy * 0.375 + 0.025, 0.0, 0.72, M["walnut"], 0.006)
    c_ = fr.at(0.2, 0.0)
    if not place("ceramic_vase_01", c_.x, c_.y, z=fr.z + 0.76, height=0.24):
        lcyl(fr, "vase", 0.2, 0.0, 0.06, 0.76, 0.98, M["ceramic"], 0.02)
    lb(fr, "runner", -w / 3, w / 3, -0.15, 0.15, 0.76, 0.765, M["linen_greige"], 0.002)


def f_chair(fr, ex):
    for sx in (-1, 1):
        for sy in (-1, 1):
            lb(fr, "chair_leg", sx * 0.18 - 0.016, sx * 0.18 + 0.016, sy * 0.19 - 0.016, sy * 0.19 + 0.016, 0.0, 0.44, M["walnut"], 0.005)
    lb(fr, "chair_seat", -0.22, 0.22, -0.22, 0.22, 0.43, 0.49, M[ex.get("mat", "linen_greige")], 0.025, 4)
    for sx in (-1, 1):
        lb(fr, "chair_post", sx * 0.19 - 0.016, sx * 0.19 + 0.016, 0.2, 0.235, 0.44, 0.86, M["walnut"], 0.005)
    lb(fr, "chair_back", -0.21, 0.21, 0.205, 0.24, 0.62, 0.86, M["walnut"], 0.012, 3)


def f_bistro(fr, ex):
    """A café chair: black steel frame, a bent plywood seat and back."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            lcyl(fr, "bistro_pata", sx * 0.19, sy * 0.19, 0.011, 0.0, 0.45, M["black"], 0.002, verts=12)
    lb(fr, "bistro_asiento", -0.22, 0.22, -0.22, 0.22, 0.45, 0.47, M[ex.get("mat", "oak")], 0.012, 3)
    for sx in (-1, 1):
        lcyl(fr, "bistro_poste", sx * 0.19, 0.2, 0.011, 0.45, 0.82, M["black"], 0.002, verts=12)
    lb(fr, "bistro_respaldo", -0.2, 0.2, 0.19, 0.215, 0.62, 0.82, M[ex.get("mat", "oak")], 0.01, 3)


def f_plant(fr, ex):
    k = int(fr.p.x * 7 + fr.p.y * 3) % 2
    if place(("potted_plant_01", "potted_plant_02")[k], fr.p.x, fr.p.y, z=fr.z, yaw=fr.p.x * 53 % 360, height=ex.get("h", 1.1)):
        return
    lcyl(fr, "pot", 0, 0, 0.18, 0.0, 0.42, M["ceramic"], 0.02)
    for i in range(9):
        a = i / 9 * math.pi * 2
        c = fr.at(math.cos(a) * 0.12, math.sin(a) * 0.12)
        K.sphere("leaf", c.x, c.y, fr.z + 0.6 + (i % 4) * 0.14, 0.15 + (i % 3) * 0.03, M["leaf"] if i % 2 else M["leaf2"], squash=0.7, seg=12)


def f_bed(fr, ex, W=1.4, Lb=2.0, throw="rust"):
    W, Lb = ex.get("w", W), ex.get("l", Lb)
    hd, ft = Lb / 2, -Lb / 2
    lb(fr, "bed_frame", -W / 2, W / 2, ft, hd - 0.06, 0.08, 0.34, M["oak"], 0.02, 3)
    lb(fr, "bed_plinth", -W / 2 + 0.08, W / 2 - 0.08, ft + 0.08, hd - 0.14, 0.0, 0.09, M["black"], 0.004)
    lb(fr, "headboard", -W / 2 - 0.04, W / 2 + 0.04, hd - 0.08, hd, 0.08, 1.1, M["linen_greige"], 0.05, 5)
    lb(fr, "mattress", -W / 2 + 0.03, W / 2 - 0.03, ft + 0.03, hd - 0.1, 0.34, 0.58, M["linen"], 0.05, 5)
    lb(fr, "duvet", -W / 2 - 0.02, W / 2 + 0.02, ft - 0.02, hd - 0.66, 0.3, 0.64, M["linen"], 0.06, 6)
    lb(fr, "duvet_fold", -W / 2 - 0.02, W / 2 + 0.02, hd - 0.8, hd - 0.6, 0.6, 0.67, M["linen"], 0.035, 5)
    lb(fr, "throw", -W / 2 - 0.035, W / 2 + 0.035, ft + 0.1, ft + 0.6, 0.62, 0.66, M[ex.get("throw", throw)], 0.02, 4)
    pw = (W - 0.2) / 2
    for s_ in (-1, 1):
        a0 = 0.02 if s_ > 0 else -0.02 - pw
        lb(fr, "pillow", a0, a0 + pw, hd - 0.56, hd - 0.12, 0.58, 0.76, M["linen"], 0.07, 6)
    lb(fr, "pillow_front", -0.3, 0.3, hd - 0.64, hd - 0.46, 0.58, 0.88, M["linen_greige"], 0.07, 6)


def f_night(fr, ex):
    lb(fr, "buro", -0.22, 0.22, -0.2, 0.2, 0.14, 0.52, M["oak"], 0.006)
    legs(fr, 0.44, 0.4, 0.14, M["black"], 0.012)
    lcyl(fr, "lamp_base", 0.0, 0.05, 0.065, 0.52, 0.7, M["ceramic"], 0.02)
    lcyl(fr, "lamp_shade", 0.0, 0.05, 0.14, 0.68, 0.88, M["shade"], 0.004)
    c = fr.at(0.0, 0.05)
    interior_light("lamp_light", "POINT", (c.x, c.y, fr.z + 0.8), 18, (1.0, 0.75, 0.5))


def f_wardrobe(fr, ex):
    w = ex.get("w", 1.8)
    lb(fr, "closet", -w / 2, w / 2, -0.3, 0.3, 0.0, 2.3, M["white"], 0.004)
    for k in range(1, round(w / 0.45)):
        x = -w / 2 + w * k / round(w / 0.45)
        lb(fr, "closet_seam", x - 0.002, x + 0.002, -0.305, -0.295, 0.06, 2.26, M["black"], 0.0)
    for k in (-0.05, 0.05):
        lb(fr, "closet_pull", k - 0.006, k + 0.006, -0.33, -0.305, 0.9, 1.3, M["oak"], 0.003)


def f_counter(fr, ex):
    W = ex["w"]
    lb(fr, "zoclo", -W / 2, W / 2, -0.26, 0.31, 0.0, 0.1, M["black"], 0.002)
    lb(fr, "gabinete", -W / 2, W / 2, -0.29, 0.31, 0.1, 0.86, M[ex.get("mat", "sage")], 0.004)
    n = max(1, round(W / 0.6))
    for k in range(1, n):
        x = -W / 2 + W * k / n
        lb(fr, "seam", x - 0.002, x + 0.002, -0.3, -0.29, 0.12, 0.84, M["black"], 0.0)
    for k in range(n):
        x = -W / 2 + W * (k + 0.5) / n
        lb(fr, "jaladera", x - 0.1, x + 0.1, -0.31, -0.29, 0.78, 0.79, M["steel"], 0.003)
    lb(fr, "cubierta", -W / 2, W / 2, -0.31, 0.31, 0.86, 0.9, M[ex.get("top", "marble")], 0.004)
    lb(fr, "salpicadero", -W / 2, W / 2, 0.29, 0.31, 0.9, 0.9 + ex.get("splash", 0.55), M[ex.get("top", "marble")], 0.002)
    if ex.get("upper", True):
        lb(fr, "alacena", -W / 2, W / 2, -0.04, 0.31, 1.5, 2.25, M["white"], 0.004)
    if "sink" in ex:
        x = -W / 2 + ex["sink"]
        lb(fr, "tarja", x - 0.27, x + 0.27, -0.22, 0.2, 0.86, 0.905, M["steel"], 0.01)
        lb(fr, "tarja_hueco", x - 0.24, x + 0.24, -0.19, 0.17, 0.76, 0.906, M["black"], 0.0)
        lcyl(fr, "llave", x, 0.24, 0.016, 0.9, 1.25, M["steel"], 0.004)
        lb(fr, "llave_cuello", x - 0.012, x + 0.012, 0.03, 0.24, 1.22, 1.245, M["steel"], 0.005)
    if "stove" in ex:
        x = -W / 2 + ex["stove"]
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
    w = ex.get("w", 1.56)
    lb(fr, "isla", -w / 2, w / 2, -0.38, 0.38, 0.0, 0.86, M[ex.get("mat", "walnut")], 0.004)
    lb(fr, "isla_cubierta", -w / 2 - 0.05, w / 2 + 0.05, -0.43, 0.43, 0.86, 0.9, M[ex.get("top", "marble")], 0.004)
    lb(fr, "frutero", -0.15, 0.15, -0.1, 0.1, 0.9, 0.96, M["ceramic"], 0.02)


def f_stool(fr, ex):
    if place("bar_chair_round_01", fr.p.x, fr.p.y, z=fr.z, yaw=0, height=ex.get("h", 0.75)):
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
    if not place("ceramic_vase_01", fr.at(0.3, 0).x, fr.at(0.3, 0).y, z=fr.z + 0.82, height=0.3):
        lcyl(fr, "jarron", 0.3, 0.0, 0.07, 0.82, 1.12, M["rust"], 0.03)
    for k_, (h_, key) in enumerate(((0.04, "rust"), (0.035, "linen_greige"), (0.045, "olive"))):
        zb_ = 0.82 + sum((0.04, 0.035, 0.045)[:k_])
        lb(fr, "libro", -0.4 + 0.01 * k_, -0.12 - 0.01 * k_, -0.12, 0.12, zb_, zb_ + h_, M[key], 0.003)


# -------------------------------- the new pieces: barber shop, café, shops, cabin


def f_bench(fr, ex):
    """A waiting bench: black steel frame, oak slats, a leather cushion."""
    W = ex.get("w", 1.8)
    for sx in (-W / 2 + 0.06, W / 2 - 0.06):
        lb(fr, "banca_marco", sx - 0.02, sx + 0.02, -0.22, 0.22, 0.0, 0.42, M["black"], 0.004)
    lb(fr, "banca_travesano", -W / 2 + 0.06, W / 2 - 0.06, -0.02, 0.02, 0.1, 0.13, M["black"], 0.003)
    for k in range(5):
        y0 = -0.22 + k * 0.09
        lb(fr, "banca_tabla", -W / 2, W / 2, y0 + 0.004, y0 + 0.086, 0.42, 0.45, M["oak"], 0.004)
    if ex.get("cushion", True):
        lb(fr, "banca_cojin", -W / 2 + 0.04, W / 2 - 0.04, -0.2, 0.2, 0.45, 0.52, M["leather"], 0.03, 4)
    if ex.get("back", False):
        lb(fr, "banca_respaldo", -W / 2, W / 2, 0.2, 0.24, 0.55, 0.95, M["leather"], 0.03, 4)


def register(fr, lx, ly, z):
    """A point-of-sale terminal: a base, a tilted screen, a card reader."""
    lb(fr, "caja_base", lx - 0.16, lx + 0.16, ly - 0.14, ly + 0.14, z, z + 0.05, M["black"], 0.008)
    c = fr.at(lx, ly + 0.02)
    obox("caja_pantalla", (c.x, c.y, fr.z + z + 0.22), (0.3, 0.02, 0.22), (math.radians(-12), 0, fr.r), M["screen"], bevel=0.006)
    lb(fr, "caja_poste", lx - 0.015, lx + 0.015, ly + 0.03, ly + 0.06, z + 0.05, z + 0.14, M["black"], 0.003)
    lb(fr, "terminal", lx + 0.22, lx + 0.3, ly - 0.06, ly + 0.08, z, z + 0.04, M["black"], 0.006)


def f_reception(fr, ex):
    W = ex.get("w", 1.4)
    lb(fr, "recepcion_frente", -W / 2, W / 2, -0.32, -0.28, 0.0, 1.05, M["walnut"], 0.004)
    for k in range(int(W / 0.06)):  # vertical oak battens on the front
        x = -W / 2 + 0.03 + k * 0.06
        lb(fr, "recepcion_liston", x - 0.018, x + 0.018, -0.345, -0.32, 0.06, 1.02, M["oak"], 0.003)
    for sx in (-1, 1):
        lb(fr, "recepcion_lado", sx * W / 2 - 0.03, sx * W / 2 + 0.03, -0.32, 0.3, 0.0, 1.05, M["walnut"], 0.004)
    lb(fr, "recepcion_cubierta", -W / 2 - 0.03, W / 2 + 0.03, -0.37, 0.3, 1.05, 1.09, M[ex.get("top", "black")], 0.004)
    lb(fr, "recepcion_trabajo", -W / 2 + 0.03, W / 2 - 0.03, -0.25, 0.3, 0.72, 0.75, M["oak"], 0.004)
    register(fr, -W / 4, 0.05, 1.09 - 0.0)
    if not place("ceramic_vase_01", fr.at(W / 3, -0.05).x, fr.at(W / 3, -0.05).y, z=fr.z + 1.09, height=0.25):
        lcyl(fr, "florero", W / 3, -0.05, 0.05, 1.09, 1.3, M["ceramic"], 0.02)
    lb(fr, "tarjetas", W / 6 - 0.05, W / 6 + 0.05, -0.2, -0.14, 1.09, 1.1, M["paper"], 0.001)


def bottles(fr, lx0, lx1, ly, z, n, h=0.18, r=0.03, keys=None, B=None):
    keys = keys or [f"p{i}" for i in range(len(PALETTE))]
    own = B is None
    B = B or Batch("productos")
    for k in range(n):
        x = lx0 + (lx1 - lx0) * (k + 0.5) / n
        key = keys[(k * 7 + int(z * 13)) % len(keys)]
        hh = h * (0.75 + 0.5 * ((k * 37) % 7) / 7)
        bcyl(B, fr, x, ly, r, z, z + hh, M[key], 12)
        bcyl(B, fr, x, ly, r * 0.55, z + hh, z + hh + 0.025, M["black" if k % 3 else "chrome"], 10)
    if own:
        B.done()


def f_station(fr, ex):
    """A barber station on the wall: drawer unit, a wood-framed mirror, a glass shelf with products, a sconce."""
    W = ex.get("w", 1.1)
    lb(fr, "estacion_mueble", -W / 2, W / 2, 0.0, 0.42, 0.0, 0.82, M["walnut"], 0.005)
    for k in range(3):
        z = 0.08 + k * 0.25
        lb(fr, "cajon", -W / 2 + 0.03, W / 2 - 0.03, -0.006, 0.0, z, z + 0.22, M["walnut"], 0.002)
        lb(fr, "cajon_jaladera", -0.12, 0.12, -0.03, -0.006, z + 0.17, z + 0.185, M["brass"], 0.003)
    lb(fr, "estacion_cubierta", -W / 2 - 0.02, W / 2 + 0.02, -0.02, 0.44, 0.82, 0.86, M["marble"], 0.004)
    lb(fr, "espejo_marco", -0.5, 0.5, 0.43, 0.47, 1.0, 2.25, M["walnut"], 0.01, 3)
    lb(fr, "espejo", -0.44, 0.44, 0.415, 0.43, 1.06, 2.19, M["mirror"], 0.002)
    lb(fr, "repisa_vidrio", -0.44, 0.44, 0.27, 0.43, 0.98, 0.99, M["glass"], 0.0)
    bottles(fr, -0.4, 0.4, 0.34, 0.99, 6, h=0.15, r=0.028)
    # tools on the counter: clippers, a comb, a spray bottle, a towel
    lb(fr, "maquina", 0.18, 0.24, 0.1, 0.26, 0.86, 0.9, M["black"], 0.012)
    lb(fr, "peine", -0.2, -0.06, 0.12, 0.14, 0.86, 0.868, M["black"], 0.001)
    lcyl(fr, "atomizador", -0.32, 0.24, 0.035, 0.86, 1.06, M["glass"], 0.01, verts=16)
    lb(fr, "toalla", -0.48, -0.36, 0.05, 0.36, 0.86, 0.92, M["towel"], 0.02, 3)
    for sx in (-1, 1):  # two brass sconces either side of the mirror
        lcyl(fr, "arbotante", sx * 0.58, 0.43, 0.03, 1.85, 1.95, M["brass"], 0.004, verts=16)
        c = fr.at(sx * 0.58, 0.36)
        K.sphere("arbotante_foco", c.x, c.y, fr.z + 1.9, 0.05, M["bulb"], seg=12)
        interior_light("sconce", "POINT", (c.x, c.y, fr.z + 1.9), 10, (1.0, 0.75, 0.48))


def f_barber_chair(fr, ex):
    """The Poly Haven barber chair, turned to face the mirror (its headrest away from it); a built one if it is missing."""
    yaw = facing_yaw("BarberShopChair_01", math.degrees(fr.r))
    if yaw is not None and place("BarberShopChair_01", fr.p.x, fr.p.y, z=fr.z, yaw=yaw, height=1.12):
        return
    lcyl(fr, "silla_base", 0, 0, 0.3, 0.0, 0.03, M["chrome"], 0.01)
    lcyl(fr, "silla_hidraulico", 0, 0, 0.07, 0.03, 0.42, M["chrome"], 0.01)
    lb(fr, "silla_asiento", -0.27, 0.27, -0.28, 0.24, 0.42, 0.58, M["leather"], 0.05, 4)
    lb(fr, "silla_respaldo", -0.26, 0.26, 0.2, 0.32, 0.55, 1.15, M["leather"], 0.05, 4)
    lb(fr, "silla_cabecera", -0.14, 0.14, 0.24, 0.34, 1.2, 1.38, M["leather"], 0.04, 4)
    lb(fr, "silla_cabecera_poste", -0.02, 0.02, 0.3, 0.33, 1.1, 1.22, M["chrome"], 0.004)
    for sx in (-1, 1):
        lb(fr, "silla_brazo", sx * 0.31 - 0.05, sx * 0.31 + 0.05, -0.26, 0.2, 0.7, 0.75, M["leather"], 0.02, 3)
        lb(fr, "silla_brazo_cromo", sx * 0.31 - 0.015, sx * 0.31 + 0.015, -0.24, -0.2, 0.5, 0.7, M["chrome"], 0.004)
    lb(fr, "silla_reposapies", -0.22, 0.22, -0.62, -0.42, 0.18, 0.21, M["chrome"], 0.006)
    lb(fr, "silla_reposapies_brazo", -0.03, 0.03, -0.44, -0.26, 0.2, 0.44, M["chrome"], 0.004)


def facing_yaw(mid, want_deg):
    """The yaw that turns a model so its front faces want_deg: the front is away from where the tall parts sit (a chair's
    back, a lamp's arm the other way round). None if the model is missing."""
    if mid not in K.ASSETS:
        if OPTS.get("strict"):
            raise RuntimeError(f"missing model {mid}: run fetch_assets.py")
        return None
    src, mn, mx = K.model_src(mid)
    hi = mn.z + 0.65 * (mx.z - mn.z)
    acc, n = Vector((0, 0)), 0
    for o in src.all_objects:
        if o.type != "MESH":
            continue
        mw = o.matrix_world
        for v in o.data.vertices[:: max(1, len(o.data.vertices) // 4000)]:
            p = mw @ v.co
            if p.z > hi:
                acc += Vector((p.x, p.y))
                n += 1
    if n == 0:
        return want_deg
    back = acc / n - Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2))
    front_ang = math.degrees(math.atan2(-back.y, -back.x))
    want = want_deg - 90.0  # local front -y turned by r points at angle r - 90
    return want - front_ang


def f_shelf(fr, ex):
    """Open shelving on the wall: a frame, shelves and what is on them (products, books, cups, boxes, plants, flowers)."""
    W, D, Hh = ex.get("w", 1.8), ex.get("d", 0.35), ex.get("h", 2.1)
    fmat = M[ex.get("mat", "black")]
    n_up = max(2, round(W / 0.9)) + 1
    for k in range(n_up):
        x = -W / 2 + W * k / (n_up - 1)
        if ex.get("posts", True):
            lb(fr, "repisa_poste", x - 0.015, x + 0.015, -D / 2, D / 2, 0.0, Hh, fmat, 0.003)
        else:  # floating shelves: a small black bracket under each board, on the wall
            for k2 in range(ex.get("levels", 5)):
                z = 0.12 + (Hh - 0.2) * k2 / max(1, ex.get("levels", 5) - 1)
                lb(fr, "mensula", x - 0.01, x + 0.01, D / 2 - 0.12, D / 2, z - 0.1, z, M["black"], 0.002)
    levels = ex.get("levels", 5)
    items = ex.get("items", "products")
    B = Batch("mercancia")
    for k in range(levels):
        z = 0.12 + (Hh - 0.2) * k / (levels - 1) if levels > 1 else 0.4
        lb(fr, "repisa", -W / 2, W / 2, -D / 2, D / 2, z, z + 0.025, M[ex.get("board", "oak")], 0.003)
        zt = z + 0.025
        if k == levels - 1 and Hh > 1.9:
            continue
        nn = int(W / 0.09)
        if items == "products":
            bottles(fr, -W / 2 + 0.05, W / 2 - 0.05, -0.02, zt, nn, h=0.2, r=0.032, B=B)
        elif items == "books" or items == "notebooks":
            x = -W / 2 + 0.03
            i = 0
            while x < W / 2 - 0.06:
                bw = 0.025 + ((i * 17) % 5) * 0.008
                bh = 0.2 + ((i * 7) % 4) * 0.03
                blb(B, fr, x, x + bw - 0.003, -D / 2 + 0.04, D / 2 - 0.04, zt, zt + bh, M[f"p{(i * 3 + k) % len(PALETTE)}"])
                x += bw
                i += 1
        elif items == "boxes":  # pharmacy: rows of small boxes facing out
            x = -W / 2 + 0.03
            i = 0
            while x < W / 2 - 0.12:
                bw = 0.07 + (i % 3) * 0.02
                key = ("paper", f"p{(i * 5 + k) % len(PALETTE)}", "white")[i % 3]
                blb(B, fr, x, x + bw - 0.006, -D / 2 + 0.03, D / 2 - 0.06, zt, zt + 0.12 + (i % 2) * 0.05, M[key])
                x += bw
                i += 1
        elif items == "cups":
            for i in range(int(W / 0.14)):
                x = -W / 2 + 0.08 + i * 0.14
                bcyl(B, fr, x, 0.0, 0.04, zt, zt + 0.09, M["ceramic" if (i + k) % 3 else "ceramic_black"], 16)
        elif items == "coffee":
            for i in range(int(W / 0.16)):
                x = -W / 2 + 0.09 + i * 0.16
                blb(B, fr, x - 0.055, x + 0.055, -0.04, 0.04, zt, zt + 0.22, M["coffee" if i % 2 else "paper"])
        elif items == "groceries":
            x = -W / 2 + 0.03
            i = 0
            while x < W / 2 - 0.1:
                if i % 2:
                    bcyl(B, fr, x + 0.04, 0.0, 0.035, zt, zt + 0.12, M[f"p{(i + k) % len(PALETTE)}"], 14)
                    x += 0.085
                else:
                    blb(B, fr, x, x + 0.1, -D / 2 + 0.04, D / 2 - 0.04, zt, zt + 0.24, M[f"p{(i * 3 + k) % len(PALETTE)}"])
                    x += 0.11
                i += 1
        elif items == "plants":
            for i in range(int(W / 0.3)):
                x = -W / 2 + 0.17 + i * 0.3
                bcyl(B, fr, x, 0.0, 0.07, zt, zt + 0.13, M["ceramic" if i % 2 else "rust"], 16)
                c = fr.at(x, 0.0)
                B.sphere(c.x, c.y, fr.z + zt + 0.2, 0.1, M["leaf" if i % 2 else "leaf2"], squash=0.9, seg=10)
        elif items == "towels":
            for i in range(int(W / 0.32)):
                x = -W / 2 + 0.18 + i * 0.32
                for j in range(3):
                    blb(B, fr, x - 0.14, x + 0.14, -D / 2 + 0.03, D / 2 - 0.03, zt + j * 0.06, zt + j * 0.06 + 0.055, M["towel"])
        elif items == "stock":  # a store room: cardboard boxes
            x = -W / 2 + 0.04
            i = 0
            while x < W / 2 - 0.3:
                bw = 0.28 + (i % 3) * 0.08
                blb(B, fr, x, x + bw - 0.01, -D / 2 + 0.03, D / 2 - 0.03, zt, zt + 0.22 + (i % 2) * 0.1, M["coffee"])
                x += bw
                i += 1
    B.done()


def f_washbasin(fr, ex):
    """The shampoo station: a black basin on a cabinet against the wall, a reclined leather chair in front of it."""
    lb(fr, "lavacabezas_mueble", -0.32, 0.32, 0.0, 0.42, 0.0, 0.8, M["walnut"], 0.005)
    lb(fr, "lavacabezas_tina", -0.3, 0.3, -0.18, 0.4, 0.8, 0.98, M["ceramic_black"], 0.06, 5)
    lcyl(fr, "lavacabezas_llave", 0.0, 0.36, 0.015, 0.98, 1.15, M["chrome"], 0.004)
    lb(fr, "lavacabezas_cuello", -0.012, 0.012, 0.2, 0.36, 1.12, 1.15, M["chrome"], 0.004)
    lb(fr, "lavacabezas_asiento", -0.28, 0.28, -1.15, -0.55, 0.0, 0.48, M["leather"], 0.06, 5)
    c = fr.at(0, -0.36)
    obox("lavacabezas_respaldo", (c.x, c.y, fr.z + 0.72), (0.54, 0.5, 0.12), (math.radians(55), 0, fr.r), M["leather"], bevel=0.04, seg=4)


def f_tv(fr, ex):
    lb(fr, "tv", -0.62, 0.62, 0.0, 0.04, 1.55, 2.25, M["black"], 0.008)
    lb(fr, "tv_pantalla", -0.6, 0.6, -0.002, 0.0, 1.57, 2.23, M["screen"], 0.0)


def f_bar(fr, ex):
    """A café bar: a fluted oak front, a black top, the barista's step behind."""
    W = ex.get("w", 4.0)
    lb(fr, "barra_cuerpo", -W / 2, W / 2, -0.2, 0.4, 0.0, 1.0, M["walnut"], 0.004)
    for k in range(int(W / 0.05)):
        x = -W / 2 + 0.025 + k * 0.05
        lcyl(fr, "barra_estria", x, -0.215, 0.022, 0.05, 1.0, M["oak"], 0.002, verts=10)
    lb(fr, "barra_zoclo", -W / 2, W / 2, -0.17, 0.4, 0.0, 0.05, M["black"], 0.002)
    lb(fr, "barra_cubierta", -W / 2 - 0.03, W / 2 + 0.03, -0.3, 0.45, 1.0, 1.04, M[ex.get("top", "marble")], 0.004)
    lb(fr, "barra_trabajo", -W / 2, W / 2, 0.4, 0.68, 0.86, 0.9, M["steel"], 0.004)
    lb(fr, "barra_trabajo_mueble", -W / 2, W / 2, 0.42, 0.66, 0.0, 0.86, M["white"], 0.004)
    lb(fr, "reposapies", -W / 2 + 0.1, W / 2 - 0.1, -0.33, -0.3, 0.22, 0.25, M["brass"], 0.006)
    register(fr, W / 2 - 0.45, 0.15, 1.04)
    for k in range(3):  # a stack of cups and saucers by the machine
        lcyl(fr, "plato", -W / 2 + 0.35, 0.2, 0.07, 1.04 + k * 0.012, 1.05 + k * 0.012, M["ceramic"], 0.002, verts=20)
    lcyl(fr, "taza", -W / 2 + 0.35, 0.2, 0.04, 1.08, 1.16, M["ceramic"], 0.008, verts=20)
    lcyl(fr, "propinero", W / 2 - 0.8, 0.05, 0.06, 1.04, 1.18, M["glass"], 0.005, verts=20)


def f_espresso(fr, ex):
    """A two-group espresso machine and the grinder beside it (on the bar's back counter: give z)."""
    z = ex.get("z", 1.04)
    lb(fr, "espresso_cuerpo", -0.38, 0.38, -0.12, 0.28, z, z + 0.42, M["steel"], 0.012, 3)
    lb(fr, "espresso_frente", -0.38, 0.38, -0.13, -0.12, z + 0.08, z + 0.42, M["black"], 0.004)
    lb(fr, "espresso_bandeja", -0.36, 0.36, -0.26, -0.1, z, z + 0.03, M["chrome"], 0.004)
    lb(fr, "espresso_tazas", -0.36, 0.36, -0.08, 0.26, z + 0.42, z + 0.45, M["chrome"], 0.004)
    for sx in (-0.18, 0.18):
        lcyl(fr, "grupo", sx, -0.15, 0.04, z + 0.22, z + 0.3, M["chrome"], 0.006, verts=16)
        lb(fr, "portafiltro", sx - 0.012, sx + 0.012, -0.32, -0.15, z + 0.2, z + 0.225, M["black"], 0.006)
        lcyl(fr, "taza_espresso", sx, -0.17, 0.03, z + 0.03, z + 0.09, M["ceramic"], 0.006, verts=16)
    for k in range(4):
        lcyl(fr, "taza_arriba", -0.27 + k * 0.18, 0.08, 0.04, z + 0.45, z + 0.53, M["ceramic" if k % 2 else "ceramic_black"], 0.006, verts=16)
    lcyl(fr, "vaporizador", 0.33, -0.16, 0.008, z + 0.12, z + 0.3, M["chrome"], 0.003, verts=8)
    lb(fr, "molino_base", 0.5, 0.7, -0.1, 0.15, z, z + 0.32, M["black"], 0.012)
    lcyl(fr, "molino_tolva", 0.6, 0.02, 0.09, z + 0.32, z + 0.56, M["glass"], 0.01, verts=20, r2=0.07)
    lcyl(fr, "molino_granos", 0.6, 0.02, 0.075, z + 0.34, z + 0.46, M["chocolate"], 0.01, verts=20)


def f_display(fr, ex):
    """A pastry case: glass on a wood base, two shelves of pastries, lit inside."""
    W = ex.get("w", 1.2)
    lb(fr, "vitrina_base", -W / 2, W / 2, -0.3, 0.3, 0.0, 0.9, M["walnut"], 0.005)
    B = Batch("panes")
    for z in (0.9, 1.12):
        lb(fr, "vitrina_repisa", -W / 2 + 0.02, W / 2 - 0.02, -0.28, 0.28, z, z + 0.015, M["glass"], 0.0)
        for i in range(int(W / 0.13)):
            for j, ly in enumerate((-0.14, 0.12)):
                x = -W / 2 + 0.1 + i * 0.13
                key = ("pastry", "cream", "chocolate", "pastry")[(i + j + int(z * 10)) % 4]
                c = fr.at(x, ly)
                if (i + j) % 2:
                    B.sphere(c.x, c.y, fr.z + z + 0.045, 0.05, M[key], squash=0.6, seg=12)
                else:
                    bcyl(B, fr, x, ly, 0.045, z + 0.015, z + 0.07, M[key], 16)
    B.done()
    for sx in (-1, 1):
        lb(fr, "vitrina_lado", sx * W / 2 - 0.006, sx * W / 2 + 0.006, -0.3, 0.3, 0.9, 1.35, M["glass"], 0.0)
    lb(fr, "vitrina_frente", -W / 2, W / 2, -0.306, -0.3, 0.9, 1.35, M["glass"], 0.0)
    lb(fr, "vitrina_tapa", -W / 2, W / 2, -0.3, 0.3, 1.35, 1.37, M["glass"], 0.0)
    lb(fr, "vitrina_led", -W / 2 + 0.03, W / 2 - 0.03, -0.02, 0.02, 1.34, 1.35, M["led"], 0.0)


def f_cafe_table(fr, ex):
    """A round café table, marble on a black pedestal, with chairs round it and a cup."""
    lcyl(fr, "mesa_base", 0, 0, 0.22, 0.0, 0.03, M["black"], 0.006)
    lcyl(fr, "mesa_pie", 0, 0, 0.03, 0.03, 0.72, M["black"], 0.004, verts=16)
    lcyl(fr, "mesa_cubierta", 0, 0, ex.get("r", 0.35), 0.72, 0.75, M[ex.get("top", "marble")], 0.006)
    lcyl(fr, "taza", 0.1, 0.05, 0.04, 0.75, 0.83, M["ceramic"], 0.008, verts=16)
    lcyl(fr, "plato", 0.1, 0.05, 0.07, 0.75, 0.756, M["ceramic"], 0.002, verts=20)
    for k in range(ex.get("chairs", 2)):
        a = math.radians(ex.get("a0", 90) + k * 360 / ex.get("chairs", 2))
        c = fr.at(math.cos(a) * 0.62, math.sin(a) * 0.62)
        f_bistro(Fr((c.x, c.y), math.degrees(a + fr.r) - 90, fr.z), {"mat": ex.get("chair", "oak")})


def f_menu(fr, ex):
    """A chalk menu board hung on the wall, with a hand-lettered title and lines of chalk."""
    W, Hh, zc = ex.get("w", 1.4), ex.get("h", 0.9), ex.get("z", 2.1)
    lb(fr, "menu_marco", -W / 2, W / 2, 0.0, 0.04, zc - Hh / 2, zc + Hh / 2, M["walnut"], 0.006)
    lb(fr, "menu_pizarron", -W / 2 + 0.05, W / 2 - 0.05, -0.004, 0.0, zc - Hh / 2 + 0.05, zc + Hh / 2 - 0.05, M["chalk_board"], 0.0)
    c = fr.at(0, -0.006)
    letters(ex.get("title", "MENÚ"), c.x, c.y, fr.z + zc + Hh / 2 - 0.2, 0.13, M["chalk"], yaw=math.degrees(fr.r), depth=0.004,
            width=W * 0.5, font="Kalam-Bold.ttf", stage=None)
    for k in range(5):
        z = zc + Hh / 2 - 0.32 - k * 0.1
        lb(fr, "menu_linea", -W / 2 + 0.15, W / 2 - 0.45 + ((k * 13) % 5) * 0.05, -0.008, -0.004, z, z + 0.012, M["chalk"], 0.0)
        lb(fr, "menu_precio", W / 2 - 0.3, W / 2 - 0.15, -0.008, -0.004, z, z + 0.012, M["chalk"], 0.0)


def f_store_counter(fr, ex):
    W = ex.get("w", 2.0)
    lb(fr, "mostrador", -W / 2, W / 2, -0.3, 0.3, 0.0, 0.95, M[ex.get("mat", "white")], 0.005)
    lb(fr, "mostrador_cubierta", -W / 2 - 0.02, W / 2 + 0.02, -0.33, 0.32, 0.95, 0.99, M[ex.get("top", "oak")], 0.004)
    lb(fr, "mostrador_zoclo", -W / 2 + 0.02, W / 2 - 0.02, -0.31, 0.29, 0.0, 0.08, M["black"], 0.002)
    if ex.get("glass"):  # a glass front showing what is inside
        lb(fr, "mostrador_vidrio", -W / 2 + 0.04, W / 2 - 0.04, -0.31, -0.3, 0.12, 0.9, M["glass"], 0.0)
    register(fr, W / 2 - 0.35, 0.05, 0.99)
    if ex.get("bag"):
        lb(fr, "bolsas", -W / 2 + 0.1, -W / 2 + 0.4, -0.1, 0.15, 0.99, 1.02, M["paper"], 0.004)


def f_cooler(fr, ex):
    """A glass-door drinks cooler, lit inside, rows of bottles."""
    W = ex.get("w", 0.75)
    lb(fr, "refri_vitrina", -W / 2, W / 2, -0.36, 0.36, 0.0, 2.0, M[ex.get("mat", "white")], 0.01)
    lb(fr, "refri_interior", -W / 2 + 0.05, W / 2 - 0.05, -0.365, 0.3, 0.12, 1.8, M["fridge_glow"], 0.0)
    for k in range(5):
        z = 0.2 + k * 0.33
        lb(fr, "refri_parrilla", -W / 2 + 0.05, W / 2 - 0.05, -0.32, 0.28, z - 0.01, z, M["steel"], 0.0)
        bottles(fr, -W / 2 + 0.07, W / 2 - 0.07, -0.25, z, int(W / 0.08), h=0.22, r=0.03)
    lb(fr, "refri_puerta", -W / 2 + 0.02, W / 2 - 0.02, -0.39, -0.37, 0.08, 1.85, M["glass"], 0.0)
    lb(fr, "refri_letrero", -W / 2, W / 2, -0.37, -0.36, 1.85, 2.0, M["p0"], 0.002)


def f_flower_stand(fr, ex):
    """Three tiers of zinc buckets full of flowers, and plants underneath."""
    W = ex.get("w", 1.6)
    for k, (z, dy) in enumerate(((0.0, -0.3), (0.35, 0.0), (0.7, 0.3))):
        lb(fr, "grada", -W / 2, W / 2, dy - 0.15, dy + 0.15, z, z + 0.03, M["oak"], 0.004)
        for i in range(int(W / 0.26)):
            x = -W / 2 + 0.14 + i * 0.26
            lcyl(fr, "cubeta", x, dy, 0.1, z + 0.03, z + 0.28, M["steel"], 0.006, verts=18, r2=0.115)
            key = f"fl{(i * 2 + k) % len(FLOWERS)}"
            B = Batch("ramo")
            for j in range(5):
                a = j * 2.4 + i
                c = fr.at(x + math.cos(a) * 0.06, dy + math.sin(a) * 0.06)
                B.sphere(c.x, c.y, fr.z + z + 0.42 + (j % 3) * 0.04, 0.05, M[key], squash=0.8, seg=10)
                B.tube((c.x, c.y, fr.z + z + 0.2), (c.x, c.y, fr.z + z + 0.4), 0.004, M["leaf"])
            B.done()
    for sx in (-1, 1):
        lb(fr, "grada_lado", sx * W / 2 - 0.02, sx * W / 2 + 0.02, -0.45, 0.45, 0.0, 0.75, M["oak"], 0.004)


def f_fireplace(fr, ex):
    """A stone chimney breast against the wall: firebox, a raised hearth, an oak mantel, logs and fire; the stack goes up
    through the roof."""
    W = ex.get("w", 1.5)
    D = 0.55
    top = ex.get("top", roof_z(fr.p.y) + 1.1 if GABLE else ZR + 1.0)
    lb(fr, "chimenea", -W / 2, W / 2, 0.0, D, 0.0, top - fr.z, M["slate"], 0.01, 2)
    lb(fr, "hogar_hueco", -0.45, 0.45, -0.01, 0.35, 0.35, 0.95, M["black"], 0.0)
    lb(fr, "hogar_banco", -W / 2 - 0.15, W / 2 + 0.15, -0.35, D, 0.0, 0.35, M["concrete"], 0.01)
    lb(fr, "repisa_roble", -W / 2 - 0.1, W / 2 + 0.1, -0.12, 0.08, 1.35, 1.5, M["beam"], 0.008)
    for k, (dx, dz) in enumerate(((-0.15, 0.39), (0.15, 0.39), (0.0, 0.47))):
        c = fr.at(dx, 0.16)
        K.tube("lena", (c.x - 0.2 * math.cos(fr.r), c.y - 0.2 * math.sin(fr.r), fr.z + dz), (c.x + 0.2 * math.cos(fr.r), c.y + 0.2 * math.sin(fr.r), fr.z + dz + 0.02), 0.045, M["bark"])
    c = fr.at(0, 0.15)
    cyl("fuego", c.x, c.y, 0.17, fr.z + 0.45, fr.z + 0.75, M["fire"], bevel=0.0, r2=0.02, verts=12)
    K.sphere("brasas", c.x, c.y, fr.z + 0.38, 0.18, M["ember"], squash=0.25, seg=12)
    interior_light("fuego_luz", "POINT", (c.x, c.y - 0.2, fr.z + 0.6), ex.get("energy", 120), (1.0, 0.45, 0.15), size=0.15)
    if not place("ceramic_vase_01", fr.at(0.4, -0.02).x, fr.at(0.4, -0.02).y, z=fr.z + 1.5, height=0.3):
        lcyl(fr, "jarron", 0.4, -0.02, 0.06, 1.5, 1.8, M["ceramic"], 0.02)
    for k in range(6):  # a stack of firewood beside it
        c = fr.at(W / 2 + 0.35, -0.1 + (k % 3) * 0.12)
        K.tube("lena_pila", (c.x - 0.18 * math.sin(fr.r), c.y + 0.18 * math.cos(fr.r) * 0 - 0.0, fr.z + 0.06 + (k // 3) * 0.11),
               (c.x + 0.18 * math.sin(fr.r), c.y, fr.z + 0.06 + (k // 3) * 0.11), 0.05, M["bark"])


def f_floor_lamp(fr, ex):
    lcyl(fr, "lampara_base", 0, 0, 0.14, 0.0, 0.03, M["black"], 0.006)
    lcyl(fr, "lampara_poste", 0, 0, 0.012, 0.03, 1.45, M["brass"], 0.002, verts=12)
    lcyl(fr, "lampara_pantalla", 0, 0, 0.22, 1.35, 1.65, M["shade"], 0.004, r2=0.18)
    c = fr.at(0, 0)
    interior_light("lampara_luz", "POINT", (c.x, c.y, fr.z + 1.45), 35, (1.0, 0.72, 0.45), size=0.1)


def f_sideboard(fr, ex):
    W = ex.get("w", 1.6)
    lb(fr, "credenza", -W / 2, W / 2, -0.22, 0.22, 0.15, 0.75, M["walnut"], 0.005)
    legs(fr, W, 0.44, 0.15, M["black"], 0.012)
    for k in range(1, 4):
        x = -W / 2 + W * k / 4
        lb(fr, "credenza_seam", x - 0.002, x + 0.002, -0.225, -0.215, 0.18, 0.72, M["black"], 0.0)


def f_washer(fr, ex):
    for k, dx in enumerate((-0.33, 0.33)):
        lb(fr, "lavadora", dx - 0.3, dx + 0.3, -0.3, 0.3, 0.0, 0.85, M["white"], 0.02, 3)
        c = fr.at(dx, -0.305)
        obox("lavadora_puerta", (c.x, c.y, fr.z + 0.45), (0.36, 0.02, 0.36), (0, 0, fr.r), M["glass"], bevel=0.0)
        cyl("lavadora_aro", c.x, c.y, 0.2, fr.z + 0.44, fr.z + 0.46, M["chrome"], bevel=0.0)
        lb(fr, "lavadora_panel", dx - 0.28, dx + 0.28, -0.305, -0.295, 0.72, 0.82, M["black"], 0.002)
    lb(fr, "toallas_pila", -0.25, 0.25, -0.2, 0.2, 0.85, 1.05, M["towel"], 0.04, 3)


def f_prep(fr, ex):
    W = ex.get("w", 1.8)
    lb(fr, "mesa_acero", -W / 2, W / 2, -0.35, 0.35, 0.88, 0.92, M["steel"], 0.004)
    lb(fr, "entrepano", -W / 2 + 0.04, W / 2 - 0.04, -0.32, 0.32, 0.2, 0.22, M["steel"], 0.002)
    legs(fr, W, 0.7, 0.88, M["steel"], 0.02, 0.05)
    for k in range(3):
        lcyl(fr, "olla", -W / 2 + 0.35 + k * 0.5, 0.05, 0.13, 0.92, 1.12 - k * 0.03, M["steel"], 0.006, verts=24)


def f_range(fr, ex):
    lb(fr, "estufa_ind", -0.6, 0.6, -0.4, 0.4, 0.0, 0.9, M["steel"], 0.008)
    for a_, b_ in ((-0.3, -0.18), (0.3, -0.18), (-0.3, 0.18), (0.3, 0.18)):
        lcyl(fr, "quemador", a_, b_, 0.12, 0.9, 0.93, M["black"], 0.004)
    lb(fr, "campana_ind", -0.7, 0.7, -0.2, 0.45, 1.75, 2.15, M["steel"], 0.008)


def f_desk(fr, ex):
    lb(fr, "desk_top", -0.6, 0.6, -0.3, 0.3, 0.72, 0.75, M["oak"], 0.006)
    for s_ in (-1, 1):
        lb(fr, "desk_side", s_ * 0.57 - 0.02, s_ * 0.57 + 0.02, -0.28, 0.28, 0.0, 0.72, M["black"], 0.004)
    lb(fr, "monitor", -0.28, 0.28, 0.1, 0.12, 0.92, 1.24, M["black"], 0.006)
    lb(fr, "laptop", -0.17, 0.17, -0.12, 0.12, 0.75, 0.765, M["steel"], 0.004)


def f_printer(fr, ex):
    lb(fr, "copiadora", -0.32, 0.32, -0.3, 0.3, 0.0, 1.0, M["white"], 0.01, 3)
    lb(fr, "copiadora_tapa", -0.3, 0.3, -0.28, 0.28, 1.0, 1.05, M["black"], 0.006)
    lb(fr, "copiadora_bandeja", -0.2, 0.2, -0.4, -0.3, 0.7, 0.72, M["white"], 0.004)


def f_coat(fr, ex):
    lcyl(fr, "perchero_base", 0, 0, 0.18, 0.0, 0.03, M["black"], 0.006)
    lcyl(fr, "perchero", 0, 0, 0.015, 0.03, 1.75, M["black"], 0.002, verts=12)
    for k in range(4):
        a = k * math.pi / 2
        c = fr.at(0.12 * math.cos(a), 0.12 * math.sin(a))
        K.tube("gancho", (fr.at(0, 0).x, fr.at(0, 0).y, fr.z + 1.62), (c.x, c.y, fr.z + 1.72), 0.008, M["black"], verts=8)


def f_art(fr, ex):
    """Framed prints on the wall: an oak frame, a white mat, a print in one of the palette colours (or a mirror)."""
    W, Hh, zc = ex.get("w", 0.5), ex.get("h", 0.7), ex.get("z", 1.6)
    lb(fr, "marco", -W / 2, W / 2, 0.0, 0.03, zc - Hh / 2, zc + Hh / 2, M[ex.get("frame", "black")], 0.004)
    lb(fr, "paspartu", -W / 2 + 0.03, W / 2 - 0.03, -0.004, 0.0, zc - Hh / 2 + 0.03, zc + Hh / 2 - 0.03, M["paper"], 0.0)
    lb(fr, "lamina", -W / 2 + 0.08, W / 2 - 0.08, -0.006, -0.004, zc - Hh / 2 + 0.08, zc + Hh / 2 - 0.08, M[ex.get("print", "p1")], 0.0)


def f_neon(fr, ex):
    """A neon sign hung in the shop window on two wires: tube letters on a clear acrylic plate, read from the street."""
    h, zc = ex.get("h", 0.16), ex.get("z", 1.85)
    text = ex.get("text", "ABIERTO")
    W = ex.get("w", len(text) * h * 0.75)
    lb(fr, "acrilico", -W / 2 - 0.05, W / 2 + 0.05, 0.0, 0.006, zc - h / 2 - 0.06, zc + h / 2 + 0.06, M["glass"], 0.0)
    c = fr.at(0, -0.01)
    letters(text, c.x, c.y, fr.z + zc - h / 2, h, M[ex.get("mat", "neon")], yaw=math.degrees(fr.r), depth=0.012, width=W, stage=None, side=M[ex.get("mat", "neon")])
    for sx in (-1, 1):
        lcyl(fr, "alambre", sx * W / 2, 0.003, 0.0015, zc + h / 2 + 0.06, ceiling_z(fr.p.x, fr.p.y) - fr.z, M["steel"], 0.0, verts=6)
    c = fr.at(0, 0.15)
    interior_light("neon_luz", "POINT", (c.x, c.y, fr.z + zc), 6, (1.0, 0.25, 0.35), size=0.2)


def f_ledge(fr, ex):
    """A counter along a window: an oak top on black steel brackets, stools in front."""
    W = ex.get("w", 3.0)
    lb(fr, "barra_ventana", -W / 2, W / 2, -0.2, 0.2, 1.02, 1.06, M["oak"], 0.004)
    for k in range(max(2, round(W / 1.0)) + 1):
        x = -W / 2 + 0.08 + (W - 0.16) * k / max(2, round(W / 1.0))
        lb(fr, "mensula", x - 0.015, x + 0.015, -0.05, 0.2, 0.82, 1.02, M["black"], 0.003)
    for k in range(ex.get("stools", 3)):
        x = -W / 2 + W * (k + 0.5) / ex.get("stools", 3)
        c = fr.at(x, -0.5)
        f_stool(Fr((c.x, c.y), math.degrees(fr.r), fr.z), {"h": 0.75})


def f_outdoor_set(fr, ex):
    """The Poly Haven outdoor table and chairs (or a built table)."""
    if place("outdoor_table_chair_set_01", fr.p.x, fr.p.y, z=fr.z, yaw=math.degrees(fr.r), height=0.95):
        return
    lcyl(fr, "mesa_ext", 0, 0, 0.45, 0.72, 0.75, M["cedar"], 0.005)
    lcyl(fr, "mesa_ext_pie", 0, 0, 0.04, 0.0, 0.72, M["black"], 0.003)


def f_lounger(fr, ex):
    """A timber lounge chair with a cushion, its back raised."""
    for sx in (-1, 1):
        lb(fr, "camastro_lado", sx * 0.33 - 0.025, sx * 0.33 + 0.025, -0.95, 0.95, 0.03, 0.32, M["cedar"], 0.01)
    for k in range(10):
        y0 = -0.95 + k * 0.13
        lb(fr, "camastro_tabla", -0.31, 0.31, y0 + 0.01, y0 + 0.11, 0.28, 0.31, M["cedar"], 0.006)
    lb(fr, "camastro_colchon", -0.3, 0.3, -0.95, 0.4, 0.31, 0.39, M["cushion"], 0.03, 4)
    c = fr.at(0, 0.68)
    obox("camastro_respaldo", (c.x, c.y, fr.z + 0.62), (0.6, 0.6, 0.06), (math.radians(-55), 0, fr.r), M["cushion"], bevel=0.025, seg=3)


def f_wall_lamp(fr, ex):
    """An outdoor wall lantern: a black box with a frosted lit face, a warm light (on with the wave)."""
    zc = ex.get("z", 2.0)
    lb(fr, "farol_muro", -0.08, 0.08, -0.14, 0.0, zc - 0.16, zc + 0.16, M["black"], 0.008)
    lb(fr, "farol_muro_luz", -0.06, 0.06, -0.146, -0.14, zc - 0.13, zc + 0.13, M["bulb"], 0.0)
    c = fr.at(0, -0.4)
    light("farol_muro_luz", "POINT", (c.x, c.y, fr.z + zc), ex.get("energy", 30), (1.0, 0.7, 0.4), 0.1)


def f_clock(fr, ex):
    """A wall clock: a black rim, a white face, two hands at ten to two."""
    zc, r = ex.get("z", 2.2), ex.get("r", 0.2)
    c = fr.at(0, 0.0)
    for nm_, rr, y0, y1, key in (("reloj_aro", r, 0.0, 0.045, "black"), ("reloj_cara", r - 0.02, -0.003, 0.0, "paper")):
        a, b = fr.at(0, y0), fr.at(0, y1)
        K.tube(nm_, (a.x, a.y, fr.z + zc), (b.x, b.y, fr.z + zc), rr, M[key], verts=40)
    for ang_, ln in ((math.radians(60), r * 0.5), (math.radians(-60), r * 0.75)):
        tip = fr.at(math.sin(ang_) * ln, -0.006)
        K.tube("reloj_manecilla", (c.x + (fr.at(0, -0.006) - c).x, c.y + (fr.at(0, -0.006) - c).y, fr.z + zc), (tip.x, tip.y, fr.z + zc + math.cos(ang_) * ln), 0.006, M["black"], verts=6)


def f_side_table(fr, ex):
    lcyl(fr, "mesita_base", 0, 0, 0.16, 0.0, 0.02, M["black"], 0.004)
    lcyl(fr, "mesita_pie", 0, 0, 0.02, 0.02, 0.5, M["black"], 0.003, verts=12)
    lcyl(fr, "mesita", 0, 0, ex.get("r", 0.24), 0.5, 0.53, M[ex.get("top", "walnut")], 0.006)
    for k in range(3):
        lb(fr, "revista", -0.12 + k * 0.02, 0.1 + k * 0.02, -0.08 - k * 0.01, 0.06 - k * 0.01, 0.53 + k * 0.006, 0.536 + k * 0.006, M[f"p{(k * 3) % 10}"], 0.001)


def f_pendant(fr, ex):
    pendant_lamp(fr.p.x, fr.p.y, fr.z + ex.get("z", 2.0), ex.get("style", "dome"), ex.get("energy", 40))


def f_rack(fr, ex):
    f_shelf(fr, dict(ex, mat="steel", board="steel", items=ex.get("items", "stock"), levels=4, d=0.5, h=2.0))


BUILD = {"sofa": f_sofa, "coffee": f_coffee, "rug": f_rug, "armchair": f_armchair, "dining": f_dining, "chair": f_chair, "plant": f_plant,
         "bed": f_bed, "bedQ": lambda fr, ex: f_bed(fr, ex, 1.6, 2.05, "olive"), "night": f_night, "wardrobe": f_wardrobe,
         "counter": f_counter, "fridge": f_fridge, "island": f_island, "stool": f_stool, "toilet": f_toilet, "sink": f_sink, "shower": f_shower,
         "console": f_console, "bench": f_bench, "reception": f_reception, "station": f_station, "barber_chair": f_barber_chair,
         "shelf": f_shelf, "washbasin": f_washbasin, "tv": f_tv, "bar": f_bar, "espresso": f_espresso, "display": f_display,
         "cafe_table": f_cafe_table, "bistro": f_bistro, "menu": f_menu, "store_counter": f_store_counter, "cooler": f_cooler,
         "flower_stand": f_flower_stand, "fireplace": f_fireplace, "floor_lamp": f_floor_lamp, "sideboard": f_sideboard,
         "washer": f_washer, "prep": f_prep, "range": f_range, "desk": f_desk, "printer": f_printer, "coat": f_coat,
         "pendant": f_pendant, "rack": f_rack, "art": f_art, "neon": f_neon, "side_table": f_side_table, "clock": f_clock, "ledge": f_ledge, "outdoor_set": f_outdoor_set, "lounger": f_lounger, "wall_lamp": f_wall_lamp}
STAGE_OF = {"counter": "builtin", "fridge": "builtin", "island": "builtin", "wardrobe": "builtin", "toilet": "builtin", "sink": "builtin",
            "shower": "builtin", "station": "builtin", "shelf": "builtin", "washbasin": "builtin", "bar": "builtin", "display": "builtin",
            "store_counter": "builtin", "cooler": "builtin", "fireplace": "builtin", "washer": "builtin", "prep": "builtin", "range": "builtin",
            "reception": "builtin", "rack": "builtin", "rug": "rug", "plant": "decor", "menu": "decor", "tv": "decor", "pendant": "ceiling",
            "espresso": "decor", "flower_stand": "decor", "floor_lamp": "decor", "coat": "decor", "art": "decor", "neon": "signs", "clock": "decor", "ledge": "builtin", "wall_lamp": "lights_ext",
            "side_table": "furniture"}


# ---------------------------------------------------------------- 3D letters (the signs, the menu board)
_fonts = {}


def letters(text, x, y, z0, h, mat, yaw=0.0, depth=0.06, width=None, font="Inter-SemiBold.otf", stage="signs", side=None, spacing=0.14):
    """Block letters standing on a facade: centred at (x, y), the cap height h from z0, read from the side they face
    (yaw 0 faces -y, the street). Each letter is its own part, so the film lands them one by one."""
    path = os.path.join(KIT_DIR, "fonts", font)
    if path not in _fonts:
        _fonts[path] = bpy.data.fonts.load(path)
    if stage:
        K.STAGE[0] = stage
    size = h / 0.73
    glyphs = []
    for ch in text:
        if ch == " ":
            glyphs.append(None)
            continue
        cu = bpy.data.curves.new("txt", "FONT")
        cu.body = ch
        cu.font = _fonts[path]
        cu.size = size
        cu.extrude = depth / 2
        cu.bevel_depth = min(0.004, depth / 8)
        ob = bpy.data.objects.new("tmp_txt", cu)
        scene.collection.objects.link(ob)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        xs = [v.co.x for v in me.vertices] or [0.0]
        ys = [v.co.y for v in me.vertices] or [0.0]
        glyphs.append((me, min(xs), max(xs), max(ys)))
    tops = sorted(g[3] for g in glyphs if g)
    if tops and tops[len(tops) // 2] > 1e-4:  # fonts differ in cap height: scale so the typical letter is h tall
        k = h / tops[len(tops) // 2]
        for g in glyphs:
            if g:
                g[0].transform(Matrix.Scale(k, 4))
        glyphs = [(g[0], g[1] * k, g[2] * k, g[3] * k) if g else None for g in glyphs]
    gap = h * spacing
    widths = [(g[2] - g[1]) if g else h * 0.4 for g in glyphs]
    total = sum(widths) + gap * (len(glyphs) - 1)
    s = min(1.0, (width / total)) if width else 1.0
    R = Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X")
    cx = -total * s / 2
    side_mat = M["black"] if side is None else side
    out = []
    for g, wdt in zip(glyphs, widths):
        if g:
            me, mn, mx, _top = g
            me.materials.append(mat)
            me.materials.append(side_mat)
            for p in me.polygons:
                p.material_index = 0 if abs(p.normal.z) > 0.5 else 1
            o = bpy.data.objects.new("letra", me)
            K.link(o)
            local = Vector((cx - mn * s, 0, 0))
            o.matrix_world = Matrix.Translation(Vector((x, y, z0)) + (Matrix.Rotation(math.radians(yaw), 4, "Z") @ local)) @ R @ Matrix.Scale(s, 4)
            out.append(o)
        cx += wdt * s + gap * s
    return out


K.STAGE[0] = "furniture"
for k_, p, r, ex in FURN:
    K.STAGE[0] = STAGE_OF.get(k_, "furniture")
    BUILD[k_](Fr(p, r, ex.get("zf")), ex)

# downlights: an even grid in every room that asks for them (DOWNLIGHTS: room -> spacing)
K.STAGE[0] = "ceiling"
for nm, (x0, y0, x1, y1, fl) in ROOMS.items():
    sp = P.get("DOWNLIGHTS", {}).get(nm, P.get("DOWNLIGHT_STEP", 2.2))
    if not sp or (GABLE and VAULT and VAULT[0] - 0.01 <= x0 and x1 <= VAULT[1] + 0.01):
        continue
    nx, ny = max(1, round((x1 - x0) / sp)), max(1, round((y1 - y0) / sp))
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (x1 - x0) * (i + 0.5) / nx, y0 + (y1 - y0) * (j + 0.5) / ny
            cyl("downlight_aro", x, y, 0.055, Z0 + H - 0.022, Z0 + H - 0.012, M["white"], bevel=0.002)
            cyl("downlight", x, y, 0.038, Z0 + H - 0.024, Z0 + H - 0.02, M["downlight"], bevel=0.0)
            interior_light("downlight_spot", "SPOT", (x, y, Z0 + H - 0.04), float(OPTS.get("down", P.get("DOWN_W", 55))), (1.0, 0.84, 0.64),
                           size=0.04, spot=(110, 0.7))

# ---------------------------------------------------------------- 8. the site
FACADE_Y = -0.075 - SK  # the street face of the front wall


def rect_split(x0, y0, x1, y1, step):
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    for i in range(nx):
        for j in range(ny):
            yield x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * (j + 1) / ny


def s_street(x0, y0, x1, y1, ex):
    """Asphalt 15 cm below the sidewalk, laid in panels, with a dashed yellow centre line and white edge lines."""
    K.STAGE[0] = "street"
    for a0, b0, a1, b1 in rect_split(x0, y0, x1, y1, 3.0):
        box("asfalto", a0 + 0.003, a1 - 0.003, b0 + 0.003, b1 - 0.003, -0.35, -0.15, M["asphalt"], bevel=0.0)
    yc = (y0 + y1) / 2 if ex.get("axis", "x") == "x" else None
    if ex.get("lines", True) and yc is not None:
        x = x0 + 0.5
        while x < x1 - 1.5:
            box("raya", x, x + 1.5, yc - 0.06, yc + 0.06, -0.15, -0.146, M["line_yellow"], bevel=0.0)
            x += 3.0
        for yy in (y0 + 0.4, y1 - 0.4):
            box("raya_borde", x0, x1, yy - 0.05, yy + 0.05, -0.15, -0.146, M["line_white"], bevel=0.0)
    HARD.append((x0, y0, x1, y1))


def s_sidewalk(x0, y0, x1, y1, ex):
    """Concrete sidewalk in 1.5 m panels (the joints show), the curb on the street side."""
    K.STAGE[0] = "sidewalk"
    st = ex.get("panel", 1.5)
    curb = ex.get("curb", "y0")
    cx0, cy0, cx1, cy1 = x0, y0 + (0.15 if curb == "y0" else 0), x1, y1 - (0.15 if curb == "y1" else 0)
    for a0, b0, a1, b1 in rect_split(cx0, cy0, cx1, cy1, st):
        box("acera", a0 + 0.004, a1 - 0.004, b0 + 0.004, b1 - 0.004, -0.15, ex.get("z", 0.0), M["sidewalk"], bevel=0.006, seg=1)
    if curb:
        cy = y0 if curb == "y0" else y1 - 0.15
        for a0, b0, a1, b1 in rect_split(x0, cy, x1, cy + 0.15, 1.0):
            box("guarnicion", a0 + 0.003, a1 - 0.003, b0, b1, -0.4, ex.get("z", 0.0), M["curb"], bevel=0.015, seg=2)
    HARD.append((x0, y0, x1, y1))


def s_pavers(x0, y0, x1, y1, ex):
    K.STAGE[0] = ex.get("stage", "pavers")
    st = ex.get("tile", 0.6)
    z = ex.get("z", 0.03)
    gx = x0
    while gx < x1 - 0.01:
        xb = min(x1, gx + st)
        gy = y0
        while gy < y1 - 0.01:
            yb = min(y1, gy + st)
            if not any(h0 <= (gx + xb) / 2 <= h2 and h1 <= (gy + yb) / 2 <= h3 for (h0, h1, h2, h3) in ex.get("holes", [])):
                box("adoquin", gx + 0.006, xb - 0.006, gy + 0.006, yb - 0.006, min(z - 0.06, GROUND.get("z", 0.0) - 0.01), z, M[ex.get("mat", "paver")], bevel=0.006, seg=1)
            gy = yb
        gx = xb
    HARD.append((x0, y0, x1, y1))


def s_deck(x0, y0, x1, y1, ex):
    """A timber deck on posts and joists, board by board, with steps down where it says."""
    K.STAGE[0] = "deck_frame"
    z = ex.get("z", DZ)
    for x in [x0 + 0.1 + k * (x1 - x0 - 0.2) / max(1, round((x1 - x0) / 2.2)) for k in range(max(1, round((x1 - x0) / 2.2)) + 1)]:
        for y in [y0 + 0.15 + k * (y1 - y0 - 0.3) / max(1, round((y1 - y0) / 1.8)) for k in range(max(1, round((y1 - y0) / 1.8)) + 1)]:
            box("poste_deck", x - 0.05, x + 0.05, y - 0.05, y + 0.05, -0.1, z - 0.19, M["joist"], bevel=0.004)
    along_y = ex.get("boards", "x") == "x"
    k = 0
    while True:
        if along_y:
            x = x0 + 0.05 + k * 0.4
            if x > x1 - 0.04:
                break
            box("viga_deck", x - 0.025, x + 0.025, y0, y1, z - 0.19, z - 0.03, M["joist"], bevel=0.003)
        else:
            y = y0 + 0.05 + k * 0.4
            if y > y1 - 0.04:
                break
            box("viga_deck", x0, x1, y - 0.025, y + 0.025, z - 0.19, z - 0.03, M["joist"], bevel=0.003)
        k += 1
    K.STAGE[0] = "deck"
    if along_y:  # boards run along x, laid one after another in y
        y = y0 + 0.002
        while y < y1 - 0.01:
            yb = min(y1, y + 0.14)
            box("tabla", x0, x1, y + 0.003, yb - 0.003, z - 0.03, z, M["deck"], bevel=0.004, seg=1)
            y = yb
    else:
        x = x0 + 0.002
        while x < x1 - 0.01:
            xb = min(x1, x + 0.14)
            box("tabla", x + 0.003, xb - 0.003, y0, y1, z - 0.03, z, M["deck"], bevel=0.004, seg=1)
            x = xb
    for (a0, a1, b0, b1) in ((x0 - 0.02, x0 + 0.02, y0, y1), (x1 - 0.02, x1 + 0.02, y0, y1), (x0, x1, y0 - 0.02, y0 + 0.02), (x0, x1, y1 - 0.02, y1 + 0.02)):
        box("fascia_deck", a0, a1, b0, b1, max(-0.05, z - 0.22), z, M["deck"], bevel=0.003)
    for st in ex.get("steps", []):  # (x0, x1, side 'y0'/'y1'/'x0'/'x1', count)
        a0, a1, side_, n = st
        rise = z / (n + 1)
        for k in range(n):
            if side_ == "y0":
                box("escalon_deck", a0, a1, y0 - 0.3 * (k + 1), y0 - 0.3 * k, -0.05, z - rise * (k + 1), M["deck"], bevel=0.004, seg=1)
            elif side_ == "y1":
                box("escalon_deck", a0, a1, y1 + 0.3 * k, y1 + 0.3 * (k + 1), -0.05, z - rise * (k + 1), M["deck"], bevel=0.004, seg=1)
    HARD.append((x0, y0 - 1.0, x1, y1))
    if ex.get("rail"):
        K.STAGE[0] = "railing"
        for seg_ in ex["rail"]:  # ((xa, ya), (xb, yb)): posts every 1.5 m, a top rail and four steel cables
            a, b = Vector(seg_[0]), Vector(seg_[1])
            n = max(1, round((b - a).length / 1.5))
            for k in range(n + 1):
                p = a.lerp(b, k / n)
                box("poste_barandal", p.x - 0.04, p.x + 0.04, p.y - 0.04, p.y + 0.04, z, z + 1.0, M["joist"], bevel=0.005)
            K.beam("pasamanos", (a.x, a.y, z + 1.02), (b.x, b.y, z + 1.02), 0.1, 0.04, M["deck"])
            for hz in (0.2, 0.4, 0.6, 0.8):
                K.tube("cable", (a.x, a.y, z + hz), (b.x, b.y, z + hz), 0.003, M["steel"], verts=6)


def s_planter(x0, y0, x1, y1, ex):
    """A concrete planter with soil and shrubs (Poly Haven), or grasses."""
    K.STAGE[0] = "planters"
    hz = ex.get("h", 0.45)
    zb = ex.get("z", 0.0)
    t = 0.06
    for (a0, a1, b0, b1) in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0 + t, y1 - t), (x1 - t, x1, y0 + t, y1 - t)):
        box("jardinera", a0, a1, b0, b1, zb, zb + hz, M[ex.get("mat", "concrete")], bevel=0.01)
    box("jardinera_tierra", x0 + t, x1 - t, y0 + t, y1 - t, zb, zb + hz - 0.05, M["soil"], bevel=0.0)
    n = max(1, round(max(x1 - x0, y1 - y0) / 0.6))
    for k in range(n):
        u = (k + 0.5) / n
        x, y = (x0 + (x1 - x0) * u, (y0 + y1) / 2) if x1 - x0 >= y1 - y0 else ((x0 + x1) / 2, y0 + (y1 - y0) * u)
        K.STAGE[0] = "garden" if ex.get("wave") else "planters"
        if not place_variant(ex.get("plant", "shrub_01"), x, y, z=zb + hz - 0.05, yaw=k * 61, height=ex.get("ph", 0.6), k=k):
            K.sphere("arbusto", x, y, zb + hz + 0.15, 0.25, M["leaf2"], squash=0.8, seg=14)
        K.STAGE[0] = "planters"
    HARD.append((x0, y0, x1, y1))


def s_tree(x, y, ex):
    """A tree (Poly Haven), in a tree pit with a cast-iron grate when it stands in paving."""
    if ex.get("pit"):
        K.STAGE[0] = "planters"
        box("cajete", x - 0.6, x + 0.6, y - 0.6, y + 0.6, -0.1, ex.get("z", 0.0) + 0.005, M["soil"], bevel=0.0)
        for k in range(7):
            box("rejilla", x - 0.6 + 0.04 + k * 0.17, x - 0.6 + 0.1 + k * 0.17, y - 0.58, y + 0.58, ex.get("z", 0.0), ex.get("z", 0.0) + 0.012, M["black"], bevel=0.0)
    K.STAGE[0] = "garden"
    mid = ex.get("model", "island_tree_02")
    if not place(mid, x, y, z=ex.get("z", 0.0) - 0.05, yaw=(x * 37 + y * 11) % 360, height=ex.get("h", 5.0)):
        cyl("tronco", x, y, 0.12, 0.0, ex.get("h", 5.0) * 0.45, M["joist"], bevel=0.01)
        K.sphere("copa", x, y, ex.get("h", 5.0) * 0.65, ex.get("h", 5.0) * 0.32, M["leaf"], squash=0.9, seg=24)


def s_pole(x, y, ex):
    """The barber pole on the facade: a glass cylinder over turning red, white and blue bands, chrome caps, a bracket."""
    K.STAGE[0] = "signs"
    z0, z1 = Z0 + ex.get("z0", 1.45), Z0 + ex.get("z1", 2.35)
    cyl("poste_barbero_franjas", x, y, 0.075, z0, z1, M["pole"], bevel=0.0, verts=48)
    cyl("poste_barbero_vidrio", x, y, 0.09, z0, z1, M["glass"], bevel=0.0, verts=48)
    for zc, hh in ((z0 - 0.08, 0.08), (z1, 0.08)):
        cyl("poste_barbero_tapa", x, y, 0.1, zc, zc + hh, M["chrome"], bevel=0.01)
    K.sphere("poste_barbero_bola", x, y, z1 + 0.14, 0.07, M["chrome"], seg=20)
    box("poste_barbero_soporte", x - 0.02, x + 0.02, y, FACADE_Y, (z0 + z1) / 2 - 0.03, (z0 + z1) / 2 + 0.03, M["chrome"], bevel=0.005)


def s_sign(x0, x1, z, text, ex):
    """The name on the facade in 3D letters (lit faces, dark returns), or on a blade sign."""
    yaw = ex.get("yaw", 0.0)
    y = ex.get("y", FACADE_Y - 0.035)
    mat = M[ex.get("mat", "sign")]
    if ex.get("band"):  # a dark band behind the letters
        K.STAGE[0] = "signs"
        box("letrero_banda", x0 - 0.15, x1 + 0.15, y + 0.02, y + 0.04, z - 0.12, z + ex.get("h", 0.4) + 0.12, M[ex["band"]], bevel=0.006)
    letters(text, (x0 + x1) / 2, y, z, ex.get("h", 0.4), mat, yaw=yaw, depth=ex.get("depth", 0.06), width=x1 - x0, font=ex.get("font", "Inter-SemiBold.otf"))


def s_cross(x, y, z, ex):
    """A pharmacy's green cross, lit, on a bracket off the facade (both faces)."""
    K.STAGE[0] = "signs"
    s = ex.get("s", 0.6)
    for (a, b) in (((-s / 2, s / 2), (-s / 6, s / 6)), ((-s / 6, s / 6), (-s / 2, s / 2))):
        box("cruz", x - 0.04, x + 0.04, y + a[0], y + a[1], z + b[0], z + b[1], M["sign_green"], bevel=0.01)
    box("cruz_brazo", x - 0.025, x + 0.025, FACADE_Y if y < FACADE_Y else y, y + s / 2 if y > FACADE_Y else FACADE_Y, z + s / 2 + 0.02, z + s / 2 + 0.06, M["steel"], bevel=0.004)


def s_awning(x0, x1, z, depth, ex):
    """A canvas awning on the facade: sloped, with a straight valance, on a steel frame."""
    K.STAGE[0] = "awning"
    y0 = FACADE_Y - 0.02
    drop = ex.get("drop", 0.45)
    ang = math.atan2(drop, depth)
    ln = math.hypot(depth, drop)
    n = max(1, round((x1 - x0) / 1.0))
    for k in range(n):
        a0, a1 = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
        obox("toldo", ((a0 + a1) / 2, y0 - depth / 2, z - drop / 2), (a1 - a0 + 0.002, ln, 0.012), (-ang, 0, 0), M["canvas"], bevel=0.003, seg=1)
        box("toldo_faldon", a0, a1, y0 - depth - 0.006, y0 - depth + 0.006, z - drop - 0.25, z - drop, M["canvas"], bevel=0.002)
    for xx in (x0 + 0.05, x1 - 0.05):
        K.tube("toldo_brazo", (xx, y0, z - drop - 0.25), (xx, y0 - depth, z - drop), 0.012, M["black"], verts=8)


def s_umbrella(x, y, ex):
    """A café umbrella over an outdoor table set (Poly Haven) on the terrace."""
    K.STAGE[0] = "outdoor"
    z = ex.get("z", DZ)
    if not place("outdoor_table_chair_set_01", x, y, z=z, yaw=ex.get("yaw", 0), height=0.95):
        cyl("mesa_ext", x, y, 0.45, z + 0.72, z + 0.75, M["cedar"], bevel=0.005)
        cyl("mesa_ext_pie", x, y, 0.04, z, z + 0.72, M["black"], bevel=0.003)
    K.STAGE[0] = "umbrellas"
    cyl("sombrilla_poste", x, y, 0.022, z + 0.03, z + 2.45, M["steel"], bevel=0.003)
    cyl("sombrilla", x, y, ex.get("r", 1.35), z + 2.15, z + 2.6, M["umbrella"], bevel=0.02, r2=0.04, verts=8)
    cyl("sombrilla_remate", x, y, 0.05, z + 2.6, z + 2.7, M["umbrella"], bevel=0.01, verts=8)


def s_string_lights(pts, ex):
    """Festoon lights: warm bulbs on a sagging cable between posts."""
    K.STAGE[0] = "lights_ext"
    for (a, b) in zip(pts, pts[1:]):
        A, B = Vector(a[:3]), Vector(b[:3])
        n = max(2, int((B - A).length / 0.5))
        prev = None
        for k in range(n + 1):
            u = k / n
            p = A.lerp(B, u) - Vector((0, 0, ex.get("sag", 0.35) * 4 * u * (1 - u)))
            if prev is not None:
                K.tube("cable_foco", prev, p, 0.004, M["black"], verts=6)
            if 0 < k < n:
                K.sphere("foco_ext", p.x, p.y, p.z - 0.06, 0.035, M["bulb"], seg=10)
            prev = p
    for p in pts:
        if len(p) > 3 and p[3]:
            cyl("poste_luces", p[0], p[1], 0.04, p[3], p[2] + 0.05, M["black"], bevel=0.004)
    for (a, b) in zip(pts, pts[1:]):
        m_ = (Vector(a[:3]) + Vector(b[:3])) / 2 - Vector((0, 0, ex.get("sag", 0.35)))
        light("guirnalda_luz", "POINT", tuple(m_), ex.get("energy", 25), (1.0, 0.7, 0.42), 0.3)


def s_lamp(x, y, ex):
    """A street lamp: a steel pole, an arm out over the street, a lit head."""
    K.STAGE[0] = "lights_ext"
    z0 = ex.get("z", 0.0)
    hh = ex.get("h", 6.0)
    yaw = math.radians(ex.get("yaw", -90))
    cyl("farol_base", x, y, 0.12, z0, z0 + 0.5, M["black"], bevel=0.01)
    cyl("farol_poste", x, y, 0.06, z0 + 0.5, z0 + hh, M["black"], bevel=0.004, r2=0.045)
    ax, ay = x + math.cos(yaw) * 1.2, y + math.sin(yaw) * 1.2
    K.tube("farol_brazo", (x, y, z0 + hh - 0.1), (ax, ay, z0 + hh), 0.035, M["black"])
    obox("farol_cabeza", (ax, ay, z0 + hh - 0.05), (0.55, 0.25, 0.1), (0, 0, yaw), M["black"], bevel=0.02)
    obox("farol_lente", (ax, ay, z0 + hh - 0.105), (0.45, 0.18, 0.01), (0, 0, yaw), M["bulb"], bevel=0.0)
    light("farol_luz", "SPOT", (ax, ay, z0 + hh - 0.15), ex.get("energy", 900), (1.0, 0.75, 0.45), 0.15, spot=(100, 0.6))


def s_neighbor(x0, y0, x1, y1, ex):
    """A neighbour's building as context: a storefront closed behind its rolling shutter, windows upstairs, a tinaco."""
    K.STAGE[0] = "context"
    floors = ex.get("floors", 2)
    fh = 3.0
    col = M["ctx_" + ex.get("color", "stucco")]
    front = ex.get("front", "y0")
    ztop = floors * fh + 0.2
    box("vecino", x0, x1, y0, y1, 0.0, ztop, col, bevel=0.01)
    box("vecino_pretil", x0, x1, y0, y1, ztop, ztop + 0.5, col, bevel=0.01)
    fy = y0 if front == "y0" else y1
    sgn = -1 if front == "y0" else 1
    w = x1 - x0
    if ex.get("shop", True):
        box("vecino_cortina", x0 + 0.4, x1 - 0.4, fy + sgn * 0.02 - 0.03, fy + sgn * 0.02 + 0.03, 0.0, 2.6, M["ctx_shutter"], bevel=0.0)
        box("vecino_cortina_caja", x0 + 0.35, x1 - 0.35, fy + sgn * 0.12 - 0.12, fy + sgn * 0.12 + 0.12, 2.6, 2.95, M["ctx_shutter"], bevel=0.01)
    for f in range(1 if ex.get("shop", True) else 0, floors):
        n = max(1, int(w / 2.4))
        for k in range(n):
            cx = x0 + w * (k + 0.5) / n
            box("vecino_ventana", cx - 0.6, cx + 0.6, fy + sgn * 0.01 - 0.03, fy + sgn * 0.01 + 0.03, f * fh + 0.9, f * fh + 2.3, M["ctx_glass"], bevel=0.0)
            box("vecino_marco", cx - 0.66, cx + 0.66, fy + sgn * 0.03 - 0.03, fy + sgn * 0.03 + 0.03, f * fh + 0.84, f * fh + 0.9, M["ctx_frame"], bevel=0.0)
    if ex.get("tank", True):
        tx, ty = (x0 + x1) / 2, (y0 + y1) / 2
        cyl("vecino_tinaco", tx, ty, 0.55, ztop, ztop + 1.4, M["ctx_tank"], bevel=0.04)


def s_portal(x0, y0, x1, y1, ex):
    """A covered walk along the shop fronts: columns, a beam, the slab and its fascia where the signs go."""
    K.STAGE[0] = "portal"
    cols = ex.get("cols", [])
    zt = Z0 + H
    for cx in cols:
        box("columna", cx - 0.17, cx + 0.17, y0 + 0.05, y0 + 0.39, Z0 - 0.02, zt, M["concrete"], bevel=0.01)
        box("columna_aplanado", cx - 0.185, cx + 0.185, y0 + 0.035, y0 + 0.405, Z0 - 0.02, zt - 0.02, M[ex.get("col_mat", "stucco")], bevel=0.006)
    n = max(1, round((x1 - x0) / 3.0))
    for k in range(n):
        a0, a1 = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
        box("trabe_portal", a0, a1, y0 + 0.03, y0 + 0.41, zt - 0.4, zt, M["concrete"], bevel=0.004)
    K.STAGE[0] = "portal_roof"
    for a0, b0, a1, b1 in rect_split(x0, y0, x1, y1, 1.6):
        box("losa_portal", a0, a1, b0, b1, zt, zt + SLAB, M[ex.get("mat", "stucco")], bevel=0.0, mats=[M["roof_coat"], M[ex.get("mat", "stucco")], M["ceiling"]])
    for a0, b0, a1, b1 in rect_split(x0, y0 - 0.12, x1, y0, 2.0):
        box("faldon_portal", a0, a1, b0, b1, zt - 0.5, zt + SLAB + ex.get("fascia", 0.9), M[ex.get("fascia_mat", "stucco")], bevel=0.006)
    for k in range(int((x1 - x0) / 3.0)):  # downlights in the portal soffit
        x = x0 + 1.5 + k * 3.0
        y = (y0 + y1) / 2
        cyl("downlight_aro", x, y, 0.055, zt - 0.012, zt, M["white"], bevel=0.002)
        cyl("downlight", x, y, 0.038, zt - 0.014, zt - 0.01, M["downlight"], bevel=0.0)
        interior_light("portal_spot", "SPOT", (x, y, zt - 0.03), 60, (1.0, 0.84, 0.64), 0.04, spot=(110, 0.7))
    s_pavers(x0, y0, x1, y1, {"tile": 0.6, "z": Z0, "mat": "paver", "stage": "portal_floor"})


def s_parking(x0, y0, x1, y1, ex):
    """Asphalt in panels with painted stalls (white lines, a wheel stop each, one accessible stall in blue)."""
    K.STAGE[0] = "parking"
    z = ex.get("z", -0.15)
    for a0, b0, a1, b1 in rect_split(x0, y0, x1, y1, 3.0):
        box("asfalto_est", a0 + 0.003, a1 - 0.003, b0 + 0.003, b1 - 0.003, z - 0.2, z, M["asphalt"], bevel=0.0)
    K.STAGE[0] = "stalls"
    for row in ex.get("rows", []):  # (x_start, y_line, stall width, count, depth, direction +1 into +y / -1)
        xs, yl, sw, cnt, dep, sgn = row
        for k in range(cnt + 1):
            x = xs + k * sw
            box("cajon_linea", x - 0.05, x + 0.05, min(yl, yl + sgn * dep), max(yl, yl + sgn * dep), z, z + 0.004, M["line_white"], bevel=0.0)
        for k in range(cnt):
            cxs = xs + (k + 0.5) * sw
            yb = yl + sgn * 0.6
            box("tope", cxs - 0.8, cxs + 0.8, yb - 0.07, yb + 0.07, z, z + 0.12, M["line_yellow"] if k % 2 else M["curb"], bevel=0.02)
            if k == ex.get("accessible", -1):
                box("cajon_azul", cxs - sw / 2 + 0.06, cxs + sw / 2 - 0.06, min(yl, yl + sgn * dep) + 0.06, max(yl, yl + sgn * dep) - 0.06, z, z + 0.003, M["line_blue"], bevel=0.0)
    HARD.append((x0, y0, x1, y1))


def s_firepit(x, y, ex):
    """A stone fire ring with logs and a low fire, log benches round it."""
    K.STAGE[0] = "firepit"
    r = ex.get("r", 0.8)
    box("fogata_base", x - r - 1.6, x + r + 1.6, y - r - 1.6, y + r + 1.6, -0.05, 0.02, M["gravel"], bevel=0.0)
    for k in range(18):
        a = k / 18 * 2 * math.pi
        K.sphere("fogata_piedra", x + math.cos(a) * r, y + math.sin(a) * r, 0.1, 0.16 + 0.03 * math.sin(k * 3.1), M["rock"], squash=0.65, seg=12)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        K.tube("fogata_lena", (x + math.cos(a) * 0.45, y + math.sin(a) * 0.45, 0.06), (x - math.cos(a) * 0.05, y - math.sin(a) * 0.05, 0.3), 0.05, M["bark"])
    cyl("fogata_fuego", x, y, 0.3, 0.08, 0.7, M["fire"], bevel=0.0, r2=0.02, verts=10)
    K.sphere("fogata_brasas", x, y, 0.06, 0.32, M["ember"], squash=0.2, seg=12)
    light("fogata_luz", "POINT", (x, y, 0.7), ex.get("energy", 260), (1.0, 0.45, 0.15), 0.3)
    K.STAGE[0] = "outdoor"
    for k, a in enumerate(ex.get("benches", (math.radians(200), math.radians(340)))):
        bx, by = x + math.cos(a) * (r + 1.0), y + math.sin(a) * (r + 1.0)
        t = Vector((-math.sin(a), math.cos(a)))
        K.tube("banca_tronco", (bx - t.x * 0.9, by - t.y * 0.9, 0.22), (bx + t.x * 0.9, by + t.y * 0.9, 0.22), 0.2, M["bark"])
        for dd in (-0.6, 0.6):
            K.tube("banca_tronco_pata", (bx + t.x * dd, by + t.y * dd, 0.0), (bx + t.x * dd, by + t.y * dd, 0.12), 0.14, M["bark"])
    HARD.append((x - r - 1.6, y - r - 1.6, x + r + 1.6, y + r + 1.6))


def s_rock(x, y, ex):
    K.STAGE[0] = "garden"
    mid = ex.get("model", "boulder_01")
    if ex.get("set"):
        if place_variant(mid, x, y, z=-0.1, yaw=(x * 31 + y * 17) % 360, height=ex.get("h", 1.0), k=int(abs(x * 3 + y)) % 7):
            return
    elif place(mid, x, y, z=-0.15, yaw=(x * 31 + y * 17) % 360, height=ex.get("h", 1.0)):
        return
    K.sphere("roca", x, y, ex.get("h", 1.0) * 0.3, ex.get("h", 1.0) * 0.7, M["rock"], squash=0.6, seg=16)


def s_path(x0, y0, x1, y1, ex):
    """Stepping stones (laja) from (x0, y0) to (x1, y1)."""
    K.STAGE[0] = "path"
    a, b = Vector((x0, y0)), Vector((x1, y1))
    n = max(1, int((b - a).length / 0.62))
    d = (b - a).normalized()
    for k in range(n + 1):
        p = a.lerp(b, k / n)
        w_ = 0.55 + 0.1 * math.sin(k * 1.7)
        obox("laja", (p.x + 0.08 * math.sin(k * 2.3), p.y, ex.get("z", 0.0)), (w_, 0.45, 0.06), (0, 0, math.atan2(d.y, d.x) + math.radians(90 + 8 * math.sin(k * 3.1))), M["laja"], bevel=0.015, seg=2)
    HARD.append((min(x0, x1) - 0.5, min(y0, y1) - 0.5, max(x0, x1) + 0.5, max(y0, y1) + 0.5))


def s_gravel(x0, y0, x1, y1, ex):
    K.STAGE[0] = "path"
    for a0, b0, a1, b1 in rect_split(x0, y0, x1, y1, 2.0):
        box("grava", a0, a1, b0, b1, -0.04, 0.02, M["gravel"], bevel=0.0)
    HARD.append((x0, y0, x1, y1))


def s_barda(pts, ex):
    """A block boundary wall, stuccoed, block by block (its own stage)."""
    K.STAGE[0] = "barda"
    hz = ex.get("h", 2.2)
    for (a, b) in zip(pts, pts[1:]):
        A, B = Vector(a), Vector(b)
        d = (B - A)
        ln = d.length
        d.normalize()
        n = Vector((-d.y, d.x))
        nb = max(1, round(ln / 0.4))
        for c in range(round(hz / 0.2)):
            off = 0.2 if c % 2 else 0.0
            for k in range(nb):
                sa, sb = max(0.0, k * ln / nb - off), min(ln, (k + 1) * ln / nb - off) if k < nb - 1 else ln
                if sb - sa < 0.05:
                    continue
                p, q = A + d * (sa + 0.004), A + d * (sb - 0.004)
                pts4 = [p + n * 0.075, p - n * 0.075, q + n * 0.075, q - n * 0.075]
                box("block_lindero", min(v.x for v in pts4), max(v.x for v in pts4), min(v.y for v in pts4), max(v.y for v in pts4), c * 0.2 + 0.004, (c + 1) * 0.2 - 0.004, M["block"], bevel=0.006, seg=1)
        pts4 = [A + n * 0.095, A - n * 0.095, B + n * 0.095, B - n * 0.095]
        box("lindero_aplanado", min(v.x for v in pts4), max(v.x for v in pts4), min(v.y for v in pts4), max(v.y for v in pts4), 0.0, hz, M[ex.get("mat", "stucco")], bevel=0.006)
        box("lindero_remate", min(v.x for v in pts4) - 0.02, max(v.x for v in pts4) + 0.02, min(v.y for v in pts4) - 0.02, max(v.y for v in pts4) + 0.02, hz, hz + 0.06, M["concrete"], bevel=0.008)


def s_bike_rack(x, y, ex):
    K.STAGE[0] = "outdoor"
    for k in range(ex.get("n", 3)):
        xx = x + k * 0.8
        K.tube("rack_pata", (xx, y, 0.0), (xx, y, 0.75), 0.025, M["steel"])
        K.tube("rack_pata", (xx + 0.5, y, 0.0), (xx + 0.5, y, 0.75), 0.025, M["steel"])
        K.tube("rack_arco", (xx, y, 0.75), (xx + 0.5, y, 0.75), 0.025, M["steel"])


def s_terrain(ex):
    """The mountain: the lot flat, the ground falling away in front to a valley and rising to ridges all round, scanned
    pines on the slopes. One mesh (part of the ground: it appears with the wave)."""
    size, n = ex.get("size", 1400.0), ex.get("n", 260)
    cx, cy = (LOT[0] + LOT[2]) / 2, (LOT[1] + LOT[3]) / 2

    def hgt(x, y):
        dx, dy = x - cx, y - cy
        r_lot = max(abs(x - cx) - (LOT[2] - LOT[0]) / 2, abs(y - cy) - (LOT[3] - LOT[1]) / 2, 0.0)
        k = K.sstep(2.0, 30.0, r_lot)
        valley = -ex.get("valley", 55.0) * K.sstep(0, 1, (-(dy) - 20) / 260.0) if dy < 0 else 0.0
        ridges = ex.get("ridges", 140.0) * K.sstep(250, 650, math.hypot(dx * 1.0, dy * 0.8))
        side = ex.get("sides", 25.0) * K.sstep(30, 180, abs(dx)) * (1 if dy > -80 else 0.6)
        back = ex.get("back", 30.0) * K.sstep(20, 200, dy)
        bumps = K.fbm(x, y, 0.006, 5, 3.0) * 55.0 + K.fbm(x, y, 0.03, 3, 7.0) * 6.0
        return (valley + ridges + side + back + bumps * K.sstep(40, 300, math.hypot(dx, dy))) * k - 0.02

    bm = bmesh.new()
    vs = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            u, v = i / n - 0.5, j / n - 0.5
            # finer near the lot: a power curve on the grid coordinates
            x = cx + math.copysign(abs(u * 2) ** 1.7, u) * size / 2
            y = cy + math.copysign(abs(v * 2) ** 1.7, v) * size / 2
            row.append(bm.verts.new((x, y, hgt(x, y))))
        vs.append(row)
    for j in range(n):
        for i in range(n):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    me = bpy.data.meshes.new("terreno")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(M["terrain"])
    ob = bpy.data.objects.new("terreno", me)
    scene.collection.objects.link(ob)
    LAWN.append(ob)
    rng = random.Random(7)
    trees = ex.get("trees", ("pine_tree_01", "fir_tree_01"))
    for i in range(int(OPTS.get("far_trees", ex.get("far_trees", 260)))):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(26, 420) ** 1.0
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        if -60 < y - cy < 0 and abs(x - cx) < 40:  # keep the view to the valley open
            continue
        K.STAGE[0] = "context"
        place(trees[i % len(trees)], x, y, z=hgt(x, y) - 0.3, yaw=rng.uniform(0, 360), height=rng.uniform(9, 18))
    return hgt


SITE_FN = {"street": lambda e: s_street(*e[1:5], e[5] if len(e) > 5 else {}), "sidewalk": lambda e: s_sidewalk(*e[1:5], e[5] if len(e) > 5 else {}),
           "pavers": lambda e: s_pavers(*e[1:5], e[5] if len(e) > 5 else {}), "deck": lambda e: s_deck(*e[1:5], e[5] if len(e) > 5 else {}),
           "planter": lambda e: s_planter(*e[1:5], e[5] if len(e) > 5 else {}), "tree": lambda e: s_tree(e[1], e[2], e[3] if len(e) > 3 else {}),
           "pole": lambda e: s_pole(e[1], e[2], e[3] if len(e) > 3 else {}), "sign": lambda e: s_sign(e[1], e[2], e[3], e[4], e[5] if len(e) > 5 else {}),
           "cross": lambda e: s_cross(e[1], e[2], e[3], e[4] if len(e) > 4 else {}), "awning": lambda e: s_awning(e[1], e[2], e[3], e[4], e[5] if len(e) > 5 else {}),
           "umbrella": lambda e: s_umbrella(e[1], e[2], e[3] if len(e) > 3 else {}), "string_lights": lambda e: s_string_lights(e[1], e[2] if len(e) > 2 else {}),
           "lamp": lambda e: s_lamp(e[1], e[2], e[3] if len(e) > 3 else {}), "neighbor": lambda e: s_neighbor(*e[1:5], e[5] if len(e) > 5 else {}),
           "portal": lambda e: s_portal(*e[1:5], e[5] if len(e) > 5 else {}), "parking": lambda e: s_parking(*e[1:5], e[5] if len(e) > 5 else {}),
           "firepit": lambda e: s_firepit(e[1], e[2], e[3] if len(e) > 3 else {}), "rock": lambda e: s_rock(e[1], e[2], e[3] if len(e) > 3 else {}),
           "path": lambda e: s_path(*e[1:5], e[5] if len(e) > 5 else {}), "gravel": lambda e: s_gravel(*e[1:5], e[5] if len(e) > 5 else {}),
           "barda": lambda e: s_barda(e[1], e[2] if len(e) > 2 else {}), "bike_rack": lambda e: s_bike_rack(e[1], e[2], e[3] if len(e) > 3 else {}),
           "ctx": lambda e: (K.STAGE.__setitem__(0, "context"), box("calle_ctx" if "asphalt" in e[7] else "campo_ctx", e[1], e[3], e[2], e[4], e[5], e[6], M[e[7]], bevel=0.0)),
           "furn": lambda e: (K.STAGE.__setitem__(0, e[4].get("stage", "outdoor")), BUILD[e[1]](Fr(e[2], e[3], e[4].get("zf", 0.0)), e[4]))}
def s_ground(x0, y0, x1, y1, ex):
    """A patch of ground at its own level (a raised lawn by the sidewalk): it appears with the wave, like the ground."""
    m = M[ex.get("mat", "lawn")].copy()
    m.name = "ground_" + ex.get("mat", "lawn")
    LAWN.append(box("lawn", x0, x1, y0, y1, -2.0, ex.get("z", 0.0), m, bevel=0.0))
    K.PARTS.pop()


SITE_FN["ground"] = lambda e: s_ground(*e[1:5], e[5] if len(e) > 5 else {})
TERRAIN = None
for e in SITE:
    if e[0] == "terrain":
        TERRAIN = s_terrain(e[1] if len(e) > 1 else {})
    else:
        SITE_FN[e[0]](e)


# ---------------------------------------------------------------- grass: scanned clumps scattered by geometry nodes over the open ground
def hard(x, y):
    m_ = 0.3
    return any(a0 - m_ <= x <= a1 + m_ and b0 - m_ <= y <= b1 + m_ for (a0, b0, a1, b1) in HARD)


def grass_field(density, area=None):
    vs = K.model_variants("grass_medium_01")
    hs = [mx.z - mn.z for _, mn, mx in vs]
    base = float(OPTS.get("grass_h", 0.14)) / (sum(hs) / len(hs))
    gset = bpy.data.collections.new("grass_set")
    for coll, mn, mx in vs:
        coll.instance_offset = ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)
        gset.children.link(coll)
    bm = bmesh.new()
    cell = 0.5
    ax0, ay0, ax1, ay1 = area or LOT
    nx, ny = int((ax1 - ax0) / cell), int((ay1 - ay0) / cell)
    for i in range(nx):
        for j in range(ny):
            x0_, y0_ = ax0 + i * cell, ay0 + j * cell
            if hard(x0_ + cell / 2, y0_ + cell / 2):
                continue
            z_ = TERRAIN(x0_ + cell / 2, y0_ + cell / 2) + 0.02 if TERRAIN and not (LOT[0] <= x0_ <= LOT[2] and LOT[1] <= y0_ <= LOT[3]) else 0.0
            v = [bm.verts.new((x0_ + a_, y0_ + b_, z_)) for a_, b_ in ((0, 0), (cell, 0), (cell, cell), (0, cell))]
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
    L_.new(ri.outputs["Value"], iop.inputs["Instance Index"])
    rr = N_.new("FunctionNodeRandomValue")
    rr.data_type = "FLOAT_VECTOR"
    rr.inputs["Min"].default_value = (0, 0, 0)
    rr.inputs["Max"].default_value = (0.12, 0.12, 6.283)
    L_.new(rr.outputs["Value"], iop.inputs["Rotation"])
    rs = N_.new("FunctionNodeRandomValue")
    rs.data_type = "FLOAT"
    rs.inputs["Min"].default_value = base * 0.6
    rs.inputs["Max"].default_value = base * 1.4
    L_.new(rs.outputs["Value"], iop.inputs["Scale"])
    L_.new(iop.outputs["Instances"], go.inputs[0])
    mod = ob.modifiers.new("grass", "NODES")
    mod.node_group = ng
    return ob, len(me.polygons) * cell * cell * density


GRASS = None
n_grass = 0
if P.get("GRASS", GROUND.get("lot", "lawn") == "lawn") and "grass_medium_01" in K.ASSETS:
    GRASS, n_grass = grass_field(float(OPTS.get("grass", P.get("GRASS_DENSITY", 90))), P.get("GRASS_AREA"))
print(f"grass clumps: about {int(n_grass)}")
context_parts = [o for o, st in K.PARTS if st == "context"]

# ---------------------------------------------------------------- light: the sky and the sun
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
    WL.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = float(OPTS.get("sky", 0.25))
SUN_AZ, SUN_EL = math.radians(float(OPTS.get("sun_az", P.get("SUN_AZ", 225)))), math.radians(float(OPTS.get("sun_el", 38)))
sun_d = bpy.data.lights.new("sun", "SUN")
sun_d.energy = float(OPTS.get("sun", 4.2))
sun_d.angle = math.radians(1.2)
sun_d.color = (1.0, 0.92, 0.8)
SUN = bpy.data.objects.new("sun", sun_d)
scene.collection.objects.link(SUN)
to_sun = Vector((math.cos(SUN_EL) * math.cos(SUN_AZ), math.cos(SUN_EL) * math.sin(SUN_AZ), math.sin(SUN_EL)))
SUN.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()

ROOF_STAGES = {"roof", "parapet", "roof_items", "ceiling_skin", "rafters", "roof_deck", "gable", "portal_roof"}
ROOF_PARTS = [o for o, st in K.PARTS if st in ROOF_STAGES]


def show_roof(on):
    for o in ROOF_PARTS:
        o.hide_render = not on


# the stills: a high hero view, the dollhouse, and the design's own shots (plan.py SHOTS)
_cx, _cy = SX / 2, SY / 2
_span = max(LOT[2] - LOT[0], LOT[3] - LOT[1])
SHOT = {
    "hero": dict(loc=tuple(P.get("HERO", {}).get("loc", (_cx - _span * 0.6, LOT[1] - _span * 0.55, _span * 0.5))),
                 target=tuple(P.get("HERO", {}).get("target", (_cx, _cy, 1.0))), lens=P.get("HERO", {}).get("lens", 30), roof=True, lights=False, ev=0.0),
    "dollhouse": dict(loc=(_cx - _span * 0.35, _cy - _span * 0.6, _span * 0.75), target=(_cx, _cy, 0.6), lens=30, roof=False, lights=False, ev=0.0),
}
for k_, v_ in P.get("SHOTS", {}).items():
    SHOT[k_] = dict(dict(lens=18, roof=True, lights=True, ev=0.6), **v_)
print(f"built in {time.time() - t0:.1f} s, {len(K.PARTS)} parts")


def finish():
    """Stills (when it is not the film): each SHOT named on the command line."""
    if OPTS.get("blend"):
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{NAME}.blend"))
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
