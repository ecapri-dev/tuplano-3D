"""Download the CC0 Poly Haven assets CASA 1 + patio uses into $SIMULAB_ARQUI_ASSETS (default ~/.simulab-arqui/assets).

Models as glTF 2k with their textures, textures as 4k jpg maps (diffuse, GL normal, roughness, displacement), the sky as a 4k HDR.
Plus a few ambientCG photogrammetry materials (CC0) found by search: the lawn, the garden soil, the stepping stones.
Downloads go through the system curl (its certificates work on macOS, Blender's Python may lack them). Anything missing
on Poly Haven is reported and skipped: build.py falls back to a flat colour or a simple shape for it.
Run: python3 casas/casa1/fetch_assets.py   (or: blender -b -P casas/casa1/fetch_assets.py)
"""
import json
import os
import subprocess

ROOT = os.environ.get("SIMULAB_ARQUI_ASSETS") or os.environ.get("BLUEPRINT_ASSETS") or os.path.join(os.path.expanduser("~"), ".simulab-arqui", "assets")
UA = "simulab-arqui-asset-fetch"
MODELS = ["coffee_table_round_01", "modern_arm_chair_01", "potted_plant_01", "potted_plant_02", "potted_plant_04", "bar_chair_round_01",
          "ceramic_vase_01", "decorative_book_set_01", "outdoor_table_chair_set_01", "shrub_01", "shrub_04", "grass_medium_01",
          "island_tree_01", "island_tree_02", "island_tree_03", "tree_small_02"]
TEXTURES = ["concrete_wall_008", "brushed_concrete", "white_plaster_02", "large_sandstone_blocks_01", "marble_01", "oak_veneer_01",
            "wool_boucle", "rough_linen", "wood_floor_deck", "concrete_tiles", "aerial_grass_rock", "brown_mud_leaves_01"]
HDRI = ["kloofendal_48d_partly_cloudy_puresky"]


def curl(url, path=None):
    cmd = ["curl", "-sSfL", "--retry", "3", "-A", UA, url]
    if path:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path) and os.path.getsize(path) > 0:
            return path
        subprocess.run(cmd + ["-o", path + ".part"], check=True)
        os.replace(path + ".part", path)
        return path
    return json.loads(subprocess.run(cmd, check=True, capture_output=True).stdout)


meta = {}
mf = os.path.join(ROOT, "assets.json")
if os.path.exists(mf):
    meta = json.load(open(mf))
for i in MODELS:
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
for i in TEXTURES:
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
    try:
        u = curl(f"https://api.polyhaven.com/files/{i}")["hdri"]["4k"]["hdr"]["url"]
        meta[i] = curl(u, os.path.join(ROOT, i, os.path.basename(u)))
        print("hdri", i, flush=True)
    except Exception as e:  # noqa: BLE001
        print("hdri", i, "FAILED", e, flush=True)
# ambientCG (CC0): the most popular photogrammetry material for each search, 4K JPG maps out of its zip
ACG = {"acg_grass": "grass", "acg_soil": "ground soil", "acg_stones": "paving stones"}
import zipfile  # noqa: E402
for key, q in ACG.items():
    try:
        if key in meta:
            print("ambientcg", key, "already there", flush=True)
            continue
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
