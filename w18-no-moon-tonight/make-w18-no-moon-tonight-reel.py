"""Do 07.01.2027 - "TONIGHT has NO MOON: 6 faint wonders, hour by hour" (Raster 2x3, 8-s-Loop, Aufbau Geminids-Tonight).
Neumond 07.01.2027 ~20:24 UTC. Sternorte J2000, Blickrichtung je Uhrzeit fuer 45 N per Hoehe/Azimut-Rechnung (skykit).
Haufensterne sind statistisch verteilt (Plejaden: echte Orte), Nebel/Galaxie heller als mit blossem Auge.
    python make-w18-no-moon-tonight-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm
from brandkit import ACC, FG, f
from gridkit import CW, CH, ST, background, compose, label, run
from skykit import XX, YY, glow, sky, silhouette, star_altaz, to_im

OUT = Path(__file__).resolve().parent
LOOP = 8.0
WHITE, BLUE, ORANGE = (235, 240, 255), (190, 210, 255), (255, 176, 120)


def chart(center, when, scale, cy=195):
    """Projektion (stereografisch, oben = Zenit) um das Objekt `center` zur Uhrzeit `when` -> xy(ra, dec)."""
    a0, h0 = (math.radians(v) for v in star_altaz(*center, when))

    def xy(ra, dec):
        a, h = (math.radians(v) for v in star_altaz(ra, dec, when))
        k = 2 / (1 + math.sin(h0) * math.sin(h) + math.cos(h0) * math.cos(h) * math.cos(a - a0))
        px = math.degrees(k) * scale
        return CW / 2 + math.cos(h) * math.sin(a - a0) * px, cy - (math.cos(h0) * math.sin(h) - math.sin(h0) * math.cos(h) * math.cos(a - a0)) * px
    return xy


def tw(t, j, k=0.08):
    return 1 + k * math.sin(2 * math.pi * 2 * t / LOOP + j * 1.7)


def lines(im, xy, pts, col=(96, 116, 168)):
    ImageDraw.Draw(im).line([xy(*p) for p in pts], fill=col, width=2)


def name(im, s, x, y, col=FG):
    ImageDraw.Draw(im).text((x, y), s, font=f(20, bold=True), fill=col, **ST)


def ring(im, x, y, r, t):
    r += 4 * math.sin(2 * math.pi * 2 * t / LOOP)
    ImageDraw.Draw(im).ellipse([x - r, y - r, x + r, y + r], outline=ACC, width=3)


def cluster(seed, n, sigma):
    g = np.random.default_rng(seed)
    return [(g.normal(0, sigma), g.normal(0, sigma), 0.9 + 1.7 * g.random() ** 2, j) for j in range(n)]


CAS = [(28.60, 63.67), (21.45, 60.24), (14.18, 60.72), (10.13, 56.54), (2.29, 59.15)]


def andromeda(t):
    c = (10.68, 41.27)
    xy = chart((11.5, 48.0), "2027-01-07 19:00", 9.5, cy=200)
    a = sky(t, LOOP, low=(12, 18, 40))
    gx, gy = xy(*c)
    px, py = xy(10.68 + 0.82, 41.27 + 0.79)                     # Punkt entlang PA 38 Grad -> Achsrichtung am Himmel
    w = math.atan2(py - gy, px - gx)
    u = (XX - gx) * math.cos(w) + (YY - gy) * math.sin(w)
    v = -(XX - gx) * math.sin(w) + (YY - gy) * math.cos(w)
    g = np.exp(-np.hypot(u, v / 0.32) / 15) * 0.9 + np.exp(-np.hypot(u, v / 0.7) / 4) * 0.9
    a += (g * tw(t, 0, 0.05))[..., None] * np.array([214, 220, 240], np.float32)
    for j, p in enumerate(CAS):
        glow(a, *xy(*p), 4, WHITE if j != 3 else (255, 214, 170), strength=1.4 * tw(t, j))
    glow(a, *xy(17.43, 35.62), 4, ORANGE)
    im = to_im(a)
    lines(im, xy, CAS)
    ring(im, gx, gy, 44, t)
    x, y = xy(*CAS[3])
    name(im, "Cassiopeia", x - 125, y + 34)
    return im


DC = [cluster(3, 34, 9), cluster(4, 34, 10)]


def double(t):
    xy = chart((34.0, 58.0), "2027-01-07 20:00", 17, cy=205)
    a = sky(t, LOOP, low=(14, 20, 44), dim=0.9)
    for (ra, de), cl in zip(((34.74, 57.13), (35.58, 57.15)), DC):
        x, y = xy(ra, de)
        x += -14 if ra < 35 else 14                               # Abstand leicht gespreizt, damit beide trennbar sind
        a += (np.exp(-(np.hypot(XX - x, YY - y) / 17) ** 2) * 0.22)[..., None] * np.array(BLUE, np.float32)
        for dx, dy, r, j in cl:
            glow(a, x + dx, y + dy, r * tw(t, j, 0.15), BLUE if j % 9 else ORANGE, strength=1.3, halo=0.12)
    for p in CAS[:3] + [(46.20, 53.51), (51.08, 49.86)]:
        glow(a, *xy(*p), 4.5, WHITE)
    im = to_im(a)
    lines(im, xy, CAS[:3])
    x, y = xy(35.16, 57.14)
    ring(im, x, y, 52, t)
    return im


PLEI = [(56.87, 24.11, 6.2), (56.22, 24.11, 4.7), (57.29, 24.05, 4.8), (56.46, 24.37, 4.5), (56.58, 23.95, 4.4), (56.30, 24.47, 3.8), (57.30, 24.14, 3.2), (56.20, 24.29, 2.6), (56.48, 24.55, 2.4)]


def pleiades(t):
    xy = chart((56.75, 24.2), "2027-01-07 21:00", 185, cy=205)
    a = sky(t, LOOP, low=(14, 22, 48))
    for j, (ra, de, r) in enumerate(PLEI):
        glow(a, *xy(ra, de), r * tw(t, j, 0.07), (185, 208, 255), strength=1.6, halo=0.45)
    return to_im(a)


N1, N2 = (fbm(s, h=CW, w=2 * CW, octaves=7, base=b, wrap=False)[:CH, :CW] for s, b in ((51, 4), (52, 9)))
_g = np.random.default_rng(5)
BANDST = []
while len(BANDST) < 900:
    x, y = _g.integers(0, CW), _g.integers(0, CH)
    if _g.random() < math.exp(-((x - (150 + (y - 165) * -0.28)) / 95) ** 2):
        BANDST.append((int(x), int(y), float(_g.random() ** 4 * 170 + 20)))


def trees(d, s):
    d.rectangle([0, 306 * s, CW * s, CH * s], fill=255)
    for x, h in ((18, 70), (52, 96), (92, 60), (424, 74), (462, 104), (492, 66)):
        for k in range(4):
            w, y = (22 - k * 4.5) * h / 96, 310 - k * h * 0.22
            d.polygon([((x - w) * s, y * s), ((x + w) * s, y * s), (x * s, (y - h * 0.36) * s)], fill=255)


TREES = silhouette(trees)
ORI = [(88.79, 7.41, 5, ORANGE), (81.28, 6.35, 3.6, BLUE), (83.0, -0.3, 3.4, BLUE), (84.05, -1.2, 3.6, BLUE), (85.19, -1.94, 3.4, BLUE), (78.63, -8.2, 5, BLUE), (86.94, -9.67, 3.5, BLUE),
       (101.29, -16.72, 7.5, WHITE), (114.83, 5.22, 5, WHITE), (99.43, 16.4, 3.2, WHITE)]


def milky(t):
    """Blick nach Suedsuedosten: Milchstrasse laeuft links an Orion vorbei zwischen Sirius und Procyon."""
    xy = chart((97.0, -1.0), "2027-01-07 22:00", 6.0, cy=172)
    a = sky(t, LOOP, low=(20, 28, 54), dim=0.9)
    p0, p1 = xy(97.5, 12.0), xy(106.0, -14.0)                      # zwei Punkte nahe galaktischer Breite 0
    w = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    v = -(XX - p0[0]) * math.sin(w) + (YY - p0[1]) * math.cos(w)
    b = np.exp(-(v / 62) ** 2) * (0.35 + 0.9 * N1) * (1 - 0.75 * np.exp(-((v - 8) / 22) ** 2) * np.clip((N2 - 0.38) / 0.25, 0, 1))
    a += b[..., None] * np.array([104, 108, 132], np.float32)
    for x, y, s in BANDST:
        a[y, x] += s * 0.8
    for j, (ra, de, r, c) in enumerate(ORI):
        glow(a, *xy(ra, de), r * tw(t, j), c)
    a = a * (1 - TREES) + np.array([4, 6, 10], np.float32) * TREES
    im = to_im(a)
    x, y = xy(84.05, -1.2)
    name(im, "Orion", x + 34, y - 12)
    x, y = xy(101.29, -16.72)
    name(im, "Sirius", x - 76, y - 12)
    return im


BEE = cluster(12, 46, 21)


def beehive(t):
    xy = chart((130.1, 19.7), "2027-01-07 23:00", 30, cy=200)
    a = sky(t, LOOP, low=(14, 20, 44), dim=0.9)
    x, y = xy(130.1, 19.7)
    a += (np.exp(-(np.hypot(XX - x, YY - y) / 34) ** 2) * 0.12)[..., None] * np.array(WHITE, np.float32)
    for dx, dy, r, j in BEE:
        glow(a, x + dx, y + dy, r * 1.25 * tw(t, j, 0.15), (225, 232, 255) if j % 7 else ORANGE, strength=1.35, halo=0.15)
    for ra, de in ((130.82, 21.47), (131.17, 18.15)):              # Asellus Borealis / Australis
        glow(a, *xy(ra, de), 4.4, (255, 226, 190))
    im = to_im(a)
    ring(im, x, y, 74, t)
    return im


COMA = [(186.75, 27.27, 3.2), (186.08, 26.10, 3.0), (185.63, 25.85, 2.9), (186.60, 26.83, 2.8), (187.23, 25.91, 2.9), (185.18, 27.27, 2.3), (186.35, 23.94, 2.6), (184.76, 23.95, 2.4),
        (187.75, 24.57, 2.6), (188.71, 22.63, 2.4), (185.08, 26.00, 2.2), (186.90, 26.62, 2.0), (187.96, 24.10, 2.2), (186.0, 24.93, 1.9), (184.1, 26.0, 1.9), (186.46, 28.27, 4.0)]


def coma(t):
    xy = chart((186.3, 25.8), "2027-01-08 01:00", 34, cy=205)
    a = sky(t, LOOP, low=(14, 20, 44), dim=0.7)
    for j, (ra, de, r) in enumerate(COMA):
        glow(a, *xy(ra, de), (r + 0.9) * tw(t, j, 0.12), WHITE if j % 5 else (255, 226, 190), strength=1.5, halo=0.3)
    return to_im(a)


CELLS = [("7 PM · ANDROMEDA", "a whole galaxy, high WEST", "2.5 million ly", andromeda),
         ("8 PM · DOUBLE CLUSTER", "next to Cassiopeia, high NORTH", "7,500 ly", double),
         ("9 PM · PLEIADES", "count the stars, high SOUTH", "440 ly", pleiades),
         ("10 PM · WINTER MILKY WAY", "left of Orion, SOUTHEAST", "our own galaxy", milky),
         ("11 PM · BEEHIVE", "a smudge between Pollux + Jupiter", "600 ly", beehive),
         ("1 AM · COMA CLUSTER", "almost nobody knows it, EAST", "280 ly", coma)]


def cell(i, t):
    title, note, dist, fn = CELLS[i]
    im = fn(t)
    label(im, title, note, accent=i == 0)
    d = ImageDraw.Draw(im)
    fo = f(28, bold=True)
    d.text((CW - 18 - d.textlength(dist, font=fo), CH - 46), dist, font=fo, fill=ACC, **ST)
    return im


BG = background(207, ["TONIGHT has NO MOON:", "6 faint wonders, hour by hour"], "NO MOON",
                "Jan 7, local time, mid-northern latitudes · naked eye, dark site · simulation, drawn brighter · ly = light-years",
                "Send this to who'd stay up with you", "Save it: works all weekend, until about Jan 10")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


if __name__ == "__main__":
    for n, c, w in (("M31", (10.68, 41.27), "2027-01-07 19:00"), ("DC", (35.1, 57.1), "2027-01-07 20:00"), ("Plej", (56.75, 24.1), "2027-01-07 21:00"),
                    ("MW", (100, 0), "2027-01-07 22:00"), ("M44", (130.1, 19.7), "2027-01-07 23:00"), ("Coma", (186.3, 25.8), "2027-01-08 01:00")):
        print(n, [round(v) for v in star_altaz(*c, w)], [round(v) for v in star_altaz(*c, w, lat=35)])
    run("w18-no-moon-tonight", OUT, frame, LOOP)
