"""The brochure plan's labels as a transparent overlay (room names with their m², the patio, dimensions, north arrow,
scale bar and title block), drawn from the same numbers as build.py. plan_render.py lays it over the top-down render.
Same frame as the sheet in film.py: the lot plus 2 m of margin, 1 px = 1 cm at --ppm 100.
Run: python3 casas/casa1/plan_labels.py [--ppm 100] [out.png]
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:]]
PPM = 100
if "--ppm" in args:
    i = args.index("--ppm")
    PPM = int(args[i + 1])
    del args[i:i + 2]
OUT = args[0] if args else os.path.join(HERE, "plano_etiquetas.png")

src = open(os.path.join(HERE, "build.py"), encoding="utf-8").read()
a, b = src.index("SX, SY = 12.0, 10.0"), src.index("# ---------------------------------------------------------------- materials")
G = {}
exec(src[a:b], G)
LOT, ROOMS, POOL, SWING, DOGHOUSE, DECK = G["LOT"], G["ROOMS"], G["POOL"], G["SWING"], G["DOGHOUSE"], G["DECK"]
MARGIN = 2.0
X0, Y0, X1, Y1 = LOT[0] - MARGIN, LOT[1] - MARGIN, LOT[2] + MARGIN, LOT[3] + MARGIN
W, H = int(round((X1 - X0) * PPM)), int(round((Y1 - Y0) * PPM))
s = PPM / 100.0
INK = (36, 33, 44, 255)
SOFT = (92, 94, 102, 255)



def _find_kit():  # SIMULAB ARQUI's kit: $SIMULAB_ARQUI_KIT, the skill this design sits in, or the installed skill
    for p in (os.environ.get("SIMULAB_ARQUI_KIT"), os.path.join(HERE, "..", "..", "kit"),
              os.path.join(os.path.expanduser("~"), ".claude", "skills", "simulab-arqui", "kit")):
        if p and os.path.exists(os.path.join(p, "bkit.py")):
            return os.path.normpath(p)
    return None


KIT = _find_kit()
FONTS = os.path.join(KIT or HERE, "fonts")  # hand lettering (SIL Open Font License): Kalam for names, Architects Daughter for notes


def font(size, bold=False):
    for f in ((os.path.join(FONTS, "Kalam-Bold.ttf"),) if bold else (os.path.join(FONTS, "ArchitectsDaughter-Regular.ttf"),)) + (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",):
        if os.path.exists(f):
            return ImageFont.truetype(f, max(8, int(size * s)))
    return ImageFont.load_default()


def P(x, y):
    return ((x - X0) * PPM, (Y1 - y) * PPM)


img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))  # a soft light glow behind the text that sits on the render
d, dh = ImageDraw.Draw(img), ImageDraw.Draw(halo)
f_room, f_area, f_title, f_sub, f_dim = font(46, True), font(30), font(96, True), font(32), font(32)


def label(x, y, name, sub=None, on_render=True):
    cx, cy = P(x, y)
    for dd in ((d, INK), (dh, (247, 243, 233, 215))) if on_render else ((d, INK),):
        drw, col = dd
        drw.text((cx, cy - (16 * s if sub else 0)), name, font=f_room, fill=col, anchor="mm",
                 stroke_width=int(7 * s) if drw is dh else 0, stroke_fill=col)
        if sub:
            drw.text((cx, cy + 24 * s), sub, font=f_area, fill=SOFT if drw is d else col, anchor="mm",
                     stroke_width=int(7 * s) if drw is dh else 0, stroke_fill=col)


NAME = {"sala": "SALA-COMEDOR", "rec2": "RECÁMARA 2", "cocina": "COCINA", "pasillo": "PASILLO", "bano": "BAÑO", "rec1": "RECÁMARA PRINCIPAL"}
OFF = {"sala": (-1.3, -1.0), "rec2": (0.0, -1.3), "cocina": (0.2, -0.4), "pasillo": (1.5, 0.0), "bano": (0.0, -0.9), "rec1": (1.3, -0.2)}
for nm, (x0, y0, x1, y1, _fl) in ROOMS.items():
    label((x0 + x1) / 2 + OFF[nm][0], (y0 + y1) / 2 + OFF[nm][1], NAME[nm], f"{x1 - x0:.1f} x {y1 - y0:.1f} m")
label((POOL[0] + POOL[2]) / 2, (POOL[1] + POOL[3]) / 2, "ALBERCA", f"{POOL[2] - POOL[0]:.1f} x {POOL[3] - POOL[1]:.1f} m")
label((DECK[0] + DECK[2]) / 2 + 0.9, (DECK[1] + DECK[3]) / 2 + 0.2, "DECK", f"{DECK[2] - DECK[0]:.1f} x {DECK[3] - DECK[1]:.1f} m")
label(-2.25, 22.9, "HUERTO")
label(SWING[0], SWING[1] - 1.6, "JUEGOS")
label(DOGHOUSE[0] - 0.2, DOGHOUSE[1] - 1.3, "CASA DEL PERRO")
label(6.1, -2.7, "ACCESO")


def line(pts, width=3):
    d.line([P(*p) for p in pts], fill=SOFT, width=max(1, int(width * s)))


def dim(x0, y0, x1, y1, txt, off):
    if abs(y1 - y0) < 1e-6:
        yy = y0 + off
        line([(x0, yy), (x1, yy)])
        for x in (x0, x1):
            line([(x - 0.12, yy - 0.12), (x + 0.12, yy + 0.12)])
            line([(x, yy - 0.25), (x, yy + 0.25)], 2)
        cx, cy = P((x0 + x1) / 2, yy)
        d.text((cx, cy - 8 * s), txt, font=f_dim, fill=INK, anchor="mb")
    else:
        xx = x0 + off
        line([(xx, y0), (xx, y1)])
        for y in (y0, y1):
            line([(xx - 0.12, y - 0.12), (xx + 0.12, y + 0.12)])
            line([(xx - 0.25, y), (xx + 0.25, y)], 2)
        cx, cy = P(xx, (y0 + y1) / 2)
        tw = Image.new("RGBA", (int(260 * s), int(50 * s)), (0, 0, 0, 0))
        ImageDraw.Draw(tw).text((tw.width / 2, tw.height / 2), txt, font=f_dim, fill=INK, anchor="mm")
        tw = tw.rotate(90, expand=True)
        img.alpha_composite(tw, (int(cx - tw.width - 6 * s), int(cy - tw.height / 2)))


# dimensions in the margins (on the paper)
dim(LOT[0], LOT[3], LOT[2], LOT[3], f"{LOT[2] - LOT[0]:.2f} m", 0.9)
dim(LOT[0], LOT[1], LOT[0], LOT[3], f"{LOT[3] - LOT[1]:.2f} m", -0.9)
# title block, scale bar and north arrow in the bottom margin
tx0, ty0 = P(LOT[2] - 8.4, LOT[1] - 0.35)
d.text((tx0, ty0), "CASA 1 + PATIO", font=f_title, fill=INK)
d.text((tx0, ty0 + 92 * s), f"Planta arquitectónica  ·  lote {LOT[2] - LOT[0]:.1f} x {LOT[3] - LOT[1]:.1f} m  ·  casa 120 m²", font=f_sub, fill=SOFT)
sx0, sy0 = P(LOT[0] + 0.1, LOT[1] - 0.9)
for k in range(5):
    d.rectangle([sx0 + k * PPM, sy0, sx0 + (k + 1) * PPM, sy0 + 16 * s], fill=INK if k % 2 == 0 else (244, 240, 230, 255), outline=INK, width=max(1, int(2 * s)))
d.text((sx0, sy0 + 26 * s), "0", font=f_area, fill=INK)
d.text((sx0 + 5 * PPM, sy0 + 26 * s), "5 m", font=f_area, fill=INK, anchor="ma")
nx_, ny_ = P(LOT[2] + 0.9, LOT[3] + 1.1)
d.polygon([(nx_, ny_ - 62 * s), (nx_ - 24 * s, ny_ + 22 * s), (nx_, ny_ + 6 * s), (nx_ + 24 * s, ny_ + 22 * s)], fill=INK)
d.text((nx_ - 70 * s, ny_ - 22 * s), "N", font=f_room, fill=INK)

halo = halo.filter(ImageFilter.GaussianBlur(5 * s))
out = Image.alpha_composite(halo, img)
out.save(OUT)
print(OUT, out.size)
