"""Woche 16, Do 17.12.2026 - "How OLD is the light you see TONIGHT?" (6 Felder, 8-s-Loop, Himmelsblick mit Handlung).
Ersatz fuer das am 16.12. vorgezogene Cosmic-Address-Reel. Entfernungen: Mond ~1,3 Lichtsekunden, Saturn ~77 Lichtminuten
(JPL Horizons, 17.12.2026), Sirius 8,6 Lj, Plejaden ~440 Lj, Orionnebel ~1.350 Lj, Andromeda ~2,5 Mio. Lj (NASA/ESA).
    python make-w16-light-age-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm, smooth
from gridkit import CW, CH, background, compose, label, run
from reelkit import body_sprite, paste_center

OUT = Path(__file__).resolve().parent
LOOP = 8.0
CX, CY = 320, 205
RNG = np.random.default_rng(17)
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(0, CH)), float(RNG.random() ** 2 * 170 + 25), float(RNG.random() * 6.28))
         for _ in range(190)]
MOON = body_sprite("moon", 160, lon0=180, light=(0.55, -0.2, 0.75))
SATURN = body_sprite("saturn", 100, lon0=180, light=(-0.5, -0.35, 0.8), ring_tilt=9.0)
NEB1 = fbm(5, CH, CW * 2, octaves=6, base=6, wrap=False)[:, :CW]
NEB2 = fbm(9, CH, CW * 2, octaves=7, base=9, wrap=False)[:, :CW]


def sky(t):
    a = np.zeros((CH, CW, 3), np.float32) + np.array([4, 6, 14], np.float32)
    for x, y, b, ph in STARS:
        a[y, x] += b * (0.75 + 0.25 * math.sin(2 * math.pi * 2 * t / LOOP + ph))
    return a


def to_im(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def star(a, x, y, r, col, spikes=0.0):
    d = np.hypot(XX - x, YY - y)
    g = np.exp(-(d / r) ** 2) * 1.3 + 0.3 * np.exp(-d / (r * 3))
    if spikes:
        g += (np.exp(-np.abs(XX - x) / 1.2 - np.abs(YY - y) / spikes) + np.exp(-np.abs(YY - y) / 1.2 - np.abs(XX - x) / spikes)) * 0.8
    a += g[..., None] * np.array(col, np.float32)


def sprite(spr, t):
    im = to_im(sky(t))
    paste_center(im, spr, CX, CY + 4 * math.sin(2 * math.pi * t / LOOP))
    return im


def sirius(t):
    a = sky(t)
    p = math.sin(2 * math.pi * 3 * t / LOOP)
    star(a, CX, CY, 13 + 1.5 * p, (205, 222, 255), spikes=62 + 12 * p)
    return to_im(a)


def pleiades(t):
    a = sky(t)
    pts = [(0, 0, 8), (-52, 8, 6), (44, -24, 6), (-20, -36, 5), (-70, -10, 4.5), (20, 34, 5.5), (62, 8, 4), (-4, 58, 3.5),
           (74, -40, 3)]
    for i, (dx, dy, r) in enumerate(pts):
        d = np.hypot(XX - CX - dx, YY - CY - dy)
        a += (np.exp(-d / (r * 4.5)) * (0.25 + 0.5 * NEB2) * r / 8)[..., None] * np.array([80, 130, 235], np.float32)
        star(a, CX + dx, CY + dy, r * (1 + 0.06 * math.sin(2 * math.pi * 2 * t / LOOP + i)), (200, 218, 255), spikes=r * 3)
    return to_im(a)


def orion(t):
    a = sky(t)
    dx, dy = (XX - CX) / 120, (YY - CY - 6) / 86
    w = 0.9 * (NEB1 - 0.5)
    r = np.hypot(dx + w, dy - 0.8 * (NEB2 - 0.5))
    glow = np.exp(-r ** 2 * 1.5) * smooth(0.25, 0.75, NEB1) * (1.1 + 0.08 * math.sin(2 * math.pi * t / LOOP))
    a += glow[..., None] * np.array([235, 110, 165], np.float32)
    a += (np.exp(-r ** 2 * 6) * (0.5 + NEB2))[..., None] * np.array([140, 205, 215], np.float32) * 0.8
    for sx, sy in ((-8, 0), (6, -6), (10, 8), (-2, 12)):
        star(a, CX + sx, CY + sy, 3, (235, 240, 255))
    return to_im(a)


def andromeda(t):
    a = sky(t)
    c, s = math.cos(math.radians(-32)), math.sin(math.radians(-32))
    x, y = (XX - CX + 10) * c - (YY - CY) * s, ((XX - CX + 10) * s + (YY - CY) * c) / 0.34
    r = np.hypot(x, y)
    disc = np.exp(-(r / 92) ** 2) * (0.55 + 0.6 * NEB2)
    lanes = 1 - 0.55 * np.exp(-((r - 66) / 9) ** 2) - 0.4 * np.exp(-((r - 40) / 7) ** 2)
    a += (disc * np.clip(lanes, 0, 1))[..., None] * np.array([150, 165, 215], np.float32)
    a += np.exp(-(r / 30) ** 2)[..., None] * np.array([255, 225, 180], np.float32) * (1 + 0.05 * math.sin(2 * math.pi * t / LOOP))
    star(a, CX + 62, CY + 34, 6, (230, 215, 195))
    return to_im(a)


CELLS = [("MOON", "1.3 seconds old", lambda t: sprite(MOON, t)),
         ("SATURN", "77 minutes old", lambda t: sprite(SATURN, t)),
         ("SIRIUS", "8.6 years: left in 2018", sirius),
         ("PLEIADES", "~440 years: the 1580s", pleiades),
         ("ORION NEBULA", "~1,350 years: the 600s", orion),
         ("ANDROMEDA", "2.5 MILLION years", andromeda)]


def cell(i, t):
    title, note, fn = CELLS[i]
    im = fn(t)
    label(im, title, note, accent=i == 5)
    return im


BG = background(236, ["How OLD is the light", "you see TONIGHT?"], "TONIGHT",
                "All visible without a telescope · Andromeda needs a dark sky · simulation · Moon/Saturn maps: NASA",
                "Send this to someone who looks up", "Save it: find all six tonight")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


run("w16-light-age", OUT, frame, LOOP)
