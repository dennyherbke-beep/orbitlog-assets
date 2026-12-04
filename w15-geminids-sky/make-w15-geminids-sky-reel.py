"""Woche 15, Di 08.12.2026 19:00 UTC - Raster-Loop "What the GEMINIDS look like from YOUR sky" (Typ-A-Blick mit
Himmelstermin, Regel 14; 8-s-Loop = ~10 min Zeitraffer).

Termin: Maximum in der Nacht 13./14.12.2026 (EarthSky: 14.12. ~05:44 UTC; IMO-Angaben weichen um Stunden ab -> "night of
Dec 13-14"). Mond: 20 % beleuchtet (zunehmende Sichel, JPL Horizons 14.12. 00:00 UTC), geht abends unter -> dunkler Himmel.
Raten: ZHR ~120 (EarthSky/RASC; IMO bis 150), Radiant ~60 Grad hoch (sin = 0,87), Populationsindex r = 2,6.
Sichtbare Rate = ZHR * sin(h) / r^(6,5 - Grenzgroesse):
  Dunkler Ort  6,5 mag -> ~100/h     Land 6,0 -> ~65/h     Dorf 5,5 -> ~40/h
  Vorort 5,0 -> ~25/h                Stadt 4,0 -> ~10/h    Innenstadt 3,0 -> ~4/h
Gerundet, im Bild "estimated". Simulation, eigene Animation.
Hook-Varianten: 1 "What the GEMINIDS look like from YOUR sky" (gewaehlt) 2 "City vs dark sky: 4 vs 100 meteors an hour"
3 "Best meteor shower of the year: Dec 13-14" 4 "Drive 30 minutes, see 10x more"
    python make-w15-geminids-sky-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import S, FG, SEC, ACC, f, downscale
from reelkit import new_frame, header_band, encode, cinematic

OUT = Path(__file__).resolve().parent
NAME = "w15-geminids-sky"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
RAD = (390, 40)                                   # Radiant (Zwillinge) oben rechts in jeder Zelle

# Name, Rate/h, Grenzgroesse, Himmelsglow (Farbe, Staerke), Silhouette
WORLDS = [
    ("Dark sky site", 100, 6.5, ((20, 24, 40), 0.0), "hills"),
    ("Countryside", 65, 6.0, ((60, 50, 50), 0.25), "trees"),
    ("Village", 40, 5.5, ((90, 70, 55), 0.45), "houses"),
    ("Suburbs", 25, 5.0, ((120, 90, 60), 0.65), "houses"),
    ("City", 10, 4.0, ((150, 110, 70), 0.85), "city"),
    ("Downtown", 4, 3.0, ((170, 125, 80), 1.0), "towers"),
]
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
RNG = np.random.default_rng(14)
ALLSTARS = [(float(RNG.uniform(0, CW)), float(RNG.uniform(0, CH)), float(RNG.uniform(-1.5, 6.5))) for _ in range(900)]


def cell_origin(i):
    return X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH


def skyline(i, kind):
    rng = np.random.default_rng(100 + i)
    x = np.arange(CW, dtype=np.float32)
    win = np.zeros((CH, CW), np.float32)
    if kind == "hills":
        prof = CH - 40 + 10 * np.sin(x * 0.01 + 1) + 5 * np.sin(x * 0.033)
    elif kind == "trees":
        prof = CH - 34 + 6 * np.sin(x * 0.02)
        for cx in rng.uniform(0, CW, 22):
            hgt, wd = rng.uniform(30, 70), rng.uniform(10, 22)
            prof = np.minimum(prof, CH - 34 - hgt * np.clip(1 - np.abs(x - cx) / wd, 0, 1))
    else:
        base = {"houses": (20, 46, 40, 70), "city": (50, 120, 30, 60), "towers": (90, 230, 24, 50)}[kind]
        prof = np.full(CW, CH - 30, np.float32)
        xp = 0.0
        while xp < CW:
            wd = rng.uniform(base[2], base[3])
            hgt = rng.uniform(base[0], base[1])
            top = CH - 30 - hgt
            sl = (x >= xp) & (x < xp + wd)
            prof[sl] = np.minimum(prof[sl], top)
            for wy in np.arange(top + 8, CH - 34, 12):                       # Fenster
                for wx in np.arange(xp + 5, xp + wd - 6, 10):
                    if rng.random() < 0.35:
                        win[int(wy):int(wy) + 5, int(wx):int(wx) + 4] = rng.uniform(0.6, 1.0)
            xp += wd + rng.uniform(2, 10)
        if kind == "houses":                                                  # Daecher
            prof = prof + 0
    mask = np.clip(YY - prof[None, :] + 1, 0, 1)
    return mask, win * mask


SKY = [skyline(i, w[4]) for i, w in enumerate(WORLDS)]


def meteors(i):
    rate = WORLDS[i][1]
    n = max(1, round(rate / 6))                                   # 8 s = ~10 min Zeitraffer
    rng = np.random.default_rng(300 + i)
    out = []
    for k in range(n):
        t0 = (k + rng.uniform(0.1, 0.9)) * LOOP / n
        ang = rng.uniform(math.radians(95), math.radians(200))        # weg vom Radiant (nach links/unten)
        d0 = rng.uniform(40, 200)
        ln = rng.uniform(100, 210)
        br = rng.uniform(0.6, 1.0)
        out.append((t0, ang, d0, ln, br))
    return out


MET = [meteors(i) for i in range(6)]


def cell_image(i, t):
    name, rate, lm, (gcol, gs), kind = WORLDS[i]
    tt = np.clip(YY / CH, 0, 1)[..., None]
    sky = np.array([3, 4, 10], np.float32) * (1 - tt) + np.array([8, 10, 22], np.float32) * tt
    sky = sky + np.array(gcol, np.float32) * gs * (tt ** 2.2) * 0.9 + np.array(gcol, np.float32) * gs * 0.12
    mw = max(0.0, (lm - 5.0) / 1.5)                                # Milchstrasse nur unter dunklem Himmel
    if mw > 0:
        band = np.exp(-((YY - (260 - 0.55 * XX)) / 48) ** 2) * (0.6 + 0.4 * np.sin(XX * 0.05) * np.sin(YY * 0.07))
        sky = sky + band[..., None] * np.array([40, 42, 52], np.float32) * mw
    for x, y, m in ALLSTARS:                                       # nur Sterne heller als die Grenzgroesse
        if m < lm:
            b = 70 + 185 * np.clip((lm - m) / 4.5, 0, 1)
            sky[int(y), int(x)] += b
    for t0, ang, d0, ln, br in MET[i]:
        dt = (t - t0) % LOOP
        if dt > 0.7:
            continue
        prog = dt / 0.7
        ca, sa = math.cos(ang), math.sin(ang)                     # Bildschirm: x rechts, y unten
        tx, ty = RAD[0] + ca * (d0 + ln * prog * 0.3), RAD[1] + sa * (d0 + ln * prog * 0.3)
        hx, hy = RAD[0] + ca * (d0 + ln * prog), RAD[1] + sa * (d0 + ln * prog)
        vx, vy = hx - tx, hy - ty
        L = math.hypot(vx, vy) + 1e-3
        u = np.clip(((XX - tx) * vx + (YY - ty) * vy) / L ** 2, 0, 1)
        dist = np.hypot(XX - (tx + u * vx), YY - (ty + u * vy))
        fade = math.sin(math.pi * prog)
        g = (np.exp(-(dist / 1.6) ** 2) + 0.25 * np.exp(-dist / 6)) * u ** 1.3 * br * fade
        sky = sky + g[..., None] * np.array([255, 250, 235], np.float32) * 1.6
    mask, win = SKY[i]
    sil = np.array([6, 7, 10], np.float32) + np.array(gcol, np.float32) * gs * 0.08
    sky = sky * (1 - mask[..., None]) + sil * mask[..., None]
    sky = sky + win[..., None] * np.array([255, 200, 120], np.float32) * 0.8
    im = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))
    return im


def background():
    img, _ = new_frame(88)
    header_band(img, ["What the GEMINIDS look like", "from YOUR sky"], "GEMINIDS")
    d = ImageDraw.Draw(img)
    foot = "Simulation · meteors per hour estimated (ZHR ~120) · 8 s = ~10 min"
    d.text(((W * S - d.textlength(foot, font=f(22 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(22 * S), fill=SEC)
    cta = "Send this to who you'd watch it with"
    d.text(((W * S - d.textlength(cta, font=f(34 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta,
           font=f(34 * S, bold=True), fill=FG)
    sv = "Save it: night of Dec 13-14, after midnight, look up"
    d.text(((W * S - d.textlength(sv, font=f(26 * S))) / 2, (GRID_TOP + 3 * CH + 98) * S), sv, font=f(26 * S), fill=ACC)
    return downscale(img, W, H)


BG = background()


def frame(t):
    im = BG.copy()
    st = dict(stroke_width=3, stroke_fill=(8, 10, 14))
    for i, w in enumerate(WORLDS):
        x0, y0 = cell_origin(i)
        c = cell_image(i, t)
        d = ImageDraw.Draw(c)
        d.text((16, 12), w[0], font=f(32, bold=True), fill=ACC if i == 0 else FG, **st)
        d.text((16, 52), f"~{w[1]} meteors an hour", font=f(22), fill=(230, 232, 238), **st)
        d.rectangle([0, 0, CW - 1, CH - 1], outline=(8, 10, 14), width=4)
        im.paste(c, (x0, y0))
    return im


def main():
    if "--preview" in sys.argv:
        prev = Path(sys.argv[sys.argv.index("--preview") + 1])
        prev.mkdir(parents=True, exist_ok=True)
        for t in (0.0, 2.2, 5.1):
            cinematic(frame(t), 0).save(prev / f"{NAME}-{t:04.1f}.png")
        print("preview saved")
        return
    encode(OUT / f"{NAME}.mp4", frame, LOOP)
    cinematic(frame(0.2), 0, grain_sigma=0).save(OUT / f"{NAME}-cover.png")


if __name__ == "__main__":
    main()
