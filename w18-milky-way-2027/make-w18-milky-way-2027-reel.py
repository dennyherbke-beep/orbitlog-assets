"""Mo 04.01.2027 - "6 weekends to see the MILKY WAY in 2027" (Raster 2x3, 8-s-Loop, Kalender mit Handlung).
Variante der Kalender-Winner (Jan-Dates 64,6K), neues Motiv. Milchstrasse prozedural in galaktischen Koordinaten, per Pixel fuer
40 Grad N, Datum und Uhrzeit an den Horizont gerechnet; echte Sterne von Skorpion/Schuetze (J2000). Der Loop schwenkt +-40 min.
Neumonde 2027 (JPL Horizons, Abruf 29.12.2026): 06./07.4., 06.5., 04.6., 04.7., 02.8., 31.8. Mond zu allen Zeiten unter dem Horizont
(moon.json, 40 N, wird beim Lauf geprueft).
    python make-w18-milky-way-2027-reel.py [--preview DIR]
"""
import datetime as dt
import math
import sys
from pathlib import Path

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm
from brandkit import ACC, f
from gridkit import CW, CH, ST, background, compose, label, run
from skykit import HILL, XX, YY, cached, radec, silhouette, star_altaz, to_im

OUT = Path(__file__).resolve().parent
LOOP, HOR, PX, LAT = 8.0, 292, 6.0, 40.0


def P(d, s, pts, fill=255):
    d.polygon([(x * s, y * s) for x, y in pts], fill=fill)


def hills(d, s, base, amp=10):
    P(d, s, [(x, base + amp * (HILL[x] - 0.5)) for x in range(0, CW, 4)] + [(CW, CH), (0, CH)])


def pines(d, s):
    hills(d, s, 304)
    r = np.random.default_rng(3)
    for x in list(range(-6, 150, 17)) + list(range(372, 510, 17)):
        h = r.uniform(34, 74) * (1.15 if x < 80 or x > 440 else 0.8)
        for j in range(4):
            y, w = 308 - h + j * h * 0.22, (6 + j * 4) * h / 60
            P(d, s, [(x, y), (x - w, y + h * 0.36), (x + w, y + h * 0.36)])


def person(d, s, x, h):
    y = 306
    d.ellipse([(x - h * 0.09) * s, (y - h) * s, (x + h * 0.09) * s, (y - h * 0.80) * s], fill=255)
    P(d, s, [(x - h * .13, y - h * .77), (x + h * .13, y - h * .77), (x + h * .11, y - h * .38), (x + h * .12, y), (x + h * .03, y), (x, y - h * .34), (x - h * .03, y), (x - h * .12, y), (x - h * .11, y - h * .38)])


def couple(d, s):
    hills(d, s, 306, 6)
    person(d, s, 92, 58)
    person(d, s, 114, 52)
    P(d, s, [(97, 268), (110, 266), (110, 271), (97, 273)])


def butte(d, s):
    hills(d, s, 308, 5)
    P(d, s, [(20, 310), (48, 278), (58, 250), (118, 248), (126, 276), (160, 310)])
    P(d, s, [(390, 310), (410, 284), (416, 262), (440, 260), (446, 284), (470, 310)])


def scope(d, s):
    hills(d, s, 306, 6)
    person(d, s, 70, 56)
    P(d, s, [(96, 270), (144, 238), (150, 247), (102, 279)])
    for x in (104, 122, 140):
        P(d, s, [(120, 262), (124, 262), (x + 2, 308), (x - 1, 308)])


def tent(d, s):
    hills(d, s, 306, 6)
    P(d, s, [(50, 308), (100, 258), (160, 308)])


def light(d, s):
    P(d, s, [(0, 300), (70, 288), (150, 298), (190, 312), (500, 312), (500, 330), (0, 330)])
    P(d, s, [(80, 294), (86, 232), (102, 232), (108, 294)])
    d.rectangle([82 * s, 227 * s, 106 * s, 232 * s], fill=255)
    d.rectangle([88 * s, 214 * s, 100 * s, 228 * s], fill=255)
    P(d, s, [(85, 215), (94, 204), (103, 215)])


