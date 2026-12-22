"""So 27.12.2026 - "Look UP at MIDNIGHT on New Year's Eve" (Raster 2x3, 8-s-Loop, Termin + Handlung).
Part 2 zu w16-christmas-eve-sky, Aufbau wie w15-geminids-tonight. Je Feld ein Himmelsausschnitt fuer 45 Grad N,
0 Grad Laenge, Ortszeit = UTC (1.1.2027 00:00 und 06:00). Mond/Planeten: JPL Horizons (Abruf 22.12.2026),
Sterne: J2000-Orte, eigene Hoehe/Azimut-Rechnung.
    python make-w16-nye-sky-reel.py [--preview DIR]
"""
import datetime as dt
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
from reelkit import body_sprite, paste_center

OUT = Path(__file__).resolve().parent
LOOP, HOR, LAT = 8.0, 300, 45.0
# (Titel, Notiz, UTC-Zeit, Blickrichtung Azimut, Ziel, px je Grad, Hoehe am unteren Rand)
CELLS = [("MIDNIGHT · SOUTH", "ORION, highest of the night", "2027-01-01 00:00", 200, "Orion", 7.0, 25),
         ("MIDNIGHT · SOUTH", "SIRIUS flashes colors", "2027-01-01 00:00", 185, "Sirius", 4.6, 8),
         ("MIDNIGHT · EAST", "JUPITER + MARS, high up", "2027-01-01 00:00", 108, "Jupiter", 4.0, 0),
         ("MIDNIGHT · SOUTHWEST", "PLEIADES + red ALDEBARAN", "2027-01-01 00:00", 245, "Pleiades", 6.0, 30),
         ("6 AM JAN 1 · SOUTH", "Crescent MOON, first of 2027", "2027-01-01 06:00", 165, "Moon", 4.0, 0),
         ("6 AM JAN 1 · SOUTHEAST", "VENUS, brightest planet", "2027-01-01 06:00", 140, "Venus", 4.0, 0)]
BODIES = {"Moon": "301", "Venus": "299", "Mars": "499", "Jupiter": "599", "Saturn": "699"}
COL = {"Venus": (255, 250, 235), "Mars": (255, 140, 90), "Jupiter": (255, 232, 200), "Saturn": (240, 214, 150)}
SIZE = {"Venus": 9, "Mars": 5, "Jupiter": 7, "Saturn": 5}
# Sterne: (RA, Dekl, mag, Farbe, Name oder "")
STARS = [(88.79, 7.41, 0.5, (255, 160, 110), "Betelgeuse"), (78.63, -8.20, 0.13, (190, 210, 255), "Rigel"),
         (81.28, 6.35, 1.64, (200, 215, 255), ""), (86.94, -9.67, 2.06, (200, 215, 255), ""),
         (83.00, -0.30, 2.23, (200, 215, 255), ""), (84.05, -1.20, 1.69, (200, 215, 255), ""),
         (85.19, -1.94, 1.77, (200, 215, 255), ""), (101.29, -16.72, -1.46, (215, 230, 255), "Sirius"),
         (114.83, 5.22, 0.34, (255, 246, 225), "Procyon"), (116.33, 28.03, 1.14, (255, 206, 150), "Pollux"),
         (113.65, 31.89, 1.58, (235, 240, 255), "Castor"), (68.98, 16.51, 0.86, (255, 188, 120), "Aldebaran"),
         (79.17, 46.00, 0.08, (255, 236, 190), "Capella"), (152.09, 11.97, 1.35, (215, 225, 255), "Regulus"),
         (95.67, -17.96, 1.98, (215, 230, 255), ""), (104.66, -28.97, 1.5, (215, 230, 255), ""),
         (56.75, 24.12, 2.9, (190, 210, 255), ""), (56.2, 24.3, 3.7, (190, 210, 255), ""),
         (57.3, 24.05, 3.6, (190, 210, 255), ""), (56.46, 24.37, 3.9, (190, 210, 255), ""),
         (56.58, 23.95, 4.1, (190, 210, 255), ""), (56.30, 24.47, 4.3, (190, 210, 255), "")]
PLEIADES = [16, 17, 18, 19, 20, 21]  # Indizes in STARS
ORION = [(0, 2), (2, 4), (4, 5), (5, 6), (6, 0), (6, 3), (3, 1), (1, 4)]  # Indizes in STARS
NAMES_SHOWN = {"Orion": {"Betelgeuse", "Rigel", "Sirius"}, "Sirius": {"Sirius", "Betelgeuse", "Rigel", "Procyon"},
               "Jupiter": {"Regulus"}, "Pleiades": {"Aldebaran"}}
RAINBOW = [(255, 120, 110), (140, 255, 170), (120, 170, 255), (255, 255, 255)]  # Szintillation tief am Horizont


