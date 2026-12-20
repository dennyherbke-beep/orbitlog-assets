"""Fr 25.12.2026 - "Got a TELESCOPE for Christmas? What you'll REALLY see" (Raster 2x3, 8-s-Loop, Anlass + Handlung).
Blick durchs Okular eines kleinen Teleskops, bewusst ehrlich (Orionnebel grau-gruen, Mars winzig, Saturnringe schmal).
JPL Horizons 25.12.2026: Jupitermonde 22:00 UTC, Saturn-Ringneigung 7,7 Grad, Mars 9,7 Bogensekunden, Mond ~95 % (abnehmend).
    python make-w16-new-telescope-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm, smooth
from gridkit import CW, CH, background, compose, label, run
from reelkit import body_sprite, paste_center
from skykit import XX, YY, glow, to_im

OUT = Path(__file__).resolve().parent
LOOP, CX, CY, R = 8.0, 350, 184, 130
RNG = np.random.default_rng(25)
FIELD = [(CX + R * math.sqrt(a) * math.cos(b), CY + R * math.sqrt(a) * math.sin(b), c ** 3, d)
         for a, b, c, d in zip(RNG.random(34), RNG.random(34) * 6.28, RNG.random(34), RNG.random(34) * 6.28)]
DIST = np.hypot(XX - CX, YY - CY)
MASK = np.clip(R - DIST + 0.5, 0, 1)[..., None]
RIM = np.exp(-((DIST - R - 5) / 4) ** 2)[..., None]
MOON = body_sprite("moon", 228, lon0=180, light=(-0.42, -0.05, 0.9))
JUP = body_sprite("jupiter", 25, lon0=180, light=(0.0, 0.0, 1.0))
SAT = body_sprite("saturn", 52, lon0=180, light=(0.05, -0.05, 1.0), ring_tilt=7.7)
MARS = body_sprite("mars", 20, lon0=120, light=(-0.35, 0.0, 0.94))
NEB1 = fbm(5, CH, CW * 2, octaves=6, base=6, wrap=False)[:, :CW]
NEB2 = fbm(9, CH, CW * 2, octaves=7, base=9, wrap=False)[:, :CW]
# Galileische Monde: Versatz in Bogensekunden (Ost, Nord), 25.12.2026 22:00 UTC, aus Horizons
MOONS = {"Io": (82, -33), "Europa": (81, -30), "Ganymede": (-280, 115), "Callisto": (432, -170)}


def field(t, stars=True, bg=(7, 9, 16)):
    a = np.zeros((CH, CW, 3), np.float32) + np.array(bg, np.float32)
    if stars:
        for x, y, b, ph in FIELD:
            a += (np.exp(-((XX - x) ** 2 + (YY - y) ** 2) / 2.2) * (40 + 190 * b) * (0.85 + 0.15 * math.sin(2 * math.pi * 2 * t / LOOP + ph)))[..., None]
    return a


def seeing(t, amp, ph=0.0):
    """Luftunruhe: leichtes Zittern, loopt bei 8 s."""
    w = 2 * math.pi * t / LOOP
    return amp * (math.sin(7 * w + ph) + 0.6 * math.sin(11 * w + 1 + ph)), amp * (math.cos(9 * w + ph) + 0.6 * math.sin(13 * w + 2 + ph))


def moon(t):
    im = to_im(field(t, stars=False))
    dx, dy = seeing(t, 0.7)
    paste_center(im, MOON, CX + dx + 10 * math.sin(2 * math.pi * t / LOOP), CY + dy)
    return np.asarray(im, np.float32)


def soft(spr, r):
    return spr[0].filter(ImageFilter.GaussianBlur(r)), spr[1].filter(ImageFilter.GaussianBlur(r))


def jupiter(t):
    a = field(t)
    k = 0.255  # px je Bogensekunde (Abstaende der Monde untereinander massstaeblich)
    ox = 18
    for i, (mx, my) in enumerate(MOONS.values()):
        glow(a, CX + ox - mx * k, CY - my * k, 3.0, (255, 246, 226), strength=1.3 + 0.12 * math.sin(2 * math.pi * 5 * t / LOOP + i), halo=0.12)
    glow(a, CX + ox, CY, 15, (255, 225, 185), strength=0, halo=0.3)
    im = to_im(a)
    dx, dy = seeing(t, 0.6)
    paste_center(im, JUP, CX + ox + dx, CY + dy)
    return np.asarray(im, np.float32)


def saturn(t):
    a = field(t)
    glow(a, CX - 98, CY - 15, 3.0, (255, 240, 215), strength=1.1, halo=0.1)  # Titan
    im = to_im(a)
    dx, dy = seeing(t, 0.6, 1)
    paste_center(im, SAT, CX + dx, CY + dy)
    return np.asarray(im, np.float32)


def orion(t):
    a = field(t)
    dx, dy = (XX - CX) / 96, (YY - CY + 6) / 70
    w = 0.9 * (NEB1 - 0.5)
    r = np.hypot(dx + w, dy - 0.8 * (NEB2 - 0.5))
    g = np.exp(-r ** 2 * 1.7) * smooth(0.22, 0.75, NEB1) * (0.62 + 0.04 * math.sin(2 * math.pi * t / LOOP))
    g += np.exp(-r ** 2 * 6) * (0.35 + 0.6 * NEB2) * 0.55
    a += g[..., None] * np.array([150, 186, 172], np.float32)
    for sx, sy in ((-7, 0), (6, -7), (10, 7), (-2, 11)):
        glow(a, CX + sx, CY + sy, 2.6, (235, 240, 255), strength=1.3, halo=0.05)
    for sx, sy, s in ((-70, -62, 3.6), (48, 78, 3.4), (22, 70, 2.6)):
        glow(a, CX + sx, CY + sy, s, (215, 228, 255), halo=0.12)
    return a


# Plejaden (RA, Dekl, mag)
PLE = [(56.871, 24.105, 2.87), (57.291, 24.053, 3.62), (56.219, 24.113, 3.70), (56.457, 24.368, 3.87), (56.582, 23.948, 4.14),
       (56.302, 24.467, 4.30), (57.297, 24.137, 5.05), (56.201, 24.289, 5.45), (56.477, 24.555, 5.75), (56.512, 24.528, 6.43)]


def pleiades(t):
    a = field(t)
    for i, (ra, de, m) in enumerate(PLE):
        x, y = CX - (ra - 56.75) * math.cos(math.radians(24.1)) * 172, CY - (de - 24.2) * 172
        glow(a, x, y, (7.4 - m) * 1.75 + 1, (196, 216, 255), strength=1.4 + 0.15 * math.sin(2 * math.pi * (2 + i % 3) * t / LOOP + i), halo=0.16)
    return a


def mars(t):
    a = field(t)
    glow(a, CX, CY, 11, (255, 140, 80), strength=0, halo=0.4)
    im = to_im(a)
    dx, dy = seeing(t, 0.6, 2)
    paste_center(im, MARS, CX + dx, CY + dy)
    return np.asarray(im, np.float32)


CELLS = [("MOON", "from 8 PM: craters", moon),
         ("JUPITER", "10:30 PM: its moons", jupiter),
         ("SATURN", "6 PM: thin rings", saturn),
         ("ORION NEBULA", "gray-green, NOT pink", orion),
         ("PLEIADES", "lowest power", pleiades),
         ("MARS", "midnight: a tiny dot", mars)]


def cell(i, t):
    title, note, fn = CELLS[i]
    a = fn(t) * MASK + (1 - MASK) * np.array([5, 6, 9], np.float32) + RIM * np.array([34, 38, 48], np.float32)
    im = to_im(a)
    label(im, title, note, accent=i == 3)
    return im


BG = background(1226, ["Got a NEW TELESCOPE?", "What you'll REALLY see"], "REALLY",
                "Small telescope, Dec 25, 45° north · simulation, planets drawn larger · maps: NASA",
                "Send this to who just unwrapped one", "Save it: your first-night list")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


if __name__ == "__main__":
    run("w16-new-telescope", OUT, frame, LOOP)
