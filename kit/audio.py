"""SIMULAB ARQUI: the soundtrack of a film, made from its timeline.json. No samples, no downloads: everything is
synthesised with numpy, so it never needs a licence.

  - every part that lands clicks into place like a plastic brick (--style real: a hit per real material),
    thinned when hundreds land at once so the build sounds busy but never like static
  - a soft whoosh grows with the number of parts in the air
  - the wave: a swell and a low boom; then an evening ambience (a little wind and crickets)
  - footsteps on every step of the walk: stone outside, tile inside, wood on the deck
  - calm piano music (an original progression in C major, soft pad, long reverb) under everything
  - mixed and normalised to -14 LUFS with ffmpeg, then muxed onto the video without touching the picture

Run (needs numpy and ffmpeg on PATH):
  python3 kit/audio.py --video film.mp4 --timeline film/timeline.json --out film_audio.mp4 [--music 1.0] [--sfx 1.0]
  [--seed 7] [--wav only_audio.wav]
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

SR = 48000

# which sound each build stage makes
MATERIAL = {
    "footings": "stone", "plinth": "stone", "slab_floor": "stone", "castillos": "stone", "cadena": "stone",
    "lintels": "stone", "blocks": "block", "plaster": "soft", "ceiling_skin": "soft", "ceiling": "soft",
    "floor": "tile", "pavers": "tile", "coping": "tile", "steps": "tile", "path": "tile", "pool": "tile",
    "windows": "glass", "doors": "wood", "deck": "wood", "deck_frame": "wood", "fence": "wood", "builtin": "wood",
    "furniture": "wood", "beds": "soft", "rug": "soft", "decor": "wood", "loungers": "wood", "outdoor": "wood",
    "swing": "metal", "doghouse": "wood", "veggies": "plant", "water": "water", "roof": "stone",
    "parapet": "stone", "roof_items": "metal",
    # the stages of the designs built with kit/arqui.py
    "street": "stone", "sidewalk": "stone", "parking": "stone", "stalls": "soft", "portal": "stone", "portal_floor": "tile",
    "portal_roof": "stone", "veneer": "stone", "cladding": "wood", "rafters": "wood", "roof_deck": "wood", "gable": "wood",
    "railing": "wood", "signs": "metal", "awning": "soft", "planters": "stone", "umbrellas": "soft", "lights_ext": "metal",
    "firepit": "stone", "barda": "block",
}


def env(n, attack, decay):
    t = np.arange(n) / SR
    e = np.exp(-t / max(decay, 1e-4))
    a = max(1, int(attack * SR))
    e[:a] *= np.linspace(0, 1, a)
    return e


def bandnoise(n, lo, hi, rng):
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    y = np.fft.irfft(spec, n)
    return y / (np.abs(y).max() + 1e-9)


STYLE = "lego"  # lego: every part clicks into place like a plastic brick; real: a sound per real material


def lego(material, size, rng):
    """a plastic brick snapping on: a light contact, then the snap 10-25 ms later, and a short hollow ring"""
    s = float(np.clip(size, 0.05, 3.0))
    n = int(SR * 0.09)
    t = np.arange(n) / SR
    # bigger parts ring lower; each material gets its own small pitch range so the build still has colour
    base = {"block": 1250, "stone": 1000, "tile": 1550, "wood": 1150, "glass": 1900, "metal": 1700,
            "plant": 1400, "soft": 1100, "water": 1300}.get(material, 1250)
    f0 = base / (0.75 + 0.35 * min(s, 2.0)) * rng.uniform(0.9, 1.12)
    gap = rng.uniform(0.010, 0.024)
    contact = bandnoise(n, 2500, 9000, rng) * env(n, 0.0003, 0.0025) * 0.45
    snap = np.zeros(n)
    k = int(gap * SR)
    m = n - k
    snap[k:] = bandnoise(m, 3000, 11000, rng) * env(m, 0.0002, 0.0035)
    ring = np.zeros(n)
    tt = t[:m]
    ring[k:] = (np.sin(2 * np.pi * f0 * tt) + 0.5 * np.sin(2 * np.pi * 2.31 * f0 * tt)) * env(m, 0.0005, 0.016)
    thock = np.zeros(n)
    thock[k:] = np.sin(2 * np.pi * rng.uniform(320, 420) * tt) * env(m, 0.0008, 0.010) * min(1.0, 0.4 + 0.4 * s)
    return (contact + snap * 0.9 + ring * 0.55 + thock * 0.5) * 0.8


def hit(material, size, rng):
    """one landing, ~0.05-0.4 s"""
    if STYLE == "lego":
        return lego(material, size, rng)
    s = float(np.clip(size, 0.05, 3.0))
    if material in ("block", "stone"):
        n = int(SR * 0.18)
        f0 = (150 if material == "block" else 110) * (1.6 - 0.35 * min(s, 1.5)) * rng.uniform(0.9, 1.1)
        t = np.arange(n) / SR
        body = np.sin(2 * np.pi * f0 * t) * env(n, 0.002, 0.045)
        click = bandnoise(n, 900, 4000, rng) * env(n, 0.0005, 0.008) * 0.5
        return (body + click) * 0.9
    if material == "wood":
        n = int(SR * 0.16)
        f0 = rng.uniform(420, 720) / (0.8 + 0.3 * min(s, 1.5))
        t = np.arange(n) / SR
        body = (np.sin(2 * np.pi * f0 * t) + 0.4 * np.sin(2 * np.pi * 2.7 * f0 * t)) * env(n, 0.001, 0.035)
        click = bandnoise(n, 1500, 6000, rng) * env(n, 0.0005, 0.005) * 0.4
        return (body + click) * 0.7
    if material == "tile":
        n = int(SR * 0.12)
        t = np.arange(n) / SR
        f0 = rng.uniform(900, 1500)
        body = np.sin(2 * np.pi * f0 * t) * env(n, 0.0008, 0.02) + bandnoise(n, 2000, 7000, rng) * env(n, 0.0005, 0.006) * 0.6
        return body * 0.55
    if material == "glass":
        n = int(SR * 0.4)
        t = np.arange(n) / SR
        f0 = rng.uniform(2200, 3400)
        body = sum(np.sin(2 * np.pi * f0 * k * t) / k ** 1.5 for k in (1, 2.4, 3.9)) * env(n, 0.0005, 0.12)
        return body * 0.35
    if material == "metal":
        n = int(SR * 0.35)
        t = np.arange(n) / SR
        f0 = rng.uniform(600, 1100)
        body = sum(np.sin(2 * np.pi * f0 * k * t) for k in (1, 2.76, 5.4)) * env(n, 0.0008, 0.09) / 3
        return body * 0.45
    if material == "plant":
        n = int(SR * 0.2)
        return bandnoise(n, 1500, 7000, rng) * env(n, 0.01, 0.06) * 0.35
    if material == "water":
        n = int(SR * 0.8)
        t = np.arange(n) / SR
        sweep = np.sin(2 * np.pi * (300 + 900 * t) * t) * env(n, 0.02, 0.25) * 0.3
        return sweep + bandnoise(n, 300, 3000, rng) * env(n, 0.03, 0.3) * 0.4
    n = int(SR * 0.12)  # soft
    return bandnoise(n, 150, 1200, rng) * env(n, 0.002, 0.03) * 0.5


def add(buf, sig, t0, gain=1.0):
    i = int(t0 * SR)
    if i >= len(buf) or i + len(sig) <= 0:
        return
    j = min(len(buf), i + len(sig))
    k0 = max(0, -i)
    buf[max(i, 0):j] += sig[k0:j - i] * gain


def reverb(x, seconds=2.6, mix=0.35, rng=None):
    rng = rng or np.random.default_rng(1)
    n = int(SR * seconds)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 6.9 / seconds)
    ir[:int(SR * 0.012)] = 0
    ir /= np.sqrt((ir ** 2).sum())
    m = len(x) + n
    size = 1 << (m - 1).bit_length()
    wet = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), size)[:len(x)]
    return x * (1 - mix) + wet * mix


def piano(freq, dur, vel, rng):
    n = int(SR * dur)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for k, a in ((1, 1.0), (2, 0.45), (3, 0.22), (4, 0.12), (5, 0.06)):
        fk = freq * k * (1 + 0.0004 * k * k)  # a touch of string stiffness
        y += a * np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28)) * np.exp(-t * (0.9 + 0.55 * k))
    y *= env(n, 0.004, 9.0)
    y[: int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))
    return y * vel


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def music(dur, rng):
    """an original, slow, sparse piano piece in C major (about 66 BPM), with a soft pad"""
    out = np.zeros(int(SR * (dur + 6)))
    beat = 60 / 66
    # four bars per chord: Fmaj7, C/E, Am7, G6sus (written for this film)
    chords = [[53, 57, 60, 64], [52, 55, 60, 67], [45, 57, 60, 64], [43, 55, 62, 64]]
    scale = [60, 62, 64, 67, 69, 72, 74, 76, 79]
    t, bar = 0.0, 0
    motif = [0, 2, 4, 3, 2, 4, 5, 4]
    while t < dur + 2:
        ch = chords[(bar // 2) % len(chords)]
        add(out, piano(midi(ch[0]) , 6.0, 0.30, rng), t)  # bass note on the bar
        add(out, piano(midi(ch[1]), 5.0, 0.16, rng), t + beat * 0.02)
        for i in range(4):  # a quiet broken chord
            if rng.random() < 0.75:
                add(out, piano(midi(ch[(i + 1) % 4] + 12), 3.5, 0.10 + 0.04 * rng.random(), rng), t + beat * i + rng.uniform(-0.02, 0.02))
        if bar % 2 == 1 or rng.random() < 0.5:  # the melody comes and goes
            for i in range(rng.integers(2, 5)):
                note = scale[(motif[(bar * 3 + i) % len(motif)] + rng.integers(0, 2)) % len(scale)]
                add(out, piano(midi(note + 12), 3.0, 0.13, rng), t + beat * (i * 1.5 + 0.5))
        # pad: the chord held softly
        n = int(SR * beat * 4.4)
        tt = np.arange(n) / SR
        pad = sum(np.sin(2 * np.pi * midi(m) * tt) + 0.3 * np.sin(2 * np.pi * midi(m) * 2.003 * tt) for m in ch[1:])
        pad *= np.minimum(1, tt / 1.2) * np.minimum(1, (n / SR - tt) / 1.2) * 0.022
        add(out, pad, t)
        t += beat * 4
        bar += 1
    out = reverb(out, 3.2, 0.45, rng)
    out = out[: int(SR * dur)]
    fade = int(SR * 2.5)
    out[-fade:] *= np.linspace(1, 0, fade)
    out[: int(SR * 1.0)] *= np.linspace(0, 1, int(SR * 1.0))
    return out


def sfx(tl, dur, rng):
    out = np.zeros(int(SR * (dur + 2)))
    parts = sorted(tl["parts"], key=lambda p: p["t"])
    # thin the landings: at most ~45 hits a second per material, louder where they are fewer
    slot, seen = 1 / 45.0, {}
    for p in parts:
        mat = MATERIAL.get(p["stage"], "soft")
        key = (mat, int(p["t"] / slot))
        seen[key] = seen.get(key, 0) + 1
    used = {}
    for p in parts:
        mat = MATERIAL.get(p["stage"], "soft")
        key = (mat, int(p["t"] / slot))
        n = seen[key]
        used[key] = used.get(key, 0) + 1
        if used[key] > 2:  # two per slot is plenty
            continue
        g = 0.55 / np.sqrt(min(n, 2)) * rng.uniform(0.7, 1.0)
        add(out, hit(mat, p.get("size", 0.5), rng), p["t"] + rng.uniform(-0.004, 0.004), g)
    # the air: a whoosh that follows the number of parts in flight
    nt = int(SR * dur)
    fl = np.zeros(int(dur * 100) + 1)
    for p in parts:
        a, b = int(p.get("launch", p["t"] - 0.5) * 100), int(p["t"] * 100)
        fl[max(a, 0):max(b, 0)] += 1
    fl = np.convolve(fl / (fl.max() + 1e-9), np.ones(15) / 15, mode="same")
    air = bandnoise(nt, 300, 2500, rng) * np.interp(np.arange(nt) / SR, np.arange(len(fl)) / 100, fl) * 0.10
    out[:nt] += air
    T = tl["T"]
    # the wave: a swell into a low boom, then the evening
    w = T["wave"]
    n = int(SR * 2.2)
    tt = np.arange(n) / SR
    swell = bandnoise(n, 500, 7000, rng) * (tt / tt[-1]) ** 2 * 0.35
    add(out, swell, w - 1.6)
    n = int(SR * 2.5)
    tt = np.arange(n) / SR
    boom = np.sin(2 * np.pi * (55 + 25 * np.exp(-tt * 6)) * tt) * env(n, 0.01, 0.7) * 0.7
    add(out, boom, w + 0.55)
    n = nt - int(SR * (w + 0.6))
    if n > 0:  # evening: a little wind and crickets, fading in
        tt = np.arange(n) / SR
        wind = bandnoise(n, 120, 900, rng) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * tt)) * 0.05
        crick = np.zeros(n)
        for c in np.arange(0.3, n / SR, 0.9):
            if rng.random() < 0.8:
                m = int(SR * 0.12)
                ct = np.arange(m) / SR
                chirp = np.sin(2 * np.pi * rng.uniform(4300, 4700) * ct) * (np.sin(2 * np.pi * 30 * ct) > 0) * env(m, 0.005, 0.05)
                i = int(c * SR)
                crick[i:i + m] += chirp[: max(0, min(m, n - i))] * 0.035
        amb = (wind + crick) * np.minimum(1, tt / 2.0)
        # quieter indoors (between the door and the deck)
        inside = (tt + w + 0.6 > T["door"]) & (tt + w + 0.6 < T["deck"])
        amb[inside] *= 0.35
        out[int(SR * (w + 0.6)):int(SR * (w + 0.6)) + n] += amb
    # footsteps: what each step lands on (timeline "surfaces"), else stone path outside, tile inside, wood on the deck
    surf = tl.get("surfaces") or []
    for i, ts in enumerate(tl.get("steps", [])):
        mat = surf[i] if i < len(surf) else ("tile" if T["door"] <= ts < T["deck"] else ("wood" if ts >= T["deck"] else "stone"))
        if mat in ("gravel", "grass"):  # a crunch or a soft brush, no hard thump
            n = int(SR * 0.22)
            tt = np.arange(n) / SR
            crunch = bandnoise(n, 900 if mat == "gravel" else 300, 6000 if mat == "gravel" else 2500, rng) * env(n, 0.004, 0.07 if mat == "gravel" else 0.05)
            add(out, crunch * (0.35 if mat == "gravel" else 0.2) * (1.0 if i % 2 else 0.85), ts)
            continue
        n = int(SR * 0.16)
        tt = np.arange(n) / SR
        thump = np.sin(2 * np.pi * 85 * tt) * env(n, 0.003, 0.03) * 0.6
        scuff = bandnoise(n, 400 if mat != "tile" else 1200, 3500 if mat != "tile" else 6000, rng) * env(n, 0.002, 0.02 if mat == "tile" else 0.035)
        add(out, (thump + scuff * 0.5) * (0.5 if i % 2 else 0.42), ts)
        if mat == "wood":  # the deck boards answer a little
            n2 = int(SR * 0.1)
            t2 = np.arange(n2) / SR
            add(out, np.sin(2 * np.pi * rng.uniform(380, 460) * t2) * env(n2, 0.002, 0.03) * 0.12, ts)
    return reverb(out, 1.1, 0.18, rng)[: nt]


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    st = np.stack([x, x], axis=1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--video", required=True)
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--music", type=float, default=1.0, help="music level (0 = none)")
    ap.add_argument("--sfx", type=float, default=1.0, help="sound effects level")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--style", choices=("lego", "real"), default="lego", help="lego: plastic brick clicks; real: real materials")
    ap.add_argument("--wav", help="also keep the mixed audio as a WAV here")
    a = ap.parse_args()
    global STYLE
    STYLE = a.style
    tl = json.load(open(a.timeline, encoding="utf-8"))
    dur = float(tl["duration"])
    rng = np.random.default_rng(a.seed)
    fx = sfx(tl, dur, rng)
    mu = music(dur, np.random.default_rng(a.seed + 1))
    fx /= np.abs(fx).max() + 1e-9
    mu /= np.abs(mu).max() + 1e-9
    mix = fx * 0.8 * a.sfx + mu * 0.32 * a.music
    mix /= np.abs(mix).max() + 1e-9
    tmp = tempfile.mkdtemp()
    raw = os.path.join(tmp, "mix.wav")
    write_wav(raw, mix * 0.9)
    if a.wav:
        write_wav(a.wav, mix * 0.9)
    # two-pass loudnorm: measure, then apply linearly so the dynamics stay as mixed
    meas = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "loudnorm=I=-14:TP=-1:LRA=20:print_format=json",
                           "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    ln = ("loudnorm=I=-14:TP=-1:LRA=20:linear=true:measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:"
          "measured_thresh={input_thresh}:offset={target_offset}").format(**m)
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", a.video, "-i", raw, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
           "-af", ln, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", a.out]
    subprocess.run(cmd, check=True)
    print("audio ->", a.out, flush=True)


if __name__ == "__main__":
    sys.exit(main())
