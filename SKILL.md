---
name: simulab-arqui
description: Turn a floor plan (a photo, a PDF, a pen sketch or a few dimensions) into a photoreal Blender film of the building assembling itself on a hand-drawn colour sketch of its own plan, then golden hour and a walk inside at eye height. Every footing, block, tile, board, window and piece of furniture is its own object, laid in the order of a real Mexican build, with scanned CC0 materials. Works for houses, shops, barbershops, cafés, plazas or any building with a plan. Use when someone wants to see a plan in 3D, a house "maqueta" or render from its plan, an architectural walkthrough video, or a building that builds itself.
---

# SIMULAB ARQUI

One plan, one film. It opens on a colour sketch of the plan lying on a desk: a floor plan cut at 1.2 m, ink and watercolour, hand-lettered labels. In 10 seconds the building assembles on top of it, part by part and already in its final materials, while the camera spirals down. Then a wave runs out from the house: the paper becomes the lot, the studio becomes a golden-hour sky and the lights come on. The camera walks in through the front door at eye height and ends on the best view.

The example, Casa 1 + patio, is 4,748 parts: 1,772 blocks course by course, 544 floor pieces, 845 fence pickets, written by hand in `casas/casa1/build.py`. Four templates are written as data instead (`casas/barberia`, `casas/cafeteria`, `casas/montana`, `casas/plaza`): one `plan.py` each, built by the shared engine `kit/arqui.py` and filmed by `kit/filmkit.py`. A new design is a copy of the closest template with a new `plan.py`.

`SKILL_DIR` is the folder this file lives in. Put each new design in the user's own project (copy a template to `./casas/<name>`) and the renders in `./simulab-arqui-out/`, never inside `SKILL_DIR`.

## First run

```
pip install -r "$SKILL_DIR/requirements.txt"
python3 "$SKILL_DIR/casas/casa1/fetch_assets.py"
```

The second line downloads the CC0 textures, models and sky once (about 1.1 GB, Poly Haven and ambientCG) into `$SIMULAB_ARQUI_ASSETS`, by default `~/.simulab-arqui/assets`. Blender 4.2 or newer (tested on 5.3) must be on PATH as `blender` (macOS: `/Applications/Blender.app/Contents/MacOS/Blender`; on Windows `tools/render_pc.ps1` finds it). A GPU: Apple Silicon (Metal) or NVIDIA (OptiX). `ffmpeg` only to cut clips.

## What is inside

| Path | What it does |
|---|---|
| `casas/casa1/build.py` | The design as numbers (WALLS, OPENINGS, ROOMS, the lot) and the whole scene, every part its own object with its stage. Renders stills: `hero`, `dollhouse`, `patio`, `living`. |
| `casas/casa1/film.py` | The film: sketch, build in 10 s, wave, golden hour, walk. Writes `timeline.json` with every landing and every step. |
| `casas/casa1/fetch_assets.py` | The CC0 assets this design uses. |
| `casas/casa1/plan_labels.py` | The hand-lettered labels of the sketch (rooms with m², patio, dimensions, north, scale, title), from the same numbers. |
| `casas/casa1/draw_plan.py` | The ink plan on paper, from the same numbers (to check the reading before building). |
| `casas/barberia`, `cafeteria`, `montana`, `plaza` | The templates. `plan.py` is the whole design as data (see "Templates" below); `build.py`, `film.py`, `plan_labels.py` and `fetch_assets.py` are the same file in every template and only point the kit at their folder. |
| `kit/arqui.py` | The engine a template's `build.py` runs: footings to roof (flat slab with parapet, tinaco and condensers, or a gable on exposed rafters with a vault), plaster, stone veneer and timber cladding, floors tile by tile (tile, small, wood, polished, checker), windows, shop fronts and glass doors, a furniture library, 3D letters, the site and the neighbours. |
| `kit/filmkit.py` | The film of a template: the same film as Casa 1, the walk from plan.py `FILM`, every step's floor material in `timeline.json`. |
| `kit/labels.py` | The sketch lettering of a template (rooms, site labels, neighbours hatched, dimensions, title block). |
| `kit/fetch.py` | The asset download: the core set plus plan.py `MODELS` and `TEXTURES`, skipping what is already there. |
| `kit/bkit.py` | Blender helpers: Cycles setup, materials from scans, primitives, lights, parts and stages. |
| `kit/plan_render.py` | The colour sketch of any design (`--house`). |
| `kit/encode.py` | Frames to MP4 with Blender's own FFmpeg. |
| `kit/audio.py` | The soundtrack from `timeline.json`: a hit per landing by material, the wave, footsteps, evening ambience and calm original piano, at -14 LUFS, muxed onto the MP4 (numpy + ffmpeg, no samples). |
| `tools/render.sh`, `tools/render_pc.ps1` | Sketch, film and MP4 in one command (macOS/Linux, Windows + NVIDIA). |

