"""BARBERÍA: a 6.5 x 11 m shop between two buildings, on a street. The numbers build.py (kit/arqui.py) turns into the
scene, plan_labels.py into the sketch's lettering and film.py into the walk. Metres; x along the street front (0 -> 6.5),
y from the front wall (0) to the back wall (11), z up from the sidewalk. Pure data, no Blender.

The shop: a glass front with a black awning, the name in lit letters on the parapet, a barber pole. Inside, a black and
white checker floor, an exposed brick wall on the left with the waiting bench, a low product shelf with a TV over it and
the shampoo station; a deep green wall on the right with three stations (wood-framed mirrors, brass sconces, a barber
chair facing each one) and a pendant over every chair; the reception by the door. Behind a partition: the bathroom, a
store room and a laundry with the back door to a small service patio.
"""
NAME = "barberia"
TITLE = "BARBERÍA"
SUBTITLE = "Local de 6.5 x 11 m, 3 sillas"
SX, SY = 6.5, 11.0
Z0 = 0.15  # one step up from the sidewalk
H = 3.0  # a shop's ceiling


def box_walls(sx, sy):
    return [((0, 0), (sx, 0), 0.15, -0.075, -0.075, True), ((sx, 0), (sx, sy), 0.15, 0.075, 0.075, True),
            ((sx, sy), (0, sy), 0.15, -0.075, -0.075, True), ((0, sy), (0, 0), 0.15, 0.075, 0.075, True)]


# walls: (a, b, thickness, trim at a, trim at b, exterior); exterior walls run counter-clockwise (outside on the right)
WALLS = box_walls(SX, SY) + [
    ((0, 8.2), (SX, 8.2), 0.12, 0.075, 0.075, False),  # 4: the partition behind the shop
    ((2.2, 8.2), (2.2, SY), 0.12, 0.06, 0.075, False),  # 5: bathroom | store room
    ((4.3, 8.2), (4.3, SY), 0.12, 0.06, 0.075, False),  # 6: store room | laundry
]
# openings: (wall, distance from a, width, sill, height, kind, extra)
OPENINGS = [
    (0, 0.3, 3.85, 0.35, 2.45, "store", {"module": 1.3, "transom": 2.4}),
    (0, 4.35, 1.2, 0.0, 2.3, "glassdoor", {"swing": 1, "hinge": "b", "transom_to": 2.8, "open": 80}),
    (2, 0.15, 0.9, 0.0, 2.2, "door", {"swing": 1, "hinge": "b", "mat": "walnut"}),  # back door, laundry -> patio
    (2, 5.0, 0.6, 1.7, 0.5, "window", {}),  # bathroom
    (4, 0.7, 0.8, 0.0, 2.2, "door", {"swing": 1, "mat": "walnut"}),
    (4, 2.9, 0.9, 0.0, 2.2, "door", {"swing": 1, "mat": "walnut"}),
    (4, 4.95, 0.9, 0.0, 2.2, "door", {"swing": 1, "mat": "walnut"}),
]
ROOMS = {"barbería": (0, 0, SX, 8.2, "checker"), "baño": (0, 8.2, 2.2, SY, "small"), "bodega": (2.2, 8.2, 4.3, SY, "polished"),
         "lavado": (4.3, 8.2, SX, SY, "small")}
ROOM_NAMES = {"barbería": ("BARBERÍA", (-0.3, -0.6)), "baño": ("BAÑO", (0, -0.3)), "bodega": ("BODEGA", (0, -0.3)), "lavado": ("LAVADO", (0, 0.2))}
FINISH = {
    "ext": "stucco", "int": "paint", "plinth": "concrete", "front": "charcoal",
    "walls": {0: {"out": "charcoal"}},
    # the brick wall (left, waiting side) and the deep green wall (right, the stations), only in the shop
    "accents": [(3, 1, 2.8, 11.0, "brick"), (1, 1, 0.0, 8.2, "accent2")],
    "colors": {"stucco": (0.8, 0.76, 0.68), "paint": (0.88, 0.86, 0.82), "accent2": (0.07, 0.15, 0.12), "ceiling": (0.86, 0.85, 0.82),
               "charcoal": (0.075, 0.075, 0.08), "canvas": (0.045, 0.045, 0.05), "sign": (1.0, 0.84, 0.58)},
    "ctx_colors": {"terracota": (0.6, 0.32, 0.22), "arena": (0.78, 0.7, 0.56), "azul": (0.36, 0.45, 0.56), "crema": (0.86, 0.8, 0.66)},
}
ROOF = {"kind": "flat", "parapet": 0.35, "front_up": 0.85, "drip": 0.1,
        "items": [("tank", 1.4, 9.6), ("ac", 3.4, 9.9), ("ac", 5.2, 4.5), ("vent", 1.1, 7.5)]}

