"""Mi 30.12.2026 - "When 6 PLANETS look their BEST in 2027" (Raster 2x3, 8-s-Loop, Kalender-Variante).
Termine aus JPL Horizons (Tagesraster 2027, Abruf 25.12.2026): Venus groesste westl. Elongation 3./4.1. (47 Grad, 50 % beleuchtet),
Merkur oestl. Elongation 3.2. (18 Grad, 55 %), Jupiter-Opposition 10./11.2. (45", mag -2,6), Mars-Opposition 19./20.2. (13,8", mag -1,3),
Saturn-Opposition 18.10. (Ringe 16 Grad geoeffnet, mag 0,1), Uranus-Opposition 30.11. (mag 5,6).
    python make-w17-planets-2027-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gridkit import background, compose, label, run
from reelkit import body_sprite, paste_center
from skykit import XX, YY, sky, to_im

OUT = Path(__file__).resolve().parent
LOOP, CX, CY = 8.0, 250, 200
FACE = (-0.25, -0.2, 0.95)
EAST, WEST = (-1.0, 0.0, 0.02), (1.0, 0.0, 0.1)   # Halbphase: morgens Sonne links/unten (Osten), abends rechts/unten (Westen)
# Titel, Notiz, Art, Durchmesser, Licht, Schein, Ringneigung, Umdrehungen je Loop
CELLS = [("VENUS · early JAN", "before sunrise, southeast", "venus", 170, EAST, (255, 236, 190), None, 0),
         ("MERCURY · FEB 3", "after sunset, very low in the west", "mercury", 150, WEST, (210, 200, 190), None, 0),
         ("JUPITER · FEB 10-11", "up all night, at its biggest", "jupiter", 190, FACE, (255, 222, 170), None, 1),
         ("MARS · FEB 19-20", "up all night, bright orange", "mars", 170, FACE, (255, 120, 70), None, 1),
         ("SATURN · OCT 18", "up all night, rings opening up", "saturn", 125, (0.0, 0.0, 1.0), (240, 214, 150), 16, 0),
         ("URANUS · late NOV", "binoculars, near Aldebaran", "uranus", 150, FACE, (150, 225, 235), None, 0)]
N = 6 if "--preview" in sys.argv else 120
SPR = []
for title, note, kind, d, light, halo, ring, turns in CELLS:
    kw = {} if ring is None else dict(ring_tilt=ring)
    SPR.append([body_sprite(kind, d, lon0=(200 - 360 * j / N) % 360, light=light, **kw) for j in range(N if turns else 1)])


def cell(i, t):
    title, note, kind, d, light, halo, ring, turns = CELLS[i]
    low = (92, 62, 66) if i < 2 else (18, 26, 52)
    a = sky(t, LOOP, top=(5, 8, 20), low=low, dim=0.8)
    r = np.hypot(XX - CX, YY - CY)
    a += (np.exp(-np.clip(r - d * 0.46, 0, None) / 38) * (0.24 + 0.05 * math.sin(2 * math.pi * 2 * t / LOOP + i)))[..., None] * \
        np.array(halo, np.float32)
    im = to_im(a)
    paste_center(im, SPR[i][int(t / LOOP * len(SPR[i])) % len(SPR[i])], CX, CY + 5 * math.sin(2 * math.pi * t / LOOP + i))
    label(im, title, note, accent=i == 2)
    return im


BG = background(303, ["When 6 PLANETS look", "their BEST in 2027"], "6 PLANETS",
                "Northern mid-latitudes, local time · planets enlarged, not to scale · simulation",
                "Send this to your stargazing buddy", "Save it: your 2027 planet calendar")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


run("w17-planets-2027", OUT, frame, LOOP)
