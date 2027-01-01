"""Di 05.01.2027 - "Can't find the PLANETS? The MOON will POINT at them" (Raster 2x3, 8-s-Loop, Januar-Kalender).
Je Termin steht der Mond neben einem hellen Ziel. Richtung Mond -> Ziel und Mondphase aus JPL Horizons (Abruf 01.01.2027,
topozentrisch 45 N / 0 O, ephemeris.json; Gegenprobe 40 N / 90 W), Mond vergroessert, Abstaende nicht massstaeblich.
    python make-w18-moon-points-reel.py [--preview DIR]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import ACC, FG, f
from gridkit import CW, CH, ST, background, compose, label, run
from reelkit import body_sprite, paste_center
from skykit import XX, YY, glow, ground, sky, star_altaz, to_im

OUT = Path(__file__).resolve().parent
LOOP = 8.0
EPH = json.loads((OUT / "ephemeris.json").read_text(encoding="utf-8"))
MOON_D = 92
PLEI = [(56.75, 24.12, 4.2), (56.2, 24.3, 3.2), (57.3, 24.05, 3.3), (56.46, 24.37, 3.0), (56.58, 23.95, 3.0), (56.30, 24.47, 2.5), (57.30, 24.14, 2.2)]


def scene(name):
    """Einheitsvektor Mond -> Ziel (Bild: x rechts, y unten), Winkelabstand und Lichtvektor fuer die Mondphase."""
    e = EPH[name + "0"]
    (am, hm), (at, ht), (asn, hs) = (star_altaz(*e[k], e["utc"], lat=e["lat"], lon=e["lon"]) for k in ("moon", "target", "sun"))

    def rel(a, h):
        da, h0, h1 = math.radians(a - am), math.radians(hm), math.radians(h)
        x = math.cos(h1) * math.sin(da)
        y = math.cos(h0) * math.sin(h1) - math.sin(h0) * math.cos(h1) * math.cos(da)
        z = math.sin(h0) * math.sin(h1) + math.cos(h0) * math.cos(h1) * math.cos(da)
        n = math.hypot(x, y)
        return x / n, -y / n, math.degrees(math.atan2(n, z))
    ux, uy, sep = rel(at, ht)
    sx, sy, el = rel(asn, hs)
    return ux, uy, sep, (sx * math.sin(math.radians(el)), sy * math.sin(math.radians(el)), -math.cos(math.radians(el)))


# Ziel, Titel, Zeile, Farbe, Radius, Horizont, Morgenrot
CELLS = [("Saturn", "THU JAN 14 · 7 PM", "SATURN: the steady dot below it", (240, 214, 150), 8, None),
         ("Pleiades", "SUN JAN 17 · 9 PM", "PLEIADES: tiny cluster, upper left", (185, 208, 255), 0, None),
         ("Pollux", "THU JAN 21 · 9 PM", "POLLUX: a giant star, upper left", (255, 206, 150), 6.5, None),
         ("Jupiter", "SAT JAN 23 · 9 PM", "JUPITER: brilliant, close beside it", (255, 232, 200), 11, 296),
         ("Mars", "SUN JAN 24 · 9 PM", "MARS: the orange one, to the left", (255, 130, 80), 9, 296),
         ("Spica", "THU JAN 28 · 6 AM", "SPICA: blue-white star above it", (190, 210, 255), 6.5, None)]
SC = {c[0]: scene(c[0]) for c in CELLS}
SPR = {n: body_sprite("moon", MOON_D, lon0=180.0, light=s[3], tint=(1.5, 1.5, 1.46)) for n, s in SC.items()}


def cell(i, t):
    name, title, note, col, r, hor = CELLS[i]
    ux, uy, sep, _ = SC[name]
    dist = 88 + sep * 8
    cx, cy = CW / 2, 196 if hor is None else 186
    mx, my = cx - ux * dist / 2, cy - uy * dist / 2
    tx, ty = cx + ux * dist / 2, cy + uy * dist / 2
    a = sky(t, LOOP, low=(24, 32, 60), dim=0.55)
    a += (np.exp(-np.hypot(XX - mx, YY - my) / 52) * 0.30)[..., None] * np.array([226, 230, 240], np.float32)
    puls = 1 + 0.08 * math.sin(2 * math.pi * 2 * t / LOOP + i)
    if name == "Pleiades":
        for ra, de, rr in PLEI:                       # Bild leicht gedreht wie am Suedwesthimmel: Norden rechts oben
            x, y = -(ra - 56.78) * math.cos(math.radians(24.1)) * 52, -(de - 24.18) * 52
            w = math.radians(35)
            glow(a, tx + x * math.cos(w) - y * math.sin(w), ty + x * math.sin(w) + y * math.cos(w), rr * puls, col, strength=1.6, halo=0.4)
    else:
        glow(a, tx, ty, r * puls, col, strength=1.8, halo=0.5)
    im = to_im(ground(a, hor) if hor else a)
    paste_center(im, SPR[name], mx, my)
    d = ImageDraw.Draw(im)
    rr = 36 + 4 * math.sin(2 * math.pi * 2 * t / LOOP)
    d.ellipse([tx - rr, ty - rr, tx + rr, ty + rr], outline=ACC, width=3)
    u = (t / LOOP * 4) % 1                            # Lichtpunkte laufen vom Mond zum Ziel
    for k in range(3):
        s = (u + k / 3) % 1
        p0, p1 = MOON_D / 2 + 6, dist - 42
        if p1 > p0 + 6:
            x, y = mx + ux * (p0 + (p1 - p0) * s), my + uy * (p0 + (p1 - p0) * s)
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=ACC)
    label(im, title, note, accent=name == "Jupiter")
    return im


BG = background(311, ["Can't find the PLANETS?", "The MOON will POINT at them"], "POINT",
                "Local time, northern mid-latitudes · simulation, Moon drawn larger, gaps not to scale",
                "Send this to who always asks \"is that a star?\"", "Save it: 6 dates in January 2027")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


if __name__ == "__main__":
    print({n: tuple(round(v, 2) for v in s[:3]) for n, s in SC.items()})
    run("w18-moon-points", OUT, frame, LOOP)
