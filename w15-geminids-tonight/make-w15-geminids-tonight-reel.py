"""Woche 15, So 13.12.2026 19:00 UTC - Raster-Loop "What TONIGHT'S GEMINIDS look like, hour by hour" (Typ-A-Blick mit
Himmelstermin, Regel 14; Folge-Reel zu w15-geminids-sky vom 08.12. mit 19 Shares; 8-s-Loop).
6 Felder = 20, 22, 0, 2, 4, 6 Uhr Ortszeit (mittlere Ortszeit) in der Nacht 13./14.12.2026, Blick zum Radianten.
Radiant RA 112 Grad / Dekl. +33 Grad (IMO). Hoehe/Azimut fuer 45 Grad N mit GMST-Formel nachgerechnet (Lauf 09.12.):
  20 h 23 Grad, 22 h 43, 0 h 64, 2 h 78, 4 h 63, 6 h 42.
Rate = ZHR x sin(Hoehe), ZHR ~120 (EarthSky; IMO bis 150), dunkler Himmel (Grenzgroesse 6,5): ~45, 80, 105, 115, 105, 80 pro Stunde.
Maximum ~14.12. 05:44 UTC (EarthSky), Mond ~20 % beleuchtet, geht am Abend unter (JPL Horizons, Lauf 04.12.).
Meteor-Anzahl im Bild proportional zur Rate, stark beschleunigt (Simulation, im Bild markiert).
Hook-Varianten: 1 "What TONIGHT'S GEMINIDS look like, hour by hour" (gewaehlt) 2 "Set an alarm for 2 AM"
3 "The best meteor shower of 2026 is TONIGHT" 4 "Don't go out at 8 PM. Here's why"
    python make-w15-geminids-tonight-reel.py [--preview DIR]
"""
import datetime as dt
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm
from brandkit import S, FG, SEC, ACC, f, downscale
from reelkit import new_frame, header_band, encode, cinematic

OUT = Path(__file__).resolve().parent
NAME = "w15-geminids-tonight"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
HOR = 292
LAT, RA, DEC, ZHR = 45.0, 112.0, 33.0, 120

HOURS = [(20, "8 PM", "Gemini rising"), (22, "10 PM", ""), (24, "MIDNIGHT", ""),
         (26, "2 AM", "Gemini highest"), (28, "4 AM", ""), (30, "6 AM", "dawn")]


def gmst(t):
    jd = (t - dt.datetime(2000, 1, 1, 12)) / dt.timedelta(days=1)
    return (280.46061837 + 360.98564736629 * jd) % 360


def altaz(h):
    t = dt.datetime(2026, 12, 13) + dt.timedelta(hours=h)               # Laenge 0 -> mittlere Ortszeit = UTC
    ha, L, d = math.radians(gmst(t) - RA), math.radians(LAT), math.radians(DEC)
    alt = math.asin(math.sin(L) * math.sin(d) + math.cos(L) * math.cos(d) * math.cos(ha))
    az = math.atan2(-math.cos(d) * math.sin(ha), math.sin(d) * math.cos(L) - math.cos(d) * math.sin(L) * math.cos(ha))
    return math.degrees(alt), math.degrees(az) % 360


DATA = []
for h, lab, extra in HOURS:
    alt, az = altaz(h)
    rate = int(round(ZHR * math.sin(math.radians(alt)) / 5.0) * 5)
    DATA.append((lab, extra, alt, az, rate))

YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
RNG = np.random.default_rng(14)
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(0, HOR)), float(RNG.uniform(60, 260)) * float(RNG.random() ** 2 + 0.3))
         for _ in range(260)]
HILL = np.interp(np.arange(CW), np.linspace(0, CW, 128), fbm(55, h=4, w=128, octaves=5, base=6, wrap=False)[0])
TREES = [(int(RNG.integers(0, CW)), int(RNG.integers(12, 34))) for _ in range(18)]


def radiant_xy(alt, az):
    x = 90 + (az - 60) / 240 * 320
    y = HOR - alt / 90 * (HOR - 120)
    return x, y


def meteors(i, rate):
    rng = np.random.default_rng(100 + i)
    n = max(4, int(round(rate / 3)))
    out = []
    for _ in range(n):
        out.append((rng.uniform(0, LOOP), rng.uniform(0, 2 * math.pi), rng.uniform(40, 150), rng.uniform(45, 110),
                    rng.uniform(0.6, 1.0)))
    return out


METEORS = [meteors(i, d[4]) for i, d in enumerate(DATA)]
DUR = 0.7


