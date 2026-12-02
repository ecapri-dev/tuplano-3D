"""CAFETERÍA: a 10 x 12 m café with a timber terrace on the street and a garden on its side. Metres; x along the street
(0 -> 10), y from the front wall (0) to the back wall (12), z up from the sidewalk. Pure data, no Blender.

The café: a glass front with a double glass door, CAFÉ in lit letters on the parapet, a deck terrace with two umbrellas,
bistro tables, planters and festoon lights. Inside, oak floors and a sage wall: the bar with its fluted oak front and a
pastry case, the espresso machine and the grinder on the back counter under shelves of cups and coffee and a chalk
menu, a communal table, four two-tops, a counter with stools along the garden windows and a lounge corner with a sofa.
Behind: the kitchen (range, prep table, sink, fridge, a rack), the restroom and the store room, a service yard.
"""
NAME = "cafeteria"
TITLE = "CAFETERÍA"
SUBTITLE = "Local de 10 x 12 m con terraza"
SX, SY = 10.0, 12.0
Z0 = 0.15
H = 3.2


def box_walls(sx, sy):
    return [((0, 0), (sx, 0), 0.15, -0.075, -0.075, True), ((sx, 0), (sx, sy), 0.15, 0.075, 0.075, True),
            ((sx, sy), (0, sy), 0.15, -0.075, -0.075, True), ((0, sy), (0, 0), 0.15, 0.075, 0.075, True)]


WALLS = box_walls(SX, SY) + [
    ((0, 8), (SX, 8), 0.12, 0.075, 0.075, False),  # 4: salon | back of house
    ((4.5, 8), (4.5, SY), 0.12, 0.06, 0.075, False),  # 5: kitchen | restroom
    ((7, 8), (7, SY), 0.12, 0.06, 0.075, False),  # 6: restroom | store room
]
OPENINGS = [
    (0, 0.35, 3.3, 0.35, 2.55, "store", {"module": 1.1, "transom": 2.45}),
    (0, 4.0, 2.0, 0.0, 2.5, "glassdoor", {"double": True, "swing": 1, "transom_to": 2.9, "open": 75}),
    (0, 6.35, 3.3, 0.35, 2.55, "store", {"module": 1.1, "transom": 2.45}),
    (1, 0.9, 3.2, 0.95, 1.5, "window", {}), (1, 4.6, 2.6, 0.95, 1.5, "window", {}),  # to the garden
    (1, 9.0, 1.4, 1.3, 0.9, "window", {}),  # store room
    (2, 7.1, 0.9, 0.0, 2.2, "door", {"swing": 1, "mat": "walnut"}),  # kitchen back door
    (2, 5.6, 1.2, 1.2, 0.9, "window", {}),  # kitchen
    (4, 3.6, 0.8, 0.0, 2.2, "door", {"swing": 1, "mat": "walnut"}),  # kitchen
    (4, 5.2, 0.8, 0.0, 2.2, "door", {"swing": 1, "mat": "walnut"}),  # restroom
    (4, 8.0, 0.9, 0.0, 2.2, "door", {"swing": 1, "mat": "walnut"}),  # store room
]
ROOMS = {"salón": (0, 0, SX, 8, "wood"), "cocina": (0, 8, 4.5, SY, "tile"), "baño": (4.5, 8, 7, SY, "small"), "bodega": (7, 8, SX, SY, "polished")}
ROOM_NAMES = {"salón": ("SALÓN", (0.4, 0.2)), "cocina": ("COCINA", (0.3, 0.2)), "baño": ("BAÑO", (0, -0.4)), "bodega": ("BODEGA", (0, 0.4))}
FINISH = {
    "ext": "stucco", "int": "paint", "plinth": "concrete",
    "accents": [(3, 1, 4.0, 12.0, "accent")],  # the sage wall over the two-tops
    "colors": {"stucco": (0.9, 0.87, 0.8), "paint": (0.9, 0.88, 0.84), "accent": (0.5, 0.56, 0.47), "ceiling": (0.9, 0.89, 0.86),
               "umbrella": (0.9, 0.86, 0.76), "cabinet": (0.42, 0.47, 0.4), "sign": (1.0, 0.86, 0.62)},
    "ctx_colors": {"terracota": (0.6, 0.32, 0.22), "arena": (0.78, 0.7, 0.56), "azul": (0.36, 0.45, 0.56)},
}
ROOF = {"kind": "flat", "parapet": 0.35, "front_up": 0.75, "drip": 0.1,
        "items": [("tank", 8.6, 10.6), ("ac", 6.0, 10.4), ("ac", 2.6, 4.2), ("ac", 7.4, 4.2), ("vent", 1.0, 11.2)]}

