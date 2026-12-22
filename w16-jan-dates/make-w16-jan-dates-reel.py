"""Sa 26.12.2026 - "6 SKY DATES for JANUARY 2027. Save this." (Raster 2x3, 8-s-Loop, Termin + Handlung).
Monatskalender wie die Winner w15-dec-dates (32K) und w16-sky-dates-2027 (10,7K). Termine per JPL Horizons
(Abruf 22.12.2026): Perihel 03.01. ~03 UTC 147,1 Mio. km; Neumond 07.01. ~21 UTC; Vollmond 22.01. ~13 UTC;
Mond-Jupiter 23.01. ~23 UTC 1,4 Grad (geozentrisch); Venus Morgenhimmel (Elongation 45-47 Grad).
Quadrantiden 03./04.01. (IMO/EarthSky, ZHR ~80-120, abnehmende Sichel stoert kaum).
    python make-w16-jan-dates-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm
from gridkit import CW, CH, background, compose, label, run
from reelkit import body_sprite, paste_center

OUT = Path(__file__).resolve().parent
LOOP = 8.0
CX, CY = 250, 200
RNG = np.random.default_rng(127)
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(80, 300)), int(RNG.integers(40, 180))) for _ in range(170)]
DENSE = [(int(RNG.integers(0, CW)), int(RNG.integers(80, 300)), int(RNG.integers(20, 120))) for _ in range(700)]
HILL = np.interp(np.arange(CW), np.linspace(0, CW, 128), fbm(91, h=4, w=128, octaves=5, base=6, wrap=False)[0])
SUN = body_sprite("sun", 120, spots=True)
EARTH = body_sprite("earth", 34, lon0=200, light=(-1.0, 0.0, 0.25))
FULL = body_sprite("moon", 96, lon0=180.0, light=(0.0, 0.0, 1.0))
MOON = body_sprite("moon", 70, lon0=180.0, light=(-0.35, 0.0, 0.94))
MET = [(RNG.uniform(0, LOOP), RNG.uniform(0, 2 * math.pi), RNG.uniform(20, 90), RNG.uniform(70, 140)) for _ in range(40)]
MET += [(t0, ang, 40, 130) for t0, ang in ((7.65, 0.5), (7.8, 2.6), (7.55, 4.0))]  # sichtbar in Frame 0 (Cover)


def sky(top=(3, 5, 14), bot=(16, 24, 48), stars=1.0, hill=True, dense=False):
    k = np.clip(YY / CH, 0, 1)[..., None] ** 1.5
    a = np.array(top, np.float32) * (1 - k) + np.array(bot, np.float32) * k
    for x, y, b in STARS:
        a[y, x] += b * stars
    if dense:
        for x, y, b in DENSE:
            a[y, x] += b
    if hill:
        m = np.clip(YY - (300 + 26 * (HILL - 0.5))[None, :] + 1, 0, 1)[..., None]
        a = a * (1 - m) + np.array([4, 6, 10], np.float32) * m
    return a


def to_im(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def glow(a, x, y, r, col, strength=1.4, halo=0.3):
    d = np.hypot(XX - x, YY - y)
    a += (np.exp(-(d / (r * 0.8)) ** 2) * strength + np.exp(-d / (r * 2.2)) * halo)[..., None] * np.array(col, np.float32)


def perihelion(t):
    a = sky(hill=False, stars=0.6)
    sx, sy = 120, 205
    # Bahnbogen (Ellipse, Erde wandert im Loop am sonnennaechsten Punkt vorbei)
    ph = -0.35 + 0.7 * ((t / LOOP) % 1)
    for k in np.linspace(-0.9, 0.9, 160):
        x, y = sx + 300 * math.cos(k), sy + 115 * math.sin(k)
        if 0 <= x < CW and 0 <= y < CH:
            a[int(y), int(x)] += np.array([90, 110, 160], np.float32)
    ex, ey = sx + 300 * math.cos(ph), sy + 115 * math.sin(ph)
    im = to_im(a)
    paste_center(im, SUN, sx, sy)
    paste_center(im, EARTH, ex, ey)
    from PIL import ImageDraw
    from brandkit import f, ACC
    from gridkit import ST
    d = ImageDraw.Draw(im)
    d.text((300, 250), "147.1M km", font=f(26, bold=True), fill=ACC, **ST)
    return im


def meteors(a, t, rx, ry):
    for t0, ang, r0, ln in MET:
        dtm = (t - t0) % LOOP
        if dtm > 0.7:
            continue
        p = dtm / 0.7
        r1 = r0 + ln * p
        x0, y0 = rx + math.cos(ang) * (r1 - ln * 0.6), ry + math.sin(ang) * (r1 - ln * 0.6)
        vx, vy = math.cos(ang) * ln * 0.6, math.sin(ang) * ln * 0.6
        u = np.clip(((XX - x0) * vx + (YY - y0) * vy) / (vx * vx + vy * vy), 0, 1)
        dist = np.hypot(XX - (x0 + u * vx), YY - (y0 + u * vy))
        a += ((np.exp(-(dist / 1.6) ** 2) + 0.3 * np.exp(-dist / 4)) * u ** 1.3 * math.sin(math.pi * p))[..., None] * \
            np.array([235, 245, 255], np.float32) * 1.9


def quad(t):
    a = sky()
    meteors(a, t, CX, 170)
    return to_im(a)


def new_moon(t):
    """Dunkelste Naechte: Orion mit Orionnebel (M42) als rosa Schimmer unter dem Guertel."""
    a = sky(dense=True, bot=(8, 12, 28))
    belt = [(220, 165), (250, 155), (280, 145)]
    for i, (x, y) in enumerate(belt):
        glow(a, x, y, 3.4, (200, 215, 255), strength=1.4 * (0.9 + 0.1 * math.sin(2 * math.pi * 2 * t / LOOP + i)))
    glow(a, 170, 95, 4.4, (255, 160, 110))   # Beteigeuze
    glow(a, 330, 250, 4.2, (190, 210, 255))  # Rigel
    glow(a, 330, 100, 3.0, (200, 215, 255))  # Bellatrix
    glow(a, 175, 255, 3.0, (200, 215, 255))  # Saiph
    neb = 0.55 + 0.1 * math.sin(2 * math.pi * t / LOOP)
    d = np.hypot((XX - 262) / 1.0, (YY - 205) / 1.5)
    a += (np.exp(-(d / 13) ** 2) * neb)[..., None] * np.array([255, 120, 170], np.float32)
    glow(a, 262, 205, 1.8, (230, 240, 255), strength=1.0, halo=0.0)
    return to_im(a)


def full_moon(t):
    a = sky(bot=(34, 40, 72), stars=0.5)
    im0 = to_im(a)
    y = 235 - 10 * math.sin(2 * math.pi * t / LOOP)
    glow(a, CX, y, 40, (200, 205, 220), strength=0, halo=0.6)
    im = to_im(sky(bot=(34, 40, 72), stars=0.5) * 0 + a)
    paste_center(im, FULL, CX, y)
    # Huegel wieder davor
    m = np.clip(YY - (300 + 26 * (HILL - 0.5))[None, :] + 1, 0, 1)
    hill = Image.fromarray((m * 255).astype(np.uint8))
    im.paste((4, 6, 10), (0, 0), hill)
    return im


def moon_jupiter(t):
    a = sky(hill=False, stars=0.7, bot=(14, 20, 44))
    jx, jy = 330, 150
    p = 1 + 0.12 * math.sin(2 * math.pi * 2 * t / LOOP)
    glow(a, jx, jy, 7 * p, (255, 232, 200), strength=1.6, halo=0.45)
    im = to_im(a)
    paste_center(im, MOON, 215, 215)
    from PIL import ImageDraw
    from brandkit import f, FG, ACC
    from gridkit import ST
    d = ImageDraw.Draw(im)
    rr = 24 + 5 * math.sin(2 * math.pi * 2 * t / LOOP)
    d.ellipse([jx - rr, jy - rr, jx + rr, jy + rr], outline=ACC, width=3)
    d.text((jx + 30, jy - 14), "Jupiter", font=f(20, bold=True), fill=FG, **ST)
    return im


def venus(t):
    k = np.clip(YY / CH, 0, 1)[..., None] ** 1.4
    a = np.array([8, 12, 32], np.float32) * (1 - k) + np.array([150, 96, 80], np.float32) * k
    for x, y, b in STARS[:70]:
        a[y, x] += b * 0.35 * (1 - y / CH)
    p = 1 + 0.1 * math.sin(2 * math.pi * 2 * t / LOOP)
    glow(a, 300, 170, 9 * p, (255, 250, 235), strength=1.8, halo=0.55)
    m = np.clip(YY - (300 + 26 * (HILL - 0.5))[None, :] + 1, 0, 1)[..., None]
    a = a * (1 - m) + np.array([6, 6, 10], np.float32) * m
    im = to_im(a)
    from PIL import ImageDraw
    from brandkit import f, FG
    from gridkit import ST
    d = ImageDraw.Draw(im)
    d.text((322, 156), "Venus", font=f(20, bold=True), fill=FG, **ST)
    d.text((290, CH - 26), "SE", font=f(18, bold=True), fill=(255, 196, 0), **ST)
    return im


CELLS = [("JAN 3", "Earth is CLOSEST to the Sun", perihelion),
         ("JAN 3-4", "Quadrantid meteors, before dawn", quad),
         ("JAN 7", "New Moon: darkest nights, find M42", new_moon),
         ("JAN 22", "Full \"Wolf Moon\"", full_moon),
         ("JAN 23", "Moon meets Jupiter (evening)", moon_jupiter),
         ("ALL MONTH", "Venus blazes before sunrise", venus)]


def cell(i, t):
    title, note, fn = CELLS[i]
    im = fn(t)
    label(im, title, note, accent=i == 1)
    return im


BG = background(1227, ["6 SKY DATES for", "JANUARY 2027. Save this."], "JANUARY",
                "Dates in UTC, check local times · simulation, not to scale",
                "Send this to who you'd watch with", "Save it: your January sky calendar")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


if __name__ == "__main__":
    run("w16-jan-dates", OUT, frame, LOOP)