def cell_image(i, t):
    lab, extra, alt, az, rate = DATA[i]
    dawn = 1.0 if i == 5 else 0.0
    top = np.array([3, 5, 14], np.float32)
    bot = np.array([14, 22, 46], np.float32) + dawn * np.array([36, 58, 96], np.float32)
    tt = np.clip(YY / HOR, 0, 1)[..., None] ** 1.6
    a = top * (1 - tt) + bot * tt
    for x, y, b in STARS:
        a[y, x] += b * (1 - 0.6 * dawn * y / HOR)
    rx, ry = radiant_xy(alt, az)
    # Castor + Pollux (Radiant liegt nahe Castor)
    for sx, sy, b, nm in ((rx - 4, ry - 8, 255, "Castor"), (rx + 16, ry + 22, 255, "Pollux")):
        d = np.hypot(XX - sx, YY - sy)
        a += np.exp(-(d / 2.2) ** 2)[..., None] * np.array([255, 240, 215], np.float32) * (b / 255)
    for t0, ang, r0, ln, br in METEORS[i]:
        dtm = (t - t0) % LOOP
        if dtm > DUR:
            continue
        p = dtm / DUR
        r1 = r0 + ln * p
        x1, y1 = rx + math.cos(ang) * r1, ry + math.sin(ang) * r1
        x0, y0 = rx + math.cos(ang) * (r1 - ln * 0.6), ry + math.sin(ang) * (r1 - ln * 0.6)
        vx, vy = x1 - x0, y1 - y0
        L2 = vx * vx + vy * vy + 1e-6
        u = np.clip(((XX - x0) * vx + (YY - y0) * vy) / L2, 0, 1)
        dist = np.hypot(XX - (x0 + u * vx), YY - (y0 + u * vy))
        fade = math.sin(math.pi * p) * br
        a += ((np.exp(-(dist / 1.5) ** 2) + 0.35 * np.exp(-dist / 4.0)) * u ** 1.3 * fade)[..., None] * np.array([235, 245, 255], np.float32) * 1.4
    prof = HOR + 6 + 16 * (HILL - 0.5)
    for tx, th in TREES:
        prof = np.minimum(prof, HOR + 4 - th * np.clip(1 - np.abs(np.arange(CW) - tx) / (th * 0.35), 0, 1))
    m = np.clip(YY - prof[None, :] + 1, 0, 1)[..., None]
    a = a * (1 - m) + np.array([4, 6, 10], np.float32) * m
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.text((rx + 24, ry - 18), "Gemini", font=f(18), fill=(190, 200, 225), stroke_width=2, stroke_fill=(4, 6, 12))
    return im


def background():
    img, _ = new_frame(214)
    header_band(img, ["What TONIGHT'S GEMINIDS", "look like, hour by hour"], "GEMINIDS")
    d = ImageDraw.Draw(img)
    foot = "Night of Dec 13-14 · dark sky, local time, northern mid-latitudes · simulation, sped up"
    d.text(((W * S - d.textlength(foot, font=f(20 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(20 * S), fill=SEC)
    cta = "Send this to who you're watching with"
    d.text(((W * S - d.textlength(cta, font=f(34 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta,
           font=f(34 * S, bold=True), fill=FG)
    sv = "Save it: tonight, after midnight, look up"
    d.text(((W * S - d.textlength(sv, font=f(26 * S))) / 2, (GRID_TOP + 3 * CH + 98) * S), sv, font=f(26 * S), fill=SEC)
    return downscale(img, W, H)


BG = background()


def cell_origin(i):
    return X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH


def frame(t):
    im = BG.copy()
    st = dict(stroke_width=3, stroke_fill=(8, 10, 14))
    for i, (lab, extra, alt, az, rate) in enumerate(DATA):
        x0, y0 = cell_origin(i)
        c = cell_image(i, t)
        d = ImageDraw.Draw(c)
        d.text((16, 12), lab, font=f(32, bold=True), fill=ACC if i == 3 else FG, **st)
        note = f"~{rate} meteors/hour" + (f" · {extra}" if extra else "")
        d.text((16, 52), note, font=f(22), fill=(230, 232, 238), **st)
        d.rectangle([0, 0, CW - 1, CH - 1], outline=(8, 10, 14), width=4)
        im.paste(c, (x0, y0))
    return im


def main():
    print([(d[0], round(d[2]), round(d[3]), d[4]) for d in DATA])
    if "--preview" in sys.argv:
        prev = Path(sys.argv[sys.argv.index("--preview") + 1])
        prev.mkdir(parents=True, exist_ok=True)
        for t in (0.0, 1.3):
            cinematic(frame(t), 0).save(prev / f"{NAME}-{t:04.1f}.png")
        print("preview saved")
        return
    encode(OUT / f"{NAME}.mp4", frame, LOOP)
    cinematic(frame(0.0), 0, grain_sigma=0).save(OUT / f"{NAME}-cover.png")


if __name__ == "__main__":
    main()
