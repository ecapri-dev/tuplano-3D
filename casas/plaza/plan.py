"""PLAZA CON LOCALES: five 6 x 10 m shops under one roof, a covered walk (portal) along their fronts, a sidewalk and an
11-stall parking lot to the street. Metres; x along the front (0 -> 30), y from the shop fronts (0) to the back wall (10),
z up from the sidewalk. Pure data, no Blender.

Each shop has a glass front, a glass door and its store room behind, and is fitted out for its trade: a café (bar with a
pastry case and an espresso machine, two-tops, a chalk menu), a pharmacy (white shelving of boxes, a glass counter, a
green cross over the door), a stationery shop (shelves and a double-sided gondola of notebooks, a copier), a flower
shop (tiers of buckets full of flowers, plants on shelves) and a corner store (grocery shelves, drinks coolers). Their
names in lit letters on the portal's fascia. In front: the sidewalk, the stalls with wheel stops (one accessible),
islands with trees, street lamps, the street. Behind: a service alley.
"""
NAME = "plaza"
TITLE = "PLAZA CON LOCALES"
SUBTITLE = "5 locales de 6 x 10 m, portal y estacionamiento"
SX, SY = 30.0, 10.0
Z0 = 0.15
H = 3.5
SHOPS = ["CAFÉ", "FARMACIA", "PAPELERÍA", "FLORERÍA", "TIENDA"]
FLOORS = ["wood", "tile", "polished", "tile", "polished"]

WALLS = [((0, 0), (SX, 0), 0.15, -0.075, -0.075, True), ((SX, 0), (SX, SY), 0.15, 0.075, 0.075, True),
         ((SX, SY), (0, SY), 0.15, -0.075, -0.075, True), ((0, SY), (0, 0), 0.15, 0.075, 0.075, True)]
for k in range(1, 5):  # 4..7: the walls between the shops
    WALLS.append(((6.0 * k, 0), (6.0 * k, SY), 0.15, 0.075, 0.075, False))
for k in range(5):  # 8..12: each shop's store room behind
    WALLS.append(((6.0 * k, 8.2), (6.0 * k + 6.0, 8.2), 0.12, 0.075, 0.075, False))
OPENINGS = []
for k in range(5):
    x0 = 6.0 * k
    OPENINGS += [
        (0, x0 + 0.45, 3.55, 0.35, 2.65, "store", {"module": 1.2, "transom": 2.55}),
        (0, x0 + 4.25, 1.3, 0.0, 2.55, "glassdoor", {"swing": 1, "hinge": "b", "transom_to": 3.0, "open": 78}),
        (8 + k, 3.9, 0.9, 0.0, 2.2, "door", {"swing": 1, "mat": "walnut"}),
        (2, SX - (x0 + 1.9), 0.9, 0.0, 2.2, "door", {"swing": 1, "mat": "frame"}),  # to the service alley
    ]
ROOMS = {}
for k in range(5):
    ROOMS[f"local {k + 1}"] = (6.0 * k, 0, 6.0 * k + 6.0, 8.2, FLOORS[k])
for k in range(5):
    ROOMS[f"bodega {k + 1}"] = (6.0 * k, 8.2, 6.0 * k + 6.0, SY, "polished")
ROOM_NAMES = {f"local {k + 1}": (SHOPS[k], (0, -0.9)) for k in range(5)}
ROOM_NAMES.update({f"bodega {k + 1}": ("BODEGA" if k == 0 else None, (0, 0)) for k in range(5)})
FINISH = {
    "ext": "stucco", "int": "paint", "plinth": "concrete",
    "colors": {"stucco": (0.88, 0.84, 0.76), "paint": (0.9, 0.89, 0.86), "ceiling": (0.9, 0.89, 0.87), "charcoal": (0.08, 0.08, 0.085),
               "sign": (1.0, 0.88, 0.66), "cabinet": (0.88, 0.88, 0.86)},
    "accents": [(4, 1, 0.0, 8.2, "accent")],  # the café's wall with the pharmacy in sage
    "ctx_colors": {"arena": (0.78, 0.7, 0.56), "azul": (0.36, 0.45, 0.56), "crema": (0.86, 0.8, 0.66)},
}
ROOF = {"kind": "flat", "parapet": 0.9, "drip": 0.1,
        "items": [("ac", 3.0, 6.5), ("ac", 9.0, 6.5), ("ac", 15.0, 6.5), ("ac", 21.0, 6.5), ("ac", 27.0, 6.5),
                  ("tank", 4.5, 9.0), ("tank", 16.5, 9.0), ("tank", 28.5, 9.0), ("skylight", 12.0, 4.0), ("skylight", 18.0, 4.0)]}

