"""Do 24.12.2026 - "What was the CHRISTMAS STAR? 6 theories" (Raster 2x3, 8-s-Loop, Termin Heiligabend).
Bahnen/Abstaende: JPL Horizons (DE441), eigener Abruf 20.12.2026: Jupiter-Saturn 7 v. Chr. (29.5., 1.10., 5.12., je ~1 Grad),
Jupiter-Regulus 3/2 v. Chr. (14.9., 17.2., 9.5.), Venus-Jupiter 17.6.2 v. Chr. (0,6 Bogenminuten), Mond bedeckt Jupiter 17.4.6 v. Chr.
bei Tag (Jerusalem). Komet: "Besenstern" 5 v. Chr., chinesische Aufzeichnungen, > 70 Tage.
    python make-w16-christmas-star-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import ACC, FG, f
from gridkit import ST, background, compose, label, run
from skykit import XX, YY, cached, glow, ground, radec, sky, to_im

OUT = Path(__file__).resolve().parent
LOOP = 8.0
JUP, SAT, VEN, REG = (255, 232, 200), (240, 206, 140), (255, 250, 235), (190, 210, 255)


def fetch():
    g = dict(COORD_TYPE="'GEODETIC'", SITE_COORD="'35.2,31.77,0.8'")
    js = ("BC 0007-May-01", "BC 0007-Dec-31", "2d")
    jr = ("BC 0003-Aug-25", "BC 0002-Jun-01", "2d")
    vj = ("BC 0002-Jun-12", "BC 0002-Jun-23", "2h")
    jm = ("BC 0006-Apr-17 08:00", "BC 0006-Apr-17 12:30", "5m")
    return {"js": [radec(5, *js), radec(6, *js)], "jr": [radec(5, *jr)], "vj": [radec(299, *vj), radec(5, *vj)],
            "jm": [radec(5, *jm, center="coord@399", **g), radec(301, *jm, center="coord@399", **g)]}


E = cached(OUT / "ephemeris.json", fetch)


def rel(a, b):
    """Ort a relativ zu b in Grad (x nach rechts = Westen, y nach unten = Sueden, wie beim Blick nach Sueden)."""
    return [(-(p[1] - q[1]) * math.cos(math.radians(q[2])), -(p[2] - q[2])) for p, q in zip(a, b)]


TR = {"js": rel(*E["js"]), "jr": rel(E["jr"][0], [(0, 152.23, 11.97)] * len(E["jr"][0])), "vj": rel(*E["vj"]), "jm": rel(*E["jm"])}


def at(track, u):
    s = u * (len(track) - 1)
    i = min(int(s), len(track) - 2)
    return tuple(track[i][k] + (track[i + 1][k] - track[i][k]) * (s - i) for k in (0, 1))


def phase(t, start):
    """Loop-Position 0..1 (t=0 -> start) und Blende an den Enden."""
    u = (t / LOOP + start) % 1
    return u, min(1.0, u / 0.06, (1 - u) / 0.06)


def lines(a, seqs, col):
    im = to_im(a)
    d = ImageDraw.Draw(im)
    for s in seqs:
        d.line(s, fill=col, width=2, joint="curve")
    return np.asarray(im, np.float32).copy()


def names(im, items):
    d = ImageDraw.Draw(im)
    for n, x, y in items:
        d.text((x, y), n, font=f(20, bold=True), fill=FG, **ST)
    return im


def dance(t, key, px, cx, cy, start, fixed, fcol, fxy):
    a = sky(t, LOOP)
    pts = [(cx + x * px, cy + y * px) for x, y in TR[key]]
    a = lines(a, [pts], (84, 104, 152))
    glow(a, cx, cy, 8, fcol, halo=0.35)
    u, al = phase(t, start)
    x, y = at(TR[key], u)
    x, y = cx + x * px, cy + y * px
    glow(a, x, y, 11, JUP, strength=1.5 * al, halo=0.45 * al)
    im = to_im(ground(a))
    return names(im, [(fixed, *fxy)] + ([("Jupiter", x - 34, y - 42)] if al > 0.5 else []))


def moon(t):
    """Taghimmel; schmale Mondsichel (Sonne 13 Grad entfernt) zieht ueber Jupiter. Durchmesser 0,5 Grad = 120 px."""
    k = (YY / 330)[..., None]
    a = np.array([52, 104, 176], np.float32) * (1 - k) + np.array([140, 178, 214], np.float32) * k
    u, al = phase(t, 0.30)
    x, y = at(TR["jm"], u)
    cx, cy, R = 300, 195, 60
    jx, jy = cx + x * 240, cy + y * 240
    glow(a, jx, jy, 6, (255, 250, 235), strength=0.9 * al, halo=0.25 * al)
    d = np.hypot(XX - cx, YY - cy)
    disc = np.clip(R - d + 0.5, 0, 1)[..., None]
    base = np.array([52, 104, 176], np.float32) * (1 - k) + np.array([140, 178, 214], np.float32) * k
    a = a * (1 - disc) + (base + 7) * disc
    # Sichel zeigt zur Sonne: 13 Grad westlich und etwas suedlich -> rechts unten
    cres = np.clip(R - d + 0.5, 0, 1) * np.clip((np.hypot(XX - cx + 7, YY - cy + 3) - R) / 3, 0, 1)
    a += cres[..., None] * np.array([120, 105, 80], np.float32)
    im = to_im(ground(a, col=(58, 46, 36)))
    return names(im, [("Moon", cx + 64, cy - 44)] + ([("Jupiter", *((jx - 34, jy - 40) if jx < cx else (jx + 14, jy - 13)))] if al > 0.5 and math.hypot(jx - cx, jy - cy) > R + 8 else []))


def comet(t):
    a = sky(t, LOOP, low=(34, 34, 62))
    hx, hy = 250, 230
    ux, uy = math.cos(math.radians(-38)), math.sin(math.radians(-38))
    s = (XX - hx) * ux + (YY - hy) * uy
    q = -(XX - hx) * uy + (YY - hy) * ux
    for bend, wid, ln, col, st in ((0.0011, 0.16, 120, (255, 226, 178), 0.85), (0.0, 0.05, 170, (130, 180, 255), 0.7)):
        w = 5 + wid * np.clip(s, 0, None)
        fl = 1 + 0.12 * np.sin(s / 26 - 2 * math.pi * 3 * t / LOOP)
        a += (np.exp(-((q - bend * s ** 2) / w) ** 2) * np.exp(-np.clip(s, 0, None) / ln) * (s > -4) * st * fl)[..., None] * np.array(col, np.float32)
    glow(a, hx, hy, 11 + 0.8 * math.sin(2 * math.pi * 2 * t / LOOP), (240, 250, 240), strength=1.5, halo=0.5)
    return to_im(ground(a))


def merge(t):
    a = sky(t, LOOP, top=(24, 26, 62), low=(196, 104, 70), dim=0.25)
    u, al = phase(t, 0.5136)  # t=0: 17. Juni 18 UTC
    x, y = at(TR["vj"], u)
    cx, cy, px = 320, 190, 34
    close = math.exp(-(math.hypot(x, y) / 0.5) ** 2)
    glow(a, cx + x * px / 2, cy + y * px / 2, 11 + 3 * close, VEN, strength=1.5 * al, halo=0.5 * al, spikes=(10 + 45 * close) * al + 0.1)
    glow(a, cx - x * px / 2, cy - y * px / 2, 9, JUP, strength=1.4 * al, halo=0.35 * al)
    im = to_im(ground(a, col=(16, 10, 12)))
    if al < 0.5:
        return im
    if close > 0.5:
        return names(im, [("Venus + Jupiter", cx - 72, cy + 34)])
    return names(im, [("Venus", cx + x * px / 2 - 28, cy + y * px / 2 + 18), ("Jupiter", cx - x * px / 2 - 34, cy - y * px / 2 - 42)])


def nothing(t):
    a = ground(sky(t, LOOP, dim=1.0))
    im = to_im(a)
    d = ImageDraw.Draw(im)
    cx, cy = 330, 185
    k = 0.65 + 0.35 * math.sin(2 * math.pi * 2 * t / LOOP)
    col = tuple(int(c * k) for c in ACC)
    p = []
    for j in range(8):
        r, w = (74 if j % 2 == 0 else 26), math.radians(45 * j - 90)
        p.append((cx + r * math.cos(w), cy + r * math.sin(w)))
    for j in range(8):  # gestrichelter Stern = fehlt
        (x1, y1), (x2, y2) = p[j], p[(j + 1) % 8]
        for s in np.arange(0, 1, 0.2):
            d.line([x1 + (x2 - x1) * s, y1 + (y2 - y1) * s, x1 + (x2 - x1) * (s + 0.11), y1 + (y2 - y1) * (s + 0.11)], fill=col, width=3)
    fo = f(34, bold=True)
    d.text((cx - d.textlength("?", font=fo) / 2, cy - 24), "?", font=fo, fill=FG, **ST)
    return im


CELLS = [("7 BC", "Jupiter passes Saturn 3 times", lambda t: dance(t, "js", 50, 260, 235, 0.62, "Saturn", SAT, (232, 252))),
         ("6 BC", "the Moon hides Jupiter, by day", moon),
         ("5 BC", 'a "broom star" in Chinese records', comet),
         ("3-2 BC", "Jupiter passes the king star 3 times", lambda t: dance(t, "jr", 29, 285, 195, 0.62, "Regulus", REG, (249, 214))),
         ("2 BC", "Venus + Jupiter almost touch", merge),
         ("NO STAR AT ALL?", "a story, not a sighting", nothing)]


def cell(i, t):
    title, note, fn = CELLS[i]
    im = fn(t)
    label(im, f"{i + 1} · {title}", note, accent=i == 5)
    return im


BG = background(1225, ["What was the CHRISTMAS", "STAR? 6 theories"], "6 theories",
                "Planet paths: NASA/JPL Horizons · cells not to the same scale · simulation",
                "Send this to your family chat", "Save it for the dinner table")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


if __name__ == "__main__":
    for k, v in TR.items():
        m = min(range(len(v)), key=lambda i: math.hypot(*v[i]))
        print(k, len(v), "min bei", round(m / (len(v) - 1), 3), E[k][0][m][0], round(math.hypot(*v[m]), 3),
              "x", round(min(p[0] for p in v), 1), round(max(p[0] for p in v), 1), "y", round(min(p[1] for p in v), 1), round(max(p[1] for p in v), 1))
    run("w16-christmas-star", OUT, frame, LOOP)
