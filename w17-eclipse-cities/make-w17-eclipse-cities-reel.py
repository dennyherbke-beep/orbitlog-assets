"""Di 29.12.2026 - "AUG 2, 2027: how much SUN will YOUR city lose?" (Raster 2x3, 8-s-Loop).
Kreuzung aus Mega-Winner w13-eclipses (Finsternis im Vergleich) und Termin-Kalender. Sonne/Mond je Stadt topozentrisch
aus JPL Horizons (Abruf 25.12.2026, 2-min-Raster, ephemeris.json: Zeit UTC, dx, dy Mond-Sonne in Bogensekunden,
Radien, Sonnenhoehe); Bedeckung = verdeckter Flaechenanteil, daraus gerechnet. Dauer der Totalitaet: Luxor ~6 min 20 s,
Malaga ~1 min 50 s (veroeffentlichte Tabellen).
    python make-w17-eclipse-cities-reel.py [--preview DIR]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import ACC, FG, f
from gridkit import CW, ST, background, compose, label, run
from skykit import XX, YY, ground, to_im

OUT = Path(__file__).resolve().parent
LOOP, CX, CY, R = 8.0, 250, 188, 66.0
E = json.loads((OUT / "ephemeris.json").read_text(encoding="utf-8"))
# Stadt, UTC-Versatz Sommerzeit, Titel, Notiz
CITIES = [("Luxor", 3, "LUXOR: TOTAL", "6 min 20 s of darkness"), ("Malaga", 2, "MÁLAGA: TOTAL", "1 min 50 s of darkness"),
          ("Madrid", 2, "MADRID", ""), ("Rome", 2, "ROME", ""), ("Paris", 2, "PARIS", ""), ("London", 1, "LONDON", "")]


def obsc(d, rs, rm):
    if d >= rs + rm:
        return 0.0
    if d <= abs(rm - rs):
        return 1.0 if rm >= rs else (rm / rs) ** 2
    a = rs * rs * math.acos((d * d + rs * rs - rm * rm) / (2 * d * rs)) + rm * rm * math.acos((d * d + rm * rm - rs * rs) / (2 * d * rm))
    a -= 0.5 * math.sqrt((-d + rm + rs) * (d + rm - rs) * (d - rm + rs) * (d + rm + rs))
    return a / (math.pi * rs * rs)


def track(name):
    rows = [r for r in E[name] if r[5] > 0]
    m = np.array([int(r[0][:2]) * 60 + int(r[0][3:]) for r in rows], float)
    v = np.array([r[1:5] for r in rows], float)
    fine = np.arange(m[0], m[-1], 0.1)
    c = np.array([np.interp(fine, m, v[:, j]) for j in range(4)])
    ob = np.array([obsc(math.hypot(x, y), a, b) for x, y, a, b in c.T])
    on = np.where(ob > 0)[0]
    full = np.where(ob >= 1)[0]
    top = int(full.mean()) if len(full) else int(ob.argmax())
    return fine, c, ob, on[0], top, on[-1]


TR = {n: track(n) for n, *_ in CITIES}
for n, *_ in CITIES:
    print(n, "max %.1f %%" % (100 * TR[n][2].max()), "UTC min", TR[n][0][TR[n][4]], "Totalitaet min", round((TR[n][2] >= 1).sum() * 0.1, 1))


def state(name, t):
    fine, c, ob, i0, top, i1 = TR[name]
    u = (t / LOOP) * 2                      # Loop startet im Maximum: 0..1 Austritt, 1..2 Eintritt
    if u < 1:
        k = top + (i1 - top) * u ** 2.2
    else:
        k = top - (top - i0) * (2 - u) ** 2.2
    k = int(round(k))
    return fine[k], c[:, k], ob[k]


def cell(i, t):
    name, off, title, note = CITIES[i]
    mins, (dx, dy, rs, rm), ob = state(name, t)
    s = R / rs
    mx, my, rmp = CX - dx * s, CY - dy * s, rm * s     # Osten links, Norden oben
    tot = float(np.clip((ob - 0.985) / 0.015, 0, 1)) if i < 2 else 0.0
    dim = 1 - 0.45 * ob ** 2 - 0.45 * tot
    k = np.clip(YY / 300, 0, 1)[..., None] ** 1.2
    a = (np.array([44, 92, 176], np.float32) * (1 - k) + np.array([138, 180, 226], np.float32) * k) * dim
    a += tot * k * np.array([120, 62, 20], np.float32)
    r = np.hypot(XX - CX, YY - CY)
    a += (np.exp(-np.clip(r - R, 0, None) / 26) * 0.55 * (1 - ob) + np.exp(-np.clip(r - R, 0, None) / 12) * 0.35 * (1 - tot))[..., None] * \
        np.array([255, 214, 130], np.float32)
    if tot > 0:
        th = np.arctan2(YY - CY, XX - CX)
        st = 1 + 0.35 * np.sin(th * 5 + 1) + 0.25 * np.sin(th * 11 + 2)
        a += (np.exp(-np.clip(r - R, 0, None) / (26 * st)) * tot)[..., None] * np.array([230, 236, 255], np.float32)
    sky_c = a.copy()
    sun = np.clip(R + 0.5 - r, 0, 1)[..., None]
    limb = np.sqrt(np.clip(1 - (r / R) ** 2, 0, 1))[..., None]
    a = a * (1 - sun) + (np.array([255, 176, 60], np.float32) * (1 - limb) + np.array([255, 232, 150], np.float32) * limb) * sun
    md = np.hypot(XX - mx, YY - my)
    occ = np.clip(rmp + 0.5 - md, 0, 1)[..., None]
    dark = sun * occ                         # Mond nur vor der Sonnenscheibe sichtbar, ausser bei Totalitaet
    a = a * (1 - dark) + np.array([14, 18, 30], np.float32) * dark
    if tot > 0:
        o2 = occ * tot
        a = a * (1 - o2) + np.array([8, 9, 14], np.float32) * o2
    im = to_im(ground(a, hor=296))
    pk = int(round(100 * TR[name][2].max()))
    label(im, title if i < 2 else f"{title}: {pk}%", note, accent=i < 2)
    d = ImageDraw.Draw(im)
    h = int(mins // 60 + off)
    clock = f"{(h - 1) % 12 + 1}:{int(mins % 60):02d} {'AM' if h < 12 else 'PM'}"
    d.text((16, 262), clock, font=f(26, bold=True), fill=FG, **ST)
    pct = f"{int(ob * 100 + (0.5 if ob < 0.99 else 0))}% covered"
    fo = f(26, bold=True)
    d.text((CW - 16 - d.textlength(pct, font=fo), 262), pct, font=fo, fill=ACC, **ST)
    return im


BG = background(292, ["AUG 2, 2027: how much SUN", "will YOUR city lose?"], "AUG 2, 2027",
                "Local time · Sun shown as through eclipse glasses, enlarged · never look without them · simulation",
                "Send this to who you'd travel with", "Save it: only a narrow strip gets TOTAL")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


run("w17-eclipse-cities", OUT, frame, LOOP)