# Titel, Zeit in UTC bei lon=0 (Ortszeit = Sommerzeit = UTC+1), Vordergrund
CELLS = [("SUN APR 11 · 4:30 AM", "2027-04-11 03:30", pines), ("SUN MAY 9 · 3:30 AM", "2027-05-09 02:30", butte),
         ("SUN JUN 6 · 1:30 AM", "2027-06-06 00:30", scope), ("SAT JUL 3 · MIDNIGHT", "2027-07-03 23:00", couple),
         ("SAT JUL 31 · 10:30 PM", "2027-07-31 21:30", tent), ("SAT AUG 28 · 9:30 PM", "2027-08-28 20:30", light)]
HOW = ["set the alarm", "before dawn", "short night, high core", "best night, July 4 weekend", "right after dark", "easiest: no late night"]
DIRS = ["N", "NE", "EAST", "SE", "SOUTH", "SW", "WEST", "NW"]

# --- Milchstrasse in (l, b): l -180..180, b -40..40, 0,1-Grad-Raster
GH, GW = 800, 3600
B_, L_ = np.mgrid[0:GH, 0:GW].astype(np.float32)
B_, L_ = B_ / 10 - 40, L_ / 10 - 180


def tex(seed, base):
    x = fbm(seed, h=GH, w=GW, octaves=7, base=base, wrap=True)
    return ((x - x.mean()) / x.std()).astype(np.float32)


N1, N2, N3 = tex(12, 5), tex(57, 9), tex(91, 14)
band = np.exp(-np.abs(B_ + 0.8) / (5.0 + 0.9 * N1)) * (0.34 + 0.40 * np.exp(-(L_ / 45) ** 2))
bulge = np.exp(-np.sqrt((L_ / 12) ** 2 + ((B_ + 2.2) / 7) ** 2))
cloud = np.exp(-((L_ - 13) / 3.2) ** 2 - ((B_ + 2.8) / 2.0) ** 2) * 0.35 + np.exp(-((L_ - 2) / 4.5) ** 2 - ((B_ + 3.4) / 2.0) ** 2) * 0.35
LUM = (band + 0.62 * bulge + cloud) * np.clip(1 + 0.20 * N2 + 0.20 * N3, 0.15, 2)
rift = np.exp(-((B_ - 0.9 - 0.9 * N1 - 0.05 * np.clip(L_, 0, 60)) / (2.3 + 0.6 * N2)) ** 2)
pipe = np.exp(-((B_ - 6 - 1.3 * N2 - (L_ - 2) * 0.45) / 1.5) ** 2) * np.exp(-((L_ - 3) / 9) ** 2)
fil = np.clip(N3 * 0.6 + N2 * 0.6 - 0.35, 0, 2) * np.exp(-(B_ / 6) ** 2)
DUST = np.clip(rift * (1.0 + 0.55 * N3 + 0.35 * N2), 0, 2.2) * (0.35 + 0.65 * np.exp(-((L_ - 12) / 45) ** 2)) + 0.7 * np.clip(pipe * (1 + 0.6 * N3), 0, 1.5) + 0.55 * fil
LUM *= np.exp(-1.55 * DUST)
LUM = 1.12 * (1 - np.exp(-1.75 * LUM ** 1.35))                              # Belichtung: Kern nicht ausgebrannt
warm = np.exp(-(L_ / 36) ** 2)[..., None]
red = np.clip(DUST, 0, 1.6)[..., None] * warm                       # Staub roetet
GAL = LUM[..., None] * (np.array([255, 216, 172], np.float32) * warm + np.array([176, 196, 240], np.float32) * (1 - warm)) * (1 - red * np.array([0.0, 0.10, 0.20], np.float32))
for gl, gb, r, w in ((6.0, -1.2, 0.8, 1.0), (7.0, -0.3, 0.5, 0.7), (15.1, -0.7, 0.6, 0.8), (17.0, 0.8, 0.6, 0.6), (351.2 - 360, 0.6, 0.7, 0.6)):
    GAL += (np.exp(-((L_ - gl) ** 2 + (B_ - gb) ** 2) / r ** 2) * w * 0.45)[..., None] * np.array([255, 90, 130], np.float32)

