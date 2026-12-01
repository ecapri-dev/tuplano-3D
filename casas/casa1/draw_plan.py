"""CASA 1 + PATIO: the site plan the film opens on, drawn from the same numbers as build.py (1 px = 1 cm).

Ink on warm paper: walls in solid poché, door swings, windows in three lines, furniture outlines, the deck boards,
the pavers, the pool with its steps, the beds, the fence, trees as loose circles, dimensions, a title block.
The sheet spans the lot plus 2 m of margin; film.py lays it on the ground at 1:1.
Run: python3 casas/casa1/draw_plan.py [out.png]
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "build.py"), encoding="utf-8").read()
# the plan's numbers, straight out of build.py (the block between the plan header and the materials)
a, b = src.index("SX, SY = 12.0, 10.0"), src.index("# ---------------------------------------------------------------- materials")
G = {}
exec(src[a:b], G)
LOT, WALLS, OPENINGS, ROOMS, FURN, COLUMNS = G["LOT"], G["WALLS"], G["OPENINGS"], G["ROOMS"], G["FURN"], G["COLUMNS"]
DECK, PAVERS, POOL, BEDS, SWING, DOGHOUSE, GATE = G["DECK"], G["PAVERS"], G["POOL"], G["BEDS"], G["SWING"], G["DOGHOUSE"], G["GATE"]
MARGIN = 2.0
PPM = 100
X0, Y0, X1, Y1 = LOT[0] - MARGIN, LOT[1] - MARGIN, LOT[2] + MARGIN, LOT[3] + MARGIN
W, H = int((X1 - X0) * PPM), int((Y1 - Y0) * PPM)
INK = (34, 36, 48)
SOFT = (110, 112, 120)
FAINT = (170, 168, 160)
PAPER = (244, 240, 230)
WATER = (196, 222, 226)
random.seed(4)


def _find_kit():  # SIMULAB ARQUI's kit: $SIMULAB_ARQUI_KIT, the skill this design sits in, or the installed skill
    for p in (os.environ.get("SIMULAB_ARQUI_KIT"), os.path.join(HERE, "..", "..", "kit"),
              os.path.join(os.path.expanduser("~"), ".claude", "skills", "simulab-arqui", "kit")):
        if p and os.path.exists(os.path.join(p, "bkit.py")):
            return os.path.normpath(p)
    return None


KIT = _find_kit()
FONTS = os.path.join(KIT or HERE, "fonts")  # Inter (SIL Open Font License)


def font(size, bold=False):
    for f in (os.path.join(FONTS, "Inter-SemiBold.otf" if bold else "Inter-Regular.otf"),
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def P(x, y):
    return ((x - X0) * PPM, (Y1 - y) * PPM)


img = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(img)


def rect(x0, y0, x1, y1, fill=None, outline=INK, width=3):
    (ax, ay), (bx, by) = P(x0, y1), P(x1, y0)
    d.rectangle([ax, ay, bx, by], fill=fill, outline=outline, width=width)


def line(pts, fill=INK, width=3):
    d.line([P(*p) for p in pts], fill=fill, width=width)


def wall_frame(w):
    (ax, ay), (bx, by), t, s0, s1, ext = WALLS[w]
    L = math.hypot(bx - ax, by - ay)
    return (ax, ay), ((bx - ax) / L, (by - ay) / L), L, t, s0, s1, ext


def wpoly(w, sa, sb):
    (ax, ay), (dx, dy), L, t, *_ = wall_frame(w)
    nx, ny = -dy, dx
    p = (ax + dx * sa, ay + dy * sa)
    q = (ax + dx * sb, ay + dy * sb)
    h = t / 2
    return [(p[0] + nx * h, p[1] + ny * h), (q[0] + nx * h, q[1] + ny * h), (q[0] - nx * h, q[1] - ny * h), (p[0] - nx * h, p[1] - ny * h)]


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
    return out


# ---- the site: lawn stipple, the fence, the path, the street
for _ in range(9000):  # a light stipple for the lawn
    x, y = random.uniform(LOT[0], LOT[2]), random.uniform(LOT[1], LOT[3])
    px, py = P(x, y)
    d.point((px, py), fill=FAINT)
line([(LOT[0], LOT[1]), (GATE[0], LOT[1])], width=4)
line([(GATE[1], LOT[1]), (LOT[2], LOT[1]), (LOT[2], LOT[3]), (LOT[0], LOT[3]), (LOT[0], LOT[1])], width=4)
for (ax_, ay_), (bx_, by_) in (((LOT[0], LOT[1]), (LOT[2], LOT[1])), ((LOT[2], LOT[1]), (LOT[2], LOT[3])), ((LOT[2], LOT[3]), (LOT[0], LOT[3])), ((LOT[0], LOT[3]), (LOT[0], LOT[1]))):
    L = math.hypot(bx_ - ax_, by_ - ay_)
    n = round(L / 2.4)
    for k in range(n + 1):
        x, y = ax_ + (bx_ - ax_) * k / n, ay_ + (by_ - ay_) * k / n
        rect(x - 0.06, y - 0.06, x + 0.06, y + 0.06, fill=INK, width=1)
# the open gate
gx, gy = P(GATE[1], LOT[1])
r = (GATE[1] - GATE[0]) * PPM
d.arc([gx - r, gy - r, gx + r, gy + r], 180, 250, fill=SOFT, width=2)
# stepping stones
y, k = LOT[1] + 0.2, 0
while y < -1.1:
    w_ = 0.55 + 0.1 * math.sin(k * 1.7)
    cx = 6.1 + 0.1 * math.sin(k * 2.3)
    rect(cx - w_ / 2, y + 0.03, cx + w_ / 2, y + 0.47, outline=SOFT, width=2)
    y += 0.62
    k += 1

# ---- the patio: deck boards, pavers, pool, beds, swing, dog house
rect(*DECK[:1], DECK[1], DECK[2], DECK[3]) if False else rect(DECK[0], DECK[1], DECK[2], DECK[3], width=3)
yy = DECK[1]
while yy < DECK[3]:
    line([(DECK[0], yy), (DECK[2], yy)], fill=FAINT, width=1)
    yy += 0.14
for k in range(3):
    rect(8.0, DECK[3] + 0.02 + k * 0.3, 10.6, DECK[3] + 0.02 + (k + 1) * 0.3, width=2)
px0, py0, px1, py1 = PAVERS
ix0, iy0, ix1, iy1 = POOL[0] - 0.4, POOL[1] - 0.4, POOL[2] + 0.4, POOL[3] + 0.4
gx_ = px0
while gx_ < px1 - 0.01:
    gy_ = py0
    while gy_ < py1 - 0.01:
        if not (gx_ + 0.6 > ix0 and gx_ < ix1 and gy_ + 0.6 > iy0 and gy_ < iy1):
            rect(gx_, gy_, min(px1, gx_ + 0.6), min(py1, gy_ + 0.6), outline=FAINT, width=1)
        gy_ += 0.6
    gx_ += 0.6
rect(ix0, iy0, ix1, iy1, width=3)
rect(POOL[0], POOL[1], POOL[2], POOL[3], fill=WATER, width=3)
for k in range(3):
    rect(POOL[2] - 0.35 * (k + 1), POOL[1], POOL[2] - 0.35 * k, POOL[1] + 1.4, outline=SOFT, width=2)
for k in range(1, 9):  # water ripples
    x = POOL[0] + (POOL[2] - POOL[0] - 1.2) * k / 9
    line([(x, POOL[1] + 0.6), (x + 0.5, POOL[3] - 0.6)], fill=(160, 196, 202), width=2)
for bx, by in BEDS:
    rect(bx, by, bx + 1.3, by + 1.9, width=3)
    for r_ in range(2):
        for c_ in range(4):
            cx, cy = P(bx + 0.35 + r_ * 0.6, by + 0.3 + c_ * 0.43)
            d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], outline=SOFT, width=2)
sx, sy = SWING
line([(sx - 1.3, sy), (sx + 1.3, sy)], width=4)
for xx in (sx - 1.2, sx + 1.2):
    line([(xx, sy - 0.7), (xx, sy + 0.7)], width=3)
for xx in (sx - 0.55, sx + 0.55):
    rect(xx - 0.25, sy - 0.1, xx + 0.25, sy + 0.1, width=2)
rect(sx - 1.5, sy - 1.0, sx + 1.5, sy + 1.0, outline=FAINT, width=1)
hx, hy = DOGHOUSE
rect(hx - 0.45, hy - 0.55, hx + 0.45, hy + 0.55, width=3)
line([(hx, hy - 0.55), (hx, hy + 0.55)], fill=SOFT, width=2)
# loungers, umbrella, table
for ly in (15.9, 17.4):
    rect(9.9 - 0.95, ly - 0.33, 9.9 + 0.95, ly + 0.33, width=2)
cx, cy = P(9.9, 19.0)
d.ellipse([cx - 120, cy - 120, cx + 120, cy + 120], outline=SOFT, width=2)
cx, cy = P(10.9, 11.6)
d.ellipse([cx - 45, cy - 45, cx + 45, cy + 45], outline=INK, width=2)

# ---- trees: loose scribbled circles
for x, y, rr in ((-2.2, 23.0, 2.4), (14.3, 12.5, 2.0), (13.8, -3.6, 1.8), (-2.4, -2.6, 1.6), (4.0, 23.2, 2.2)):
    cx, cy = P(x, y)
    for k in range(3):
        R = rr * PPM * (1 - 0.06 * k)
        pts = [(cx + R * (1 + 0.05 * math.sin(7 * t + k)) * math.cos(t), cy + R * (1 + 0.05 * math.sin(7 * t + k)) * math.sin(t)) for t in [i * 2 * math.pi / 90 for i in range(91)]]
        d.line(pts, fill=SOFT, width=2)
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=INK)
for x, y in ((8.6, -0.75), (9.9, -0.75), (11.2, -0.75), (0.6, -0.75), (2.0, -0.8), (3.4, -0.8), (-0.8, 11.0), (-0.8, 12.4), (12.9, 23.0), (8.0, 23.6), (13.0, 7.0), (13.0, 2.0)):
    cx, cy = P(x, y)
    d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], outline=SOFT, width=2)

# ---- the house: floor fill, walls in poché, openings, doors, furniture
rect(-0.075, -0.075, 12.075, 10.075, fill=(250, 248, 242), outline=None)
for nm, (x0, y0, x1, y1, fl) in ROOMS.items():
    if fl == "wood":
        yy = y0
        while yy < y1:
            line([(x0, yy), (x1, yy)], fill=(222, 218, 208), width=1)
            yy += 0.19
    else:
        st = 0.6 if fl == "tile" else 0.3
        xx = x0
        while xx < x1:
            line([(xx, y0), (xx, y1)], fill=(226, 222, 214), width=1)
            xx += st
        yy = y0
        while yy < y1:
            line([(x0, yy), (x1, yy)], fill=(226, 222, 214), width=1)
            yy += st
for w in range(len(WALLS)):
    (ax, ay), (dx, dy), L, t, s0, s1, ext = wall_frame(w)
    ops = [o for o in OPENINGS if o[0] == w]
    for sa, sb in subtract((s0, L - s1), [(o[1], o[1] + o[2]) for o in ops]):
        d.polygon([P(*p) for p in wpoly(w, sa, sb)], fill=INK)
    for o in ops:
        _, s, wd, sill, hh, kind, ex = o
        poly = wpoly(w, s, s + wd)
        if kind == "window":
            d.polygon([P(*p) for p in poly], outline=INK, fill=PAPER)
            (cx0, cy0), (cx1, cy1) = ((poly[0][0] + poly[3][0]) / 2, (poly[0][1] + poly[3][1]) / 2), ((poly[1][0] + poly[2][0]) / 2, (poly[1][1] + poly[2][1]) / 2)
            line([(cx0, cy0), (cx1, cy1)], width=2)
        elif kind == "slide":
            d.polygon([P(*p) for p in poly], outline=INK, fill=PAPER)
            nx, ny = -dy, dx
            for off in (-0.025, 0.025):
                m0 = (ax + dx * (s + 0.05) + nx * off, ay + dy * (s + 0.05) + ny * off)
                m1 = (ax + dx * (s + wd / 2) + nx * off, ay + dy * (s + wd / 2) + ny * off)
                line([m0, m1], width=4)
        elif kind == "door":
            nx, ny = -dy, dx
            sw = 1 if ex.get("main") else ex.get("swing", 1)
            if ex.get("main"):
                hx_, hy_ = ax + dx * (s + wd), ay + dy * (s + wd)
                tip = (hx_ + nx * wd, hy_ + ny * wd)
                a0 = math.degrees(math.atan2(-(-dy), -dx))
            else:
                hx_, hy_ = ax + dx * s, ay + dy * s
                tip = (hx_ + nx * sw * wd, hy_ + ny * sw * wd)
            line([(hx_, hy_), tip], width=4)
            # the swing arc from the leaf tip to the closed position
            c = P(hx_, hy_)
            R = wd * PPM
            ang_open = math.degrees(math.atan2(-(tip[1] - hy_), tip[0] - hx_))
            closed = (ax + dx * (s if ex.get("main") else s + wd), ay + dy * (s if ex.get("main") else s + wd))
            ang_closed = math.degrees(math.atan2(-(closed[1] - hy_), closed[0] - hx_))
            a_lo, a_hi = sorted((ang_open, ang_closed))
            if a_hi - a_lo > 180:
                a_lo, a_hi = a_hi, a_lo + 360
            d.arc([c[0] - R, c[1] - R, c[0] + R, c[1] + R], a_lo, a_hi, fill=SOFT, width=2)
for cx, cy in COLUMNS:
    rect(cx - 0.075, cy - 0.075, cx + 0.075, cy + 0.075, fill=INK, outline=INK, width=1)

FOOT = {"sofa": (2.2, 0.9), "coffee": (1.1, 0.6), "rug": (2.4, 1.7), "dining": (1.8, 0.95), "chair": (0.45, 0.5), "bed": (1.4, 2.0), "bedQ": (1.6, 2.05),
        "night": (0.45, 0.4), "wardrobe": (1.8, 0.6), "desk": (1.2, 0.6), "fridge": (0.75, 0.72), "island": (1.6, 0.8), "stool": (0.38, 0.38),
        "toilet": (0.4, 0.68), "sink": (0.6, 0.48), "shower": (0.95, 0.95), "plant": (0.45, 0.45), "armchair": (0.8, 0.8), "console": (1.1, 0.35)}
for k, (px_, py_), r, ex in FURN:
    w_, h_ = (ex["w"], 0.62) if k == "counter" else FOOT[k]
    th = math.radians(r)
    pts = []
    for lx, ly in ((-w_ / 2, -h_ / 2), (w_ / 2, -h_ / 2), (w_ / 2, h_ / 2), (-w_ / 2, h_ / 2)):
        pts.append(P(px_ + lx * math.cos(th) - ly * math.sin(th), py_ + lx * math.sin(th) + ly * math.cos(th)))
    if k in ("plant", "stool"):
        c = P(px_, py_)
        R = w_ / 2 * PPM
        d.ellipse([c[0] - R, c[1] - R, c[0] + R, c[1] + R], outline=SOFT, width=2)
    else:
        d.polygon(pts, outline=SOFT if k == "rug" else INK, width=2)
    if k in ("bed", "bedQ"):  # pillows
        for sgn in (-1, 1):
            lx0, lx1, ly0, ly1 = (0.04 if sgn > 0 else -w_ / 2 + 0.1), (w_ / 2 - 0.1 if sgn > 0 else -0.04), h_ / 2 - 0.5, h_ / 2 - 0.12
            q = [P(px_ + lx * math.cos(th) - ly * math.sin(th), py_ + lx * math.sin(th) + ly * math.cos(th)) for lx, ly in ((lx0, ly0), (lx1, ly0), (lx1, ly1), (lx0, ly1))]
            d.polygon(q, outline=SOFT, width=2)

# ---- labels, dimensions, title block
f_room, f_small, f_title, f_sub = font(34, True), font(26), font(64, True), font(30)
LABEL = {"sala": "SALA-COMEDOR", "rec2": "RECÁMARA 2", "cocina": "COCINA", "pasillo": "PASILLO", "bano": "BAÑO", "rec1": "RECÁMARA PRINCIPAL"}
OFF = {"sala": (0.6, -1.35), "rec2": (0, -0.9), "cocina": (0, 0.0), "pasillo": (1.4, 0), "bano": (0, -0.2), "rec1": (1.2, 0.2)}
for nm, (x0, y0, x1, y1, fl) in ROOMS.items():
    cx, cy = P((x0 + x1) / 2 + OFF[nm][0], (y0 + y1) / 2 + OFF[nm][1])
    t = LABEL[nm]
    area = f"{(x1 - x0) * (y1 - y0):.1f} m²"
    d.text((cx, cy), t, font=f_room, fill=INK, anchor="mm")
    d.text((cx, cy + 36), area, font=f_small, fill=SOFT, anchor="mm")
for txt, (x, y) in (("ALBERCA 7.0 x 4.2", ((POOL[0] + POOL[2]) / 2, (POOL[1] + POOL[3]) / 2)), ("DECK", (9.4, 11.6)), ("HUERTO", (-2.25, 22.7)),
                    ("JUEGOS", (SWING[0], SWING[1] - 1.4)), ("ACCESO", (6.1, -4.4))):
    cx, cy = P(x, y)
    d.text((cx, cy), txt, font=f_room, fill=INK, anchor="mm")


def dim(x0, y0, x1, y1, txt, off):
    horiz = abs(y1 - y0) < 1e-6
    if horiz:
        yy = y0 + off
        line([(x0, yy), (x1, yy)], fill=SOFT, width=2)
        for x in (x0, x1):
            line([(x, yy - 0.12), (x, yy + 0.12)], fill=SOFT, width=2)
        cx, cy = P((x0 + x1) / 2, yy)
        d.text((cx, cy - 6), txt, font=f_small, fill=INK, anchor="mb")
    else:
        xx = x0 + off
        line([(xx, y0), (xx, y1)], fill=SOFT, width=2)
        for y in (y0, y1):
            line([(xx - 0.12, y), (xx + 0.12, y)], fill=SOFT, width=2)
        cx, cy = P(xx, (y0 + y1) / 2)
        tw = Image.new("RGBA", (200, 40), (0, 0, 0, 0))
        ImageDraw.Draw(tw).text((100, 20), txt, font=f_small, fill=INK, anchor="mm")
        tw = tw.rotate(90, expand=True)
        img.paste(tw, (int(cx - 30), int(cy - 100)), tw)


dim(0, 0, 7.5, 0, "7.50", -1.6)
dim(7.5, 0, 12, 0, "4.50", -1.6)
dim(12, 0, 12, 10, "10.00", 1.0)
dim(LOT[0], LOT[3], LOT[2], LOT[3], f"{LOT[2] - LOT[0]:.2f}", 0.8)
dim(LOT[0], LOT[1], LOT[0], LOT[3], f"{LOT[3] - LOT[1]:.2f}", -0.9)
# title block bottom-right, scale bar, north arrow
tx0, ty1 = P(LOT[2] - 7.5, LOT[1] - 0.3)
tx1, ty2 = P(LOT[2] + 1.7, LOT[1] - 1.85)
d.rectangle([tx0, ty1, tx1, ty2], outline=INK, width=3)
d.text((tx0 + 30, ty1 + 22), "CASA 1 + PATIO", font=f_title, fill=INK)
d.text((tx0 + 30, ty1 + 100), "Planta de conjunto · Esc. 1:100 · lote 19.0 x 29.5 m", font=f_sub, fill=SOFT)
sx0, sy0 = P(LOT[0] + 0.2, LOT[1] - 1.2)
for k in range(5):
    d.rectangle([sx0 + k * PPM, sy0, sx0 + (k + 1) * PPM, sy0 + 16], fill=INK if k % 2 == 0 else PAPER, outline=INK, width=2)
d.text((sx0, sy0 + 26), "0", font=f_small, fill=INK)
d.text((sx0 + 5 * PPM, sy0 + 26), "5 m", font=f_small, fill=INK, anchor="ma")
nx_, ny_ = P(LOT[0] + 0.0, LOT[3] + 1.2)
d.polygon([(nx_, ny_ - 60), (nx_ - 22, ny_ + 20), (nx_, ny_ + 5), (nx_ + 22, ny_ + 20)], fill=INK)
d.text((nx_ + 40, ny_ - 20), "N", font=f_room, fill=INK)

# paper: a slight grain and a soft vignette
noise = Image.effect_noise((W, H), 10).convert("L").filter(ImageFilter.GaussianBlur(0.6))
img = Image.blend(img, Image.merge("RGB", (noise, noise, noise)), 0.04)
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "plano_lote.png")
img.save(out)
print(out, img.size, "px; 1 px = 1 cm; spans", (X0, Y0), "to", (X1, Y1))
