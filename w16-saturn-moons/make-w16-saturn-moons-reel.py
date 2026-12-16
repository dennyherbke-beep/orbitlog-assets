"""Woche 16, Fr 18.12.2026 - "What SATURN looks like from its MOONS" (Typ A, 8-s-Loop, 6 Felder).
Winkelgroesse = 2 x asin(60268 km / Bahnradius), NASA Planetary Fact Sheets. Monde in der Ringebene sehen die Ringe
als duenne Linie (Iapetus ~15 Grad geneigt). Titan: Saturn hinter dem Dunst nicht sichtbar (NASA/ESA Cassini-Huygens).
    python make-w16-saturn-moons-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm
from brandkit import f
from gridkit import CW, CH, ST, background, compose, label, run
from reelkit import body_sprite, paste_center

OUT = Path(__file__).resolve().parent
LOOP, PXDEG = 8.0, 8.0
CX, CY = 300, 190
RNG = np.random.default_rng(18)
MOONS = [("MIMAS", 185540, 1.3, "rings: just a thin line"), ("ENCELADUS", 238040, 1.3, "rings: just a thin line"),
         ("DIONE", 377420, 1.3, "rings: just a thin line"), ("RHEA", 527070, 1.5, "rings: just a thin line"),
         ("TITAN", 1221870, None, "you can't see Saturn: haze"), ("IAPETUS", 3560820, 14.0, "finally: tilted rings")]
ANG = [2 * math.degrees(math.asin(60268 / a)) for _, a, _, _ in MOONS]
SPR = [None if tilt is None else body_sprite("saturn", ANG[i] * PXDEG, lon0=180, light=(-0.6, -0.35, 0.7), ring_tilt=tilt)
       for i, (_, _, tilt, _) in enumerate(MOONS)]
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(0, CH)), int(RNG.integers(50, 190))) for _ in range(150)]
HILLS = [np.interp(np.arange(CW), np.linspace(0, CW, 128), fbm(60 + i, h=4, w=128, octaves=5, base=6, wrap=False)[0])
         for i in range(6)]
GROUND = [(150, 156, 166), (206, 214, 228), (140, 142, 150), (132, 134, 142), (112, 74, 34), (92, 76, 62)]
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)


def cell(i, t):
    name, _, tilt, note = MOONS[i]
    a = np.zeros((CH, CW, 3), np.float32) + np.array([3, 4, 10], np.float32)
    if tilt is None:                                                   # Titan: oranger Dunst
        k = np.clip(YY / CH, 0, 1)[..., None]
        a = np.array([150, 92, 34], np.float32) * (1 - k) + np.array([206, 140, 62], np.float32) * k
        cloud = fbm(91, CH, CW * 2, octaves=5, base=5, wrap=True)
        shift = int(t / LOOP * CW * 2) % (CW * 2)
        a = a * (0.86 + 0.28 * np.roll(cloud, shift, axis=1)[:, :CW, None])
    else:
        for j, (x, y, b) in enumerate(STARS):
            a[y, x] += b * (0.75 + 0.25 * math.sin(2 * math.pi * 2 * t / LOOP + j))
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if tilt is not None:
        paste_center(im, SPR[i], CX, CY + 3 * math.sin(2 * math.pi * t / LOOP))
    a = np.asarray(im, np.float32)
    prof = 292 + 34 * (HILLS[i] - 0.5)
    m = np.clip(YY - prof[None, :] + 1, 0, 1)[..., None]
    shade = 0.28 + 0.42 * np.exp(-np.clip(YY - prof[None, :], 0, None) / 14)[..., None]
    a = a * (1 - m) + np.array(GROUND[i], np.float32) * shade * m
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    r = max(2.0, 0.52 * PXDEG / 2)                                     # unser Vollmond im selben Massstab
    d.ellipse([34 - r, 262 - r, 34 + r, 262 + r], fill=(235, 236, 240))
    d.text((48, 250), "our Moon", font=f(17), fill=(232, 234, 240), **ST)
    wide = f"{ANG[i]:.0f}°" if ANG[i] >= 5 else f"{ANG[i]:.1f}°"
    label(im, name, note if tilt is None else f"{ANG[i] / 0.52:.0f}x as wide as our Moon", accent=tilt is None or name == "IAPETUS")
    if tilt is not None:
        d = ImageDraw.Draw(im)
        d.text((16, 76), note, font=f(19), fill=(206, 212, 226), **ST)
    return im


BG = background(232, ["What SATURN looks like", "from its MOONS"], "SATURN",
                "Same scale in every panel · simulation, colors approximated · Saturn map: NASA",
                "Send this to a Saturn fan", "Save it: most moons barely see the rings")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


print([(m[0], round(a, 1), round(a / 0.52)) for m, a in zip(MOONS, ANG)])
run("w16-saturn-moons", OUT, frame, LOOP)