RNG = np.random.default_rng(8)
p = (LUM.ravel() + 0.05) / (LUM.ravel() + 0.05).sum()
ix = RNG.choice(p.size, 9000, p=p)
SL, SB = L_.ravel()[ix] + RNG.random(ix.size) * 0.1, B_.ravel()[ix] + RNG.random(ix.size) * 0.1
FL, FB = RNG.uniform(-180, 180, 2600), np.degrees(np.arcsin(RNG.uniform(-0.64, 0.64, 2600)))
SL, SB = np.concatenate([SL, FL]), np.concatenate([SB, FB])
SM = RNG.random(SL.size) ** 5 * 190 + 22
# helle Sterne Skorpion/Schuetze: RA, Dekl, Radius, Farbe
O, W_ = (255, 150, 100), (215, 226, 255)
BRIGHT = [(247.35, -26.43, 3.4, O), (240.08, -22.62, 2.4, W_), (239.71, -26.11, 2.2, W_), (241.36, -19.81, 2.2, W_), (252.54, -34.29, 2.2, W_), (263.40, -37.10, 2.8, W_),
          (264.33, -43.0, 2.4, W_), (276.04, -34.38, 2.6, W_), (283.82, -26.30, 2.4, W_), (275.25, -29.83, 2.0, W_), (285.65, -29.88, 2.0, W_), (276.99, -25.42, 2.0, W_),
          (271.45, -30.42, 1.9, W_), (281.41, -26.99, 1.8, W_), (286.74, -27.67, 1.7, W_)]
M = np.array([[-0.0548755604, -0.8734370902, -0.4838350155], [0.4941094279, -0.4448296300, 0.7469822445], [-0.8676661490, -0.1980763734, 0.4559837762]])


def lst(when):
    jd = (when - dt.datetime(2000, 1, 1, 12)) / dt.timedelta(days=1)
    return math.radians((280.46061837 + 360.98564736629 * jd) % 360)


def rot(th):
    """Matrix aequatorial -> Horizont (Nord, Ost, Zenit) fuer Sternzeit th."""
    L = math.radians(LAT)
    z = np.array([math.cos(L) * math.cos(th), math.cos(L) * math.sin(th), math.sin(L)])
    e = np.array([-math.sin(th), math.cos(th), 0.0])
    return np.array([np.cross(z, e), e, z])


def unit(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)])


