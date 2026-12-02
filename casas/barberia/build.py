"""The scene of this design: plan.py (the numbers) built by SIMULAB ARQUI's shared builder, kit/arqui.py.

Stills (from the project folder):
  blender -b --factory-startup -P casas/<name>/build.py -- hero dollhouse inside --samples 128 --res 1920x1080 --strict
--strict stops on any missing texture or model (run fetch_assets.py) instead of falling back to a flat colour.
A new design: copy this folder and change plan.py; build.py, film.py, plan_labels.py and fetch_assets.py stay as they are.
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _find_kit():  # SIMULAB ARQUI's kit: $SIMULAB_ARQUI_KIT, the skill this design sits in, or the installed skill
    for p in (os.environ.get("SIMULAB_ARQUI_KIT"), os.path.join(HERE, "..", "..", "kit"),
              os.path.join(os.path.expanduser("~"), ".claude", "skills", "simulab-arqui", "kit")):
        if p and os.path.exists(os.path.join(p, "arqui.py")):
            return os.path.normpath(p)
    raise SystemExit("No encontré kit/arqui.py de SIMULAB ARQUI: instala el skill o pon SIMULAB_ARQUI_KIT=<carpeta del skill>/kit")


KIT = _find_kit()
sys.path.insert(0, KIT)
PLAN = runpy.run_path(os.path.join(HERE, "plan.py"))
_ENGINE = os.path.join(KIT, "arqui.py")
exec(compile(open(_ENGINE, encoding="utf-8").read(), _ENGINE, "exec"))
finish()  # noqa: F821  (defined by kit/arqui.py)
