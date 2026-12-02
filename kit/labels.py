"""The sketch's lettering for any design built with kit/arqui.py, as a transparent overlay: room names with their size,
the site labels, the neighbours' lots hatched, the lot's dimensions, a north arrow, a scale bar and the title block.
Drawn from the same numbers as the scene (the design's plan.py). kit/plan_render.py lays it over the drawing.
Same frame as the sheet in the film: the lot plus 2 m of margin, 1 px = 1 cm at --ppm 100.
Run through the design's plan_labels.py:  python3 casas/<name>/plan_labels.py [--ppm 100] [out.png]
"""
import os
import runpy
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

KIT = os.path.dirname(os.path.abspath(__file__))


def draw(house, out=None, ppm=100):
    P = runpy.run_path(os.path.join(house, "plan.py"))
    LOT, ROOMS = P["LOT"], P["ROOMS"]
    MARGIN = 2.0
    X0, Y0, X1, Y1 = LOT[0] - MARGIN, LOT[1] - MARGIN, LOT[2] + MARGIN, LOT[3] + MARGIN
    W, H = int(round((X1 - X0) * ppm)), int(round((Y1 - Y0) * ppm))
    s = ppm / 100.0
    INK, SOFT = (36, 33, 44, 255), (92, 94, 102, 255)
    FONTS = os.path.join(KIT, "fonts")

    def font(size, bold=False):
        for f in ((os.path.join(FONTS, "Kalam-Bold.ttf"),) if bold else (os.path.join(FONTS, "ArchitectsDaughter-Regular.ttf"),)) + (
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",):
            if os.path.exists(f):
                return ImageFont.truetype(f, max(8, int(size * s)))
        return ImageFont.load_default()

    def Pt(x, y):
        return ((x - X0) * ppm, (Y1 - y) * ppm)

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d, dh = ImageDraw.Draw(img), ImageDraw.Draw(halo)
    big = P.get("LABEL_SIZE", 1.0)
    sheet = min(1.6, max(1.0, (X1 - X0) / 22.0))  # a big sheet gets bigger lettering (it is seen from as far)
    f_room, f_area, f_title, f_sub, f_dim = font(46 * big, True), font(30 * big), font(96 * sheet, True), font(32 * sheet), font(32 * sheet)

    def label(x, y, name, sub=None):
        cx, cy = Pt(x, y)
        for drw, col in ((d, INK), (dh, (247, 243, 233, 215))):
            drw.text((cx, cy - (16 * s * big if sub else 0)), name, font=f_room, fill=col, anchor="mm",
                     stroke_width=int(7 * s) if drw is dh else 0, stroke_fill=col)
            if sub:
                drw.text((cx, cy + 24 * s * big), sub, font=f_area, fill=SOFT if drw is d else col, anchor="mm",
                         stroke_width=int(7 * s) if drw is dh else 0, stroke_fill=col)

    # the neighbours' lots: light hatching at 45 degrees, a name
    for (hx0, hy0, hx1, hy1, txt) in P.get("HATCH", []):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        a, b = Pt(hx0, hy1), Pt(hx1, hy0)
        step = int(26 * s)
        for k in range(int(a[0]) - int(b[1] - a[1]), int(b[0]) + step, step):
            dl.line([(k, b[1]), (k + (b[1] - a[1]), a[1])], fill=(92, 94, 102, 120), width=max(1, int(2 * s)))
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).rectangle([a, b], fill=255)
        img.paste(layer, (0, 0), Image.composite(layer, Image.new("RGBA", (W, H), (0, 0, 0, 0)), mask).split()[3])
        d.rectangle([a, b], outline=SOFT, width=max(1, int(3 * s)))
        if txt:
            tw = Image.new("RGBA", (int(min(b[1] - a[1], 900 * s)), int(60 * s)), (0, 0, 0, 0))
            ImageDraw.Draw(tw).text((tw.width / 2, tw.height / 2), txt, font=f_area, fill=SOFT, anchor="mm")
            tw = tw.rotate(90, expand=True) if (b[0] - a[0]) < (b[1] - a[1]) else tw
            img.alpha_composite(tw, (int((a[0] + b[0]) / 2 - tw.width / 2), int((a[1] + b[1]) / 2 - tw.height / 2)))
    names = P.get("ROOM_NAMES", {})
    for nm, (x0, y0, x1, y1, _fl) in ROOMS.items():
        disp, (ox, oy) = names.get(nm, (nm.upper(), (0.0, 0.0)))
        if disp:
            label((x0 + x1) / 2 + ox, (y0 + y1) / 2 + oy, disp, f"{x1 - x0:.1f} x {y1 - y0:.1f} m")
    for (x, y, txt, sub) in P.get("LABELS", []):
        label(x, y, txt, sub)

    def line(pts, width=3):
        d.line([Pt(*p) for p in pts], fill=SOFT, width=max(1, int(width * s)))

    def dim(x0, y0, x1, y1, txt, off):
        if abs(y1 - y0) < 1e-6:
            yy = y0 + off
            line([(x0, yy), (x1, yy)])
            for x in (x0, x1):
                line([(x - 0.12, yy - 0.12), (x + 0.12, yy + 0.12)])
                line([(x, yy - 0.25), (x, yy + 0.25)], 2)
            cx, cy = Pt((x0 + x1) / 2, yy)
            d.text((cx, cy - 8 * s), txt, font=f_dim, fill=INK, anchor="mb")
        else:
            xx = x0 + off
            line([(xx, y0), (xx, y1)])
            for y in (y0, y1):
                line([(xx - 0.12, y - 0.12), (xx + 0.12, y + 0.12)])
                line([(xx - 0.25, y), (xx + 0.25, y)], 2)
            cx, cy = Pt(xx, (y0 + y1) / 2)
            tw = Image.new("RGBA", (int(260 * s), int(50 * s)), (0, 0, 0, 0))
            ImageDraw.Draw(tw).text((tw.width / 2, tw.height / 2), txt, font=f_dim, fill=INK, anchor="mm")
            tw = tw.rotate(90, expand=True)
            img.alpha_composite(tw, (int(cx - tw.width - 6 * s), int(cy - tw.height / 2)))

    SX, SY = P["SX"], P["SY"]
    dim(LOT[0], LOT[3], LOT[2], LOT[3], f"{LOT[2] - LOT[0]:.2f} m", 0.9)
    dim(LOT[0], LOT[1], LOT[0], LOT[3], f"{LOT[3] - LOT[1]:.2f} m", -0.9)
    if P.get("DIM_BUILDING", True):
        dim(0, SY, SX, SY, f"{SX:.2f} m", 0.45)
    # the title block in the bottom margin, right of the scale bar; it shrinks (and the subtitle wraps) on a narrow lot
    area = sum((r[2] - r[0]) * (r[3] - r[1]) for r in ROOMS.values())
    title = P.get("TITLE", P["NAME"].upper())
    sub = [f"Planta arquitectónica  ·  {P.get('SUBTITLE', '')}", f"{area:.0f} m² interiores"]
    left, right = Pt(LOT[0] + 5.9, 0)[0], Pt(LOT[2] + 1.8, 0)[0]
    avail = right - left
    ft, fs = f_title, f_sub
    for k in range(12):
        tw = d.textlength(title, font=ft)
        one = d.textlength("  ·  ".join(sub), font=fs)
        if tw <= avail and (one <= avail or max(d.textlength(t, font=fs) for t in sub) <= avail):
            break
        ft, fs = font(96 * sheet * (0.88 ** (k + 1)), True), font(32 * sheet * (0.9 ** (k + 1)))
    lines = ["  ·  ".join(sub)] if d.textlength("  ·  ".join(sub), font=fs) <= avail else sub
    tw = max([d.textlength(title, font=ft)] + [d.textlength(t, font=fs) for t in lines])
    tx0 = max(left, right - tw)
    ty0 = Pt(0, LOT[1] - 0.3)[1]
    d.text((tx0, ty0), title, font=ft, fill=INK)
    yy = ty0 + ft.size * 0.98
    for t in lines:
        d.text((tx0, yy), t, font=fs, fill=SOFT)
        yy += fs.size * 1.15
    sx0, sy0 = Pt(LOT[0] + 0.1, LOT[1] - 0.9)
    for k in range(5):
        d.rectangle([sx0 + k * ppm, sy0, sx0 + (k + 1) * ppm, sy0 + 16 * s], fill=INK if k % 2 == 0 else (244, 240, 230, 255), outline=INK, width=max(1, int(2 * s)))
    d.text((sx0, sy0 + 26 * s), "0", font=f_area, fill=INK)
    d.text((sx0 + 5 * ppm, sy0 + 26 * s), "5 m", font=f_area, fill=INK, anchor="ma")
    nx_, ny_ = Pt(LOT[2] + 0.9, LOT[3] + 1.1)
    d.polygon([(nx_, ny_ - 62 * s), (nx_ - 24 * s, ny_ + 22 * s), (nx_, ny_ + 6 * s), (nx_ + 24 * s, ny_ + 22 * s)], fill=INK)
    d.text((nx_ - 70 * s, ny_ - 22 * s), "N", font=f_room, fill=INK)
    halo = halo.filter(ImageFilter.GaussianBlur(5 * s))
    res = Image.alpha_composite(halo, img)
    out = out or os.path.join(house, "plano_etiquetas.png")
    res.save(out)
    print(out, res.size)
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    ppm = 100
    if "--ppm" in args:
        i = args.index("--ppm")
        ppm = int(args[i + 1])
        del args[i:i + 2]
    draw(args[0], args[1] if len(args) > 1 else None, ppm)
