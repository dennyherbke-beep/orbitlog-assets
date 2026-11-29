"""Woche 14, Mi 02.12.2026 14:00 UTC - Raster-Loop "What a SUNRISE looks like on other worlds" (Typ A, Part 2 von w12-sunsets, 8-s-Loop).
2x3-Raster, in jedem Feld geht die Sonne auf und wieder unter; gemeinsamer Massstab fuer die Sonnengroesse (Erde = 26 px).
Scheinbare Sonnengroesse ~ 1/Abstand (mittlere Bahnabstaende): Merkur 0,387 AU = 2,6x Erdansicht (1,4 Grad); Saturn 9,54 AU = 0,10x;
Neptun 30,1 AU = 0,033x; Pluto 39,5 AU = 0,025x (Sonne nur noch ein heller Punkt).
Venus: Rotation retrograd -> die Sonne geht im WESTEN auf (Sonnentag 117 Erdtage); dichte Wolken, Sonnenscheibe vom Boden nicht
sichtbar (Venera-Fotos). Pluto: blauer Dunst am Horizont (New Horizons 2015). Saturn/Neptun: Wolkenobergrenze, kein Boden.
Farben sind Naeherungen (NASA Goddard PSG-Simulationen fuer Venus/Mars/Titan/Uranus; Saturn/Neptun/Pluto grob), im Bild als
"colors approximated" gekennzeichnet. Eigene Animation, keine Fremdbilder.
Hook-Varianten: 1 "What a SUNRISE looks like on other worlds" (gewaehlt) 2 "On Venus the Sun rises in the WEST"
3 "Mercury's Sun is 2.6x bigger" 4 "Rate these sunrises 1-6"
    python make-w14-sunrises-reel.py [--preview DIR]
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm
from brandkit import S, FG, SEC, ACC, HAIR, f, downscale
from reelkit import new_frame, header_band, encode, cinematic, stext

OUT = Path(__file__).resolve().parent
NAME = "w14-sunrises"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
HOR = 230                                    # Horizont in der Zelle

# Name, Tag (oben, Horizont), Untergang (oben, Horizont), Glow-Farbe, Glow-Radius, Sonnen-d (px), Scheibe sichtbar, Boden
WORLDS = [
    ("Earth", ((58, 112, 205), (160, 200, 238)), ((28, 34, 82), (246, 128, 56)), (255, 168, 84), 120, 26, True, (22, 26, 22)),
    ("Mercury", ((2, 2, 4), (4, 4, 6)), ((2, 2, 4), (4, 4, 6)), (255, 244, 224), 30, 68, True, (118, 102, 90)),
    ("Venus*", ((150, 108, 46), (206, 152, 78)), ((50, 30, 14), (112, 62, 26)), (236, 160, 80), 260, 0, False, (54, 34, 18)),
    ("Saturn*", ((104, 122, 142), (206, 196, 156)), ((26, 30, 46), (150, 112, 72)), (255, 214, 140), 60, 3, True, None),
    ("Neptune*", ((34, 72, 176), (96, 150, 222)), ((8, 16, 52), (40, 96, 176)), (150, 200, 255), 55, 2, True, None),
    ("Pluto", ((6, 8, 18), (46, 80, 130)), ((3, 3, 8), (16, 26, 52)), (140, 190, 255), 40, 2, True, (96, 82, 74)),
]
NOTES = ["", "Sun 2.6x bigger", "rises in the WEST", "Sun: 1/10 the size", "Sun: a bright star", "blue haze"]


CLOUD = {"Saturn*": (206, 176, 118), "Neptune*": (56, 104, 190)}


def cell_origin(i):
    return X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH


def terrain_mask(i, ground):
    """Bodensilhouette je Welt (Maske 0..1, Zellgroesse)."""
    if ground is None:                                               # Uranus: Wolkenbank statt Boden
        n = fbm(40 + i, h=CH // 2, w=CW // 2, octaves=4, base=3, wrap=False)
        n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((CW, CH), Image.BICUBIC), np.float32) / 255
        y = np.arange(CH, dtype=np.float32)[:, None]
        return np.clip((y - HOR - 10 + 40 * (n - 0.5)) / 30, 0, 1) * 0.85
    x = np.arange(CW, dtype=np.float32)
    rng = np.random.default_rng(i)
    a, b = rng.uniform(0.008, 0.02, 2)
    prof = HOR + 10 + 14 * np.sin(x * a + i) + 7 * np.sin(x * b * 3 + 2 * i)
    if i == 0:
        prof = HOR + 16 + 0 * x                                         # Erde: Meereshorizont
    y = np.arange(CH, dtype=np.float32)[:, None]
    return np.clip(y - prof[None, :] + 1, 0, 1)


def cell_image(i, ph):
    """Zelle zum Untergangs-Grad ph (0 = Tag, 1 = Sonne 6 Grad unter dem Horizont)."""
    name, day, dusk, glow_c, glow_r, sun_d, disc, ground = WORLDS[i]
    k = min(1.0, ph * 1.25)                                             # Himmelsfarbe
    top = np.array(day[0]) * (1 - k) + np.array(dusk[0]) * k
    hor = np.array(day[1]) * (1 - k) + np.array(dusk[1]) * k
    dark = max(0.0, ph - 0.75) * 2.2                                    # nach Untergang dunkler
    y = np.arange(CH, dtype=np.float32)[:, None, None]
    t = np.clip(y / HOR, 0, 1) ** 1.4
    sky = (top * (1 - t) + hor * t) * (1 - 0.6 * dark)
    sky = np.broadcast_to(sky, (CH, CW, 3)).astype(np.float32).copy()
    sx, sy = CW * 0.58, HOR - 150 + ph * 175                            # Sonne sinkt
    yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    r = np.hypot(xx - sx, (yy - sy) * 1.15)
    g = np.exp(-r / glow_r) * (1.0 - 0.5 * dark) * (0.45 + 0.55 * k)
    if name.startswith("Venus"):
        g = np.exp(-r / glow_r) * 0.55 * (1 - ph * 0.7)
    sky = sky + g[..., None] * np.array(glow_c) * (0.9 if name != "Mercury" else 0.5)
    if name in ("Mercury", "Pluto"):                                       # Sterne bleiben sichtbar
        rng = np.random.default_rng(5)
        for _ in range(60):
            px, py = rng.integers(0, CW), rng.integers(0, HOR)
            sky[py, px] = 150
    if disc and sun_d > 0:
        if sun_d >= 6:
            m = np.clip(sun_d / 2 - np.hypot(xx - sx, yy - sy) + 0.5, 0, 1)
            sky = sky * (1 - m[..., None]) + np.array([255, 250, 238]) * m[..., None]
        else:
            sky = sky + np.exp(-(r / (sun_d + 0.8)) ** 2)[..., None] * np.array([255, 248, 236])
    im = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))
    tm = TERRAIN[i]
    gcol = np.array(ground if ground is not None else CLOUD[name]) * (1 - 0.55 * k)
    if ground is None:
        gcol = np.array(CLOUD[name]) * (1 - 0.6 * k)
    a = np.asarray(im, np.float32) * (1 - tm[..., None]) + gcol * tm[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


TERRAIN = [terrain_mask(i, w[7]) for i, w in enumerate(WORLDS)]


def background():
    img, _ = new_frame(44)
    header_band(img, ["What a SUNRISE looks like", "on other worlds"], "SUNRISE")
    d = ImageDraw.Draw(img)
    foot = "Colors approximated · Sun sizes to scale · *cloud tops / no view of the Sun"
    d.text(((W * S - d.textlength(foot, font=f(22 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(22 * S), fill=SEC)
    cta = "Send this to an early riser"
    d.text(((W * S - d.textlength(cta, font=f(34 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta,
           font=f(34 * S, bold=True), fill=FG)
    sv = "Save it: Venus has a WESTERN sunrise"
    d.text(((W * S - d.textlength(sv, font=f(26 * S))) / 2, (GRID_TOP + 3 * CH + 98) * S), sv, font=f(26 * S), fill=SEC)
    return downscale(img, W, H)


BG = background()


def frame(t):
    ph = 0.5 + 0.5 * math.cos(2 * math.pi * (t + 2.0) / LOOP)          # Start mitten im Aufgang (Sonne steigt), nahtlos
    ph = 0.15 + 0.85 * ph                                               # Start: Sonne schon tief (erstes Bild zaehlt)
    im = BG.copy()
    for i, w in enumerate(WORLDS):
        x0, y0 = cell_origin(i)
        c = cell_image(i, ph)
        d = ImageDraw.Draw(c)
        st = dict(stroke_width=3, stroke_fill=(8, 10, 14))
        d.text((16, 12), w[0], font=f(32, bold=True), fill=ACC if w[0] == "Earth" else FG, **st)
        if NOTES[i]:
            d.text((16, 52), NOTES[i], font=f(22), fill=(230, 232, 238), **st)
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
