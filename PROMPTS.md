# Prompts de SIMULAB ARQUI / SIMULAB ARQUI prompts

Cópialos en Claude Code en este orden y cambia lo que va entre [corchetes]. Uno por respuesta: revisa el resultado antes de seguir.
Paste them into Claude Code in this order and change what is in [brackets]. One per reply: check the result before moving on.

## 1. Si no tienes plano / If you have no plan

```
/simulab-arqui Dibuja el plano del lote para esta casa: [12 x 10 m, sala-comedor, cocina, 2 recámaras, 1 baño, un pasillo].
Agrega el patio de atrás: [alberca de 7 x 4.2 m, deck de madera junto a la recámara principal, camastros, huerto, columpio, casa del perro y cerca de madera alrededor del lote].
Dibújalo a escala, 1 px = 1 cm, en tinta sobre papel claro, con cotas, nombres de los cuartos y abatimiento de puertas.
Saca el dibujo de los mismos números que vas a usar para construir.
```

## 2. Léelo a números / Read it into numbers

```
/simulab-arqui Lee este plano a números antes de construir nada: [tu plano].
1. Encuentra la escala. Confía en las cotas, no en los pixeles.
2. Cada cuarto con sus esquinas en metros, cada muro con su espesor, cada puerta y ventana con su ancho y su alto.
3. Los muebles que dibuja el plano y dónde van.
4. Dime qué no cuadra.
```

## 3. Materiales reales / Real materials

```
/simulab-arqui Usa solo materiales CC0 escaneados: Poly Haven para texturas, modelos y el cielo HDRI, y ambientCG en 4K para pasto, tierra y piedra.
Los árboles, arbustos y el pasto tienen que ser modelos escaneados, no esferas ni conos.
Agrega a fetch_assets.py lo que falte y usa --strict: si falta un archivo, que el render falle en lugar de usar un color plano.
Dame la lista de cada material y de dónde sale.
```

## 4. Constrúyela como una obra / Build it like a builder

```
/simulab-arqui Construye la casa en Blender como un solo script de Python, en el orden de una obra mexicana:
[zapatas y cadena de desplante, castillos, muros de block hilada por hilada, dinteles y cadena de cerramiento, losa por tableros con pretil, tinaco, aplanados, pisos, ventanas y puertas, muebles, deck tabla por tabla, alberca, caminos, cerca tabla por tabla, jardín].
Cada pieza es su propio objeto y lleva su etapa, para que la película las haga volar por etapa.
Bisela las aristas para que la luz las agarre. Al final dime cuántas piezas hay por etapa.
```

## 5. Stills como crítico / Stills as a critic

```
/simulab-arqui Renderiza 4 vistas a 960x540 y 32 samples: [vista aérea, casa sin losa, patio con la alberca, sala].
Revísalas como crítico y haz una lista: proporciones, materiales, luz, lo que falta y lo que atraviesa otra cosa.
Corrige la lista con números en el script y vuelve a renderizar. Para cuando la lista quede vacía.
```

## 6. El boceto a color / The colour sketch

```
/simulab-arqui Haz el boceto con el que abre la película (kit/plan_render.py --house [casas/mi-casa]), desde la misma escena 3D:
1. Una planta cortada a 1.2 m del piso, vista desde arriba: el lote y 2 m de margen.
2. Que parezca dibujada a mano: muros rellenos en tinta, contornos con un poco de pulso, acuarela plana que deje ver el papel, sombras en lavado violeta con achurado suave y etiquetas con letra de mano.
3. Los árboles van encima tal como salen del render.
4. Guarda las capas del render para retocarlo sin volver a renderizar.
```

## 7. La película / The film

```
/simulab-arqui Haz la película (film.py), 33.8 s a 30 fps:
- Abre en el boceto sobre el escritorio, visto desde arriba. Medio segundo quieto.
- La cámara baja en espiral mientras las piezas vuelan por etapa al dibujo, cada una ya con su material final. Toda la casa se arma en 10 s.
- Escribe timeline.json con cada pieza que cae.
- En el 10.2 sale una ola del centro de la casa: el papel se vuelve terreno, el estudio se vuelve atardecer y se prenden las luces.
- En el 13.4 baja a la puerta principal y entra en el 17. Adentro camina a 1.3 m/s, a 1.6 m de altura, subiendo y bajando con cada paso, y enfoca lo que tiene enfrente.
- Sale por [el cancel al deck] en el 28.2 y termina frente a [la alberca].
- Nunca te quedes de frente a un muro liso de cerca.
```

