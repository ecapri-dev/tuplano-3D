"""CASA EN LA MONTAÑA: a 12 x 8 m cabin on a mountain lot, its glass front to a valley. Metres; x along the front
(0 -> 12), y from the front wall (0, the valley side) to the back wall (8), z up from the ground. Pure data, no Blender.

The cabin: a gable roof of standing-seam steel on exposed rafters, a stone base and dark timber cladding, a stone
chimney through the roof. The living room is open to the roof (pine boards between the rafters): a fireplace with a
raised hearth and an oak mantel, a sofa facing it, a dining table under two pendants, the kitchen along the back wall
and a 2.9 m opening in the glass to the deck. A hall leads to the main bedroom (its bed faces the view), a second
bedroom and the bathroom. Outside: a deck with a cable railing and loungers, steps down to a fire pit with log benches,
pines and boulders, gravel at the back door, and the land falling away to the valley.
"""
NAME = "montana"
TITLE = "CASA EN LA MONTAÑA"
SUBTITLE = "Cabaña de 12 x 8 m, 2 recámaras"
SX, SY = 12.0, 8.0
Z0 = 0.45  # on a stone base, 45 cm over the ground
H = 2.7  # to the wall plate; the living room is open to the roof


def box_walls(sx, sy):
    return [((0, 0), (sx, 0), 0.15, -0.075, -0.075, True), ((sx, 0), (sx, sy), 0.15, 0.075, 0.075, True),
            ((sx, sy), (0, sy), 0.15, -0.075, -0.075, True), ((0, sy), (0, 0), 0.15, 0.075, 0.075, True)]


WALLS = box_walls(SX, SY) + [
    ((7, 0), (7, SY), 0.12, 0.075, 0.075, False),  # 4: living room | bedroom wing
    ((7, 3.9), (SX, 3.9), 0.12, 0.06, 0.075, False),  # 5: main bedroom | hall
    ((7, 5.0), (SX, 5.0), 0.12, 0.06, 0.075, False),  # 6: hall | bedroom 2 and bathroom
    ((10, 5.0), (10, SY), 0.12, 0.06, 0.075, False),  # 7: bedroom 2 | bathroom
]
OPENINGS = [
    (0, 0.6, 5.8, 0.0, 2.4, "slide", {"leaves": 2, "park": "a"}),  # the glass to the deck: both leaves parked left, 2.9 m open
    (0, 8.0, 3.0, 0.55, 1.75, "window", {}),  # the main bedroom's view
    (1, 0.9, 1.6, 0.95, 1.3, "window", {}), (1, 6.1, 0.7, 1.6, 0.6, "window", {}),
    (2, 2.6, 1.6, 1.0, 1.3, "window", {}),  # bedroom 2
    (2, 5.8, 1.0, 0.0, 2.2, "door", {"main": True, "swing": 1, "hinge": "b", "mat": "walnut"}),  # the front door, from the gravel
    (2, 8.6, 1.6, 1.2, 0.9, "window", {}),  # over the kitchen sink
    (3, 1.8, 1.2, 0.9, 1.4, "window", {}), (3, 6.3, 1.0, 0.9, 1.4, "window", {}),  # either side of the chimney
    (4, 3.95, 1.0, 0.0, 2.2, "gap", {}),
    (5, 2.0, 0.9, 0.0, 2.2, "door", {"swing": -1, "mat": "walnut"}),
    (6, 0.6, 0.9, 0.0, 2.2, "door", {"swing": 1, "mat": "walnut"}),
    (6, 3.4, 0.8, 0.0, 2.2, "door", {"swing": 1, "mat": "walnut"}),
]
ROOMS = {"estancia": (0, 0, 7, SY, "wood"), "recámara 1": (7, 0, SX, 3.9, "wood"), "pasillo": (7, 3.9, SX, 5.0, "wood"),
         "recámara 2": (7, 5.0, 10, SY, "wood"), "baño": (10, 5.0, SX, SY, "small")}
ROOM_NAMES = {"estancia": ("ESTANCIA", (0.9, -1.3)), "recámara 1": ("RECÁMARA PRINCIPAL", (0, -0.9)), "pasillo": (None, (0, 0)),
              "recámara 2": ("RECÁMARA 2", (-0.2, -0.3)), "baño": ("BAÑO", (0, -0.6))}
