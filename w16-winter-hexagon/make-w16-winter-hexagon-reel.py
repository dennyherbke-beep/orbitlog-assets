"""Woche 16, Sa 19.12.2026 - "6 stars draw a GIANT HEXAGON tonight" (Himmelsblick mit Handlung, 8-s-Loop).
Blick 19./20.12.2026 um 22 Uhr Ortszeit, 45 Grad N, nach Suedosten. Sternorte J2000, Hoehe/Azimut per GMST-Formel.
    python make-w16-winter-hexagon-reel.py [--preview DIR]
"""
import datetime as dt
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm
from brandkit import ACC, FG, f
from gridkit import ST, background, run

OUT = Path(__file__).resolve().parent
LOOP = 8.0
LAT, T = 45.0, dt.datetime(2026, 12, 19, 22)
PW, PH, TOP = 1000, 990, 540
# Name: (RA Grad, Dekl Grad, Helligkeit mag, Farbe)
HEX = {"Rigel": (78.63, -8.20, 0.13, (190, 210, 255)), "Aldebaran": (68.98, 16.51, 0.86, (255, 188, 120)),
       "Capella": (79.17, 46.00, 0.08, (255, 236, 190)), "Pollux": (116.33, 28.03, 1.14, (255, 206, 150)),
       "Procyon": (114.83, 5.22, 0.34, (255, 246, 225)), "Sirius": (101.29, -16.72, -1.46, (215, 230, 255))}
EXTRA = [(88.79, 7.41, 0.5, (255, 160, 110)), (81.28, 6.35, 1.64, (200, 215, 255)), (86.94, -9.67, 2.06, (200, 215, 255)),
         (83.00, -0.30, 2.23, (200, 215, 255)), (84.05, -1.20, 1.69, (200, 215, 255)), (85.19, -1.94, 1.77, (200, 215, 255)),
         (113.65, 31.89, 1.58, (235, 240, 255)), (56.75, 24.12, 2.9, (190, 210, 255)), (56.2, 24.3, 3.7, (190, 210, 255)),
         (57.3, 24.05, 3.6, (190, 210, 255)), (56.9, 23.95, 4.2, (190, 210, 255)), (99.43, 16.40, 1.9, (235, 240, 255)),
         (95.67, -17.96, 1.98, (215, 230, 255)), (89.88, 44.95, 1.9, (245, 245, 255)), (111.02, -29.30, 2.45, (235, 240, 255)),
         (105.76, -23.83, 3.0, (215, 230, 255)), (104.66, -28.97, 1.5, (215, 230, 255))]
BELT = [(83.00, -0.30), (84.05, -1.20), (85.19, -1.94)]


def altaz(ra, dec):
    jd = (T - dt.datetime(2000, 1, 1, 12)) / dt.timedelta(days=1)
    ha = math.radians((280.46061837 + 360.98564736629 * jd) % 360 - ra)
    L, d = math.radians(LAT), math.radians(dec)
    alt = math.asin(math.sin(L) * math.sin(d) + math.cos(L) * math.cos(d) * math.cos(ha))
    az = math.atan2(-math.cos(d) * math.sin(ha), math.sin(d) * math.cos(L) - math.cos(d) * math.sin(L) * math.cos(ha))
    return alt, az % (2 * math.pi)


AZ0, ALT0 = math.radians(145), math.radians(40)


def project(ra, dec):
    """Stereografisch um Azimut 145 / Hoehe 40 (Blick nach Suedosten)."""
    alt, az = altaz(ra, dec)
    cosc = math.sin(ALT0) * math.sin(alt) + math.cos(ALT0) * math.cos(alt) * math.cos(az - AZ0)
    k = 2 / (1 + cosc)
    x = k * math.cos(alt) * math.sin(az - AZ0)
    y = k * (math.cos(ALT0) * math.sin(alt) - math.sin(ALT0) * math.cos(alt) * math.cos(az - AZ0))
    return PW / 2 + x * SCALE + OFFX, PH / 2 - y * SCALE + OFFY


SCALE, OFFX, OFFY = 1.0, 0.0, 0.0
pts = np.array([project(v[0], v[1]) for v in HEX.values()]) - [PW / 2, PH / 2]
SCALE = min(700 / np.ptp(pts[:, 0]), 700 / np.ptp(pts[:, 1]))
mid = (pts.max(0) + pts.min(0)) / 2 * SCALE
OFFX, OFFY = -mid[0], -mid[1] + 6
P = {n: project(v[0], v[1]) for n, v in HEX.items()}
ORDER = list(HEX)
RNG = np.random.default_rng(19)
YY, XX = np.mgrid[0:PH, 0:PW].astype(np.float32)
BACK = [(int(RNG.integers(0, PW)), int(RNG.integers(0, PH)), float(RNG.random() ** 3 * 200 + 25)) for _ in range(1100)]
HILL = np.interp(np.arange(PW), np.linspace(0, PW, 256), fbm(77, h=4, w=256, octaves=5, base=6, wrap=False)[0])