```
blender -b --factory-startup -P "$SKILL_DIR/casas/casa1/build.py" -- hero dollhouse patio living --samples 128 --res 1920x1080 --strict
blender -b --factory-startup -P "$SKILL_DIR/kit/plan_render.py" -- --house "$SKILL_DIR/casas/casa1" --keep_passes 1
blender -b --factory-startup -P "$SKILL_DIR/casas/casa1/film.py" -- --res 960x540 --samples 32 --stills 0.4,6,11.8,21,29
bash "$SKILL_DIR/tools/render.sh"                                            # macOS / Linux
powershell -ExecutionPolicy Bypass -File "$SKILL_DIR\tools\render_pc.ps1"    # Windows + NVIDIA
```

Run them from the user's project folder: the stills, the sketch (`plano_dibujo.png`), the frames, `timeline.json` and the MP4 land in `./simulab-arqui-out/<design>/`, and `film.py` picks the sketch up from there by itself. Set `SIMULAB_ARQUI_OUT` to move that folder and `SIMULAB_ARQUI_ASSETS` to point at an asset folder you already have.

## The method (this decides whether it looks real)

1. **Read the plan into numbers before any geometry.** Find the scale from the dimension labels, never from the pixels; if the drawn scale bar is off, take it from the room labels and the doors. Write every room with its corners in metres, every wall as an axis with its thickness, every opening on its wall (wall number, distance from the wall's start, width, sill, height, type), and the furniture the plan draws. Read doors by hand on a 1 m grid: automatic detection puts doors across rooms. Tell the person what does not add up and ask before guessing.
2. **Scanned CC0 materials or nothing.** Textures, models and the sky from Poly Haven, grass, soil and stone in 4K from ambientCG, all through `fetch_assets.py`. Trees, shrubs and grass are scanned models, never spheres or cones. Finals run with `--strict`: a missing file stops the render instead of falling back to a flat colour that looks like a cheap game. A material no library has is built over a real scan (painted plaster over a scanned white plaster, the red roof waterproofing over a scanned base). Scatter scanned grass clumps with Geometry Nodes on the soil and keep them off the pool, the deck and the paths.
3. **Build it the way a Mexican site does.** Footings and grade beam, castillos, block walls course by course (20 cm courses, 40 cm blocks, half a block of offset every course, 4 mm joints), lintels and the bond beam, the slab in panels with its parapet, the tinaco, plaster, floors, windows and doors, furniture, the deck board by board, the pool, the paths, the fence picket by picket, the garden. Every part is its own object tagged with its stage (`K.STAGE[0] = "blocks"`). Cut the openings and the castillos out of each wall before laying blocks, so no block lands in a door. Bevel the edges so the light catches them. Report the count per stage.
4. **Stills as a critic.** 4 views at 960x540 and 32 samples. List every difference: proportions, materials, light, what is missing, what pokes through what (a rock through a pool floor reads as a stain). Fix with numbers, render again, stop when the list is empty.
5. **The sketch comes from the same scene.** `kit/plan_render.py` renders straight down twice: the plan cut at 1.2 m (the camera clips everything above; where a ray starts inside a wall it hits the wall's inside face and a Backfacing AOV marks it, which becomes the ink poché, so door and window openings show) and the trees whole. numpy turns the passes into the drawing: ink where the object, the material or the height changes, a flat watercolour wash per part with pigment pooled at its edges, violet shadow washes with light hatching, the trees on top as rendered (`--trees drawn` paints them), the labels from `plan_labels.py`. Keep the passes (`--keep_passes 1`) and restyle in seconds with `--redraw --wash 0.62 --sat 1.3 --shadow 0.7`.
6. **The film.** Open straight down on the sketch on a desk and hold 0.4 s. Spiral down while the parts fly in by stage, already in their final materials; the whole building lands in 10 s. At 10.2 s a wave from the centre turns the paper into the lot, the studio into golden hour, and the lights come on. At 13.4 s dive to the front door, in at 17 s, walk at 1.3 m/s with the eye at 1.6 m, a head bob on every step and focus by ray cast on what is ahead; out to the deck at 28.2 s, end on the pool at 33.8 s. Never face a blank wall at close range: coming through an opening, turn to the view first. `timeline.json` records every landing, every step, the wave and the door.
7. **Light sells the film.** While it builds: a warm, low key light from the west over a cool, dim studio, so each part and its shadow stand out. After the wave: a procedural sky (multiple scattering) with the sun 17 degrees over the horizon on the same azimuth, so the shadows do not jump; warm facades, long shadows, a little bloom on windows and pool lights, interior exposure up. Tone mapping Khronos PBR Neutral. Tune with `--sun_el 17 --sun 5.6 --day_ev 0.35 --in_ev 1.1`, or `--sky hdri` for the midday HDRI sky.
8. **Preview before the long render.** Single moments with `--stills 0.4,6,11.8,21,29`, or the whole film at low quality with `--res 480x270 --samples 6 --step 3`.
9. **One render at a time, on one GPU.** Two jobs at once ran Metal out of memory on a Mac and disconnected it. `tools/render.sh` and `tools/render_pc.ps1` keep the machine awake, fetch missing assets, draw the sketch if it is missing, render and encode; a stopped render resumes where it stopped (delete an empty frame first).
10. **Sound it.** `python3 "$SKILL_DIR/kit/audio.py" --video film.mp4 --timeline film/timeline.json --out film_audio.mp4` (levels with `--music` and `--sfx`).
11. **Check the film, not the code.** `ffmpeg -i film.mp4 -vf "blackdetect=d=0.05:pic_th=0.95,freezedetect=n=0.001:d=0.2" -an -f null -` must find no black frames, and the only freeze should be the 0.4 s hold on the sketch.
12. **A new design is a copy.** Copy the closest template to `./casas/<name>` and rewrite `plan.py` only (below). Run `python3 casas/<name>/plan_labels.py` for the lettering, then everything with `--house ./casas/<name>`; the render scripts fetch any model or texture it adds. A design copied out of the skill finds the kit by itself (the installed skill in `~/.claude/skills/simulab-arqui`, or `SIMULAB_ARQUI_KIT`). Check the walk before the long render: `film.py -- --no-render` prints the route length, the steps and where the door is, and a camera that crosses a wall shows in the first still past the door.

## Templates: plan.py

Metres; x along the front, y from the front wall back, z up from the ground or sidewalk. Furniture faces -y, turned by its angle (90 faces +x, -90 faces -x, 180 faces +y).

- `SX, SY, Z0, H`: the footprint, the floor over the ground, floor to slab (or to the wall plate under a gable).
- `WALLS`: `((ax, ay), (bx, by), thickness, trim at a, trim at b, exterior)`; outside walls counter-clockwise (outside on the right).
- `OPENINGS`: `(wall, distance from a, width, sill, height, kind, extra)`; kinds `window`, `store` (shop front: `module`, `transom`), `fixed`, `slide` (`leaves`, `park`), `door` (`swing`, `hinge`, `mat`, `main`), `glassdoor` (`double`, `transom_to`), `gap`.
- `ROOMS`: `name: (x0, y0, x1, y1, floor)`; floors `tile`, `small`, `wood`, `polished`, `checker`. `ROOM_NAMES` for the sketch.
- `FINISH`: `ext`, `int`, `front`, `plinth`, per-wall `walls`, `accents` (wall, side, from, to, material), `veneer` (stone base), `cladding` (boards), `colors`, `ctx_colors`.
- `ROOF`: `{"kind": "flat", "parapet", "front_up", "drip", "items": [("tank"|"ac"|"solar"|"vent"|"skylight", x, y)]}` or `{"kind": "gable", "ridge_y", "rise", "over", "over_x", "vault": (x0, x1), "gables": [walls]}`.
- `FURN`: `(kind, (x, y), angle, extra)`. Kinds: sofa, coffee, rug, armchair, dining, chair, bistro, plant, bed, bedQ, night, wardrobe, counter, fridge, island, stool, toilet, sink, shower, console, bench, reception, station, barber_chair, shelf (`items`: products, books, notebooks, boxes, cups, coffee, groceries, plants, towels, stock), washbasin, tv, bar, espresso, display, cafe_table, menu, store_counter, cooler, flower_stand, fireplace, floor_lamp, sideboard, washer, prep, range, desk, printer, coat, pendant, rack, art, neon, side_table, clock, ledge, outdoor_set, lounger, wall_lamp.
- `SITE`: street, sidewalk, pavers, deck (`steps`, `rail`), planter, tree, pole, sign (3D letters), cross, awning, umbrella, string_lights, lamp, neighbor (context), ctx (context slab), portal, parking (`rows`), firepit, rock, path, gravel, barda, bike_rack, ground, terrain (mountain), furn (any furniture outside).
- `LOT`, `GROUND`, `GRASS`, `LABELS`, `HATCH`, `HERO`, `SHOTS`, `MODELS`, `TEXTURES`.
- `FILM`: `route` (points from the sky to the end; 2D points get eye height over whatever floor is below), `door`, `walk_from` (where walking starts, if before the door), `door_look`, `end_look`, `paper_z` (under a street that sits below the sidewalk), `sun_az`, `sun_el`, `windows` (landing windows per stage).

## Rules that cost a day each

- **Khronos PBR Neutral** for the view transform: AgX turns a sunset orange into beige.
- **`--strict` for every final render.** Flat fallback colours are the first thing that makes it look fake.
- **One render at a time.**
- **Asset paths move.** `assets.json` keeps absolute paths; `bkit` finds each file again under the asset folder when it was copied from a Mac to a PC.
- **Glass:** thin, Transparent mixed with Glossy by Fresnel, no refraction. Smooth shading on an unbevelled box turns glazing into lenses.
- **Poly Haven sets** (a row of shrubs, a heap of rocks) are split into single plants and rocks.
- **A Mix node clamps its factor:** turn `clamp_factor` off to add a sun disc or a halo over a sky.
- **Painted tile joints double up** once a slab is cut into real tiles for the film: drop the painted joints there.
- **Motion blur on thousands of moving parts eats memory:** `film.py` bakes the bevels into the meshes before keying; on an 8 GB card also use decimated copies of the heavy scanned trees.
- **A plan from a brochure or a listing stays with the person who brought it.** Never commit it, and never commit the downloaded assets.

## Credits

Third-party notices are in LICENSE. Materials, models and skies: Poly Haven and ambientCG, CC0, downloaded by `fetch_assets.py`. Fonts: Kalam, Architects Daughter and Inter (SIL OFL 1.1). Code: MIT, ecapri-dev (@0xKapri).