FINISH = {
    "ext": "stucco", "int": "paint", "plinth": "slate",
    "veneer": ("slate", 1.2),  # stone up to 1.2 m over the ground
    "cladding": ("cladding", 1.2, 0.145),  # dark vertical boards above it, up to the roof
    "colors": {"stucco": (0.3, 0.28, 0.26), "paint": (0.9, 0.88, 0.84), "ceiling": (0.9, 0.89, 0.86), "roof": (0.07, 0.075, 0.08),
               "cabinet": (0.2, 0.22, 0.2), "rug": (0.66, 0.6, 0.5)},
}
ROOF = {"kind": "gable", "ridge_y": 4.0, "rise": 2.0, "over": 0.9, "over_x": 0.7, "vault": (0.0, 7.0), "gables": [1, 3, 4]}

FURN = [
    # the fire: chimney against the west wall, the sofa facing it, armchairs, a floor lamp
    ("fireplace", (0.625, 3.0), 90, {"w": 1.5, "energy": 140}),
    ("rug", (2.55, 3.0), 90, {"size": (2.8, 2.2)}), ("sofa", (3.8, 3.0), -90, {"w": 2.4, "mat": "linen_greige"}),
    ("coffee", (2.55, 3.0), 0, {}), ("armchair", (1.75, 1.35), 150, {}), ("armchair", (1.75, 4.65), 30, {}),
    ("floor_lamp", (0.5, 4.55), 0, {}), ("plant", (0.42, 0.42), 0, {"h": 1.3}), ("plant", (6.6, 0.45), 0, {"h": 1.2}),
    ("shelf", (6.77, 1.8), -90, {"w": 2.0, "d": 0.32, "h": 2.1, "items": "books", "mat": "walnut", "board": "walnut"}),
    # dining and kitchen
    ("dining", (3.6, 6.15), 0, {"w": 1.9, "mat": "walnut"}),
    ("chair", (3.0, 6.8), 0, {}), ("chair", (3.6, 6.8), 0, {}), ("chair", (4.2, 6.8), 0, {}),
    ("chair", (3.0, 5.5), 180, {}), ("chair", (3.6, 5.5), 180, {}), ("chair", (4.2, 5.5), 180, {}),
    ("pendant", (3.2, 6.15), 0, {"z": 1.95, "style": "dome", "energy": 40}), ("pendant", (4.0, 6.15), 0, {"z": 1.95, "style": "dome", "energy": 40}),
    ("counter", (1.9, 7.62), 0, {"w": 3.2, "sink": 1.95, "stove": 0.7, "upper": False, "splash": 0.25, "mat": "sage", "top": "marble"}),
    ("fridge", (4.0, 7.55), 0, {}),
    ("console", (6.75, 6.4), -90, {}), ("coat", (6.6, 7.55), 0, {}),
    # the main bedroom: the bed faces the view
    ("bedQ", (9.5, 2.85), 0, {}), ("night", (8.45, 3.55), 0, {}), ("night", (10.55, 3.55), 0, {}),
    ("wardrobe", (7.37, 1.9), 90, {"w": 1.8}), ("armchair", (11.3, 0.75), 210, {}),
    # bedroom 2, the bathroom
    ("bed", (8.9, 6.5), -90, {"throw": "olive"}), ("night", (9.62, 7.6), -90, {}),
    ("desk", (8.15, 7.62), 0, {}), ("chair", (8.15, 7.05), 180, {}),
    ("shower", (10.53, 7.47), 0, {}), ("toilet", (11.55, 7.55), 0, {}), ("sink", (11.69, 6.1), -90, {}),
]
DOWNLIGHTS = {"recámara 1": 2.0, "pasillo": 2.0, "recámara 2": 2.0, "baño": 1.6, "estancia": 0}

