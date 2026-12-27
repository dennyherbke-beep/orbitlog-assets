"""Fr 01.01.2027 - "6 NIGHTS, 6 SIGHTS: the first week of 2027" (Raster 2x3, 8-s-Loop, Wochenkalender).
Variante des Winners w16-jan-dates (30K): je Abend/Morgen genau ein Ziel mit Uhrzeit und Richtung, Start heute Abend.
Positionen fuer 45 Grad N, 0 Grad Laenge, Ortszeit = UTC: JPL Horizons (Abruf 27.12.2026), Sterne J2000 mit eigener
Hoehe/Azimut-Rechnung. Mond am 04.01. 06:00 ~10 % beleuchtet, 12 Grad unter Venus.
    python make-w17-first-week-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import ACC, FG, f
from gridkit import CW, CH, ST, background, compose, label, run
from reelkit import body_sprite, paste_center
from skykit import XX, YY, cached, glow, ground, meteor_set, meteors, radec, sky, star_altaz, to_im

OUT = Path(__file__).resolve().parent
LOOP, HOR = 8.0, 298
CODES = {"Jupiter": "599", "Mars": "499", "Saturn": "699", "Venus": "299", "Moon": "301"}
SITE = dict(COORD_TYPE="'GEODETIC'", SITE_COORD="'0,45,0'")
EPH = cached(OUT / "ephemeris.json", lambda: {n: {r[0]: r[1:] for r in radec(c, "2027-01-01", "2027-01-05", "1h", center="coord@399", **SITE)}
                                              for n, c in CODES.items()})
STAR = {"Regulus": (152.09, 11.97), "Antares": (247.35, -26.43)}


def altaz(name, day, hour):
    w = f"2027-01-{day:02d} {hour:02d}:00"
    ra, de = STAR.get(name) or EPH[name][f"2027-Jan-{day:02d} {hour:02d}:00"]
    return star_altaz(ra, de, w)


def xy(name, day, hour, center, px):
    az, alt = altaz(name, day, hour)
    return CW / 2 + ((az - center + 180) % 360 - 180) * px, HOR - alt * px


def ring(d, x, y, r, t):
    r += 4 * math.sin(2 * math.pi * 2 * t / LOOP)
    d.ellipse([x - r, y - r, x + r, y + r], outline=ACC, width=3)


def name(d, s, x, y, col=FG):
    d.text((x, y), s, font=f(21, bold=True), fill=col, **ST)


def compass(d, s, x):
    d.text((x - 10, CH - 27), s, font=f(18, bold=True), fill=ACC, **ST)


def jupiter(t):
    a = sky(t, LOOP)
    p = {n: xy(n, 1, 22, 86, 7.5) for n in ("Jupiter", "Regulus", "Mars")}
    glow(a, *p["Jupiter"], 9, (255, 232, 200), strength=1.7, halo=0.5)
    glow(a, *p["Regulus"], 4, (215, 225, 255))
    glow(a, *p["Mars"], 6.5, (255, 140, 90), strength=1.6, halo=0.4)
    im = to_im(ground(a))
    d = ImageDraw.Draw(im)
    ring(d, *p["Jupiter"], 24, t)
    for n, (x, y) in p.items():
        name(d, n, x + 34 if n == "Jupiter" else x - 104 if n == "Regulus" else x + 14, y - 14 + (6 if n == "Regulus" else 0))
    compass(d, "E", CW / 2 + (90 - 86) * 7.5)
    return im


def saturn(t):
    a = sky(t, LOOP, low=(26, 34, 62))
    x, y = xy("Saturn", 2, 20, 215, 5.0)
    glow(a, x, y, 7, (240, 214, 150), strength=1.7, halo=0.5)
    im = to_im(ground(a))
    d = ImageDraw.Draw(im)
    ring(d, x, y, 24, t)
    name(d, "Saturn", x + 34, y - 14)
    compass(d, "SW", CW / 2 + 10 * 5.0)
    return im


METS = meteor_set(np.random.default_rng(83), 30, LOOP, first=4)


def quad(t):
    a = sky(t, LOOP, dim=0.9)
    meteors(a, METS, t, LOOP, 260, 180, gain=1.9)
    im = to_im(ground(a))
    compass(ImageDraw.Draw(im), "NE", CW / 2)
    return im


SICKLE = body_sprite("moon", 62, lon0=180.0, light=(-0.55, 0.32, -0.77), tint=(5.0, 5.0, 4.8))  # ~10 %, Sonne links unten


def venus(t):
    k = np.clip(YY / CH, 0, 1)[..., None] ** 1.6
    a = np.array([8, 12, 32], np.float32) * (1 - k) + np.array([112, 76, 78], np.float32) * k
    px = 8.6
    v, m, s = (xy(n, 4, 6, 138, px) for n in ("Venus", "Moon", "Antares"))
    glow(a, *v, 11 * (1 + 0.08 * math.sin(2 * math.pi * 2 * t / LOOP)), (255, 250, 235), strength=1.8, halo=0.55)
    glow(a, *s, 3.6, (255, 130, 90))
    a += (np.exp(-np.hypot(XX - m[0], YY - m[1]) / 40) * 0.25)[..., None] * np.array([235, 236, 240], np.float32)
    im = to_im(ground(a))
    paste_center(im, SICKLE, *m)
    d = ImageDraw.Draw(im)
    name(d, "Venus", v[0] + 26, v[1] - 14)
    name(d, "Moon", m[0] + 42, m[1] - 14)
    name(d, "Antares", s[0] - 100, s[1] - 16)
    compass(d, "SE", CW / 2 - 3 * px)
    return im


PLEI = [(56.75, 24.12, 6.0), (56.2, 24.3, 4.5), (57.3, 24.05, 4.6), (56.46, 24.37, 4.3), (56.58, 23.95, 4.2), (56.30, 24.47, 3.6), (57.30, 24.14, 3.0)]


def pleiades(t):
    a = sky(t, LOOP, low=(14, 22, 48))
    for j, (ra, de, r) in enumerate(PLEI):    # Fernglasblick, Norden oben (Osten links)
        x, y = 250 - (ra - 56.78) * math.cos(math.radians(24.1)) * 200, 205 - (de - 24.18) * 200
        glow(a, x, y, r * (1 + 0.06 * math.sin(2 * math.pi * 2 * t / LOOP + j)), (185, 208, 255), strength=1.6, halo=0.42)
    return to_im(a)


def orion(t):
    a = sky(t, LOOP, low=(8, 12, 28), dim=1.0)
    for x, y, r, c in ((170, 100, 5, (255, 160, 110)), (330, 105, 3.4, (200, 215, 255)), (222, 168, 3.6, (200, 215, 255)), (250, 158, 3.6, (200, 215, 255)),
                       (278, 148, 3.6, (200, 215, 255)), (335, 252, 5, (190, 210, 255)), (190, 262, 3.4, (200, 215, 255))):
        glow(a, x, y, r, c)
    d = np.hypot(XX - 258, (YY - 212) / 1.35)
    a += (np.exp(-(d / 15) ** 2) * (0.75 + 0.12 * math.sin(2 * math.pi * t / LOOP)))[..., None] * np.array([255, 120, 170], np.float32)
    glow(a, 258, 212, 2.2, (230, 240, 255), strength=1.0, halo=0.0)
    im = to_im(a)
    dr = ImageDraw.Draw(im)
    ring(dr, 258, 212, 34, t)
    name(dr, "belt", 296, 132)
    return im


CELLS = [("FRI JAN 1 · 10 PM", "Jupiter + Mars rise, look EAST", jupiter),
         ("SAT JAN 2 · 8 PM", "Saturn, look SOUTHWEST", saturn),
         ("SUN JAN 3 · late", "Quadrantid METEORS until dawn", quad),
         ("MON JAN 4 · 6 AM", "Thin Moon under VENUS, SOUTHEAST", venus),
         ("TUE JAN 5 · 9 PM", "Pleiades: binoculars, straight UP", pleiades),
         ("WED JAN 6 · 10 PM", "Orion Nebula, no Moon, SOUTH", orion)]


def cell(i, t):
    title, note, fn = CELLS[i]
    im = fn(t)
    label(im, title, note, accent=i == 2)
    return im


BG = background(107, ["6 NIGHTS, 6 SIGHTS:", "your FIRST WEEK of 2027"], "FIRST WEEK",
                "Local time, mid-northern latitudes · simulation, Moon, stars and nebula drawn larger",
                "Send this to who you'd go outside with", "Save it: one sight per night, starting tonight")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


if __name__ == "__main__":
    print({n: altaz(n, 4, 6) for n in ("Venus", "Moon", "Antares")})
    run("w17-first-week", OUT, frame, LOOP)