FURN = [
    # the bar: the pastry case at its left end, the bar, pendants over it
    ("display", (0.9, 6.25), 0, {"w": 1.2}), ("bar", (2.9, 6.25), 0, {"w": 2.8}),
    ("pendant", (1.9, 6.25), 0, {"z": 2.3, "style": "dome", "energy": 35}), ("pendant", (2.9, 6.25), 0, {"z": 2.3, "style": "dome", "energy": 35}),
    ("pendant", (3.9, 6.25), 0, {"z": 2.3, "style": "dome", "energy": 35}),
    # the back counter: espresso machine and grinder, cups and coffee on the shelves, the chalk menu
    ("counter", (1.85, 7.63), 0, {"w": 3.1, "upper": False, "mat": "walnut", "top": "marble", "sink": 2.6}),
    ("espresso", (1.15, 7.64), 0, {"z": 0.9}),
    ("shelf", (1.85, 7.81), 0, {"w": 3.0, "d": 0.25, "h": 0.7, "levels": 2, "items": "cups", "zf": Z0 + 1.42, "posts": False}),
    ("menu", (1.85, 7.92), 0, {"w": 2.0, "h": 0.8, "z": 2.62, "title": "MENÚ"}),
    # four two-tops by the sage wall, a communal table in the middle
    ("cafe_table", (1.2, 1.55), 0, {"a0": 0}), ("cafe_table", (3.0, 1.55), 0, {"a0": 0}),
    ("cafe_table", (1.2, 3.75), 0, {"a0": 0}), ("cafe_table", (3.0, 3.75), 0, {"a0": 0}),
    ("dining", (6.6, 3.0), 90, {"w": 2.4, "mat": "oak"}),
    ("bistro", (6.0, 2.1), -90, {}), ("bistro", (6.0, 3.0), -90, {}), ("bistro", (6.0, 3.9), -90, {}),
    ("bistro", (7.2, 2.1), 90, {}), ("bistro", (7.2, 3.0), 90, {}), ("bistro", (7.2, 3.9), 90, {}),
    ("pendant", (6.6, 2.4), 0, {"z": 2.2, "style": "shade", "energy": 35}), ("pendant", (6.6, 3.6), 0, {"z": 2.2, "style": "shade", "energy": 35}),
    # a counter with stools along the garden windows, the lounge corner
    ("ledge", (9.72, 2.5), -90, {"w": 3.0, "stools": 3}),
    ("sofa", (9.45, 6.3), -90, {"w": 2.0}), ("coffee", (8.45, 6.3), 0, {}), ("armchair", (7.45, 5.65), 60, {}), ("armchair", (7.45, 6.95), 120, {}),
    ("rug", (8.4, 6.3), 90, {"size": (2.2, 1.8)}), ("floor_lamp", (9.55, 7.55), 0, {}),
    ("plant", (0.45, 0.45), 0, {"h": 1.3}), ("plant", (9.5, 0.5), 0, {"h": 1.3}), ("plant", (5.4, 7.55), 0, {"h": 1.1}),
    ("art", (6.6, 7.92), 0, {"w": 0.9, "h": 0.6, "z": 1.7, "print": "p5", "frame": "oak"}),
    # the kitchen, the restroom, the store room
    ("range", (1.1, 11.52), 0, {}), ("prep", (2.3, 9.9), 0, {"w": 1.6}), ("counter", (0.38, 9.7), 90, {"w": 2.2, "sink": 1.1, "mat": "white", "top": "steel"}),
    ("fridge", (3.9, 11.55), 0, {}), ("rack", (4.17, 9.5), -90, {"w": 1.2}),
    ("toilet", (5.2, 11.55), 0, {}), ("sink", (6.69, 9.4), -90, {}),
    ("rack", (8.5, 11.66), 0, {"w": 2.6}), ("rack", (9.66, 9.7), -90, {"w": 1.6, "items": "coffee"}),
]
DOWNLIGHTS = {"salón": 2.4, "cocina": 1.8, "baño": 1.6, "bodega": 2.2}
STEPS = []