# ---------------------------------------------------------------- the site
LOT = (-6.0, -12.0, 18.0, 14.0)
GROUND = {"lot": "lawn", "far": "terrain"}
DZ = Z0 - 0.05
SITE = [
    ("terrain", {"valley": 60.0, "ridges": 150.0, "sides": 22.0, "back": 35.0, "trees": ("pine_tree_01", "fir_tree_01"), "far_trees": 320}),
    ("deck", -0.5, -3.6, 12.5, -0.09, {"z": DZ, "steps": [(5.0, 7.0, "y0", 2)],
                                       "rail": [((-0.45, -3.55), (4.95, -3.55)), ((7.05, -3.55), (12.45, -3.55)), ((-0.45, -3.55), (-0.45, -0.15)),
                                                ((12.45, -3.55), (12.45, -0.15))]}),
    ("furn", "lounger", (9.2, -1.9), 180, {"zf": DZ, "stage": "outdoor"}), ("furn", "lounger", (10.3, -1.9), 180, {"zf": DZ, "stage": "outdoor"}),
    ("furn", "outdoor_set", (2.4, -1.9), 0, {"zf": DZ, "stage": "outdoor"}),
    ("furn", "plant", (11.9, -0.6), 0, {"zf": DZ, "stage": "outdoor", "h": 1.0}),
    ("furn", "wall_lamp", (6.55, -0.09), 0, {"zf": Z0, "z": 2.0, "stage": "lights_ext"}),
    ("furn", "wall_lamp", (4.85, 8.09), 180, {"zf": Z0, "z": 2.0, "stage": "lights_ext"}), ("furn", "wall_lamp", (6.55, 8.09), 180, {"zf": Z0, "z": 2.0, "stage": "lights_ext"}),
    ("path", 6.0, -4.5, 6.0, -6.4, {"z": 0.02}),
    ("firepit", 6.0, -8.0, {"r": 0.8, "energy": 240}),
    ("gravel", 1.2, 8.7, 6.6, 13.4),
    # pines and saplings round the clearing, boulders
    ("tree", -3.6, -1.5, {"model": "pine_tree_01", "h": 13.0}), ("tree", -4.4, 6.0, {"model": "fir_tree_01", "h": 11.0}),
    ("tree", 15.6, 0.5, {"model": "pine_tree_01", "h": 14.0}), ("tree", 16.2, 9.0, {"model": "fir_tree_01", "h": 12.0}),
    ("tree", 9.8, 12.4, {"model": "pine_tree_01", "h": 12.5}), ("tree", -2.8, 11.8, {"model": "fir_tree_01", "h": 10.0}),
    ("tree", -4.6, -9.6, {"model": "pine_tree_01", "h": 11.0}), ("tree", 15.8, -8.4, {"model": "fir_tree_01", "h": 10.5}),
    ("tree", 13.4, -2.6, {"model": "fir_sapling", "h": 2.4}), ("tree", -2.0, -5.0, {"model": "fir_sapling", "h": 2.0}),
    ("tree", 14.0, 4.5, {"model": "fir_sapling", "h": 2.8}), ("tree", 2.0, -10.6, {"model": "fir_sapling", "h": 2.2}),
    ("rock", -2.6, -9.0, {"model": "boulder_01", "h": 1.3}), ("rock", 14.6, -5.4, {"model": "boulder_01", "h": 0.9}),
    ("rock", 9.4, -10.4, {"model": "rock_moss_set_01", "set": True, "h": 0.7}), ("rock", 13.8, 7.0, {"model": "rock_moss_set_01", "set": True, "h": 0.9}),
    ("rock", -3.8, 3.0, {"model": "rock_moss_set_01", "set": True, "h": 0.6}), ("rock", 3.4, -7.2, {"model": "boulder_01", "h": 0.55}),
]
LABELS = [(6.0, -1.9, "DECK", f"{13.0:.1f} x {3.5:.1f} m"), (6.0, -9.6, "FOGATA", None), (3.8, 11.0, "ACCESO", None),
          (6.0, -11.2, "VISTA AL VALLE", None)]
HATCH = []

# ---------------------------------------------------------------- stills and film
HERO = {"loc": (-9.5, -21.0, 9.5), "target": (6.0, 2.0, 2.2), "lens": 28}
SHOTS = {"inside": {"loc": (6.3, 5.6, Z0 + 1.55), "target": (0.8, 2.0, Z0 + 1.3)},
         "deck": {"loc": (11.8, -3.2, DZ + 1.6), "target": (3.0, 0.5, DZ + 1.6), "lens": 20, "ev": 0.3}}
STILLS = ("hero", "dollhouse", "inside", "deck")
SUN_AZ = 200
FILM = {
    "route": [(2.5, -16.5, 6.2), (4.4, -11.2), (4.8, -9.6), (5.4, -6.4), (6.0, -4.7), (6.0, -3.0), (5.4, -1.4), (4.9, -0.2),
              (4.7, 1.2), (4.75, 2.6), (5.1, 4.1), (5.6, 5.1)],
    "door": (4.9, 0.0), "door_look": (2.2, 3.0, Z0 + 1.2),
    "end_look": (0.7, 2.3, Z0 + 1.25), "turn": 3.0, "lens_in": 18.0,
    "sun_az": 200, "sun_el": 13, "haze": 2.8,
}
MODELS = ["pine_tree_01", "fir_tree_01", "fir_sapling", "boulder_01", "rock_moss_set_01"]
TEXTURES = ["castle_wall_slates"]
