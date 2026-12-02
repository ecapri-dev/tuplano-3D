#!/usr/bin/env bash
# SIMULAB ARQUI: boceto a color + película de un diseño (casas/casa1 por defecto) en Mac (Metal) o Linux (OptiX/CUDA).
# Córrelo desde la carpeta de tu proyecto: lo que sale queda en ./simulab-arqui-out/<diseño>/
#   bash ~/.claude/skills/simulab-arqui/tools/render.sh --stills 0.4,3,6,9.5,11.8,14.5,21,29   (prueba: boceto + 8 cuadros)
#   bash ~/.claude/skills/simulab-arqui/tools/render.sh                                         (la película completa)
# Opciones:
#   --house casas/casa1   la carpeta del diseño: primero se busca desde donde lo corres, luego dentro del skill
#   --samples 96  --res 1920x1080  --noblur  --fast  --stills 0.4,6,11.8
#   --assets /ruta/assets   usa una carpeta de texturas que ya tengas (si no, se bajan una vez a ~/.simulab-arqui/assets)
#   --out /ruta             dónde guardar todo (por defecto ./simulab-arqui-out)
#   --newplan   vuelve a renderizar el boceto desde cero
#   --redraw    vuelve a dibujar el boceto con las capas ya guardadas (segundos, sin render); con --planopts "--wash 0.5 --sat 1.4"
#   --extra "..."   opciones para la película, por ejemplo --extra "--sun_el 20 --sun 6.5" o --extra "--sky hdri"
# Una sola cosa a la vez: no corras dos renders en paralelo, la GPU se queda sin memoria.
set -u
SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HOUSE="casas/casa1"; SAMPLES=96; RES=1920x1080; ASSETS=""; OUT=""; NOBLUR=""; FAST=""; NEWPLAN=""; REDRAW=""
PLANOPTS=""; EXTRA=""; STILLS=""
while [ $# -gt 0 ]; do
  case "$1" in
    --house) HOUSE="$2"; shift 2 ;;
    --samples) SAMPLES="$2"; shift 2 ;;
    --res) RES="$2"; shift 2 ;;
    --assets) ASSETS="$2"; shift 2 ;;
    --out) OUT="$2"; shift 2 ;;
    --noblur) NOBLUR=1; shift ;;
    --fast) FAST=1; shift ;;
    --newplan) NEWPLAN=1; shift ;;
    --redraw) REDRAW=1; shift ;;
    --planopts) PLANOPTS="$2"; shift 2 ;;
    --extra) EXTRA="$2"; shift 2 ;;
    --stills) STILLS="$2"; shift 2 ;;
    *) echo "opción desconocida: $1"; exit 2 ;;
  esac
