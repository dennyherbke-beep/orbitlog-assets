"""Woche 16, Mo 21.12.2026 - "The LONGEST NIGHT of the year, hour by hour" (Aufbau wie der Geminiden-Winner, 8 s).
6 Felder = 17, 19, 21, 23, 3, 6 Uhr in der Nacht 21./22.12.2026, 45 Grad N, 0 Grad Laenge, Blick nach Sueden
(links Ost, rechts West). Azimut/Hoehe von Mond und Planeten: JPL Horizons (Abruf 16.12.2026).
    python make-w16-longest-night-reel.py [--preview DIR]
"""
import json
import math
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm
from brandkit import ACC, FG, f
from gridkit import CW, CH, ST, background, compose, label, run

OUT = Path(__file__).resolve().parent
LOOP, HOR = 8.0, 292
TIMES = [("5 PM", "2026-12-21 17:00"), ("7 PM", "2026-12-21 19:00"), ("9 PM", "2026-12-21 21:00"),
         ("11 PM", "2026-12-21 23:00"), ("3 AM", "2026-12-22 03:00"), ("6 AM", "2026-12-22 06:00")]
NOTES = ["Saturn + rising Moon", "Saturn high in the south", "bright Moon climbs high", "Jupiter + Mars rise",
         "Jupiter + Mars high", "VENUS before sunrise"]
BODIES = {"Moon": ("301", (235, 236, 240), 13), "Venus": ("299", (255, 250, 235), 8), "Mars": ("499", (255, 140, 90), 5),
          "Jupiter": ("599", (255, 232, 200), 7), "Saturn": ("699", (240, 214, 150), 5)}


def fetch(code):
    out = []
    for _, t in TIMES:
        p = dict(format="json", COMMAND=f"'{code}'", OBJ_DATA="'NO'", EPHEM_TYPE="'OBSERVER'", CENTER="'coord@399'",
                 COORD_TYPE="'GEODETIC'", SITE_COORD="'0,45,0'", TLIST=f"'{t}'", TLIST_TYPE="'CAL'",
                 QUANTITIES="'4'", CSV_FORMAT="'YES'")
        r = json.load(urllib.request.urlopen("https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(p), timeout=60))
        c = [x.strip() for x in r["result"].split("$$SOE")[1].split("$$EOE")[0].strip().split(",")]
        out.append((float(c[3]), float(c[4])))
        time.sleep(0.5)
    return out


CACHE = OUT / "ephemeris.json"
if not CACHE.exists():
    CACHE.write_text(json.dumps({n: fetch(v[0]) for n, v in BODIES.items()}), encoding="utf-8")
POS = json.loads(CACHE.read_text(encoding="utf-8"))
RNG = np.random.default_rng(21)
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(0, HOR)), float(RNG.random() ** 2 * 230 + 30), float(RNG.random() * 6.28))
         for _ in range(230)]
HILL = np.interp(np.arange(CW), np.linspace(0, CW, 128), fbm(33, h=4, w=128, octaves=5, base=6, wrap=False)[0])


def xy(az, alt):
    return (az - 60) / 250 * CW, HOR - alt / 80 * (HOR - 70)


def cell(i, t):
    k = np.clip(YY / HOR, 0, 1)[..., None] ** 1.6
    warm = {0: (84, 52, 62), 5: (58, 52, 82)}.get(i, (16, 26, 52))
    a = np.array([3, 5, 14], np.float32) * (1 - k) + np.array(warm, np.float32) * k
    dim = 0.45 if i == 0 else 0.75
    for x, y, b, ph in STARS:
        a[y, x] += b * dim * (0.8 + 0.2 * math.sin(2 * math.pi * 2 * t / LOOP + ph))
    shown = []
    for n, (_, col, r) in BODIES.items():
        az, alt = POS[n][i]
        x, y = xy(az, alt)
        if alt < 4 or not 8 <= x <= CW - 8:
            continue
        pulse = 1 + 0.09 * math.sin(2 * math.pi * 3 * t / LOOP + r)
        d = np.hypot(XX - x, YY - y)
        core = np.clip(r - d + 0.5, 0, 1) if n == "Moon" else np.exp(-(d / (r * 0.8)) ** 2) * 1.4
        halo = np.exp(-d / (r * (2.6 if n == "Moon" else 2.0) * pulse)) * (0.45 if n in ("Moon", "Venus") else 0.3)
        a += (core + halo)[..., None] * np.array(col, np.float32)
        shown.append((n, x, y, r))
    prof = HOR + 6 + 16 * (HILL - 0.5)
    m = np.clip(YY - prof[None, :] + 1, 0, 1)[..., None]
    a = a * (1 - m) + np.array([4, 6, 10], np.float32) * m
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for n, x, y, r in shown:
        fo = f(20, bold=True)
        w = d.textlength(n, font=fo)
        tx = x + r + 8 if x + r + 8 + w < CW - 8 else x - r - 8 - w
        if n == "Mars" and any(m == "Jupiter" and 0 < jx - x < 70 and abs(jy - y) < 24 for m, jx, jy, _ in shown):
            tx = x - r - 8 - w
        d.text((tx, y - 13), n, font=fo, fill=FG, **ST)
    for az, name in ((90, "E"), (180, "S"), (270, "W")):
        d.text((xy(az, 0)[0] - 8, CH - 26), name, font=f(18, bold=True), fill=ACC, **ST)
    label(im, TIMES[i][0], NOTES[i], accent=i == 5)
    return im


BG = background(235, ["The LONGEST NIGHT of the", "year, hour by hour"], "LONGEST NIGHT",
                "Night of Dec 21-22 · facing south, 45° north, local time · simulation",
                "Send this to who you're staying up with", "Save it: tonight, look up")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


print({n: [(round(a), round(b)) for a, b in v] for n, v in POS.items()})
run("w16-longest-night", OUT, frame, LOOP)
