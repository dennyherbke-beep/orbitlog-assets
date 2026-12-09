"""Woche 15, Do 10.12.2026 19:00 UTC - Raster-Loop "What the BIGGEST VOLCANO looks like on other worlds" (Typ A,
Part 2 des Winners w14-mountains 21,6K Reichweite; 8-s-Loop). Gleicher Aufbau wie make-w14-mountains-reel.py:
2x3-Raster, Hoehen in allen Feldern im selben Massstab (10 px pro km), Breiten gestaucht, gestrichelte Everest-Linie.

Hoehen (gerundet, NASA):
  Erde:   Mauna Kea ~10,2 km vom Meeresboden, davon ~4,2 km ueber dem Meer (USGS/NASA) -> Ozean im Bild.
  Venus:  Maat Mons ~8 km (NASA Magellan).
  Ceres:  Ahuna Mons ~4 km, Eisvulkan (NASA Dawn).
  Pluto:  Wright Mons ~4 km hoch, ~150 km breit, vermutlich Eisvulkan (NASA New Horizons) -> "likely".
  Triton: Geysir-Fahnen bis ~8 km hoch (NASA Voyager 2, 1989).
  Mars:   Olympus Mons ~21,9 km (MOLA) = 2,5x Everest.
Neptun ueber Triton nicht massstabsgetreu. Farben angenaehert. Eigene Animation.
Hook-Varianten: 1 "What the BIGGEST VOLCANO looks like on other worlds" (gewaehlt) 2 "Most of Earth's tallest volcano
is UNDERWATER" 3 "Pluto may have an ICE volcano" 4 "Rank these volcanoes"
    python make-w15-volcanoes-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm
from brandkit import S, FG, SEC, ACC, f, downscale
from reelkit import new_frame, header_band, encode, cinematic, body_sprite, paste_center

OUT = Path(__file__).resolve().parent
NAME = "w15-volcanoes"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
BASE = 312
PXK = 10.0                                            # px pro km Hoehe
SEA = 6.0                                             # Erde: Meeresspiegel 6 km ueber dem Fuss des Mauna Kea

# Name, Label, km, Form, Halbbreite px, Himmel (oben, unten), Gestein
WORLDS = [
    ("Earth", "Mauna Kea: 10.2 km", 10.2, "shield", 230, ((58, 112, 205), (170, 205, 236)), (70, 62, 60)),
    ("Venus", "Maat Mons: 8 km", 8.0, "shield", 220, ((150, 108, 46), (214, 160, 86)), (96, 66, 40)),
    ("Ceres", "Ahuna Mons: 4 km (ice)", 4.0, "dome", 70, ((2, 2, 5), (8, 8, 12)), (120, 116, 112)),
    ("Pluto", "Wright Mons: 4 km (likely ice)", 4.0, "wright", 220, ((4, 6, 14), (30, 52, 92)), (150, 120, 104)),
    ("Triton", "Geysers: 8 km plumes", 8.0, "flat", 0, ((2, 2, 5), (6, 6, 10)), (170, 150, 140)),
    ("Mars", "Olympus Mons: 21.9 km", 21.9, "olympus", 245, ((150, 112, 82), (214, 168, 126)), (172, 88, 54)),
]
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
ROCK = [np.asarray(Image.fromarray((fbm(240 + i, h=CH // 2, w=CW // 2, octaves=6, base=8, wrap=False) * 255)
                                   .astype(np.uint8)).resize((CW, CH), Image.BICUBIC), np.float32) / 255 for i in range(6)]
SPR_N = body_sprite("neptune", 120, light=(0.6, -0.3, 0.75))
RNG = np.random.default_rng(7)
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(0, 230)), float(RNG.uniform(60, 170))) for _ in range(80)]
PLUME = np.asarray(Image.fromarray((fbm(77, h=CH // 2, w=CW // 4, octaves=5, base=6, wrap=False) * 255)
                                   .astype(np.uint8)).resize((CW // 2, CH), Image.BICUBIC), np.float32) / 255


def cell_origin(i):
    return X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH


def heights(i):
    name, lab, km, form, half, sky, rock = WORLDS[i]
    x = np.arange(CW, dtype=np.float32)
    u = (x - CW / 2) / max(half, 1)
    a = np.abs(u)
    n = np.interp(x, np.linspace(0, CW, 256), fbm(260 + i, h=4, w=256, octaves=6, base=10, wrap=False)[0])
    if form == "shield":                                   # flacher Schildvulkan mit kleinem Gipfelkrater
        p = np.clip(1 - a ** 1.15, 0, 1) ** 1.1 - 0.04 * np.exp(-(u / 0.05) ** 2) + 0.03 * (n - 0.5) * (a < 1)
    elif form == "dome":                                   # Ahuna: steile Flanken, flaches Dach
        p = np.clip(1.35 * (1 - a ** 4), 0, 1) * 0.97 + 0.03 * (n - 0.5) * (a < 1.1)
    elif form == "wright":                                 # breiter Huegel mit tiefem Zentralloch
        p = np.clip(1 - a ** 1.6, 0, 1) - 0.75 * np.exp(-(u / 0.16) ** 2) + 0.06 * (n - 0.5) * (a < 1)
    elif form == "olympus":                                # Schild + Randklippe + Caldera
        p = 0.74 * np.clip(1 - a ** 1.3, 0, 1) + 0.26 * (a < 0.96) - 0.06 * np.exp(-(u / 0.08) ** 2)
    else:                                                  # Triton: flache Ebene
        p = 0.04 * n
        return BASE - p * 10 * PXK
    p = np.clip(p, 0, 1.0)
    return BASE - p * km * PXK


TOPS = [heights(i) for i in range(6)]


def cell_image(i, t):
    name, lab, km, form, half, (top, bot), rock = WORLDS[i]
    tt = np.clip(YY / BASE, 0, 1)[..., None]
    sky = np.array(top, np.float32) * (1 - tt) + np.array(bot, np.float32) * tt
    if name in ("Ceres", "Triton", "Pluto"):
        for x, y, b in STARS:
            sky[y, x] += b
    im = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))
    if name == "Triton":
        paste_center(im, SPR_N, 395, 105)
    a = np.asarray(im, np.float32).copy()
    prof = TOPS[i]
    mask = np.clip(YY - prof[None, :] + 1, 0, 1)
    slope = np.convolve(np.gradient(prof), np.ones(25) / 25, mode="same")
    la = 0.55 * math.sin(2 * math.pi * t / LOOP)                       # Licht wandert links <-> rechts
    relief = np.gradient(ROCK[i], axis=1) * 60
    shade = np.clip(1.0 - (0.9 * slope[None, :] / 3.0 - relief) * (0.6 + la), 0.4, 1.4)
    hfrac = np.clip((BASE - YY) / max(km * PXK, 1), 0, 1)
    col = np.array(rock, np.float32)[None, None] * (0.72 + 0.5 * ROCK[i])[..., None] \
        * shade[..., None] * (0.85 + 0.25 * hfrac)[..., None]
    if name in ("Venus", "Mars"):                                      # Dunst am Fuss
        hz = np.clip(1 - hfrac / 0.35, 0, 1)[..., None] * 0.35
        col = col * (1 - hz) + np.array(bot, np.float32) * hz
    if name == "Pluto":                                                # Methan-/Stickstoffeis: heller, rotbraune Flecken
        col = col * (0.8 + 0.3 * ROCK[i][..., None])
    if name == "Ceres":                                                # helle Salzstreifen an den Flanken
        streak = np.clip((np.sin(XX * 0.35 + ROCK[i] * 6) - 0.7) * 3, 0, 1) * (hfrac > 0.1)
        col = col * (1 - 0.5 * streak[..., None]) + 235 * 0.5 * streak[..., None]
    a = a * (1 - mask[..., None]) + col * mask[..., None]
    if name == "Earth":                                                # Ozean: unterer Teil unter Wasser
        ys = int(BASE - SEA * PXK)
        sea = (YY >= ys)
        wd = np.clip((YY - ys) / (BASE - ys), 0, 1)
        water = np.array([20, 70, 130], np.float32) * (1 - 0.55 * wd[..., None])
        k = np.where(sea, 0.62 - 0.3 * mask, 0.0)[..., None]
        a = a * (1 - k) + water * k
        a[ys:ys + 2] = a[ys:ys + 2] * 0.4 + np.array([200, 230, 255], np.float32) * 0.6
    if name == "Triton":                                               # zwei Geysir-Fahnen, Wind treibt sie ab
        for gx, ph in ((150, 0.0), (330, 0.45)):
            h = 8.0 * PXK * (0.92 + 0.08 * math.sin(2 * math.pi * (t / LOOP + ph)))
            yb = BASE
            yt = yb - h
            ycol = np.clip((yb - YY) / h, 0, 1)
            drift = 70 * np.clip((ycol - 0.75) / 0.25, 0, 1) ** 1.5    # oben seitlich verweht
            wid = 5 + 10 * ycol
            dx = XX - gx - drift
            pn = PLUME[YY.astype(int), (np.clip(XX - gx + CW // 4, 0, CW // 2 - 1)).astype(int)]
            dens = np.exp(-(dx / wid) ** 2) * (YY <= yb) * np.clip((YY - yt + 30) / 30, 0, 1) * (0.55 + 0.45 * pn) \
                * np.clip((yb - YY) / 8, 0, 1)
            dk = np.clip(dens * 1.5, 0, 0.9)[..., None]
            a = a * (1 - dk) + np.array([178, 170, 164], np.float32) * dk
    ye = int(BASE - 8.85 * PXK)
    dash = ((XX[0] // 12) % 2 == 0)
    a[ye:ye + 2, dash] = a[ye:ye + 2, dash] * 0.3 + np.array([255, 196, 110], np.float32) * 0.7
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    dd = ImageDraw.Draw(out)
    dd.text((CW - 96, ye - 26), "Everest", font=f(18), fill=(255, 200, 120), stroke_width=2, stroke_fill=(8, 10, 14))
    if name == "Earth":
        dd.text((16, int(BASE - SEA * PXK) + 8), "sea level", font=f(18), fill=(210, 235, 255),
                stroke_width=2, stroke_fill=(8, 10, 14))
    return out


def background():
    img, _ = new_frame(151)
    header_band(img, ["What the BIGGEST VOLCANO", "looks like on other worlds"], "BIGGEST VOLCANO")
    d = ImageDraw.Draw(img)
    foot = "Heights to scale, widths squeezed · dashed line = Everest · illustration"
    d.text(((W * S - d.textlength(foot, font=f(21 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(21 * S), fill=SEC)
    cta = "Send this to someone who has been to Hawaii"
    d.text(((W * S - d.textlength(cta, font=f(32 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta,
           font=f(32 * S, bold=True), fill=FG)
    sv = "Save it: most of Earth's tallest volcano is underwater"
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
        for t in (0.0, 4.0):
            cinematic(frame(t), 0).save(prev / f"{NAME}-{t:04.1f}.png")
        print("preview saved")
        return
    encode(OUT / f"{NAME}.mp4", frame, LOOP)
    cinematic(frame(0.0), 0, grain_sigma=0).save(OUT / f"{NAME}-cover.png")


if __name__ == "__main__":
    main()