FURN = [
    # 1. CAFÉ: a bar with the espresso machine on it (its back to the room), the pastry case, two-tops, a menu
    ("display", (0.95, 6.75), 0, {"w": 1.1}), ("bar", (3.05, 6.75), 0, {"w": 3.0}),
    ("espresso", (2.45, 6.95), 180, {"z": 1.04}),
    ("shelf", (2.2, 8.06), 0, {"w": 2.8, "d": 0.24, "h": 0.7, "levels": 2, "items": "coffee", "zf": Z0 + 1.45, "posts": False}),
    ("menu", (2.2, 8.08), 0, {"w": 1.8, "h": 0.75, "z": 2.75, "title": "MENÚ"}),
    ("cafe_table", (1.15, 2.0), 0, {"a0": 0}), ("cafe_table", (1.15, 4.1), 0, {"a0": 0}), ("cafe_table", (3.3, 3.0), 0, {"a0": 0}),
    ("pendant", (2.3, 6.75), 0, {"z": 2.55, "style": "dome", "energy": 35}), ("pendant", (3.6, 6.75), 0, {"z": 2.55, "style": "dome", "energy": 35}),
    ("plant", (0.45, 0.5), 0, {"h": 1.3}), ("plant", (5.55, 5.8), 0, {"h": 1.2}),
    # 2. FARMACIA: white shelving of boxes on both walls and behind the counter
    ("shelf", (6.26, 3.4), 90, {"w": 4.6, "d": 0.36, "items": "boxes", "mat": "white", "board": "white"}),
    ("shelf", (11.74, 3.4), -90, {"w": 4.6, "d": 0.36, "items": "boxes", "mat": "white", "board": "white"}),
    ("shelf", (8.0, 7.95), 0, {"w": 3.4, "d": 0.36, "items": "boxes", "mat": "white", "board": "white"}),
    ("store_counter", (9.0, 6.55), 0, {"w": 3.0, "glass": True, "mat": "white", "top": "white"}),
    ("plant", (9.0, 0.5), 0, {"h": 1.0}),
    # 3. PAPELERÍA: shelves of notebooks, a double-sided gondola, the counter, a copier
    ("shelf", (12.27, 3.6), 90, {"w": 5.0, "d": 0.36, "items": "notebooks", "mat": "walnut", "board": "oak"}),
    ("shelf", (14.85, 3.4), -90, {"w": 3.2, "d": 0.32, "h": 1.5, "levels": 4, "items": "notebooks"}),
    ("shelf", (15.17, 3.4), 90, {"w": 3.2, "d": 0.32, "h": 1.5, "levels": 4, "items": "books"}),
    ("store_counter", (16.3, 6.55), 0, {"w": 2.4, "mat": "walnut", "bag": True}), ("printer", (13.2, 7.7), 0, {}),
    # 4. FLORERÍA: tiers of buckets, plants on the floor and on the shelf, the counter
    ("flower_stand", (18.9, 2.6), 90, {"w": 1.9}), ("flower_stand", (18.9, 5.2), 90, {"w": 1.9}),
    ("shelf", (23.74, 3.8), -90, {"w": 4.0, "d": 0.36, "items": "plants", "mat": "oak", "board": "oak", "levels": 4}),
    ("plant", (20.6, 1.0), 0, {"h": 1.4}), ("plant", (21.3, 1.4), 0, {"h": 0.9}), ("plant", (20.4, 2.2), 0, {"h": 1.1}),
    ("store_counter", (21.3, 6.6), 0, {"w": 2.2, "mat": "oak", "bag": True}),
    # 5. TIENDA: grocery shelves on the wall and a gondola, three drinks coolers, the counter
    ("shelf", (24.27, 3.6), 90, {"w": 5.0, "d": 0.4, "items": "groceries", "mat": "white", "board": "white"}),
    ("shelf", (26.45, 3.4), -90, {"w": 3.2, "d": 0.4, "h": 1.6, "levels": 4, "items": "groceries", "mat": "white", "board": "white"}),
    ("shelf", (26.85, 3.4), 90, {"w": 3.2, "d": 0.4, "h": 1.6, "levels": 4, "items": "groceries", "mat": "white", "board": "white"}),
    ("cooler", (29.55, 2.0), -90, {}), ("cooler", (29.55, 2.8), -90, {}), ("cooler", (29.55, 3.6), -90, {}),
    ("store_counter", (28.3, 6.6), 0, {"w": 2.2, "bag": True}),
    # the store rooms
    ("rack", (2.0, 9.65), 0, {"w": 2.6}), ("rack", (8.0, 9.65), 0, {"w": 2.6}), ("rack", (14.0, 9.65), 0, {"w": 2.6}),
    ("rack", (20.0, 9.65), 0, {"w": 2.6}), ("rack", (26.0, 9.65), 0, {"w": 2.6}),
]
DOWNLIGHT_STEP = 2.0
DOWNLIGHTS = {f"bodega {k + 1}": 2.5 for k in range(5)}

