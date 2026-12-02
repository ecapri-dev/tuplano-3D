"""The film of this design (SIMULAB ARQUI): the sketch on a desk, the build in 10 s, the wave into golden hour, the walk
along plan.py's FILM route. All of it lives in kit/filmkit.py; this file only points it at this folder.

Run (from the project folder):
  blender -b --factory-startup -P casas/<name>/film.py -- --res 1920x1080 --samples 96 --strict
          [--stills 0.4,6,11.8,16,22] [--no-render] [--step 3] [--from 0 --to 12]
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def _find_kit():
    for p in (os.environ.get("SIMULAB_ARQUI_KIT"), os.path.join(HERE, "..", "..", "kit"),
              os.path.join(os.path.expanduser("~"), ".claude", "skills", "simulab-arqui", "kit")):
        if p and os.path.exists(os.path.join(p, "filmkit.py")):
            return os.path.normpath(p)
    raise SystemExit("No encontré kit/filmkit.py de SIMULAB ARQUI: instala el skill o pon SIMULAB_ARQUI_KIT=<carpeta del skill>/kit")


_FILM = os.path.join(_find_kit(), "filmkit.py")
exec(compile(open(_FILM, encoding="utf-8").read(), _FILM, "exec"), {"__file__": _FILM, "__name__": "__main__", "HOUSE": HERE})
