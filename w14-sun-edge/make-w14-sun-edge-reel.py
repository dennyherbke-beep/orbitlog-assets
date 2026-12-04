"""Woche 14, Fr 04.12.2026 14:00 UTC - Raster-Loop "What the SUN looks like from the EDGE of the Solar System"
(Typ A, Part 2 von w6-sun-from-planets 40,9K Reichweite / w14-sunrises 10,9K; 8-s-Loop).

Abstaende (JPL Horizons, heliozentrisch, 05.12.2026): Pluto 35,7 AU, Eris 95,4 AU, Voyager 1 172,5 AU (173,3 AU von der Erde
= ~1 Lichttag, 1 Lichttag = 173,1 AU). Saturn mittlerer Abstand 9,58 AU (NASA Planetary Fact Sheet). Oortsche Wolke:
Innenrand geschaetzt ~2.000 AU (NASA Science "Oort Cloud", nie direkt beobachtet) -> im Bild "est.".
Scheinbarer Sonnendurchmesser 1919"/d: Saturn 3,3', Pluto 54", Eris 20", Voyager 1 11", Oort ~1" -> ab Pluto punktfoermig
(Augenaufloesung ~1'). Helligkeit m = -26,74 + 5 log10(d); Vollmond -12,74:
  Pluto -18,98 (~310x Vollmond), Eris -16,84 (~44x), Voyager 1 -15,56 (~13x), Oort (2.000 AU) -10,2 (~1/10 Vollmond,
  aber ~170x heller als Venus -4,6).
Farben sind Naeherungen; Pluto-Dunst blau (New Horizons 2015), Eris-Oberflaeche hell (Albedo ~0,96). Eigene Animation.
Hook-Varianten: 1 "What the SUN looks like from the EDGE of the Solar System" (gewaehlt) 2 "From Voyager 1 the Sun still outshines
13 Full Moons" 3 "How far until the Sun is just a star?" 4 "Part 2: the Sun from even farther"
    python make-w14-sun-edge-reel.py [--preview DIR]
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
NAME = "w14-sun-edge"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
HOR = 236

# Name, Notiz, Himmel oben, Himmel Horizont, Sonnen-d px (0 = Punkt), Glare (0..1), Boden (None = Wolken/Weltraum), Dunst
WORLDS = [
    ("Earth", "1 AU: the Sun you know", (52, 104, 196), (168, 204, 238), 46, 0.42, (30, 52, 80), None),
    ("Saturn*", "9.6 AU: 1/10 the size", (16, 20, 34), (120, 112, 92), 5, 0.75, "clouds", None),
    ("Pluto", "36 AU: still ~300x a Full Moon", (2, 2, 6), (10, 18, 40), 0, 0.62, (98, 82, 72), (90, 150, 255)),
    ("Eris", "95 AU: a blinding star", (1, 1, 3), (4, 4, 8), 0, 0.48, (196, 198, 204), None),
    ("Voyager 1", "172 AU: still 13x a Full Moon", (1, 1, 3), (1, 1, 3), 0, 0.40, "space", None),
    ("Oort Cloud", "~2,000 AU (est.): a bright star", (1, 1, 3), (1, 1, 3), 0, 0.18, (70, 74, 84), None),
]
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
RNG = np.random.default_rng(11)
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(0, CH)), float(RNG.uniform(60, 190)), float(RNG.uniform(0, 6.28)))
         for _ in range(110)]


def cell_origin(i):
    return X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH


def ground_mask(i, kind):
    x = np.arange(CW, dtype=np.float32)
    if kind == "space":
        return np.zeros((CH, CW), np.float32)
    if kind == "clouds":
        n = fbm(60 + i, h=CH // 2, w=CW // 2, octaves=4, base=3, wrap=False)
        n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((CW, CH), Image.BICUBIC), np.float32) / 255
        return np.clip((YY - HOR - 8 + 40 * (n - 0.5)) / 26, 0, 1) * 0.9
    rng = np.random.default_rng(20 + i)
    a, b = rng.uniform(0.008, 0.02, 2)
    prof = HOR + 12 + 12 * np.sin(x * a + i) + 6 * np.sin(x * b * 3 + 2 * i)
    if i == 0:
        prof = HOR + 16 + 0 * x                                       # Erde: Meereshorizont
    if i == 5:                                                        # Komet: unregelmaessig, steiler
        prof = HOR + 10 + 22 * np.sin(x * 0.02 + 1) + 10 * np.sin(x * 0.07)
    return np.clip(YY - prof[None, :] + 1, 0, 1)


GM = [ground_mask(i, w[6] if isinstance(w[6], str) else None) for i, w in enumerate(WORLDS)]
_n = fbm(77, h=CH // 2, w=CW // 2, octaves=5, base=4, wrap=False)
_n = np.asarray(Image.fromarray((_n * 255).astype(np.uint8)).resize((CW, CH), Image.BICUBIC), np.float32) / 255
MILKY = np.exp(-((YY - (40 + 0.45 * XX)) / 55) ** 2) * (0.4 + 0.6 * _n) * 26     # schwaches Milchstrassenband
# Voyager-1-Antenne (Schuessel von hinten-seitlich, Rand von der Sonne beleuchtet), unten links
_dx, _dy = (XX - 130) / 190, (YY - 330) / 92
DISH = np.clip((1 - np.hypot(_dx, _dy)) * 60, 0, 1)
DISH_RIM = np.clip(1 - np.abs(np.hypot(_dx, _dy) - 0.97) * 30, 0, 1) * np.clip((XX - 140) / 120 + (300 - YY) / 80, 0, 1)
BOOM = np.clip(1.6 - np.abs((YY - 330) + 0.55 * (XX - 130)), 0, 1) * (XX > 130) * (XX < 330)


def cell_image(i, t):
    name, note, top, hor, sun_d, glare, ground, haze = WORLDS[i]
    ph = 0.5 - 0.5 * math.cos(2 * math.pi * t / LOOP)               # 0 -> 1 -> 0, nahtlos
    tt = np.clip(YY / HOR, 0, 1) ** 1.4
    sky = np.array(top, np.float32)[None, None] * (1 - tt[..., None]) + np.array(hor, np.float32)[None, None] * tt[..., None]
    if i == 0:                                                        # Erde: etwas waermer, wenn die Sonne sinkt
        sky = sky * (1 - 0.25 * ph) + np.array([60, 30, 10], np.float32) * 0.3 * ph * tt[..., None]
    if i >= 2:
        for sx, sy, v, p in STARS:
            if sy < HOR + 20:
                sky[sy, sx] = v * (0.75 + 0.25 * math.sin(2 * math.pi * t / LOOP * 2 + p))
    sx, sy = CW * 0.56, 96 + 44 * ph                                 # Sonne sinkt leicht und steigt wieder
    r = np.hypot(XX - sx, YY - sy)
    if sun_d > 0:
        g = np.exp(-r / (sun_d * 1.6)) * 0.8 * glare
        sky = sky + g[..., None] * np.array([255, 214, 150], np.float32)
        m = np.clip(sun_d / 2 - r + 0.5, 0, 1)
        sky = sky * (1 - m[..., None]) + np.array([255, 250, 238], np.float32) * m[..., None]
    else:                                                             # Punktstern mit Glanz und Spikes
        core = np.exp(-(r / (1.2 + 2.6 * glare)) ** 2)
        halo = np.exp(-r / (6 + 26 * glare)) * glare
        dx, dy = np.abs(XX - sx), np.abs(YY - sy)
        spike = (np.exp(-dy / 0.8) * np.exp(-dx / (6 + 34 * glare)) + np.exp(-dx / 0.8) * np.exp(-dy / (6 + 34 * glare)))
        lum = np.clip(core + halo + 0.55 * glare * spike, 0, 1.6)
        sky = sky + lum[..., None] * np.array([255, 246, 226], np.float32)
    if haze is not None:                                              # Pluto: blauer Dunst am Horizont
        hz = np.exp(-np.abs(YY - HOR) / 18) * 0.55
        sky = sky + hz[..., None] * np.array(haze, np.float32) * 0.6
    if i >= 4:
        sky = sky + MILKY[..., None] * np.array([0.9, 0.92, 1.0], np.float32)
    if i == 4:
        sky = sky * (1 - BOOM[..., None]) + np.array([70, 66, 60], np.float32) * BOOM[..., None]
        body = np.array([24, 24, 28], np.float32) * (1 + 0.6 * np.clip((XX - 60) / 200, 0, 1))[..., None]
        sky = sky * (1 - DISH[..., None]) + body * DISH[..., None]
        sky = sky + (DISH_RIM * DISH)[..., None] * np.array([150, 140, 120], np.float32)
    gm = GM[i]
    if ground == "clouds":
        gcol = np.array([214, 184, 128], np.float32) * (0.62 + 0.3 *np.clip(1 - (YY - HOR) / 90, 0, 1))[..., None]
        sky = sky * (1 - gm[..., None]) + gcol * gm[..., None]
    elif isinstance(ground, tuple):
        gshade = np.array(ground, np.float32)[None, None] * (1 - 0.5 * np.clip((YY - HOR) / 90, 0, 1))[..., None]
        sky = sky * (1 - gm[..., None]) + gshade * gm[..., None]
    return Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))


def background():
    img, _ = new_frame(52)
    header_band(img, ["What the SUN looks like from", "the EDGE of the Solar System"], "SUN")
    d = ImageDraw.Draw(img)
    foot = "Sun sizes to scale · distances: JPL, Dec 2026 · colors approximated · *cloud tops"
    d.text(((W * S - d.textlength(foot, font=f(21 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(21 * S), fill=SEC)
    cta = "Send this to someone far from home"
    d.text(((W * S - d.textlength(cta, font=f(34 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta,
           font=f(34 * S, bold=True), fill=FG)
    sv = "Save it: from Voyager 1 the Sun outshines 13 Full Moons"
    d.text(((W * S - d.textlength(sv, font=f(25 * S))) / 2, (GRID_TOP + 3 * CH + 98) * S), sv, font=f(25 * S), fill=SEC)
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
        for t in (0.0, 4.0):
            cinematic(frame(t), 0).save(prev / f"{NAME}-{t:04.1f}.png")
        print("preview saved")
        return
    encode(OUT / f"{NAME}.mp4", frame, LOOP)
    cinematic(frame(0.0), 0, grain_sigma=0).save(OUT / f"{NAME}-cover.png")


if __name__ == "__main__":
    main()
