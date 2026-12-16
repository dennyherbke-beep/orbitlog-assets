"""Woche 16, Do 17.12.2026 - "What YOUR COSMIC ADDRESS looks like" (8-s-Loop, 6 Felder).
Remake-Idee: Discover-Ausreisser thereasonroomphysics "Your cosmic address, in motion" (226x), eigene Grafik.
Fakten: NASA (Milchstrasse ~100.000 Lj, Sonne ~26.000 Lj vom Zentrum), Tully et al. 2014 (Laniakea ~520 Mio. Lj),
beobachtbares Universum ~93 Mrd. Lj Durchmesser. Darstellung schematisch.
    python make-w16-cosmic-address-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import ACC, FG, f
from gridkit import CW, CH, ST, background, compose, label, run
from reelkit import body_sprite, paste_center

OUT = Path(__file__).resolve().parent
LOOP = 8.0
CX, CY = CW // 2, CH // 2 + 34
RNG = np.random.default_rng(16)
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)

BG = background(231, ["What YOUR COSMIC ADDRESS", "looks like"], "COSMIC ADDRESS",
                "Schematic, not to scale · sizes are diameters · Earth map: NASA",
                "Send this to your neighbor in space", "Save it: this is where you live")

EARTHS = [body_sprite("earth", 210, lon0=(200 + 360 * k / 48) % 360) for k in range(48)]
SKY = [(int(RNG.integers(0, CW)), int(RNG.integers(0, CH)), int(RNG.integers(40, 150))) for _ in range(170)]


def sky():
    a = np.zeros((CH, CW, 3), np.float32) + np.array([4, 6, 14], np.float32)
    for x, y, b in SKY:
        a[y, x] += b
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def galaxy(size, arms, seed):
    """Spiralgalaxie von oben, 2 Arme (nach 180 Grad deckungsgleich genug fuer den Loop)."""
    r = np.random.default_rng(seed)
    img = np.zeros((size, size, 3), np.float32)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) - size / 2
    img += np.exp(-(np.hypot(xx, yy) / (size * 0.09)) ** 2)[..., None] * np.array([255, 224, 170], np.float32)
    n = size * 14
    t = r.random(n) ** 0.8
    arm = r.integers(0, arms, n)
    ang = arm * 2 * math.pi / arms + t * 7.0 + r.normal(0, 0.26, n)
    rad = (0.06 + 0.42 * t) * size + r.normal(0, size * 0.014, n)
    for x, y, tt in zip(size / 2 + rad * np.cos(ang), size / 2 + rad * np.sin(ang), t):
        if 0 <= x < size - 1 and 0 <= y < size - 1:
            img[int(y), int(x)] += np.array([150, 175, 255] if tt > 0.3 else [255, 220, 180], np.float32) * 0.55
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    soft = np.asarray(im.filter(ImageFilter.GaussianBlur(3)), np.float32)
    return Image.fromarray(np.clip(np.asarray(im, np.float32) + soft * 0.9, 0, 255).astype(np.uint8))


GAL = galaxy(380, 2, 3)
MINI = [galaxy(150, 2, 5), galaxy(180, 2, 7), galaxy(70, 2, 9)]


def screen(base, spr, cx, cy):
    lay = Image.new("RGB", base.size, (0, 0, 0))
    lay.paste(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)))
    a = np.asarray(base, np.float32)
    b = np.asarray(lay, np.float32)
    return Image.fromarray((255 - (255 - a) * (255 - b) / 255).astype(np.uint8))


def here(im, x, y, t, text="you are here", dx=14, dy=-30):
    d = ImageDraw.Draw(im)
    r = 9 + 4 * (0.5 + 0.5 * math.sin(2 * math.pi * 4 * t / LOOP))
    d.ellipse([x - r, y - r, x + r, y + r], outline=ACC, width=3)
    d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=ACC)
    d.text((x + dx, y + dy), text, font=f(18, bold=True), fill=ACC, **ST)


def c_earth(t):
    im = sky()
    paste_center(im, EARTHS[int(t / LOOP * 48) % 48], CX, CY)
    here(im, CX + 26, CY - 36, t, dx=72, dy=-24)
    label(im, "1 · EARTH", "12,742 km wide")
    return im


PL = [(22, 4, (170, 160, 150), 0.4), (34, 3, (230, 200, 140), 0.55), (48, 2, (110, 170, 255), 0.62),
      (62, 1, (230, 120, 80), 0.5), (88, 1, (225, 190, 150), 0.9), (108, 1, (235, 210, 150), 0.82),
      (128, 1, (150, 220, 230), 0.66), (148, 1, (90, 130, 255), 0.65)]


def c_solar(t):
    im = sky()
    d = ImageDraw.Draw(im)
    pos = None
    for i, (r, turns, col, size) in enumerate(PL):
        rx, ry = r * 1.5, r * 0.78
        d.ellipse([CX - rx, CY - ry, CX + rx, CY + ry], outline=(52, 60, 84), width=1)
        a = i * 1.9 + 0.6 + 2 * math.pi * turns * t / LOOP
        x, y = CX + rx * math.cos(a), CY + ry * math.sin(a)
        s = 7 * size + 1
        d.ellipse([x - s, y - s, x + s, y + s], fill=col)
        if i == 2:
            pos = (x, y)
    for k in range(14, 0, -1):
        d.ellipse([CX - k, CY - k, CX + k, CY + k], fill=(255, 225 - 4 * k, 150 - 7 * k))
    here(im, pos[0], pos[1], t)
    label(im, "2 · SOLAR SYSTEM", "~9 billion km across (Neptune)")
    return im


def c_galaxy(t):
    g = GAL.rotate(-180 * t / LOOP, resample=Image.BICUBIC)
    g = g.resize((380, 250), Image.LANCZOS)
    im = screen(sky(), g, CX, CY)
    here(im, CX + 82, CY + 40, t, dy=4)
    label(im, "3 · MILKY WAY", "~100,000 light-years, we're 26,000 out")
    return im


def c_group(t):
    im = sky()
    drift = 4 * math.sin(2 * math.pi * t / LOOP)
    for spr, x, y, name, sq in ((MINI[0], 118, 222, "Milky Way", 0.62), (MINI[1], 372, 152, "Andromeda", 0.45),
                                (MINI[2], 408, 262, "Triangulum", 0.7)):
        g = spr.rotate(-180 * t / LOOP, resample=Image.BICUBIC)
        g = g.resize((g.width, int(g.height * sq)), Image.LANCZOS)
        im = screen(im, g, x + drift, y)
        ImageDraw.Draw(im).text((x - 40, y + g.height // 2 - 10), name, font=f(17), fill=FG, **ST)
    here(im, 140 + drift, 232, t, dx=-20, dy=-66)
    label(im, "4 · LOCAL GROUP", "~10 million light-years")
    return im


ATT = (CX + 70, CY + 8)
FLOW = []
for _ in range(95):
    x, y = RNG.uniform(20, CW - 20), RNG.uniform(90, CH - 10)
    bend = RNG.uniform(-38, 38)
    mx, my = (x + ATT[0]) / 2 - (ATT[1] - y) * bend / 200, (y + ATT[1]) / 2 + (ATT[0] - x) * bend / 200
    s = np.linspace(0, 1, 60)[:, None]
    p = (1 - s) ** 2 * np.array([x, y]) + 2 * (1 - s) * s * np.array([mx, my]) + s ** 2 * np.array(ATT)
    FLOW.append((p, RNG.random()))


def c_lania(t):
    im = sky()
    d = ImageDraw.Draw(im)
    for p, ph in FLOW:
        d.line([tuple(v) for v in p], fill=(48, 62, 108), width=1)
        u = (ph + t / LOOP * 2) % 1
        k = int(u * 52)
        d.line([tuple(v) for v in p[k:k + 7]], fill=(150, 190, 255), width=2)
    for k in range(10, 0, -1):
        d.ellipse([ATT[0] - k, ATT[1] - k, ATT[0] + k, ATT[1] + k], fill=(255, 240 - 6 * k, 200 - 12 * k))
    here(im, 112, 205, t, dy=-32)
    label(im, "5 · LANIAKEA", "our supercluster, ~520 million ly")
    return im


R_UNI = 118
WEB = []
pts = []
while len(pts) < 260:
    x, y = RNG.uniform(-1, 1), RNG.uniform(-1, 1)
    if x * x + y * y < 1:
        pts.append((x, y))
pts = np.array(pts)
for i, p in enumerate(pts):
    for j in np.argsort(np.hypot(*(pts - p).T))[1:4]:
        if j > i:
            WEB.append((p, pts[j]))


def c_universe(t):
    im = sky()
    d = ImageDraw.Draw(im)
    cy = CY + 14
    d.ellipse([CX - R_UNI - 3, cy - R_UNI - 3, CX + R_UNI + 3, cy + R_UNI + 3], fill=(10, 12, 30), outline=(120, 130, 200), width=2)
    for i, (a, b) in enumerate(WEB):
        d.line([CX + a[0] * R_UNI, cy + a[1] * R_UNI, CX + b[0] * R_UNI, cy + b[1] * R_UNI], fill=(92, 80, 150), width=1)
    for i, p in enumerate(pts):
        tw = 0.6 + 0.4 * math.sin(2 * math.pi * 2 * t / LOOP + i)
        d.ellipse([CX + p[0] * R_UNI - 1.5, cy + p[1] * R_UNI - 1.5, CX + p[0] * R_UNI + 1.5, cy + p[1] * R_UNI + 1.5],
                  fill=(int(200 * tw) + 40, int(180 * tw) + 40, 255))
    here(im, CX, cy, t)
    label(im, "6 · UNIVERSE", "observable: ~93 billion light-years")
    return im


def frame(t):
    return compose(BG, [c(t) for c in (c_earth, c_solar, c_galaxy, c_group, c_lania, c_universe)])


run("w16-cosmic-address", OUT, frame, LOOP)
