"""The sketch's lettering for this design (rooms with their size, site labels, dimensions, north, scale, title), drawn
from plan.py by kit/labels.py into plano_etiquetas.png, which kit/plan_render.py lays over the drawing.
Run: python3 casas/<name>/plan_labels.py [--ppm 100] [out.png]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (os.environ.get("SIMULAB_ARQUI_KIT"), os.path.join(HERE, "..", "..", "kit"),
          os.path.join(os.path.expanduser("~"), ".claude", "skills", "simulab-arqui", "kit")):
    if p and os.path.exists(os.path.join(p, "labels.py")):
        sys.path.insert(0, os.path.normpath(p))
        break
import labels  # noqa: E402

args = sys.argv[1:]
ppm = 100
if "--ppm" in args:
    i = args.index("--ppm")
    ppm = int(args[i + 1])
    del args[i:i + 2]
labels.draw(HERE, args[0] if args else None, ppm)