# ---------------------------------------------------------------- the site
LOT = (-3.0, -9.6, 14.0, 14.5)
GROUND = {"lot": "soil", "far": "ctx_concrete", "z": -0.16}
GRASS_AREA = (10.1, -4.15, 14.0, 14.4)
DZ = Z0 - 0.05
SITE = [
    ("street", -3.0, -9.6, 14.0, -5.6, {"axis": "x"}),
    ("sidewalk", -3.0, -5.6, 14.0, -4.2, {"curb": "y0"}),
    ("deck", 0.0, -4.2, 10.0, -0.09, {"z": DZ, "steps": [(3.9, 6.1, "y0", 1)]}),
    ("planter", 0.05, -4.15, 3.7, -3.7, {"h": 0.5, "z": DZ, "ph": 0.55}), ("planter", 6.3, -4.15, 9.95, -3.7, {"h": 0.5, "z": DZ, "ph": 0.55}),
    ("umbrella", 1.75, -2.05, {"z": DZ, "r": 1.4}), ("umbrella", 8.25, -2.05, {"z": DZ, "r": 1.4}),
    ("furn", "cafe_table", (3.45, -1.0), 0, {"zf": DZ, "a0": 0, "stage": "outdoor"}),
    ("furn", "cafe_table", (6.55, -1.0), 0, {"zf": DZ, "a0": 0, "stage": "outdoor"}),
    ("string_lights", [(3.2, -0.2, 3.05), (0.15, -4.05, 2.85, DZ), (9.85, -4.05, 2.85, DZ), (6.8, -0.2, 3.05)], {"sag": 0.3, "energy": 20}),
    ("sign", 2.6, 7.4, 3.48, "CAFÉ", {"y": -0.21, "h": 0.5, "depth": 0.07}),
    ("lamp", -1.6, -5.0, {"yaw": -90, "h": 6.0}),
    ("bike_rack", 11.0, -5.1, {"n": 2}),
    # the side garden (a lawn at sidewalk level), a path of stepping stones to the yard behind, trees
    ("ground", 10.08, -4.2, 14.0, 14.42, {"mat": "lawn", "z": 0.0}),
    ("path", 11.6, -3.9, 11.6, 12.6, {"z": 0.02}),
    ("tree", 12.7, 1.5, {"model": "island_tree_02", "h": 6.5}), ("tree", 12.9, 8.6, {"model": "tree_small_02", "h": 4.6}),
    ("planter", 10.15, 1.0, 10.75, 7.4, {"h": 0.4, "ph": 0.5}),
    # the service yard behind, the boundary walls
    ("pavers", 0.0, 12.08, 10.05, 14.42, {"tile": 0.6}),
    ("barda", [(-0.06, 14.5), (14.0, 14.5), (14.0, -4.2)], {"h": 2.2}),
    # neighbours (context)
    ("neighbor", -3.0, 0.0, -0.06, 14.5, {"floors": 2, "color": "terracota"}),
    ("neighbor", -12.0, 0.0, -3.0, 14.0, {"floors": 2, "color": "azul"}),
    ("neighbor", 14.15, 0.0, 22.0, 14.0, {"floors": 2, "color": "arena"}),
    ("ctx", -3.0, -4.2, -0.06, 0.0, -0.16, 0.0, "ctx_concrete"),
    ("ctx", -40.0, -9.6, 40.0, -5.6, -0.35, -0.15, "ctx_asphalt"),
    ("ctx", -40.0, -12.0, 40.0, -9.6, -0.15, 0.0, "ctx_concrete"),
    ("ctx", -40.0, -5.6, -3.0, -4.2, -0.15, 0.0, "ctx_concrete"),
    ("ctx", 14.0, -5.6, 40.0, 0.0, -0.15, 0.0, "ctx_concrete"),
]
LABELS = [(5.0, -2.6, "TERRAZA", f"{10.0:.1f} x {4.1:.1f} m"), (5.0, -4.9, "BANQUETA", None), (5.0, -7.6, "CALLE", None),
          (12.4, 4.6, "JARDÍN", None), (5.0, 13.3, "PATIO DE SERVICIO", None)]
HATCH = [(-3.0, 0.0, -0.06, 14.5, "COLINDANTE")]

# ---------------------------------------------------------------- stills and film
HERO = {"loc": (-7.0, -21.0, 10.5), "target": (5.5, 2.5, 1.4), "lens": 28}
SHOTS = {"inside": {"loc": (8.6, 1.0, Z0 + 1.5), "target": (2.0, 6.4, Z0 + 1.1)},
         "terrace": {"loc": (9.6, -4.9, 1.7), "target": (3.0, -0.5, 1.4), "lens": 20, "ev": 0.3}}
STILLS = ("hero", "dollhouse", "inside", "terrace")
FILM = {
    "paper_z": -0.16,
    "route": [(4.8, -13.5, 4.6), (5.0, -8.4, 2.4), (5.0, -6.2), (5.0, -4.8), (5.0, -3.4), (5.0, -1.4), (5.0, -0.2), (4.85, 1.4),
              (4.65, 2.6), (4.45, 3.5)],
    "door": (5.0, 0.0), "door_look": (4.0, 4.6, Z0 + 1.4),
    "end_look": (1.4, 7.3, Z0 + 1.2), "turn": 2.8, "lens_in": 19.0,
    "sun_az": 205, "sun_el": 16,
}
MODELS = []
TEXTURES = ["asphalt_02"]