FURN = [
    # waiting: a bench against the brick, a coat stand, plants by the glass
    ("bench", (0.33, 1.65), 90, {"w": 2.0, "back": True}), ("plant", (0.42, 0.4), 0, {"h": 1.2}), ("coat", (0.42, 3.35), 0, {}),
    # a low shelf of products with the TV over it, the shampoo station, a plant
    ("shelf", (0.26, 4.6), 90, {"w": 2.0, "d": 0.35, "h": 1.35, "levels": 3, "items": "products"}),
    ("tv", (0.13, 4.6), 90, {}),
    ("washbasin", (0.51, 6.95), 90, {}), ("plant", (0.42, 7.9), 0, {"h": 1.0}),
    # the reception by the door
    ("reception", (5.6, 2.15), -90, {"w": 1.3, "top": "black"}),
    # three stations on the green wall, a chair facing each mirror, a pendant over each chair
    ("station", (5.955, 3.8), -90, {}), ("barber_chair", (5.2, 3.8), 90, {}), ("pendant", (5.2, 3.8), 0, {"z": 2.15, "style": "cage", "energy": 30}),
    ("station", (5.955, 5.4), -90, {}), ("barber_chair", (5.2, 5.4), 90, {}), ("pendant", (5.2, 5.4), 0, {"z": 2.15, "style": "cage", "energy": 30}),
    ("station", (5.955, 7.0), -90, {}), ("barber_chair", (5.2, 7.0), 90, {}), ("pendant", (5.2, 7.0), 0, {"z": 2.15, "style": "cage", "energy": 30}),
    ("side_table", (0.42, 2.95), 0, {"r": 0.2}),
    ("art", (0.09, 1.1), 90, {"w": 0.5, "h": 0.7, "z": 1.75, "print": "p0"}), ("art", (0.09, 1.75), 90, {"w": 0.5, "h": 0.7, "z": 1.75, "print": "p7"}),
    ("art", (0.09, 2.4), 90, {"w": 0.5, "h": 0.7, "z": 1.75, "print": "p1"}),
    ("neon", (2.2, 0.22), 0, {"text": "ABIERTO", "h": 0.17, "z": 2.05}),
    ("clock", (2.2, 8.08), 0, {"z": 2.45, "r": 0.22}),
    # behind the partition
    ("toilet", (0.5, 10.55), 0, {}), ("sink", (1.89, 9.5), -90, {}),
    ("rack", (3.25, 10.66), 0, {"w": 1.8}), ("rack", (2.53, 9.3), -90, {"w": 1.4, "items": "towels"}),
    ("washer", (6.11, 9.25), -90, {}), ("counter", (4.9, 10.62), 0, {"w": 1.0, "sink": 0.5, "upper": False, "mat": "white"}),
]
DOWNLIGHTS = {"barbería": 1.9, "baño": 1.6, "bodega": 2.2, "lavado": 2.2}
STEPS = [(4.25, -0.42, 5.65, -0.09, 0.075)]  # a half step at the door