## 8. La luz / The light

```
/simulab-arqui Mejora la luz antes de entrar a la casa:
- Mientras se arma: una luz cálida y baja desde el oeste sobre un estudio frío, para que las piezas y sus sombras resalten.
- Después de la ola: cielo de atardecer con el sol a 17 grados del horizonte, en la misma dirección que la luz del armado para que las sombras no brinquen.
- Fachadas doradas, sombras largas, un poco de bloom en ventanas y en las luces de la alberca. Sube la exposición adentro para compensar.
```

## 9. Render en la PC / Render on the PC

```
/simulab-arqui Prepárame el render en mi [PC con NVIDIA / Mac]: primero el boceto y 8 stills con tools/[render_pc.ps1 / render.sh] para revisarlos, y cuando te diga, la película completa y el MP4. Un render a la vez.
```

## 10. Revisa el video / Check the film

```
/simulab-arqui Revisa [mi_film.mp4] con ffmpeg: cuadros negros y cuadros congelados. Dime en qué segundo está cada uno y qué cuadro tengo que volver a renderizar.
```

## 11. Tu siguiente diseño / Your next design

```
/simulab-arqui Usa la Casa 1 como plantilla para [una barbería de 6 x 9 m con 3 sillas, recepción, baño y vitrina a la calle].
1. Copia casas/casa1 a ./casas/[barberia] y lee [mi plano] a números como en el paso 2. Dime qué no cuadra.
2. Cambia build.py: muros, vanos, etapas, muebles y entorno. De film.py cambia solo la ruta de la cámara y los tiempos de las etapas nuevas.
3. La ruta entra por [la puerta principal] y termina en [la vista que más vende].
4. Dame 8 stills para revisarla antes del video completo.
```

## Prompt maestro / Master prompt (EN)

```
/simulab-arqui Turn [my floor plan: photo, PDF or sketch] into a photoreal Blender film of the house building itself.
1. Read the plan into numbers first: scale from the dimension labels, every wall with its thickness, every door and window with width, sill and height, rooms and furniture in metres. Tell me what does not add up.
2. Pin the look with CC0 scanned assets only (Poly Haven textures, models and HDRI, ambientCG 4K for grass, soil and stone). Extend fetch_assets.py and render finals with --strict.
3. Build it like a builder in one Python script: footings, columns, block walls course by course, lintels and bond beam, slab, plaster, floors, windows, doors, furniture, garden. Every part its own object, tagged with its stage.
4. Render 4 views at 960x540, compare them like a critic, fix with numbers, repeat until the list is empty.
5. Draw the opening sketch from the same scene: a floor plan cut at 1.2 m, ink and watercolour on paper, hand-lettered labels.
6. Film it: open on the sketch on a desk, spiral down while the parts fly in by stage already in their final materials (10 s), then a wave turns the paper into the lot under a golden-hour sky, then walk in at eye height through the front door to the best view. Write timeline.json with every landing.
7. Render one frame at a time on one GPU, 8 stills first, then check the film for black and frozen frames.
One stage per reply.
```

## 12. Una plantilla nueva / A new template

```
/simulab-arqui Copia la plantilla [casas/cafeteria] a ./casas/[mi-local] y cambia solo plan.py para: [una panadería de 8 x 12 m con horno, vitrinas, mostrador y 4 mesas].
1. Primero los números: muros, vanos, cuartos y muebles en metros, y dime qué no cuadra.
2. Usa los muebles y el entorno que ya trae kit/arqui.py; si falta una pieza, agrégala al kit para reusarla.
3. Ruta de la cámara: de la calle a la puerta y a la vista final, sin pasar por muros (revísalo con --no-render).
4. Corre plan_labels.py y dame el comando para renderizar en mi PC con -House casas\[mi-local].
```
