# SIMULAB ARQUI

**ES** · Un skill de Claude Code que convierte el plano de una casa (o de una barbería, un café o una plaza) en una película de Blender: la obra se arma sola, pieza por pieza, encima de un boceto a color de su propio plano; después cae el atardecer y la cámara entra caminando. Cada block, loseta, tabla y mueble es su propio objeto, con materiales escaneados CC0.

**EN** · A Claude Code skill that turns the floor plan of a house (or a barbershop, a café or a plaza) into a Blender film: the building assembles itself, part by part, on a hand-drawn colour sketch of its own plan; then golden hour comes on and the camera walks in. Every block, tile, board and piece of furniture is its own object, with scanned CC0 materials.

![Casa 1 + patio: el boceto a color y la obra armándose encima / the colour sketch and the build landing on it](docs/hero.gif)

| Boceto / Sketch | Atardecer / Golden hour | Adentro / Inside |
|---|---|---|
| ![Boceto a color](docs/boceto.jpg) | ![Atardecer](docs/atardecer.jpg) | ![Adentro](docs/interior.jpg) |

## La Casa 1 + patio / Casa 1 + patio

**ES** · El ejemplo y la plantilla: una casa de 12 x 10 m (2 recámaras, 1 baño) en un lote de 19 x 29.5 m con alberca de 7 x 4.2 m, deck, huerto, columpio, casa del perro y cerca de madera. 4,748 piezas: 1,772 blocks hilada por hilada, 544 piezas de piso y 845 tablas de la cerca. La película dura 33.8 s a 30 fps: el boceto, el armado en 10 s con los materiales finales, la ola que vuelve el papel terreno, el atardecer y el recorrido de la puerta a la alberca.

**EN** · The example and the template: a 12 x 10 m house (2 bedrooms, 1 bath) on a 19 x 29.5 m lot with a 7 x 4.2 m pool, a deck, a vegetable patch, a swing, a doghouse and a wooden fence. 4,748 parts: 1,772 blocks course by course, 544 floor pieces and 845 fence pickets. The film runs 33.8 s at 30 fps: the sketch, the build in 10 s in final materials, the wave that turns paper into ground, golden hour and the walk from the door to the pool.

![Antes y ahora: la primera versión en barro blanco y la actual / Before and now: the first version in white clay and the current one](docs/antes-y-despues.jpg)

## Instalar / Install

```
npx skills add ecapri-dev/tuplano-3D -g -a claude-code
pip install -r ~/.claude/skills/simulab-arqui/requirements.txt
python3 ~/.claude/skills/simulab-arqui/casas/casa1/fetch_assets.py
```

**ES** · Necesitas Blender 4.2 o más nuevo (probado en 5.3), Python 3 y una GPU (Apple Silicon o NVIDIA). `ffmpeg` solo para cortar clips. La última línea baja una vez las texturas, modelos y el cielo (unos 1.1 GB, CC0) a `~/.simulab-arqui/assets`.

**EN** · You need Blender 4.2 or newer (tested on 5.3), Python 3 and a GPU (Apple Silicon or NVIDIA). `ffmpeg` only to cut clips. The last line downloads the textures, models and sky once (about 1.1 GB, CC0) into `~/.simulab-arqui/assets`.

## Usar / Use

Pídelo con tus palabras en Claude Code / Ask in plain words in Claude Code:

> /simulab-arqui Convierte este plano en una casa 3D que se arma sola y llévame adentro: [foto o PDF del plano].

> /simulab-arqui Usa la Casa 1 como plantilla para una barbería de 6 x 9 m con 3 sillas, recepción, baño y vitrina a la calle.

> /simulab-arqui Turn this floor plan into a film of the house building itself and walk me through it: [plan.pdf].

Los prompts paso a paso están en [PROMPTS.md](PROMPTS.md). / Step-by-step prompts are in [PROMPTS.md](PROMPTS.md).

## Renderizar / Render

Desde la carpeta de tu proyecto / From your project folder:

```
# Mac / Linux
bash ~/.claude/skills/simulab-arqui/tools/render.sh --stills 0.4,3,6,9.5,11.8,14.5,21,29   # prueba: boceto + 8 cuadros / test
bash ~/.claude/skills/simulab-arqui/tools/render.sh                                         # película completa / full film

# Windows + NVIDIA
powershell -ExecutionPolicy Bypass -File "$HOME\.claude\skills\simulab-arqui\tools\render_pc.ps1" -Stills "0.4,3,6,9.5,11.8,14.5,21,29"
powershell -ExecutionPolicy Bypass -File "$HOME\.claude\skills\simulab-arqui\tools\render_pc.ps1"
```

