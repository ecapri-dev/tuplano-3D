"""Download the CC0 assets this design uses (the core set plus plan.py MODELS and TEXTURES) into $SIMULAB_ARQUI_ASSETS,
default ~/.simulab-arqui/assets. What is already there is skipped. Run: python3 casas/<name>/fetch_assets.py
(or: blender -b -P casas/<name>/fetch_assets.py)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (os.environ.get("SIMULAB_ARQUI_KIT"), os.path.join(HERE, "..", "..", "kit"),
          os.path.join(os.path.expanduser("~"), ".claude", "skills", "simulab-arqui", "kit")):
    if p and os.path.exists(os.path.join(p, "fetch.py")):
        sys.path.insert(0, os.path.normpath(p))
        break
import fetch  # noqa: E402

fetch.fetch_design(HERE)
