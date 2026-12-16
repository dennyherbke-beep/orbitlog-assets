"""Woche 16, So 20.12.2026 - "6 SKY DATES for 2027. Save this." (6 Felder, 8-s-Loop).
Folge-Reel zum Winner w15-dec-dates. Quellen: EarthSky (Quadrantiden 3./4.1.), NASA GSFC Eclipse (6.2. ringfoermig,
2.8. total), JPL Horizons (Jupiter-Opposition ~11.2., Mars-Opposition ~19./20.2.), IMO (Perseiden ~13.8.).
    python make-w16-sky-dates-2027-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm
from gridkit import CW, CH, background, compose, label, run
from reelkit import body_sprite, paste_center

OUT = Path(__file__).resolve().parent
LOOP = 8.0
CX, CY = 330, 205
RNG = np.random.default_rng(27)
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(0, 290)), int(RNG.integers(40, 180))) for _ in range(170)]
HILL = np.interp(np.arange(CW), np.linspace(0, CW, 128), fbm(88, h=4, w=128, octaves=5, base=6, wrap=False)[0])
JUP = body_sprite("jupiter", 150, lon0=200, light=(-0.2, -0.15, 0.97))
MARS = body_sprite("mars", 130, lon0=70, light=(-0.2, -0.15, 0.97))
MET = {k: [(RNG.uniform(0, LOOP), RNG.uniform(0, 2 * math.pi), RNG.uniform(20, 90), RNG.uniform(45, 100))
           for _ in range(n)] for k, n in (("q", 22), ("p", 26))}


def sky(top=(3, 5, 14), bot=(16, 24, 48), stars=1.0, hill=True):
    k = np.clip(YY / CH, 0, 1)[..., None] ** 1.5
    a = np.array(top, np.float32) * (1 - k) + np.array(bot, np.float32) * k
    for x, y, b in STARS:
        a[y, x] += b * stars
    if hill:
        m = np.clip(YY - (300 + 26 * (HILL - 0.5))[None, :] + 1, 0, 1)[..., None]
        a = a * (1 - m) + np.array([4, 6, 10], np.float32) * m
    return a


def to_im(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def meteors(a, key, t, rx, ry):
    for t0, ang, r0, ln in MET[key]:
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
            np.array([235, 245, 255], np.float32) * 1.3


def quad(t):
    a = sky()
    meteors(a, "q", t, CX, 170)
    return to_im(a)


def perseid(t):
    a = sky((4, 6, 18), (20, 34, 62))
    meteors(a, "p", t + 1.3, CX + 20, 150)
    return to_im(a)


def eclipse(t, total):
    r = np.hypot(XX - CX, YY - CY)
    a = sky((2, 3, 10), (30, 26, 44), stars=0.5 if total else 0.2, hill=False)
    mx = CX + 14 * math.sin(2 * math.pi * t / LOOP)
    R = 68.0
    rm = np.hypot(XX - mx, YY - CY)
    moon = np.clip(R * (1.015 if total else 0.91) - rm + 0.5, 0, 1)
    sun = np.clip(R - r + 0.5, 0, 1)
    off = abs(mx - CX)
    if total:
        cover = max(0.0, 1 - off / 6)
        ang = np.arctan2(YY - CY, XX - CX)
        streak = 1 + 0.35 * np.sin(ang * 5 + 1) + 0.25 * np.sin(ang * 11 + 2 * math.pi * t / LOOP)
        cor = np.exp(-np.clip(r - R, 0, None) / (24 * streak)) * (r > R * 0.98)
        a += (cor * cover)[..., None] * np.array([225, 232, 255], np.float32)
    else:
        a += (np.exp(-np.clip(r - R, 0, None) / 14) * 0.5)[..., None] * np.array([255, 170, 70], np.float32)
    a = a * (1 - sun[..., None]) + np.array([255, 222, 130], np.float32) * sun[..., None]
    a = a * (1 - moon[..., None]) + np.array([6, 7, 13], np.float32) * moon[..., None]
    return to_im(a)


def planet_cell(spr, t, halo):
    a = sky(hill=False)
    r = np.hypot(XX - CX, YY - CY)
    a += (np.exp(-np.clip(r - 60, 0, None) / 42) * (0.34 + 0.08 * math.sin(2 * math.pi * 2 * t / LOOP)))[..., None] * \
        np.array(halo, np.float32)
    im = to_im(a)
    paste_center(im, spr, CX, CY + 4 * math.sin(2 * math.pi * t / LOOP))
    return im


CELLS = [("JAN 3-4", "Quadrantid meteors, dark sky", quad),
         ("FEB 6", "\"Ring of fire\" eclipse (S. America, W. Africa)", lambda t: eclipse(t, False)),
         ("FEB 10-11", "Jupiter at its brightest", lambda t: planet_cell(JUP, t, (255, 222, 170))),
         ("FEB 19", "Mars at opposition", lambda t: planet_cell(MARS, t, (255, 120, 70))),
         ("AUG 2", "TOTAL eclipse (Spain, N. Africa, Arabia)", lambda t: eclipse(t, True)),
         ("AUG 12-13", "Perseid meteors", perseid)]


def cell(i, t):
    title, note, fn = CELLS[i]
    im = fn(t)
    label(im, title, note, accent=i == 4)
    return im


BG = background(234, ["6 SKY DATES for 2027.", "Save this."], "2027",
                "Dates in UTC, check local times · never look at the Sun without eclipse glasses · simulation",
                "Send this to who you'd watch with", "Save it: your 2027 sky calendar")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


run("w16-sky-dates-2027", OUT, frame, LOOP)
