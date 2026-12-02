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

## 4 plantillas listas / 4 ready templates

**ES** · Cuatro diseños más, escritos solo como datos (`plan.py`) y construidos por el motor compartido `kit/arqui.py`. Cada uno trae su boceto, su película con su recorrido y su audio, igual que la Casa 1.

**EN** · Four more designs, written only as data (`plan.py`) and built by the shared engine `kit/arqui.py`. Each has its sketch, its film with its own walk and its sound, like Casa 1.

| Diseño / Design | Qué trae / What is in it | Película / Film |
|---|---|---|
| `casas/barberia` | Local de 6.5 x 11 m entre dos edificios: aparador con toldo, letrero iluminado, poste de barbero, piso de ajedrez, muro de ladrillo, 3 estaciones con espejo y silla de barbero, lavacabezas, recepción, baño, bodega y lavado. / A 6.5 x 11 m shop between two buildings: awning, lit sign, barber pole, checker floor, brick wall, 3 stations, shampoo station, reception. | ~27 s |
| `casas/cafeteria` | Café de 10 x 12 m con terraza de madera, sombrillas y luces colgantes: barra con vitrina de pan, máquina de espresso, menú de gis, mesa comunal, barra a la ventana, sala, cocina completa y jardín lateral. / A 10 x 12 m café with a deck terrace, umbrellas and festoon lights, a bar with a pastry case, espresso machine, chalk menu, kitchen and a side garden. | ~24 s |
| `casas/montana` | Cabaña de 12 x 8 m con techo de dos aguas de lámina sobre vigas a la vista, base de piedra y duela oscura, chimenea de piedra, estancia abierta al techo, deck con barandal de cable, fogata, pinos y un valle al frente. / A 12 x 8 m cabin: gable roof on exposed rafters, stone base and dark cladding, stone chimney, a living room open to the roof, deck, fire pit, pines and a valley. | ~25 s |
| `casas/plaza` | 5 locales de 6 x 10 m con portal: café, farmacia, papelería, florería y tienda, cada uno amueblado para su giro, letreros en el faldón, estacionamiento de 11 cajones con jacarandas. / Five 6 x 10 m shops under a portal (café, pharmacy, stationery, flowers, corner store), signs on the fascia, an 11-stall parking lot with jacarandas. | ~33 s |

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

# Una plantilla / A template: --house casas/barberia | casas/cafeteria | casas/montana | casas/plaza
bash ~/.claude/skills/simulab-arqui/tools/render.sh --house casas/barberia --stills 0.4,6,11.8,16,20,24
powershell -ExecutionPolicy Bypass -File "$HOME\.claude\skills\simulab-arqui\tools\render_pc.ps1" -House casas\barberia -Stills "0.4,6,11.8,16,20,24"
```

**ES** · La primera vez que corres una plantilla se bajan solo los modelos y texturas que le faltan (por ejemplo la silla de barbero o los pinos). / **EN** · The first run of a template downloads only the models and textures it is missing (the barber chair, the pines).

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
11. Un diseño nuevo es una copia de una plantilla con otro `plan.py`: solo números. / A new design is a copy of a template with a new `plan.py`: numbers only.

Todo el detalle está en [SKILL.md](SKILL.md). / The full detail is in [SKILL.md](SKILL.md).

## Qué trae / What is inside

| | |
|---|---|
| `casas/casa1/` | La Casa 1 + patio: `build.py`, `film.py`, `fetch_assets.py`, `plan_labels.py`, `draw_plan.py`. El ejemplo hecho a mano. / The hand-built example. |
| `casas/barberia`, `cafeteria`, `montana`, `plaza` | Las plantillas: un `plan.py` con todo el diseño en números; `build.py`, `film.py`, `plan_labels.py` y `fetch_assets.py` son iguales en las cuatro. / The templates: one `plan.py` each, the other files identical. |
| `kit/arqui.py` | El motor: de `plan.py` a la escena completa (estructura, techo plano o de dos aguas, fachada, pisos, vanos, una biblioteca de muebles, letreros 3D y el entorno). / The engine: from `plan.py` to the whole scene. |
| `kit/filmkit.py` | La película de cualquier plantilla, con su recorrido y lo que pisa cada paso. / The film of any template, with its walk and what each step lands on. |
| `kit/labels.py`, `kit/fetch.py` | Las etiquetas del boceto y la descarga de assets (solo lo que falte). / The sketch lettering and the asset download (only what is missing). |
| `kit/bkit.py` | Ayudas de Blender: Cycles, materiales escaneados, piezas y etapas. / Blender helpers: Cycles, scanned materials, parts and stages. |
| `kit/plan_render.py` | El boceto a color de cualquier diseño (`--house`). / The colour sketch of any design. |
| `kit/encode.py` | De cuadros a MP4 con el FFmpeg de Blender. / Frames to MP4 with Blender's FFmpeg. |
| `kit/audio.py` | El audio desde `timeline.json`: un golpe por pieza según su material, la ola, pasos, ambiente y piano original. / The soundtrack from `timeline.json`. |
| `tools/` | `render.sh` (Mac/Linux) y `render_pc.ps1` (Windows): boceto, película y MP4 en un comando. / Sketch, film and MP4 in one command. |

## Tu siguiente diseño / Your next design

**ES** · Copia la plantilla más parecida (por ejemplo `casas/cafeteria`) a `./casas/<nombre>` en tu proyecto y cambia solo `plan.py`: muros, vanos, cuartos, muebles, acabados, techo, entorno y la ruta de la cámara. Después corre todo con `--house ./casas/<nombre>`. La Casa 1 sigue siendo el ejemplo escrito a mano, pieza por pieza.

**EN** · Copy the closest template (for example `casas/cafeteria`) to `./casas/<name>` in your project and change only `plan.py`: walls, openings, rooms, furniture, finishes, roof, site and the camera route. Then run everything with `--house ./casas/<name>`. Casa 1 stays the hand-written example, part by part.

## Créditos / Credits

- Licencias de terceros en [LICENSE](LICENSE). / Third-party notices in LICENSE.
- Texturas, modelos y cielos: [Poly Haven](https://polyhaven.com) y [ambientCG](https://ambientcg.com), CC0. No vienen en el repo: los baja `fetch_assets.py`. / Not in the repo: `fetch_assets.py` downloads them.
- Fuentes / Fonts: Kalam, Architects Daughter e Inter, SIL OFL 1.1.
- Código / Code: MIT, [@0xKapri](https://x.com/0xKapri).