**ES** · Todo sale en `./simulab-arqui-out/<diseño>/`: el boceto (`plano_dibujo.png`), los cuadros, `timeline.json` y el MP4. Si lo detienes, sigue donde iba. Un render a la vez: dos al mismo tiempo dejan a la GPU sin memoria. Para retocar el boceto en segundos sin volver a renderizar: `--redraw --planopts "--wash 0.5 --sat 1.4 --shadow 0.6"` (en Windows, `-Redraw -PlanOpts "..."`).

**EN** · Everything lands in `./simulab-arqui-out/<design>/`: the sketch (`plano_dibujo.png`), the frames, `timeline.json` and the MP4. Stop it any time and it resumes. One render at a time: two at once run the GPU out of memory. To restyle the sketch in seconds without rendering again: `--redraw --planopts "--wash 0.5 --sat 1.4 --shadow 0.6"` (on Windows, `-Redraw -PlanOpts "..."`).

## El método en 11 pasos / The method in 11 steps

1. Primero los números: escala por las cotas, muros, vanos, cuartos y muebles en metros. / Numbers first: scale from the dimension labels, walls, openings, rooms and furniture in metres.
2. Materiales escaneados CC0 o nada, con `--strict`. / Scanned CC0 materials or nothing, with `--strict`.
3. Constrúyela como una obra: cada pieza su propio objeto, con su etapa. / Build it like a builder: every part its own object, tagged with its stage.
4. Stills chicos y una lista de crítico hasta que quede vacía. / Small stills and a critic's list until it is empty.
5. El boceto a color sale de la misma escena: planta cortada a 1.2 m, tinta y acuarela. / The colour sketch comes from the same scene: a plan cut at 1.2 m, ink and watercolour.
6. La película: armado en 10 s, la ola, la caminata a la altura de los ojos. / The film: build in 10 s, the wave, the walk at eye height.
7. La luz vende: luz cálida baja al armar y atardecer después de la ola. / Light sells it: a warm low key while it builds, golden hour after the wave.
8. Stills o vista rápida antes del video largo. / Stills or a quick preview before the long render.
9. Un render a la vez, en una sola GPU. / One render at a time, on one GPU.
10. Revisa el video con ffmpeg: sin cuadros negros ni congelados. / Check the film with ffmpeg: no black or frozen frames.
11. Un diseño nuevo es una copia de `casas/casa1` con otro `build.py`. / A new design is a copy of `casas/casa1` with a new `build.py`.

Todo el detalle está en [SKILL.md](SKILL.md). / The full detail is in [SKILL.md](SKILL.md).

## Qué trae / What is inside

| | |
|---|---|
| `casas/casa1/` | La Casa 1 + patio: `build.py`, `film.py`, `fetch_assets.py`, `plan_labels.py`, `draw_plan.py`. La plantilla. / The example and the template. |
| `kit/bkit.py` | Ayudas de Blender: Cycles, materiales escaneados, piezas y etapas. / Blender helpers: Cycles, scanned materials, parts and stages. |
| `kit/plan_render.py` | El boceto a color de cualquier diseño (`--house`). / The colour sketch of any design. |
| `kit/encode.py` | De cuadros a MP4 con el FFmpeg de Blender. / Frames to MP4 with Blender's FFmpeg. |
| `kit/audio.py` | El audio desde `timeline.json`: un golpe por pieza según su material, la ola, pasos, ambiente y piano original. / The soundtrack from `timeline.json`. |
| `tools/` | `render.sh` (Mac/Linux) y `render_pc.ps1` (Windows): boceto, película y MP4 en un comando. / Sketch, film and MP4 in one command. |

## Tu siguiente diseño / Your next design

**ES** · Copia `casas/casa1` a `./casas/<nombre>` en tu proyecto, cambia `build.py` (muros, vanos, cuartos, etapas, muebles y entorno) y las etiquetas en `plan_labels.py`. De `film.py` solo cambias la ruta de la cámara. Después corre todo con `--house ./casas/<nombre>`.

**EN** · Copy `casas/casa1` to `./casas/<name>` in your project, change `build.py` (walls, openings, rooms, stages, furniture and site) and the labels in `plan_labels.py`. In `film.py` change only the camera route. Then run everything with `--house ./casas/<name>`.

## Créditos / Credits

- Licencias de terceros en [LICENSE](LICENSE). / Third-party notices in LICENSE.
- Texturas, modelos y cielos: [Poly Haven](https://polyhaven.com) y [ambientCG](https://ambientcg.com), CC0. No vienen en el repo: los baja `fetch_assets.py`. / Not in the repo: `fetch_assets.py` downloads them.
- Fuentes / Fonts: Kalam, Architects Daughter e Inter, SIL OFL 1.1.
- Código / Code: MIT, [@0xKapri](https://x.com/0xKapri).
