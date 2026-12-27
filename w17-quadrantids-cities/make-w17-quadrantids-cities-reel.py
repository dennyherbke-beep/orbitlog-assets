"""Sa 02.01.2027 - "TOMORROW NIGHT: the best METEOR HOUR for YOUR CITY" (Raster 2x3, 8-s-Loop, Termin + Empfaenger).
Vorschau auf das Quadrantiden-Maximum 04.01.2027 ~03:30 UTC (EarthSky/IMO, +-2,5 h). Rate wie w17-quadrantids-tonight:
80 x 10^(-2,2 x Sonnenlaengen-Abstand) x sin(Radiantenhoehe); Zeitfenster = Rate >= 85 % des Bestwerts bei Sonne unter -13 Grad, angegeben ist der Mittelwert im Fenster.
    python make-w17-quadrantids-cities-reel.py [--preview DIR]
"""
import datetime as dt
import math
import sys
from pathlib import Path

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import ACC, f
from gridkit import CW, CH, ST, background, compose, label, run
from skykit import XX, YY, FAINT, ground, meteor_set, meteors, sky, star_altaz, to_im

OUT = Path(__file__).resolve().parent
LOOP = 8.0
PEAK, RAD, SUN = dt.datetime(2027, 1, 4, 3, 30), (230.0, 49.0), (284.6, -22.8)   # Sonnenort 04.01. (JPL Horizons, gerundet)
CITIES = [("LONDON", 51.5, -0.1, 0), ("BERLIN", 52.5, 13.4, 1), ("MADRID", 40.4, -3.7, 1), ("ISTANBUL", 41.0, 29.0, 3),
          ("NEW YORK", 40.7, -74.0, -5), ("LOS ANGELES", 34.05, -118.2, -8)]
# Silhouetten: (x, Breite, Hoehe, Form) - Form: r Block, p Spitze, d Kuppel, m Minarett
SKY = {"LONDON": [(60, 26, 70, "r"), (60, 26, 92, "p"), (150, 70, 40, "r"), (260, 44, 96, "p"), (330, 60, 48, "r"), (420, 40, 66, "d")],
       "BERLIN": [(70, 80, 36, "r"), (190, 60, 48, "r"), (268, 5, 118, "r"), (257, 27, 78, "ball"), (340, 70, 40, "r"), (430, 50, 52, "r")],
       "MADRID": [(60, 60, 46, "r"), (140, 34, 84, "r"), (190, 60, 44, "r"), (290, 90, 42, "r"), (315, 40, 70, "d"), (420, 28, 74, "p")],
       "ISTANBUL": [(110, 8, 104, "m"), (160, 170, 38, "r"), (190, 110, 74, "d"), (370, 8, 104, "m"), (420, 50, 40, "r"), (40, 50, 36, "r")],
       "NEW YORK": [(30, 44, 62, "r"), (90, 40, 84, "r"), (148, 36, 104, "p"), (205, 46, 72, "r"), (270, 30, 122, "p"), (320, 48, 82, "r"), (390, 40, 96, "r"), (445, 40, 60, "r")],
       "LOS ANGELES": [(180, 34, 66, "r"), (222, 30, 86, "r"), (260, 36, 74, "r"), (304, 30, 56, "r"), (60, 6, 60, "palm"), (420, 6, 68, "palm"), (120, 40, 30, "r"), (350, 40, 32, "r")]}


def best(lat, lon, tz):
    out = []
    for k in range(57):
        u = dt.datetime(2027, 1, 3, 12) + dt.timedelta(minutes=30 * k)
        w = u.strftime("%Y-%m-%d %H:%M")
        if star_altaz(*SUN, w, lat, lon)[1] > -13:
            continue
        alt = star_altaz(*RAD, w, lat, lon)[1]
        dl = abs((u - PEAK).total_seconds()) / 86400 * 1.019
        out.append((80 * 10 ** (-2.2 * dl) * max(0, math.sin(math.radians(alt))), u + dt.timedelta(hours=tz)))
    top = max(out)[0]
    good = [(r, h) for r, h in out if r >= 0.85 * top]
    return sum(r for r, _ in good) / len(good), good[0][1], good[-1][1]


def clock(h):
    return f"{h.hour % 12 or 12}{':30' if h.minute else ''}"


DATA = []
for c, lat, lon, tz in CITIES:
    r, h0, h1 = best(lat, lon, tz)
    span = f"{clock(h0)}-{clock(h1)} AM"
    DATA.append((c, span, max(5, int(round(r / 5) * 5))))
    print(c, "%.1f" % r, h0, h1, span)
TOP = max(d[2] for d in DATA)
METS = [meteor_set(np.random.default_rng(140 + i), max(4, round(d[2] / 2)), LOOP, first=1 + d[2] // 14) for i, d in enumerate(DATA)]
WIN = np.random.default_rng(9)


def skyline(im, key, t):
    d = ImageDraw.Draw(im)
    dark, base = (7, 9, 15), CH - 12
    d.rectangle([0, base, CW, CH], fill=dark)
    rng = np.random.default_rng(len(key) * 7)
    for x, w, h, kind in SKY[key]:
        y = base - h
        if kind == "ball":
            d.ellipse([x, y - 13, x + w, y - 13 + w], fill=(16, 19, 28), outline=(60, 68, 88))
            continue
        if kind == "palm":
            d.line([x, base, x + 3, y], fill=dark, width=5)
            for k in range(7):
                an = math.pi * (0.08 + 0.14 * k)
                d.line([x + 3, y, x + 3 + 26 * math.cos(an), y - 14 * math.sin(an) + 8], fill=dark, width=5)
            continue
        if kind == "d":
            d.pieslice([x, y - w * 0.3, x + w, y + w * 0.7], 180, 360, fill=dark)
            y += w * 0.2
        if kind in "pm":
            d.polygon([(x, y + 1), (x + w, y + 1), (x + w / 2, y - (26 if kind == "p" else 18))], fill=dark)
        d.rectangle([x, y, x + w, base], fill=dark)
        if kind in "rp" and w > 20:
            for wy in range(int(y) + 8, int(base) - 6, 11):
                for wx in range(x + 6, x + w - 6, 9):
                    if rng.random() < 0.16:
                        d.rectangle([wx, wy, wx + 2, wy + 3], fill=(214, 168, 92))
    return im


def cell(i, t):
    city, span, rate = DATA[i]
    a = sky(t, LOOP, low=(34, 40, 66), dim=0.8)
    a += (np.exp(-(CH - YY) / 45) * 0.32)[..., None] * np.array([255, 170, 90], np.float32)
    meteors(a, METS[i], t, LOOP, 265, 175, gain=1.8)
    im = skyline(to_im(a), city, t)
    label(im, city, span, accent=rate == TOP)
    s = f"~{rate}/hour"
    fo = f(30, bold=True)
    ImageDraw.Draw(im).text((CW - 16 - ImageDraw.Draw(im).textlength(s, font=fo), 12), s, font=fo, fill=ACC if rate == TOP else (230, 232, 238), **ST)
    return im


BG = background(203, ["TOMORROW NIGHT: the best", "METEOR HOUR for YOUR CITY"], "METEOR HOUR",
                "Quadrantids, early Mon Jan 4 · local time, from a dark spot outside town · estimates, simulation",
                "Send this to who's setting the alarm", "Save it: face northeast, find the Big Dipper")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


if __name__ == "__main__":
    run("w17-quadrantids-cities", OUT, frame, LOOP)