def fetch(code, t):
    p = dict(format="json", COMMAND=f"'{code}'", OBJ_DATA="'NO'", EPHEM_TYPE="'OBSERVER'", CENTER="'coord@399'",
             COORD_TYPE="'GEODETIC'", SITE_COORD="'0,45,0'", TLIST=f"'{t}'", TLIST_TYPE="'CAL'",
             QUANTITIES="'4'", CSV_FORMAT="'YES'")
    r = json.load(urllib.request.urlopen("https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(p), timeout=60))
    c = [x.strip() for x in r["result"].split("$$SOE")[1].split("$$EOE")[0].strip().split(",")]
    time.sleep(0.4)
    return float(c[3]), float(c[4])


CACHE = OUT / "ephemeris.json"
TIMES = sorted({c[2] for c in CELLS})
POS = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
if any(t not in POS for t in TIMES):
    POS.update({t: {n: fetch(code, t) for n, code in BODIES.items()} for t in TIMES if t not in POS})
    CACHE.write_text(json.dumps(POS), encoding="utf-8")


def star_altaz(ra, dec, t):
    T = dt.datetime.strptime(t, "%Y-%m-%d %H:%M")
    jd = (T - dt.datetime(2000, 1, 1, 12)) / dt.timedelta(days=1)
    ha = math.radians((280.46061837 + 360.98564736629 * jd) % 360 - ra)
    L, d = math.radians(LAT), math.radians(dec)
    alt = math.asin(math.sin(L) * math.sin(d) + math.cos(L) * math.cos(d) * math.cos(ha))
    az = math.atan2(-math.cos(d) * math.sin(ha), math.sin(d) * math.cos(L) - math.cos(d) * math.sin(L) * math.cos(ha))
    return math.degrees(az) % 360, math.degrees(alt)


RNG = np.random.default_rng(24)
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
FAINT = [(int(RNG.integers(0, CW)), int(RNG.integers(0, HOR)), float(RNG.random() ** 2 * 150 + 20), float(RNG.random() * 6.28))
         for _ in range(160)]
HILL = np.interp(np.arange(CW), np.linspace(0, CW, 128), fbm(77, h=4, w=128, octaves=5, base=6, wrap=False)[0])
MOON = body_sprite("moon", 26, lon0=180.0, light=(0.0, 0.0, 1.0))
HALF = body_sprite("moon", 54, lon0=180.0, light=(-0.956, 0.0, -0.29), tint=(1.9, 1.9, 1.9))  # abnehmende Sichel ~35 % (Elongation 73 Grad), Sonne im Osten (links)
MOON = body_sprite("moon", 26, lon0=180.0, light=(-0.956, 0.0, -0.29), tint=(1.9, 1.9, 1.9))


def xy(az, alt, center, px, alt0=0):
    return CW / 2 + ((az - center + 180) % 360 - 180) * px, HOR - (alt - alt0) * px


def glow(a, x, y, r, col, strength=1.4, halo=0.3, pulse=1.0):
    d = np.hypot(XX - x, YY - y)
    a += (np.exp(-(d / (r * 0.8)) ** 2) * strength + np.exp(-d / (r * 2.0 * pulse)) * halo)[..., None] * np.array(col, np.float32)


def cell(i, t):
    title, note, when, center, target, px, alt0 = CELLS[i]
    k = np.clip(YY / HOR, 0, 1)[..., None] ** 1.6
    warm = {4: (30, 36, 70), 5: (60, 52, 88)}.get(i, (20, 30, 58))  # Daemmerung / Mondlicht
    a = np.array([4, 7, 18], np.float32) * (1 - k) + np.array(warm, np.float32) * k
    for x, y, b, ph in FAINT:
        a[y, x] += b * 0.55 * (0.8 + 0.2 * math.sin(2 * math.pi * 2 * t / LOOP + ph))
    pulse = 1 + 0.1 * math.sin(2 * math.pi * 2 * t / LOOP + i)
    pts, labels = {}, []
    for j, (ra, dec, mag, col, name) in enumerate(STARS):
        az, alt = star_altaz(ra, dec, when)
        x, y = xy(az, alt, center, px, alt0)
        pts[j] = (x, y, alt)
        if alt < 1 or not -10 <= x <= CW + 10:
            continue
        r = max(1.6, 4.2 - mag * 1.1) * (1.6 if px > 5 else 1.0)
        if j in PLEIADES:  # Haufen gespreizt, sonst auf dem Handy ein einziger Punkt
            cx_, cy_ = xy(*star_altaz(56.87, 24.1, when), center, px, alt0)
            x, y = cx_ + (x - cx_) * 4.5, cy_ + (y - cy_) * 4.5
            pts[j] = (x, y, alt)
            r = 2.4
        tw = 0.85 + 0.15 * math.sin(2 * math.pi * 3 * t / LOOP + j)
        if target == "Sirius" and name == "Sirius":  # Farbwechsel, 4 Farben je Sekunde, loopt bei 8 s
            u = (t * 4) % len(RAINBOW)
            c0, c1 = RAINBOW[int(u)], RAINBOW[(int(u) + 1) % len(RAINBOW)]
            col = tuple(c0[m] + (c1[m] - c0[m]) * (u % 1) for m in range(3))
            r *= 1.25
        glow(a, x, y, r, col, strength=1.3 * tw, halo=0.22 if mag < 1 else 0.08)
        if name and name in NAMES_SHOWN.get(target, set()):
            labels.append((name, x, y, r))
    moon_at = None
    for n in BODIES:
        az, alt = POS[when][n]
        x, y = xy(az, alt, center, px, alt0)
        if alt < 1 or not 30 <= x <= CW - 30 or y < 90:  # Feldrand / Titelbereich auslassen
            continue
        if n == "Moon":
            moon_at = (x, y)
            glow(a, x, y, 20 if i == 4 else 12, (235, 236, 240), strength=0, halo=0.45)
            continue
        glow(a, x, y, SIZE[n], COL[n], halo=0.45 if n == "Venus" else 0.3, pulse=pulse if n == target or
             (target == "Jupiter" and n == "Mars") else 1.0)
        labels.append((n, x, y, SIZE[n]))
    if alt0 < 20:  # Ausschnitt reicht bis zum Horizont, sonst keinen falschen Boden zeichnen
        prof = HOR + 6 + 16 * (HILL - 0.5)
        m = np.clip(YY - prof[None, :] + 1, 0, 1)[..., None]
        a = a * (1 - m) + np.array([4, 6, 10], np.float32) * m
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    if target in ("Orion", "Sirius"):
        for p, q in ORION:
            (x1, y1, _), (x2, y2, _) = pts[p], pts[q]
            belt = target == "Orion" and (p, q) in ((4, 5), (5, 6))
            d.line([x1, y1, x2, y2], fill=ACC if belt else (120, 150, 210), width=4 if belt else 2)
    if target == "Sirius":  # Guertel -> Sirius, Pfeil laeuft im Loop
        (bx, by, _), (sx, sy, _) = pts[4], pts[7]
        ux, uy = sx - bx, sy - by
        ln = math.hypot(ux, uy)
        ux, uy = ux / ln, uy / ln
        s0, s1 = 14, ln - 16
        head = s0 + (s1 - s0) * min(1.0, (t % LOOP) / (LOOP * 0.6))
        for s in np.arange(s0, head, 14):
            d.line([bx + ux * s, by + uy * s, bx + ux * min(s + 8, head), by + uy * min(s + 8, head)], fill=ACC, width=4)
    if moon_at is not None:
        paste_center(im, HALF if i == 4 else MOON, *moon_at)
        d = ImageDraw.Draw(im)
        labels.append(("Moon", moon_at[0], moon_at[1], 20 if i == 4 else 13))
    # Ziel-Ring (Handlung: hier hinschauen)
    tx_, ty_ = None, None
    if target in POS[when]:
        tx_, ty_ = xy(*POS[when][target], center, px, alt0)
    elif target == "Sirius":
        tx_, ty_ = pts[7][:2]
    elif target == "Pleiades":
        tx_ = sum(pts[j][0] for j in PLEIADES) / len(PLEIADES)
        ty_ = sum(pts[j][1] for j in PLEIADES) / len(PLEIADES)
        labels.append(("Pleiades", tx_, ty_, 26))
    if tx_ is not None:
        rr = (34 if target == "Moon" else 24) + 5 * math.sin(2 * math.pi * 2 * t / LOOP)
        d.ellipse([tx_ - rr, ty_ - rr, tx_ + rr, ty_ + rr], outline=ACC, width=3)
    for n, x, y, r in labels:
        fo = f(20, bold=True)
        w = d.textlength(n, font=fo)
        lx = x + r + 10 if x + r + 10 + w < CW - 8 else x - r - 10 - w
        ly = y - 13
        if target == "Jupiter" and n == "Mars":
            ly = y + 2
        if n == "Aldebaran":
            lx = x - r - 10 - w
        if n == "Regulus":
            lx, ly = x - r - 10 - w, y - 4
        d.text((lx, ly), n, font=fo, fill=FG, **ST)
    for az, name in ((45, "NE"), (90, "E"), (135, "SE"), (180, "S"), (225, "SW"), (270, "W")):
        x = xy(az, 0, center, px, alt0)[0]
        if 20 <= x <= CW - 30:
            d.text((x - 10, CH - 26), name, font=f(18, bold=True), fill=ACC, **ST)
    label(im, title, note, accent=i == 5)
    return im


BG = background(1231, ["Look UP at MIDNIGHT", "on New Year's Eve"], "MIDNIGHT",
                "Jan 1, 2027 · 45° north, local time · simulation, Moon + Pleiades drawn larger",
                "Send this to who you'll count down with", "Save it: step outside after the countdown")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


if __name__ == "__main__":
    print({w: {n: (round(a), round(b)) for n, (a, b) in v.items()} for w, v in POS.items()})
    run("w16-nye-sky", OUT, frame, LOOP)
