"""Woche 14, Fr 04.12.2026 19:00 UTC - Raster-Loop "What an ECLIPSE looks like from other MOONS" (Typ A, Part 2 von
w13-eclipses 68K Reichweite / 554 Shares; 8-s-Loop). Hier verdeckt der PLANET die Sonne, gesehen von seinem Mond.
Ein gemeinsamer Winkelmassstab wie in Part 1 (53 px pro Grad), Erde als Referenz.

Winkelgroessen (Durchmesser = 2 asin(R / Abstand), NASA Planetary/Satellite Fact Sheets):
  Erde:      Mond 0,52 Grad, Sonne 0,53 Grad -> total, Korona.
  Phobos:    Mars R 3.390 km aus 9.376 km -> 42 Grad. Sonne von Mars 0,35 Grad.
  Europa:    Jupiter R 69.911 km aus 671.000 km -> 12,0 Grad (23x unser Mond). Sonne 0,10 Grad. Europa laeuft bei jedem
             Umlauf (3,55 Tage) durch Jupiters Schatten (Jupiter-Achsneigung nur 3 Grad), Dauer ~2,5-3 h (139.800 km / 13,7 km/s).
  Enceladus: Saturn R 58.232 km aus 238.000 km -> 28 Grad. Enceladus kreist in der Ringebene -> Ringe von der Kante
             (duenne Linie). Gegenlicht-Ringe hell (Cassini 2006/2013: Saturn verdeckt die Sonne, Ringe leuchten).
  Triton:    Neptun R 24.622 km aus 354.759 km -> 8,0 Grad (15x unser Mond). Sonne 0,018 Grad = Punkt.
  Charon:    Pluto R 1.188 km aus 19.591 km -> 7,0 Grad. Sonne 0,015 Grad (35,7 AU). Plutos Dunst leuchtet im Gegenlicht
             BLAU (New Horizons, 14.07.2015, NASA/JHUAPL/SwRI).
Farben sind Naeherungen (Atmosphaerenringe von Mars/Jupiter/Saturn/Neptun geschaetzt), im Bild "colors approximated".
Eigene Animation, keine Fremdbilder.
Hook-Varianten: 1 "What an ECLIPSE looks like from other MOONS" (gewaehlt) 2 "Pluto glows BLUE when it hides the Sun"
3 "From Phobos, Mars fills 42 degrees of sky" 4 "Part 2: eclipses where the PLANET is the shadow"
    python make-w14-eclipse-moons-reel.py [--preview DIR]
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
NAME = "w14-eclipse-moons"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
PXD = 53.0                                   # px pro Grad (wie Part 1)

# Name, Notiz, Planet-R px, Limb-Hoehe (y der Oberkante), Planet-Farbe Nachtseite, Ring-Farbe, Ring-Staerke,
# Sonnen-r px, Boden-Farbe (None = keiner)
WORLDS = [
    ("Earth", "Moon just covers the Sun", 0, 0, None, None, 0, 14.0, (22, 26, 22)),
    ("Phobos", "Mars fills 42° of the sky", 42.4 / 2 * PXD, 175, (20, 12, 10), (255, 130, 90), 0.55, 9.3, (66, 58, 54)),
    ("Europa", "Jupiter: 23x our Moon, 3 h every 3.5 days", 12.0 / 2 * PXD, 125, (16, 12, 10), (255, 190, 130), 0.75, 2.7, (176, 184, 196)),
    ("Enceladus", "Saturn: 54x wider than our Moon", 28.3 / 2 * PXD, 150, (14, 12, 10), (255, 214, 160), 0.7, 1.5, (214, 220, 228)),
    ("Triton", "Neptune: 15x our Moon", 8.0 / 2 * PXD, 110, (6, 10, 22), (110, 170, 255), 0.85, 0.5, (186, 166, 160)),
    ("Charon", "Pluto's haze glows BLUE", 7.0 / 2 * PXD, 110, (14, 12, 14), (90, 160, 255), 1.25, 0.5, (108, 104, 102)),
]
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
RNG = np.random.default_rng(23)
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(0, CH - 60)), float(RNG.uniform(60, 170))) for _ in range(80)]


def cell_origin(i):
    return X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def horizon(i):
    x = np.arange(CW, dtype=np.float32)
    rng = np.random.default_rng(30 + i)
    a, b = rng.uniform(0.01, 0.03, 2)
    base = CH - 50
    prof = base + 7 * np.sin(x * a + i) + 3 * np.sin(x * b * 3 + 2 * i)
    if i == 0:
        prof = CH - 46 + 0 * x
    return prof


PROF = [horizon(i) for i in range(6)]
SX0 = CW * 0.56


def point_sun(r, sx, sy, strength):
    core = np.exp(-(r / 1.8) ** 2)
    halo = np.exp(-r / 14) * 0.5
    dx, dy = np.abs(XX - sx), np.abs(YY - sy)
    spike = np.exp(-dy / 0.8) * np.exp(-dx / 26) + np.exp(-dx / 0.8) * np.exp(-dy / 26)
    return np.clip(core + halo + 0.4 * spike, 0, 1.6) * strength


def earth_cell(t):
    name, note, _, _, _, _, _, rs, ground = WORLDS[0]
    sy = 150
    A = 2 * rs + 28
    ox = A * (1 - math.cos(2 * math.pi * t / LOOP)) / 2            # t=0 total, t=4 frei, nahtlos
    rr = np.hypot(XX - SX0, YY - sy)
    dd = np.hypot(XX - (SX0 + ox), YY - sy)
    cov = float(np.clip(1 - abs(ox) / (2 * rs), 0, 1))
    tot = float(smooth((cov - 0.85) / 0.15))
    tt = np.clip(YY / CH, 0, 1)[..., None] ** 1.3
    sky = (np.array([58, 112, 205], np.float32) * (1 - tt) + np.array([160, 200, 238], np.float32) * tt) * (1 - 0.88 * tot)
    sun_m = np.clip(rs + 0.5 - rr, 0, 1)
    occ = np.clip(rs * 1.03 + 0.5 - dd, 0, 1)
    glow = np.exp(-rr / (rs * 1.6)) * (1 - 0.92 * tot) * 0.65
    sky = sky + glow[..., None] * np.array([255, 214, 150], np.float32)
    lit = sun_m * (1 - occ)
    sky = sky * (1 - lit[..., None]) + np.array([255, 246, 228], np.float32) * lit[..., None]
    th = np.arctan2(YY - sy, XX - SX0)
    streak = 0.55 + 0.45 * np.cos(5 * th + 0.6) ** 2
    cor = np.exp(-np.clip(rr - rs, 0, None) / (rs * 1.1)) * streak * (rr > rs - 1) * tot
    sky = sky + cor[..., None] * np.array([235, 240, 255], np.float32) * 0.85
    sky = sky * (1 - occ[..., None]) + np.array([8, 8, 12], np.float32) * occ[..., None]
    gm = np.clip(YY - PROF[0][None, :] + 1, 0, 1)
    sky = sky * (1 - gm[..., None]) + np.array(ground, np.float32) * (1 - 0.6 * tot) * gm[..., None]
    return sky


def moon_cell(i, t):
    name, note, R, limb, pcol, rcol, rstr, rs, ground = WORLDS[i]
    pcx, pcy = SX0, limb + R
    amp = rs + 30
    v = amp * math.cos(2 * math.pi * t / LOOP)                     # t=0: Sonne hinter dem Planeten (Ring am hellsten)
    sx, sy = pcx, limb + v
    hid = float(smooth((v + rs) / (2 * rs + 1e-3) * 0.5 + 0.25)) if rs >= 1 else float(v > 0)
    hid = float(smooth((v + max(rs, 3)) / (2 * max(rs, 3))))
    sky = np.zeros((CH, CW, 3), np.float32) + np.array([2, 2, 5], np.float32)
    for x, y, b in STARS:
        sky[y, x] = b * (0.5 + 0.5 * hid)
    r = np.hypot(XX - sx, YY - sy)
    if rs >= 2:
        glow = np.exp(-r / (rs * 2.0 + 4)) * 0.7
        sky = sky + glow[..., None] * np.array([255, 214, 150], np.float32)
        m = np.clip(rs + 0.5 - r, 0, 1)
        sky = sky * (1 - m[..., None]) + np.array([255, 246, 228], np.float32) * m[..., None]
    else:
        sky = sky + point_sun(r, sx, sy, 1.0)[..., None] * np.array([255, 246, 226], np.float32)
    dd = np.hypot(XX - pcx, YY - pcy)
    disc = np.clip(R + 0.5 - dd, 0, 1)
    # Atmosphaere/Dunst im Gegenlicht: duenner Ring, am hellsten nahe der Sonne
    near = np.exp(-np.abs(XX - sx) / (60 + 0.25 * min(R, 400)))
    rim = np.exp(-np.clip(dd - R, 0, None) / (2.5 if name != "Charon" else 5.0)) * (dd > R - 1.0)
    strength = rstr * (0.25 + 0.75 * hid) * (0.35 + 0.65 * near)
    planet = np.array(pcol, np.float32)[None, None] * (1 + 0.0 * dd[..., None])
    sky = sky * (1 - disc[..., None]) + planet * disc[..., None]
    sky = sky + (rim * strength)[..., None] * np.array(rcol, np.float32)
    if name == "Charon":                                            # mehrere Dunstschichten (New Horizons)
        for k in (7, 13):
            band = np.exp(-((dd - R - k) / 1.6) ** 2) * 0.35 * (0.3 + 0.7 * hid) * (0.4 + 0.6 * near)
            sky = sky + band[..., None] * np.array(rcol, np.float32)
    gm =np.clip(YY - PROF[i][None, :] + 1, 0, 1)
    gshade = np.array(ground, np.float32)[None, None] * (0.45 + 0.3 * (1 - hid)) \
        * (1 - 0.4 * np.clip((YY - PROF[i][None, :]) / 50, 0, 1))[..., None]
    sky = sky * (1 - gm[..., None]) + gshade * gm[..., None]
    return sky


def cell_image(i, t):
    sky = earth_cell(t) if i == 0 else moon_cell(i, t)
    return Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))


def background():
    img, _ = new_frame(74)
    header_band(img, ["What an ECLIPSE looks like", "from other MOONS"], "ECLIPSE")
    d = ImageDraw.Draw(img)
    foot = "Part 2 · same scale in every panel · colors approximated"
    d.text(((W * S - d.textlength(foot, font=f(22 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(22 * S), fill=SEC)
    cta = "Send this to an eclipse chaser"
    d.text(((W * S - d.textlength(cta, font=f(36 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta, font=f(36 * S, bold=True), fill=FG)
    sv = "Save it: Pluto glows BLUE when it hides the Sun"
    d.text(((W * S - d.textlength(sv, font=f(26 * S))) / 2, (GRID_TOP + 3 * CH + 98) * S), sv, font=f(26 * S), fill=SEC)
    return downscale(img, W, H)


BG = background()


def frame(t):
    im = BG.copy()
    st = dict(stroke_width=3, stroke_fill=(8, 10, 14))
    for i, w in enumerate(WORLDS):
        x0, y0 = cell_origin(i)
        c = cell_image(i, t)
        d = ImageDraw.Draw(c)
        d.text((16, 12), w[0], font=f(32, bold=True), fill=ACC if w[0] == "Earth" else FG, **st)
        d.text((16, 52), w[1], font=f(22), fill=(230, 232, 238), **st)
        d.rectangle([0, 0, CW - 1, CH - 1], outline=(8, 10, 14), width=4)
        im.paste(c, (x0, y0))
    return im


def main():
    if "--preview" in sys.argv:
        prev = Path(sys.argv[sys.argv.index("--preview") + 1])
        prev.mkdir(parents=True, exist_ok=True)
        for t in (0.0, 2.0, 4.0):
            cinematic(frame(t), 0).save(prev / f"{NAME}-{t:04.1f}.png")
        print("preview saved")
        return
    encode(OUT / f"{NAME}.mp4", frame, LOOP)
    cinematic(frame(0.0), 0, grain_sigma=0).save(OUT / f"{NAME}-cover.png")


if __name__ == "__main__":
    main()