# ---------------------------------------------------------------- the site: the sidewalk and the street, the neighbours, the service patio
LOT = (-3.0, -7.0, 9.5, 14.6)
GROUND = {"lot": "soil", "far": "ctx_concrete", "z": -0.16}  # the ground under the street level: the street and the sidewalk sit on it
GRASS = False
FACADE = -0.09
SITE = [
    ("street", -3.0, -7.0, 9.5, -3.0, {"axis": "x"}),
    ("sidewalk", -3.0, -3.0, 9.5, -0.0, {"curb": "y0"}),
    ("awning", 0.2, 4.25, 3.1, 1.0, {"drop": 0.45}),
    ("sign", 0.55, 5.95, 3.55, "BARBERÍA", {"y": -0.21, "h": 0.42}),
    ("pole", 6.03, -0.24, {}),
    ("planter", 0.15, -1.0, 1.75, -0.4, {"h": 0.45, "ph": 0.55}),
    ("lamp", 8.5, -2.65, {"yaw": -90, "h": 6.0}),
    ("tree", -1.7, -1.9, {"model": "tree_small_02", "h": 4.2, "pit": True}),
    ("tree", 7.2, -1.9, {"model": "tree_small_02", "h": 3.8, "pit": True}),
    ("bike_rack", 1.9, -2.3, {"n": 2}),
    # the service patio behind
    ("pavers", 0.0, 11.08, 6.5, 14.42, {"tile": 0.4, "holes": [(4.0, 12.6, 6.5, 14.42)]}),
    ("planter", 4.05, 12.6, 6.45, 14.38, {"h": 0.5, "plant": "shrub_04", "ph": 0.8}),
    ("tree", 5.25, 13.5, {"model": "tree_small_02", "h": 4.5, "z": 0.45}),
    ("planter", 0.1, 13.75, 3.8, 14.38, {"h": 0.5, "ph": 0.6}),
    ("barda", [(-0.06, 14.5), (6.56, 14.5)], {"h": 2.4}),
    # neighbours (context: they appear with the wave): both sides, and across the street
    ("neighbor", -3.0, 0.0, -0.06, 14.5, {"floors": 2, "color": "terracota"}),
    ("neighbor", 6.56, 0.0, 9.5, 14.5, {"floors": 2, "color": "arena"}),
    ("neighbor", -12.0, 0.0, -3.0, 14.0, {"floors": 3, "color": "crema"}),
    ("neighbor", 9.5, 0.0, 17.0, 14.0, {"floors": 2, "color": "azul"}),
    ("ctx", -40.0, -7.0, 40.0, -3.0, -0.35, -0.15, "ctx_asphalt"),
    ("ctx", -40.0, -9.6, 40.0, -7.0, -0.15, 0.0, "ctx_concrete"),
    ("ctx", -40.0, -3.0, -3.0, 0.0, -0.15, 0.0, "ctx_concrete"),
    ("ctx", 9.5, -3.0, 40.0, 0.0, -0.15, 0.0, "ctx_concrete"),
]
LABELS = [(3.25, -1.75, "BANQUETA", None), (3.25, -5.0, "CALLE", None), (2.0, 12.4, "PATIO DE SERVICIO", None)]
HATCH = [(-3.0, 0.0, -0.06, 14.5, "COLINDANTE"), (6.56, 0.0, 9.5, 14.5, "COLINDANTE")]

# ---------------------------------------------------------------- stills and film
HERO = {"loc": (-8.5, -19.5, 10.0), "target": (3.25, 3.5, 1.6), "lens": 28}
SHOTS = {"inside": {"loc": (1.3, 0.9, Z0 + 1.5), "target": (5.6, 6.2, Z0 + 1.15)},
         "street": {"loc": (1.0, -6.2, 1.6), "target": (3.6, 0.5, 2.0), "lens": 22, "lights": True, "ev": 0.3}}
STILLS = ("hero", "dollhouse", "inside", "street")
SUN_AZ = 225
FILM = {
    "paper_z": -0.16,  # the street sits 15 cm below the sidewalk: the sheet lies under it
    "route": [(0.5, -12.5, 5.6), (3.2, -7.6, 2.6), (4.9, -4.4), (4.95, -1.7), (4.95, -0.2), (4.85, 1.0), (4.0, 2.2),
              (3.5, 3.6), (3.45, 5.0), (3.6, 6.3), (3.75, 7.0)],
    "door": (4.95, 0.0), "door_look": (4.6, 2.4, Z0 + 1.45),
    "end_look": (5.85, 5.2, Z0 + 1.35), "turn": 2.8, "lens_in": 19.0,
    "sun_az": 205, "sun_el": 15,  # low in the south-west: warm light across the facade
}
MODELS = ["BarberShopChair_01"]
TEXTURES = ["red_brick_03", "asphalt_02"]