def sky():
    k = np.clip(YY / PH, 0, 1)[..., None] ** 1.5
    a = np.array([3, 5, 14], np.float32) * (1 - k) + np.array([18, 28, 56], np.float32) * k
    for x, y, b in BACK:
        a[y, x] += b
    return a


SKY = sky()
prof = PH - 70 + 50 * (HILL - 0.5)
MASK = np.clip(YY - prof[None, :] + 1, 0, 1)[..., None]


def glow(a, x, y, mag, col, pulse=1.0):
    r = max(2.4, 8.5 - 2.2 * mag) * pulse
    x0, x1, y0, y1 = int(max(0, x - 6 * r)), int(min(PW, x + 6 * r + 1)), int(max(0, y - 6 * r)), int(min(PH, y + 6 * r + 1))
    if x1 <= x0 or y1 <= y0:
        return
    d = np.hypot(XX[y0:y1, x0:x1] - x, YY[y0:y1, x0:x1] - y)
    a[y0:y1, x0:x1] += (np.exp(-(d / r) ** 2) * 1.2 + 0.25 * np.exp(-d / (r * 2.2)))[..., None] * np.array(col, np.float32)


def panel(t):
    a = SKY.copy()
    for i, (ra, dec, mag, col) in enumerate(EXTRA):
        x, y = project(ra, dec)
        glow(a, x, y, mag + 0.6, col, 1 + 0.08 * math.sin(2 * math.pi * 3 * t / LOOP + i))
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    loop = [P[n] for n in ORDER] + [P[ORDER[0]]]
    d.line(loop, fill=(150, 108, 58), width=4, joint="curve")
    d.line([project(*b) for b in BELT], fill=(110, 130, 180), width=2)
    seg = t / LOOP * 6                                              # Lichtpunkt laeuft die Figur ab
    i, u = int(seg) % 6, seg % 1
    for k in range(26):
        s = max(0.0, u - k * 0.022)
        x = loop[i][0] + (loop[i + 1][0] - loop[i][0]) * s
        y = loop[i][1] + (loop[i + 1][1] - loop[i][1]) * s
        r = max(1.0, 8 - k * 0.28)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, int(214 - k * 3), int(150 - k * 3)))
    a = np.asarray(im, np.float32).copy()
    for n, (ra, dec, mag, col) in HEX.items():
        glow(a, *P[n], mag, col, 1 + 0.1 * math.sin(2 * math.pi * 2 * t / LOOP + mag * 3))
    a = a * (1 - MASK) + np.array([5, 7, 11], np.float32) * MASK
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for n, (x, y) in P.items():
        w = d.textlength(n, font=f(32, bold=True))
        tx = x + 24 if x < PW / 2 else x - w - 24
        if n in ("Capella", "Sirius"):
            tx = x - w / 2
        ty = y - 62 if n == "Capella" else (y + 24 if n == "Sirius" else y - 22)
        d.text((max(8, min(PW - w - 8, tx)), ty), n, font=f(32, bold=True), fill=FG, **ST)
    bx, by = project(84.05, -1.2)
    d.text((bx - 140, by + 2), "Orion's belt", font=f(20), fill=(170, 188, 226), **ST)
    d.text((20, PH - 46), "EAST", font=f(24, bold=True), fill=ACC, **ST)
    d.text((PW - 100, PH - 46), "SOUTH", font=f(24, bold=True), fill=ACC, **ST)
    return im


BG = background(233, ["6 stars draw a GIANT", "HEXAGON tonight"], "HEXAGON",
                "About 10 PM local time, northern mid-latitudes, facing southeast · simulation",
                "Send this to who you'd stargaze with", "Save it: it's up there all winter", y=TOP + PH)


def frame(t):
    im = BG.copy()
    im.paste(panel(t), ((1080 - PW) // 2, TOP))
    ImageDraw.Draw(im).rectangle([40, TOP, 40 + PW - 1, TOP + PH - 1], outline=(60, 70, 96), width=2)
    return im


print({n: (round(math.degrees(altaz(v[0], v[1])[0])), round(math.degrees(altaz(v[0], v[1])[1]))) for n, v in HEX.items()})
run("w16-winter-hexagon", OUT, frame, LOOP)
