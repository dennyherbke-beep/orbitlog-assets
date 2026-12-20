"""Mi 23.12.2026 - "Find the STAR for your AGE" (Raster 2x3, 8-s-Loop). Part 2 zu w16-light-age (4,3K, Rewatch, 20 Shares).
Licht, das heute ankommt, startete im Geburtsjahr. Entfernungen gerundet (Hipparcos/Gaia): Procyon 11,5 - Vega 25,0 -
Pollux 33,8 - Capella 42,9 - Castor 51 - Aldebaran ~66 Lj. Himmelslage 45 Grad N, 23.12.2026, Ortszeit.
    python make-w16-age-star-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

from PIL import ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import ACC, FG, f
from gridkit import CW, ST, background, compose, label, run
from skykit import glow, sky, star_altaz, to_im

OUT = Path(__file__).resolve().parent
LOOP, CX, CY = 8.0, 320, 205
W_, Y_, O_, B_ = (228, 236, 255), (255, 232, 180), (255, 186, 112), (185, 208, 255)
# Sterne (RA, Dekl, mag, Farbe) und Linien je Sternbild; Index 0 = Zielstern
CMI = ([(114.83, 5.22, 0.34, (255, 246, 225)), (111.79, 8.29, 2.9, B_)], [(0, 1)])
LYR = ([(279.23, 38.78, 0.03, B_), (281.08, 39.61, 4.0, W_), (281.19, 37.60, 4.3, W_), (282.52, 33.36, 3.5, W_),
        (284.74, 32.69, 3.2, W_), (283.63, 36.90, 4.3, O_)], [(0, 1), (0, 2), (1, 2), (2, 3), (3, 4), (4, 5), (5, 2)])
GEM_ = [(116.33, 28.03, 1.14, O_), (113.65, 31.89, 1.58, W_), (110.03, 21.98, 3.5, W_), (106.03, 20.57, 4.0, Y_),
        (99.43, 16.40, 1.93, W_), (100.98, 25.13, 3.0, Y_), (95.74, 22.51, 2.9, O_), (93.72, 22.51, 3.3, O_), (107.78, 30.25, 4.4, Y_)]
GEML = [(0, 2), (2, 3), (3, 4), (1, 8), (8, 5), (5, 6), (6, 7), (0, 1)]
SW = {0: 1, 1: 0}
CAS = ([GEM_[1], GEM_[0]] + GEM_[2:], [(SW.get(a, a), SW.get(b, b)) for a, b in GEML])
AUR = ([(79.17, 46.00, 0.08, Y_), (89.88, 44.95, 1.9, W_), (89.93, 37.21, 2.65, W_), (81.57, 28.61, 1.65, B_), (74.25, 33.17, 2.7, O_),
        (75.49, 43.82, 3.0, W_)], [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)])
TAU = ([(68.98, 16.51, 0.86, O_), (67.17, 15.87, 3.4, W_), (64.95, 15.63, 3.65, Y_), (65.73, 17.54, 3.8, Y_), (67.15, 19.18, 3.5, Y_),
        (81.57, 28.61, 1.65, B_), (84.41, 21.14, 3.0, B_)], [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (0, 6)])
# (Alter, Stern, Notiz, Sternbild, UTC-Zeit, px je Grad, Verschiebung des Zielsterns)
CELLS = [("AGE 11", "PROCYON", "9 PM, east", CMI, "2026-12-23 21:00", 16, (0, 12)),
         ("AGE 25", "VEGA", "6 PM, low northwest", LYR, "2026-12-23 18:00", 15, (25, 30)),
         ("AGE 34", "POLLUX", "9 PM, east, orange", (GEM_, GEML), "2026-12-23 21:00", 8, (-60, 45)),
         ("AGE 43", "CAPELLA", "9 PM, almost overhead", AUR, "2026-12-23 21:00", 8, (0, -50)),
         ("AGE 51", "CASTOR", "9 PM, right above Pollux", CAS, "2026-12-23 21:00", 8, (-60, 15)),
         ("AGE 66", "ALDEBARAN", "9 PM, high south, orange", TAU, "2026-12-23 21:00", 9, (20, 40))]


def project(con, when, px, off):
    """Himmelsorientierung wie beim Hinsehen (oben = Zenit), tangential um den Zielstern."""
    p = [star_altaz(s[0], s[1], when) for s in con[0]]
    a0, h0 = map(math.radians, p[0])
    out = []
    for az, alt in p:
        a, h = math.radians(az), math.radians(alt)
        c = math.sin(h0) * math.sin(h) + math.cos(h0) * math.cos(h) * math.cos(a - a0)
        out.append((CX + off[0] + math.degrees(math.cos(h) * math.sin(a - a0) / c) * px,
                    CY + off[1] - math.degrees((math.cos(h0) * math.sin(h) - math.sin(h0) * math.cos(h) * math.cos(a - a0)) / c) * px))
    return out, p[0]


PROJ = [project(c[3], c[4], c[5], c[6]) for c in CELLS]


def cell(i, t):
    age, name, note, con, _, _, _ = CELLS[i]
    pts = PROJ[i][0]
    a = sky(t, LOOP)
    im = to_im(a)
    d = ImageDraw.Draw(im)
    for p, q in con[1]:
        d.line([*pts[p], *pts[q]], fill=(88, 112, 168), width=2)
    import numpy as np
    a = np.asarray(im, np.float32).copy()
    for j, ((_, _, mag, col), (x, y)) in enumerate(zip(con[0], pts)):
        if j == 0:
            glow(a, x, y, 12 + 1.4 * math.sin(2 * math.pi * 3 * t / LOOP + i), col, strength=1.5, halo=0.45,
                 spikes=34 + 6 * math.sin(2 * math.pi * 2 * t / LOOP + i))
        else:
            glow(a, x, y, max(2.0, 5.2 - mag * 0.8), col, strength=1.3, halo=0.12)
    im = to_im(a)
    d = ImageDraw.Draw(im)
    x, y = pts[0]
    rr = 32 + 4 * math.sin(2 * math.pi * 2 * t / LOOP)
    d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=ACC, width=3)
    fo = f(26, bold=True)
    w = d.textlength(name, font=fo)
    tx = x + 46 if x + 46 + w < CW - 8 else x - 46 - w
    d.text((tx, y - 17), name, font=fo, fill=FG, **ST)
    label(im, age, note, accent=True)
    return im


BG = background(1123, ["Find the STAR", "for your AGE"], "your AGE",
                "Its light left about when you were born · Dec 23, 45° north, local time · simulation",
                "Send this to someone turning 25, 34 or 51", "Save it: more ages in the caption")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


if __name__ == "__main__":
    print([(c[1], [round(v) for v in p[1]]) for c, p in zip(CELLS, PROJ)])
    run("w16-age-star", OUT, frame, LOOP)
