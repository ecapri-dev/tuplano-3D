"""Download the CC0 assets a design uses into $SIMULAB_ARQUI_ASSETS (default ~/.simulab-arqui/assets), once.

The core set (Casa 1's: concrete, plaster, marble, oak, linen, the deck, pavers, grass, the trees, the sky, ambientCG
grass, soil and stones) plus the design's own (plan.py MODELS and TEXTURES). Anything already in assets.json with its
files on disk is skipped without asking the network, so running it before every render costs nothing.
Models as glTF 2k with their textures, textures as 4k jpg maps (diffuse, GL normal, roughness, displacement), the sky as a
4k HDR, from Poly Haven; downloads go through the system curl. Anything missing upstream is reported and skipped.
Run through the design's fetch_assets.py:  python3 casas/<name>/fetch_assets.py
"""
import json
import os
import runpy
import subprocess
import time
import zipfile

ROOT = os.environ.get("SIMULAB_ARQUI_ASSETS") or os.path.join(os.path.expanduser("~"), ".simulab-arqui", "assets")
UA = "simulab-arqui-asset-fetch"
MODELS = ["coffee_table_round_01", "modern_arm_chair_01", "potted_plant_01", "potted_plant_02", "potted_plant_04", "bar_chair_round_01",
          "ceramic_vase_01", "decorative_book_set_01", "outdoor_table_chair_set_01", "shrub_01", "shrub_04", "grass_medium_01",
          "island_tree_01", "island_tree_02", "island_tree_03", "tree_small_02"]
TEXTURES = ["concrete_wall_008", "brushed_concrete", "white_plaster_02", "large_sandstone_blocks_01", "marble_01", "oak_veneer_01",
            "wool_boucle", "rough_linen", "wood_floor_deck", "concrete_tiles", "aerial_grass_rock", "brown_mud_leaves_01"]
HDRI = ["kloofendal_48d_partly_cloudy_puresky"]
ACG = {"acg_grass": "grass", "acg_soil": "ground soil", "acg_stones": "paving stones"}


TRIES = 4  # curl's --retry skips connection errors (a dropped TLS handshake, exit 35 on Windows): retry those here


def _run(cmd, **kw):
    """Run curl, retrying a failed connection after 2, 4 and 8 s. An HTTP error (exit 22, e.g. a 404) is not retried."""
    for k in range(TRIES):
        try:
            return subprocess.run(cmd, check=True, **kw)
        except subprocess.CalledProcessError as e:
            if e.returncode == 22 or k == TRIES - 1:
                raise
            wait = 2 ** (k + 1)
            print(f"  curl exit {e.returncode} on {cmd[-1].rsplit('/', 1)[-1]}: retry {k + 1}/{TRIES - 1} in {wait} s", flush=True)
            time.sleep(wait)


def curl(url, path=None):
    cmd = ["curl", "-sSfL", "--retry", "3", "-A", UA]
    if path:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path) and os.path.getsize(path) > 0:
            return path
        _run(cmd + ["-o", path + ".part", url])
        os.replace(path + ".part", path)
        return path
    return json.loads(_run(cmd + [url], capture_output=True).stdout)


def _have(v):
    if isinstance(v, str):
        return os.path.exists(v)
    return isinstance(v, dict) and all(os.path.exists(p) for k, p in v.items() if k in ("diff", "nor", "rough", "disp"))


def fetch(models=(), textures=()):
    meta = {}
    mf = os.path.join(ROOT, "assets.json")
    if os.path.exists(mf):
        meta = json.load(open(mf))
    want_m = list(dict.fromkeys(MODELS + list(models)))
    want_t = list(dict.fromkeys(TEXTURES + list(textures)))
    missing = [i for i in want_m + want_t + HDRI + list(ACG) if not _have(meta.get(i))]
    if not missing:
        print("assets: all", len(want_m) + len(want_t) + len(HDRI) + len(ACG), "already in", ROOT, flush=True)
        return meta
    print("assets to download:", ", ".join(missing), flush=True)
    for i in want_m:
        if i not in missing:
            continue
        try:
            f = curl(f"https://api.polyhaven.com/files/{i}").get("gltf", {}).get("2k", {}).get("gltf")
            if not f:
                print("model", i, "has no glTF, skipped", flush=True)
                continue
            d = os.path.join(ROOT, i)
            curl(f["url"], os.path.join(d, os.path.basename(f["url"])))
            for rel, inc in f.get("include", {}).items():
                curl(inc["url"], os.path.join(d, rel))
            meta[i] = os.path.join(d, os.path.basename(f["url"]))
            print("model", i, flush=True)
        except Exception as e:  # noqa: BLE001
            print("model", i, "FAILED", e, flush=True)
    for i in want_t:
        if i not in missing:
            continue
        try:
            f = curl(f"https://api.polyhaven.com/files/{i}")
            d = os.path.join(ROOT, i)
            out = {}
            for key, name in [("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough"), ("Displacement", "disp")]:
                if key in f:
                    res = "4k" if "4k" in f[key] else "2k"
                    out[name] = curl(f[key][res]["jpg"]["url"], os.path.join(d, f"{name}_{res}.jpg"))
            if "diff" not in out:
                print("texture", i, "has no diffuse map, skipped", flush=True)
                continue
            out["dims_mm"] = curl(f"https://api.polyhaven.com/info/{i}").get("dimensions")
            meta[i] = out
            print("texture", i, out.get("dims_mm"), flush=True)
        except Exception as e:  # noqa: BLE001
            print("texture", i, "FAILED", e, flush=True)
    for i in HDRI:
        if i not in missing:
            continue
        try:
            u = curl(f"https://api.polyhaven.com/files/{i}")["hdri"]["4k"]["hdr"]["url"]
            meta[i] = curl(u, os.path.join(ROOT, i, os.path.basename(u)))
            print("hdri", i, flush=True)
        except Exception as e:  # noqa: BLE001
            print("hdri", i, "FAILED", e, flush=True)
    for key, q in ACG.items():
        if key not in missing:
            continue
        try:
            r = curl("https://ambientcg.com/api/v2/full_json?type=Material&method=PBRPhotogrammetry&sort=Popular&limit=1&q=" + q.replace(" ", "+"))
            aid = r["foundAssets"][0]["assetId"]
            d = os.path.join(ROOT, key)
            z = curl(f"https://ambientcg.com/get?file={aid}_4K-JPG.zip", os.path.join(d, f"{aid}_4K-JPG.zip"))
            out = {"id": aid}
            with zipfile.ZipFile(z) as zf:
                for n in zf.namelist():
                    for tag_, name in (("_Color.", "diff"), ("_NormalGL.", "nor"), ("_Roughness.", "rough"), ("_Displacement.", "disp")):
                        if tag_ in n:
                            zf.extract(n, d)
                            out[name] = os.path.join(d, n)
            meta[key] = out
            print("ambientcg", key, "->", aid, flush=True)
        except Exception as e:  # noqa: BLE001
            print("ambientcg", key, "FAILED", e, flush=True)
    os.makedirs(ROOT, exist_ok=True)
    json.dump(meta, open(mf, "w"), indent=1)
    print("done:", len(meta), "assets in", ROOT, flush=True)
    return meta


def fetch_design(house):
    P = runpy.run_path(os.path.join(house, "plan.py"))
    return fetch(P.get("MODELS", []), P.get("TEXTURES", []))
