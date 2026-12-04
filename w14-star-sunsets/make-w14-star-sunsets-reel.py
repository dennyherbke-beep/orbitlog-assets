"""Woche 14, Sa 05.12.2026 19:00 UTC - Raster-Loop "What a SUNSET looks like around other STARS" (Typ A, Part 3 der Serie
w12-sunsets 9,7K / w14-sunrises 10,9K; 8-s-Loop). 2x3-Raster, in jedem Feld geht der Stern unter und wieder auf.

Daten: NASA Exoplanet Archive (Tabelle pscomppars, abgefragt 04.12.2026), Sterngroesse am Himmel relativ zur Sonne von der
Erde = Sternradius (R_sun) / Bahnradius (AU):
  Proxima Cen b   0,141 / 0,04848 = 2,9x  (2.900 K)
  TRAPPIST-1 e    0,1192 / 0,02925 = 4,1x (2.566 K)
  TOI-700 d       0,4104 / 0,1642 = 2,5x  (3.459 K)
  Kepler-186 f    0,523 / 0,432 = 1,2x    (3.755 K)
  Kepler-16 b     A 0,6489 / 0,7048 = 0,92x (4.450 K), B 0,2262 / 0,7048 = 0,32x (Doyle et al. 2011, ~3.300 K);
                  Kepler-16 b ist ein Gasriese (8,4 Erdradien) -> Blick von den Wolken, Sternchen.
Sternfarben aus der Temperatur (Schwarzkoerper-Naeherung). Himmelsfarben und Landschaften sind ausgedacht (keine Messung) ->
im Bild "skies imagined". Eigene Animation, keine Fremdbilder.
Hook-Varianten: 1 "What a SUNSET looks like around other STARS" (gewaehlt) 2 "Kepler-16b has TWO sunsets"
3 "On TRAPPIST-1e the sun is 4x bigger" 4 "Part 3: sunsets beyond the Sun"
    python make-w14-star-sunsets-reel.py [--preview DIR]
"""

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
NAME = "w14-star-sunsets"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
HOR = 230
D0 = 30                                      # Sonnendurchmesser von der Erde (px)

# Name, Notiz, Tag (oben, Horizont), Daemmerung (oben, Horizont), Sterne [(Groesse rel. Sonne, Farbe, dx)], Boden
WORLDS = [
    ("Earth", "our Sun: 1x", ((58, 112, 205), (160, 200, 238)), ((28, 34, 82), (246, 128, 56)),
     [(1.0, (255, 246, 228), 0)], (22, 26, 22)),
    ("TRAPPIST-1e", "red sun 4.1x wider", ((92, 64, 74), (196, 130, 96)), ((30, 12, 22), (200, 70, 30)),
     [(4.08, (255, 150, 72), 0)], (40, 28, 30)),
    ("Proxima b", "red sun 2.9x wider", ((70, 66, 96), (190, 140, 120)), ((22, 14, 30), (214, 90, 44)),
     [(2.91, (255, 168, 96), 0)], (52, 40, 36)),
    ("TOI-700 d", "orange sun 2.5x wider", ((64, 90, 150), (200, 170, 150)), ((24, 22, 50), (230, 110, 50)),
     [(2.50, (255, 190, 128), 0)], (34, 40, 34)),
    ("Kepler-16b*", "TWO suns set", ((96, 104, 140), (214, 180, 140)), ((30, 26, 56), (240, 120, 56)),
     [(0.92, (255, 214, 170), -46), (0.32, (255, 180, 112), 38)], None),
    ("Kepler-186f", "sun 1.2x, orange", ((70, 96, 160), (206, 176, 146)), ((26, 24, 60), (236, 116, 52)),
     [(1.21, (255, 196, 140), 0)], (30, 36, 30)),
]


def cell_origin(i):
    return X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH


def terrain_mask(i, ground):
    if ground is None:                                               # Gasriese: Wolkenbank statt Boden
        n = fbm(40 + i, h=CH // 2, w=CW // 2, octaves=4, base=3, wrap=False)
        n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((CW, CH), Image.BICUBIC), np.float32) / 255
        y = np.arange(CH, dtype=np.float32)[:, None]
        return np.clip((y - HOR - 10 + 40 * (n - 0.5)) / 30, 0, 1) * 0.88
    x = np.arange(CW, dtype=np.float32)
    rng = np.random.default_rng(50 + i)
    a, b = rng.uniform(0.008, 0.02, 2)
    prof = HOR + 10 + 14 * np.sin(x * a + i) + 7 * np.sin(x * b * 3 + 2 * i)
    if i == 0:
        prof = HOR + 16 + 0 * x                                         # Erde: Meereshorizont
    y = np.arange(CH, dtype=np.float32)[:, None]
    return np.clip(y - prof[None, :] + 1, 0, 1)


