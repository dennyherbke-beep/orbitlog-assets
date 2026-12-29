"""Mi 06.01.2027 - "The next 6 BIG SOLAR ECLIPSES and WHERE to stand" (Raster 2x3, 8-s-Loop).
Kreuzung aus Mega-Winner w13-eclipses (77,9K) und Kalender-Winner. Alle ring- und totalen Finsternisse bis Ende 2030
(2029 nur partielle): NASA GSFC SEdecade2021 (Abruf 29.12.2026) - Datum, Typ, Groesse, max. Dauer, Orte.
Mond/Sonne-Verhaeltnis = Finsternisgroesse, massstaeblich.
    python make-w18-next-eclipses-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import ACC, FG, f
from gridkit import CW, CH, ST, background, compose, label, run
from skykit import HILL, XX, YY, silhouette, to_im

OUT = Path(__file__).resolve().parent
LOOP, CX, CY, R = 8.0, 250, 172, 64.0


def P(d, s, pts):
    d.polygon([(x * s, y * s) for x, y in pts], fill=255)


def B(d, s, x0, y0, x1, y1):
    d.rectangle([x0 * s, y0 * s, x1 * s, y1 * s], fill=255)


def hills(d, s, base, amp=10):
    P(d, s, [(x, base + amp * (HILL[x] - 0.5)) for x in range(0, CW, 4)] + [(CW, CH), (0, CH)])


def andes(d, s):
    P(d, s, [(0, 290), (38, 262), (70, 278), (112, 238), (140, 262), (168, 250), (205, 284), (262, 296), (310, 280), (352, 252), (378, 268), (420, 230), (452, 262), (478, 250), (500, 268), (500, 330), (0, 330)])


def egypt(d, s):
    hills(d, s, 306, 6)
    P(d, s, [(20, 310), (92, 236), (164, 310)])
    P(d, s, [(112, 310), (160, 262), (208, 310)])
    P(d, s, [(402, 312), (406, 222), (412, 208), (418, 222), (422, 312)])
    for x in (330, 352, 374):
        B(d, s, x, 254, x + 9, 312)
    B(d, s, 324, 246, 389, 256)


def palms(d, s):
    hills(d, s, 306, 8)
    for x, y, k in ((62, 226, 1), (104, 250, -1), (430, 220, -1), (392, 256, 1)):
        P(d, s, [(x - 3 + 8 * k, 312), (x + 4 + 8 * k, 312), (x + 2, y), (x - 2, y)])
        for a in range(0, 360, 45):
            c, q = math.cos(math.radians(a)), math.sin(math.radians(a)) * 0.6
            P(d, s, [(x, y - 3), (x + 18 * c, y + 16 * q - 8), (x + 36 * c, y + 22 * q + 7), (x + 17 * c, y + 16 * q - 1), (x, y + 2)])


def sydney(d, s):
    B(d, s, 0, 304, 500, 330)
    d.arc([20 * s, 222 * s, 236 * s, 390 * s], 193, 347, fill=255, width=6 * s)
    d.arc([20 * s, 238 * s, 236 * s, 400 * s], 197, 343, fill=255, width=3 * s)
    B(d, s, 0, 284, 256, 289)
    for x in range(44, 216, 14):
        y = 306 - 84 * math.sqrt(max(0, 1 - ((x - 128) / 108) ** 2))
        B(d, s, x, y, x + 1.6, 286)
    for x in (18, 230):
        B(d, s, x, 262, x + 14, 306)
    for x, h, w in ((330, 34, 40), (360, 46, 46), (394, 40, 44), (424, 28, 36)):
        P(d, s, [(x, 306), (x + 4, 306 - h * 0.6), (x + w * 0.75, 306 - h - 12), (x + w * 0.6, 306 - h * 0.45), (x + w * 0.5, 306)])
    B(d, s, 318, 298, 462, 308)


def greece(d, s):
    P(d, s, [(0, 312), (60, 300), (120, 292), (380, 292), (440, 300), (500, 308), (500, 330), (0, 330)])
    for x in range(40, 178, 19):
        B(d, s, x, 246, x + 8, 298)
    B(d, s, 34, 238, 184, 247)
    P(d, s, [(30, 238), (109, 214), (188, 238)])
    B(d, s, 30, 290, 188, 300)
    for x in (372, 396):
        B(d, s, x, 252, x + 8, 298)


def savanna(d, s):
    hills(d, s, 306, 6)
    for x, y, k in ((92, 246, 1.0), (418, 236, 1.15), (330, 276, 0.5)):
        P(d, s, [(x - 4 * k, 312), (x + 5 * k, 312), (x + 2 * k, y + 14), (x - 2 * k, y + 14)])
        P(d, s, [(x, y + 34 * k), (x + 34 * k, y + 2), (x + 29 * k, y + 2)])
        P(d, s, [(x, y + 34 * k), (x - 34 * k, y + 2), (x - 29 * k, y + 2)])
        for dx, dy, rx, ry in ((0, -6, 50, 11), (-26, 0, 34, 8), (28, 1, 36, 8)):
            d.ellipse([(x + (dx - rx) * k) * s, (y + (dy - ry) * k) * s, (x + (dx + rx) * k) * s, (y + (dy + ry) * k) * s], fill=255)


E = [("FEB 6, 2027", "Chile, Argentina", 0.928, "7 min 51 s", andes),
     ("AUG 2, 2027", "Spain, Morocco, Egypt, Arabia", 1.079, "6 min 23 s", egypt),
     ("JAN 26, 2028", "Ecuador, Peru, Brazil, Spain", 0.921, "10 min 27 s", palms),
     ("JUL 22, 2028", "Australia, New Zealand", 1.056, "5 min 10 s", sydney),
     ("JUN 1, 2030", "Algeria, Greece, Turkey, Japan", 0.944, "5 min 21 s", greece),
     ("NOV 25, 2030", "Southern Africa, Australia", 1.047, "3 min 44 s", savanna)]
MASK = [silhouette(e[4]) for e in E]
RR = np.hypot(XX - CX, YY - CY)
TH = np.arctan2(YY - CY, XX - CX)
OUTR = np.clip(RR - R, 0, None)


def cell(i, t):
    date, where, mag, dur, _ = E[i]
    u = ((t / LOOP + i * 0.0) % 1) * 2               # Loop startet im Maximum
    off = 2.05 * (u ** 2.4 if u < 1 else -((2 - u) ** 2.4)) * R
    mx, my, rm = CX + off, CY + off * 0.22, R * mag
    dist = math.hypot(off, off * 0.22)
    cover = float(np.clip(1 - dist / (2 * R), 0, 1))
    tot = float(np.clip((rm - R + 1.5 - dist) / 3, 0, 1)) if mag > 1 else 0.0
    dim = 1 - (0.42 if mag < 1 else 0.5) * cover ** 1.5 - 0.42 * tot
    k = np.clip(YY / 300, 0, 1)[..., None] ** 1.2
    a = (np.array([40, 86, 168], np.float32) * (1 - k) + np.array([138, 180, 226], np.float32) * k) * dim
    a += tot * k ** 2 * np.array([150, 78, 26], np.float32)
    a += (np.exp(-OUTR / 26) * 0.55 * (1 - 0.6 * cover) * (1 - tot) + np.exp(-OUTR / 10) * 0.45 * (1 - tot))[..., None] * np.array([255, 214, 130], np.float32)
    if tot > 0:
        st = 1 + 0.35 * np.sin(TH * 5 + i) + 0.25 * np.sin(TH * 11 + 2 + i) + 0.3 * np.cos(TH * 2 + i * 0.7)
        a += (np.exp(-OUTR / (25 * np.clip(st, 0.25, 3))) * tot)[..., None] * np.array([230, 236, 255], np.float32)
    sun = np.clip(R + 0.5 - RR, 0, 1)[..., None]
    limb = np.sqrt(np.clip(1 - (RR / R) ** 2, 0, 1))[..., None]
    a = a * (1 - sun) + (np.array([255, 184, 70], np.float32) * (1 - limb) + np.array([255, 232, 150], np.float32) * limb) * sun
    occ = np.clip(rm + 0.5 - np.hypot(XX - mx, YY - my), 0, 1)[..., None]
    hide = sun * occ * (1 - tot) + occ * tot
    a = a * (1 - hide) + np.array([9, 11, 18], np.float32) * hide
    a = a * (1 - MASK[i]) + np.array([5, 7, 12], np.float32) * MASK[i]
    im = to_im(a)
    label(im, date, where, accent=mag > 1)
    d = ImageDraw.Draw(im)
    s = "TOTAL" if mag > 1 else "RING OF FIRE"
    d.text((16, 288), s, font=f(24, bold=True), fill=ACC if mag > 1 else FG, **ST)
    fo = f(24, bold=True)
    d.text((CW - 16 - d.textlength(dur, font=fo), 288), dur, font=fo, fill=FG, **ST)
    return im


BG = background(406, ["The next 6 BIG ECLIPSES", "and WHERE to stand"], "6 BIG ECLIPSES",
                "Longest duration on the path · never look without eclipse glasses · simulation, landmarks symbolic",
                "Send this to who you'd travel with", "Save it: after these, the next is May 2031")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


if __name__ == "__main__":
    run("w18-next-eclipses", OUT, frame, LOOP)
