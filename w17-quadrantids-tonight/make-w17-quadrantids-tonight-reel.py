"""So 03.01.2027 - "What TONIGHT'S QUADRANTIDS look like, hour by hour" (Raster 2x3, 8-s-Loop), Aufbau w15-geminids-tonight (140K).
Links Europa (50 N, 10 O, MEZ), rechts US-Ostkueste (41 N, 75 W, EST), weil das Maximum nur ~6 Std. breit ist.
Maximum 04.01.2027 ~03:30 UTC (EarthSky), ZHR 80 (IMO-Referenzwert), Radiant RA 230 / Dekl. +49.
Rate = ZHR x 10^(-2,2 x |Sonnenlaenge-Abstand|) x sin(Radiantenhoehe); 2,2/Grad entspricht ~6 Std. Halbwertsbreite.
Mond 12 % (JPL Horizons), geht erst gegen Morgen auf. Grosser Wagen: J2000-Orte, eigene Hoehe/Azimut-Rechnung.
    python make-w17-quadrantids-tonight-reel.py [--preview DIR]
"""
import datetime as dt
import math
import sys
from pathlib import Path

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import f
from gridkit import CW, background, compose, label, run
from skykit import glow, ground, meteor_set, meteors, sky, star_altaz, to_im

OUT = Path(__file__).resolve().parent
LOOP, HOR, PX, CAZ = 8.0, 298, 2.5, 50.0
PEAK, ZHR, RAD = dt.datetime(2027, 1, 4, 3, 30), 80, (230.0, 49.0)
EU, US = (50.0, 10.0, 1), (41.0, -75.0, -5)
CELLS = [("11 PM · EUROPE", EU, 23), ("11 PM · US EAST", US, 23), ("3 AM · EUROPE", EU, 27), ("3 AM · US EAST", US, 27),
         ("6 AM · EUROPE", EU, 30), ("6 AM · US EAST", US, 30)]
DIPPER = [(165.93, 61.75), (165.46, 56.38), (178.46, 53.69), (183.86, 57.03), (193.51, 55.96), (200.98, 54.93), (206.89, 49.31)]
LINES = [(0, 1), (1, 2), (2, 3), (3, 0), (3, 4), (4, 5), (5, 6)]


def xy(az, alt):
    """Stereografisch, Blick Nordost, Bildmitte 45 Grad hoch."""
    a, h, h0 = math.radians(az - CAZ), math.radians(alt), math.radians(45)
    k = 2 / (1 + math.sin(h0) * math.sin(h) + math.cos(h0) * math.cos(h) * math.cos(a))
    x = k * math.cos(h) * math.sin(a)
    y = k * (math.cos(h0) * math.sin(h) - math.sin(h0) * math.cos(h) * math.cos(a))
    y0 = -2 * math.tan(h0 / 2)
    s = PX * 180 / math.pi
    return CW / 2 + x * s, HOR - (y - y0) * s


DATA = []
for title, (lat, lon, tz), h in CELLS:
    ut = dt.datetime(2027, 1, 3) + dt.timedelta(hours=h - tz)
    w = ut.strftime("%Y-%m-%d %H:%M")
    az, alt = star_altaz(*RAD, w, lat, lon)
    dl = abs((ut - PEAK).total_seconds()) / 86400 * 1.019
    rate = ZHR * 10 ** (-2.2 * dl) * max(0, math.sin(math.radians(alt)))
    stars = [(*xy(*p), p[1]) for p in (star_altaz(ra, de, w, lat, lon) for ra, de in DIPPER)]
    DATA.append((title, max(5, int(round(rate / 5) * 5)), xy(az, alt), stars))
    print(title, w, "az %.0f alt %.0f rate %.1f" % (az, alt, rate))
BEST = max(range(6), key=lambda i: DATA[i][1])
METS = [meteor_set(np.random.default_rng(70 + i), max(3, round(d[1] / 1.8)), LOOP, first=1 + d[1] // 15) for i, d in enumerate(DATA)]
METS = [[(a, math.pi + b / 2 if i < 2 else b, *r) for a, b, *r in m] for i, m in enumerate(METS)]  # tiefer Radiant: nach oben


def cell(i, t):
    title, rate, (rx, ry), stars = DATA[i]
    a = sky(t, LOOP, low=(40, 60, 104) if i >= 4 else (16, 25, 52), dim=0.9)
    high = min(s[1] for s in stars) < 84          # Wagen (fast) im Zenit -> nicht unter die Schrift zeichnen
    for x, y, alt in stars:
        if not high:
            glow(a, x, y, 3.2, (225, 232, 255), halo=0.12)
    meteors(a, METS[i], t, LOOP, rx, ry)
    im = to_im(ground(a))
    d = ImageDraw.Draw(im)
    for p, q in LINES:
        if not high:
            d.line([*stars[p][:2], *stars[q][:2]], fill=(96, 122, 176), width=2)
    x, y = np.mean([s[0] for s in stars]), max(s[1] for s in stars)
    d.text((16, 84) if high else (min(max(x - 45, 8), CW - 110), y + 8), "Big Dipper: high overhead" if high else "Big Dipper", font=f(19), fill=(190, 200, 225), stroke_width=2, stroke_fill=(4, 6, 12))
    label(im, title, f"~{rate} meteors/hour" + (" · best of the night" if i == BEST else ""), accent=i == BEST)
    return im


BG = background(314, ["What TONIGHT'S QUADRANTIDS", "look like, hour by hour"], "QUADRANTIDS",
                "Night of Jan 3-4 · dark sky, local time, looking northeast · estimated rates, simulation, sped up",
                "Send this to who you're watching with", "Save it: before dawn, face northeast")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


run("w17-quadrantids-tonight", OUT, frame, LOOP)