TERRAIN = [terrain_mask(i, w[5]) for i, w in enumerate(WORLDS)]
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)


def cell_image(i, ph):
    """ph 0 = Stern hoch, 1 = Stern knapp unter dem Horizont."""
    name, note, day, dusk, stars, ground = WORLDS[i]
    k = min(1.0, ph * 1.25)
    top = np.array(day[0]) * (1 - k) + np.array(dusk[0]) * k
    hor = np.array(day[1]) * (1 - k) + np.array(dusk[1]) * k
    dark = max(0.0, ph - 0.75) * 2.2
    t = np.clip(YY / HOR, 0, 1) ** 1.4
    sky = (top[None, None] * (1 - t[..., None]) + hor[None, None] * t[..., None]) * (1 - 0.6 * dark)
    big = max(s[0] for s in stars) * D0
    cx = CW * 0.55
    cy = HOR - 70 - big * 0.25 + ph * (95 + big * 0.55)                # grosse Sterne brauchen laenger zum Untergang
    for rel, col, dx in stars:
        d = rel * D0
        sx, sy = cx + dx, cy + (dx * 0.25)
        r = np.hypot(XX - sx, (YY - sy) * 1.1)
        g = np.exp(-r / (d * 1.6 + 20)) * (1.0 - 0.5 * dark) * (0.45 + 0.55 * k)
        sky = sky + g[..., None] * np.array(col, np.float32) * 0.6
    for rel, col, dx in stars:                                          # Scheiben nach dem Glow, damit beide sichtbar
        d = rel * D0
        sx, sy = cx + dx, cy + (dx * 0.25)
        rr = np.hypot(XX - sx, YY - sy)
        m = np.clip(d / 2 - rr + 0.5, 0, 1)
        limb = 1 - 0.12 * np.clip(rr / (d / 2 + 1e-3), 0, 1) ** 2      # leichte Randverdunkelung
        core = np.array(col, np.float32) * 0.7 + np.array([255, 250, 240], np.float32) * 0.3   # Scheibe heller als der Glow
        disc = core[None, None] * limb[..., None]
        sky = sky * (1 - m[..., None]) + disc * m[..., None]
    im = np.clip(sky, 0, 255)
    tm = TERRAIN[i]
    if ground is None:
        gcol = np.array([200, 170, 130], np.float32) * (1 - 0.6 * k)
    else:
        gcol = np.array(ground, np.float32) * (1 - 0.55 * k)
    a = im * (1 - tm[..., None]) + gcol[None, None] * tm[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def background():
    img, _ = new_frame(46)
    header_band(img, ["What a SUNSET looks like", "around other STARS"], "SUNSET")
    d = ImageDraw.Draw(img)
    foot = "Part 3 · star sizes + colors from NASA data · skies imagined · *gas giant"
    d.text(((W * S - d.textlength(foot, font=f(22 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(22 * S), fill=SEC)
    cta = "Send this to someone who loves sunsets"
    d.text(((W * S - d.textlength(cta, font=f(34 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta,
           font=f(34 * S, bold=True), fill=FG)
    sv = "Save it: Kepler-16b has TWO sunsets"
    d.text(((W * S - d.textlength(sv, font=f(26 * S))) / 2, (GRID_TOP + 3 * CH + 98) * S), sv, font=f(26 * S), fill=SEC)
    return downscale(img, W, H)


BG = background()


def frame(t):
    ph = 0.5 - 0.5 * math.cos(2 * math.pi * t / LOOP)                 # 0 -> 1 -> 0, nahtlos
    ph = 0.55 + 0.45 * ph                                               # Start: Stern schon tief, goldenes Licht
    im = BG.copy()
    st = dict(stroke_width=3, stroke_fill=(8, 10, 14))
    for i, w in enumerate(WORLDS):
        x0, y0 = cell_origin(i)
        c = cell_image(i, ph)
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
        for t in (0.0, 4.0):
            cinematic(frame(t), 0).save(prev / f"{NAME}-{t:04.1f}.png")
        print("preview saved")
        return
    encode(OUT / f"{NAME}.mp4", frame, LOOP)
    cinematic(frame(0.0), 0, grain_sigma=0).save(OUT / f"{NAME}-cover.png")


if __name__ == "__main__":
    main()