# ---------------------------------------------------------------- the site
LOT = (-3.0, -21.5, 33.0, 13.0)
GROUND = {"lot": "soil", "far": "ctx_concrete", "z": -0.16}
GRASS = False
SITE = [("portal", 0.0, -2.6, 30.0, -0.09, {"cols": [0.2 + k * (29.6 / 10) for k in range(11)], "fascia": 0.9, "fascia_mat": "charcoal"})]
for k, nm in enumerate(SHOPS):
    SITE.append(("sign", 6.0 * k + 0.7, 6.0 * k + 5.3, Z0 + H + 0.05, nm, {"y": -2.755, "h": 0.42}))
SITE += [
    ("cross", 11.55, -0.55, Z0 + 2.95, {"s": 0.55}),
    ("sidewalk", -3.0, -4.0, 33.0, -2.6, {"curb": "y0"}),
    ("parking", -3.0, -16.0, 33.0, -4.0, {"z": -0.15, "rows": [(1.0, -4.0, 2.6, 11, 5.5, -1)], "accessible": 0}),
    ("planter", -2.9, -9.6, -0.4, -4.1, {"h": 0.2, "plant": "shrub_04", "ph": 0.7, "mat": "curb"}),
    ("planter", 29.7, -9.6, 32.9, -4.1, {"h": 0.2, "plant": "shrub_04", "ph": 0.7, "mat": "curb"}),
    ("tree", -1.65, -6.9, {"model": "jacaranda_tree", "h": 7.0}), ("tree", 31.3, -6.9, {"model": "jacaranda_tree", "h": 7.5}),
    ("planter", -3.0, -17.6, 33.0, -16.0, {"h": 0.15, "plant": "shrub_01", "ph": 0.5, "mat": "curb"}),
    ("tree", 4.0, -16.8, {"model": "jacaranda_tree", "h": 6.5}), ("tree", 15.0, -16.8, {"model": "jacaranda_tree", "h": 7.0}),
    ("tree", 26.0, -16.8, {"model": "jacaranda_tree", "h": 6.0}),
    ("lamp", 9.5, -16.8, {"yaw": 90, "h": 7.0}), ("lamp", 20.5, -16.8, {"yaw": 90, "h": 7.0}),
    ("lamp", -1.6, -4.7, {"yaw": 0, "h": 6.0}), ("lamp", 31.6, -4.7, {"yaw": 180, "h": 6.0}),
    ("street", -3.0, -21.5, 33.0, -17.6, {"axis": "x"}),
    ("bike_rack", 30.2, -3.4, {"n": 2}),
    ("pavers", 0.0, 10.08, 30.0, 12.9, {"tile": 0.6}),
    ("barda", [(-0.06, 13.0), (30.06, 13.0)], {"h": 2.4}),
    # context: what is round the plaza
    ("neighbor", -14.0, 0.0, -3.2, 12.0, {"floors": 1, "color": "arena"}),
    ("neighbor", 33.2, 0.0, 44.0, 12.0, {"floors": 2, "color": "azul"}),
    ("ctx", -60.0, -21.5, 90.0, -17.6, -0.35, -0.15, "ctx_asphalt"),
    ("ctx", -60.0, -24.0, 90.0, -21.5, -0.15, 0.0, "ctx_concrete"),
]
LABELS = [(15.0, -1.35, "PORTAL", f"{30.0:.0f} x {2.5:.1f} m"), (15.0, -12.8, "ESTACIONAMIENTO", "11 cajones"), (15.0, -19.6, "CALLE", None),
          (15.0, 11.5, "PATIO DE SERVICIO", None)]
HATCH = []
LABEL_SIZE = 1.5

# ---------------------------------------------------------------- stills and film
HERO = {"loc": (-6.5, -36.0, 15.0), "target": (15.0, 2.0, 2.0), "lens": 26}
SHOTS = {"portal": {"loc": (24.0, -1.3, Z0 + 1.6), "target": (8.0, -0.5, Z0 + 1.8), "lens": 20, "ev": 0.4},
         "inside": {"loc": (4.9, 0.9, Z0 + 1.5), "target": (1.8, 6.8, Z0 + 1.2)}}
STILLS = ("hero", "dollhouse", "portal", "inside")
FILM = {
    "paper_z": -0.16,
    "route": [(9.0, -26.5, 7.5), (13.0, -19.5, 3.4), (14.3, -13.0), (14.4, -8.0), (14.3, -4.6), (14.0, -3.2), (13.2, -1.5),
              (11.0, -1.3), (8.5, -1.3), (6.2, -1.3), (5.2, -0.9), (4.9, -0.2), (4.75, 1.2), (4.2, 2.6)],
    "walk_from": (14.3, -4.6), "door": (4.9, 0.0), "door_look": (12.0, -1.0, Z0 + 1.6),
    "end_look": (2.3, 6.8, Z0 + 1.25), "turn": 2.6, "lens_in": 19.0,
    "sun_az": 205, "sun_el": 16,
}
MODELS = ["jacaranda_tree"]
TEXTURES = ["asphalt_02"]