done
case "$HOUSE" in
  /*) HOUSE_DIR="$HOUSE" ;;
  *) if [ -f "$PWD/$HOUSE/build.py" ]; then HOUSE_DIR="$(cd "$PWD/$HOUSE" && pwd)"; else HOUSE_DIR="$SKILL/$HOUSE"; fi ;;
esac
[ -f "$HOUSE_DIR/build.py" ] || { echo "No encontré build.py en $HOUSE_DIR"; exit 1; }
NAME="$(basename "$HOUSE_DIR")"
OUT="${OUT:-$PWD/simulab-arqui-out}"
WORK="$OUT/$NAME"; FILM="$WORK/film"; LOGS="$OUT/logs"
mkdir -p "$FILM" "$LOGS"

# Blender: el de PATH o el de /Applications en Mac
B="$(command -v blender || true)"
[ -z "$B" ] && [ -x /Applications/Blender.app/Contents/MacOS/Blender ] && B=/Applications/Blender.app/Contents/MacOS/Blender
[ -z "$B" ] && { echo "No encontré Blender. Instala la 4.2 o más nueva desde https://www.blender.org/download/"; exit 1; }
echo "Blender: $B"; echo "Diseño: $HOUSE_DIR"; echo "Salida: $WORK"

[ -n "$ASSETS" ] && export SIMULAB_ARQUI_ASSETS="$ASSETS"
ASSET_DIR="${SIMULAB_ARQUI_ASSETS:-$HOME/.simulab-arqui/assets}"
export SIMULAB_ARQUI_OUT="$OUT"
export SIMULAB_ARQUI_KIT="$SKILL/kit"   # a design copied to your project finds this skill's kit
# En Mac, que no se duerma mientras corre (caffeinate se suelta solo al terminar este script)
command -v caffeinate >/dev/null 2>&1 && { caffeinate -dimsu -w $$ & }

# 1. Texturas y modelos CC0 de Poly Haven y ambientCG, solo si faltan (un diseño con plan.py revisa y baja solo lo suyo)
if [ -f "$HOUSE_DIR/plan.py" ] || [ ! -f "$ASSET_DIR/assets.json" ]; then
  echo "Revisando texturas y modelos en $ASSET_DIR (baja solo lo que falte; la primera vez ~1.1 GB)..."
  python3 "$HOUSE_DIR/fetch_assets.py" 2>&1 | tee "$LOGS/fetch.log" | grep -E "assets|model|texture|hdri|ambientcg|FAILED|done"
fi

# 2. El boceto a color
PLAN="$WORK/plano_dibujo.png"
SHOW="cycles device|plan:|cut:|veg:|washes|drawn plan|Error|Traceback"
PLAN_ARGS=(--house "$HOUSE_DIR" --plan_out "$PLAN")
[ -n "$PLANOPTS" ] && read -r -a _po <<< "$PLANOPTS" && PLAN_ARGS+=("${_po[@]}")
if [ -n "$REDRAW" ]; then
  echo "Redibujando el boceto con las capas guardadas..."
  "$B" -b --factory-startup -P "$SKILL/kit/plan_render.py" -- --redraw "${PLAN_ARGS[@]}" 2>&1 | tee "$LOGS/plan_redraw.log" | grep -E "$SHOW"
  [ -z "$STILLS" ] && { echo "Listo: revisa $PLAN"; exit 0; }
elif [ -n "$NEWPLAN" ] || [ ! -f "$PLAN" ]; then
  echo "Dibujando el boceto a color: dos renders cenitales y luego tinta y acuarela..."
  "$B" -b --factory-startup -P "$SKILL/kit/plan_render.py" -- --ppm 100 --samples 48 --strict --keep_passes 1 "${PLAN_ARGS[@]}" 2>&1 |
    tee "$LOGS/plan.log" | grep -E "$SHOW"
fi

# 3. La película
ARGS=(-b --factory-startup -P "$HOUSE_DIR/film.py" -- --res "$RES" --samples "$SAMPLES" --adaptive 0.02 --strict --plan "$PLAN" --out "$FILM")
[ -n "$NOBLUR" ] && ARGS+=(--noblur)
[ -n "$FAST" ] && ARGS+=(--fast)
[ -n "$EXTRA" ] && read -r -a _ex <<< "$EXTRA" && ARGS+=("${_ex[@]}")
[ -n "$STILLS" ] && ARGS+=(--stills "$STILLS" --tag _test)
echo "Renderizando: $RES, $SAMPLES samples${STILLS:+, solo $STILLS}"
"$B" "${ARGS[@]}" 2>&1 | tee "$LOGS/film.log" | grep -E "cycles device|walk:|set up in|still |Saved:|rendered in|Error|Traceback"
[ -n "$STILLS" ] && { echo "Listo: revisa $PLAN y $FILM/still_*_test.png"; exit 0; }

# 4. El MP4
MP4="$WORK/${NAME}_film.mp4"
"$B" -b --factory-startup -P "$SKILL/kit/encode.py" -- --frames "$FILM" --out "$MP4" 2>&1 | tee "$LOGS/encode.log" | grep -E "encoded|Error"
echo "Listo: $MP4 (y $FILM/timeline.json)"