GS = M.T @ unit(SL, SB)
BS = unit(np.array([b[0] for b in BRIGHT]), np.array([b[1] for b in BRIGHT]))
INFO = []
for title, utc, fn in CELLS:
    az, alt = star_altaz(266.42, -29.01, utc, lat=LAT)
    INFO.append((az, alt, silhouette(fn)))
    print(title, "Zentrum Az %.0f Hoehe %.0f" % (az, alt), DIRS[int((az + 22.5) // 45) % 8])
KS = np.clip(YY / HOR, 0, 1)[..., None]
XT = np.clip((np.arcsin(np.clip((HOR - YY) / PX / 57.3, 0, 1))), 0, 1)[..., None]


def cell(i, t):
    title, utc, _ = CELLS[i]
    az0, _, mask = INFO[i]
    when = dt.datetime.strptime(utc, "%Y-%m-%d %H:%M") + dt.timedelta(minutes=40 * math.sin(2 * math.pi * t / LOOP))
    R = rot(lst(when))
    c = az0 + (0 if i in (2, 3) else 0)
    A = np.radians(c + (XX - CW * 0.54) / PX)
    H = np.radians((HOR - YY) / PX)
    v = np.stack([np.cos(H) * np.cos(A), np.cos(H) * np.sin(A), np.sin(H)])
    g = np.tensordot(M @ R.T, v, axes=1)
    l, b = np.degrees(np.arctan2(g[1], g[0])), np.degrees(np.arcsin(np.clip(g[2], -1, 1)))
    u, w = (l + 180) * 10, np.clip((b + 40) * 10, 0, GH - 1.01)
    u0, w0 = np.floor(u).astype(int), np.floor(w).astype(int)
    fu, fw = (u - u0)[..., None], (w - w0)[..., None]
    q = lambda y, x: GAL[y, x % GW]
    gal = (q(w0, u0) * (1 - fu) + q(w0, u0 + 1) * fu) * (1 - fw) + (q(w0 + 1, u0) * (1 - fu) + q(w0 + 1, u0 + 1) * fu) * fw
    ext = np.clip(np.sin(np.clip(H, 0, 1))[..., None] * 5, 0, 1) ** 0.5          # Dunst am Horizont
    a = np.array([5, 8, 20], np.float32) * (1 - KS) + np.array([26, 32, 50], np.float32) * KS ** 3 + np.array([6, 9, 16], np.float32)
    a = a + gal * 0.92 * ext
    s = R @ GS
    saz, sal = np.degrees(np.arctan2(s[1], s[0])), np.degrees(np.arcsin(s[2]))
    x, y = CW * 0.54 + ((saz - c + 180) % 360 - 180) * PX, HOR - sal * PX
    ok = (x > 1) & (x < CW - 2) & (y > 1) & (y < HOR)
    x, y, m = x[ok], y[ok], SM[ok]
    xi, yi = x.astype(int), y.astype(int)
    fx, fy = x - xi, y - yi
    for dx, dy, wt in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        np.add.at(a, (yi + dy, xi + dx), (m * wt)[:, None] * np.array([1.0, 0.98, 0.95], np.float32))
    s = R @ BS
    saz, sal = np.degrees(np.arctan2(s[1], s[0])), np.degrees(np.arcsin(s[2]))
    for k, (_, _, r, col) in enumerate(BRIGHT):
        x, y = CW * 0.54 + ((saz[k] - c + 180) % 360 - 180) * PX, HOR - sal[k] * PX
        d = np.hypot(XX - x, YY - y)
        a += (np.exp(-(d / (r * 0.75)) ** 2) * 1.3 + np.exp(-d / (r * 1.6)) * 0.25)[..., None] * np.array(col, np.float32)
    if i == 5:                                                       # Leuchtfeuer
        a += (np.exp(-np.hypot(XX - 94, YY - 221) / 12) * (0.75 + 0.25 * math.cos(2 * math.pi * 2 * t / LOOP)))[..., None] * np.array([255, 220, 150], np.float32)
    a = a * (1 - mask) + np.array([4, 5, 9], np.float32) * mask
    if i == 4:                                                       # Zeltlicht
        a += (mask[..., 0] * np.exp(-((XX - 102) / 34) ** 2 - ((YY - 298) / 24) ** 2) * (YY < 307))[..., None] * np.array([235, 130, 45], np.float32) * 0.8
    im = to_im(a)
    label(im, title, f"look {DIRS[int((az0 + 22.5) // 45) % 8]}, {HOW[i]}", accent=i == 3)
    return im


BG = background(518, ["6 WEEKENDS to see the", "MILKY WAY in 2027"], "MILKY WAY",
                "Around 40° north, local time, far from city lights · as a camera sees it, simulation",
                "Send this to who you'd drive out with", "Save it: 6 dates, no Moon in the sky")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


if __name__ == "__main__":
    MOON = cached(OUT / "moon.json", lambda: {u: radec("301", u, u[:-2] + "59", "29m", center="coord@399", COORD_TYPE="'GEODETIC'", SITE_COORD="'0,40,0'")[0][1:] for _, u, _ in CELLS})
    SUN = cached(OUT / "sun.json", lambda: {u: radec("10", u, u[:-2] + "59", "29m")[0][1:] for _, u, _ in CELLS})
    for title, u, _ in CELLS:
        print(title, "Mondhoehe %.0f" % star_altaz(*MOON[u], u, lat=LAT)[1], "Sonnenhoehe %.0f" % star_altaz(*SUN[u], u, lat=LAT)[1])
    run("w18-milky-way-2027", OUT, frame, LOOP)
