"""Woche 14, So 06.12.2026 19:00 UTC - Raster-Loop "What the TALLEST MOUNTAIN looks like on other worlds" (Typ A,
Variante des Winners w12-olympus-mons 10,8K; 8-s-Loop). 2x3-Raster, Hoehen in allen Feldern im selben Massstab
(10 px pro km), Breiten gestaucht. Gestrichelte Linie = Everest-Hoehe als Referenz. Licht wandert (Tageslauf).

Hoehen (gerundet):
  Erde:    Mount Everest 8,85 km ueber dem Meer.
  Venus:   Maxwell Montes ~11 km ueber dem mittleren Radius (NASA/Magellan).
  Io:      Boosaule Montes ~17,5 km (Schenk et al. 2001, Galileo).
  Iapetus: Aequatorwall bis ~20 km (NASA Cassini).
  Mars:    Olympus Mons ~21,9 km ueber dem Mars-Nullniveau (MOLA).
  Vesta:   Zentralberg im Krater Rheasilvia ~22 km (NASA Dawn), Vesta nur ~525 km Durchmesser -> Horizont stark gekruemmt.
Himmelsobjekte (Jupiter ueber Io, Saturn ueber Iapetus) nicht massstabsgetreu. Farben angenaehert. Eigene Animation.
Hook-Varianten: 1 "What the TALLEST MOUNTAIN looks like on other worlds" (gewaehlt) 2 "Everest isn't even top 5"
3 "A 525-km asteroid has a 22-km mountain" 4 "Rank these mountains"
    python make-w14-mountains-reel.py [--preview DIR]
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
NAME = "w14-mountains"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
BASE = 312
PXK = 10.0                                            # px pro km Hoehe

# Name, Berg, km, Form, Halbbreite px, Himmel (oben, unten), Gestein, Kruemmungsradius px (Horizont)
WORLDS = [
    ("Earth", "Everest: 8.8 km", 8.85, "jagged", 120, ((58, 112, 205), (170, 205, 236)), (118, 116, 122), 1e9),
    ("Venus", "Maxwell Montes: 11 km", 11.0, "plateau", 210, ((150, 108, 46), (214, 160, 86)), (96, 66, 40), 1e9),
    ("Io", "Boosaule Montes: 17.5 km", 17.5, "steep", 150, ((2, 2, 5), (8, 8, 12)), (176, 156, 96), 1e9),
    ("Iapetus", "Equatorial ridge: 20 km", 20.0, "ridge", 190, ((2, 2, 5), (6, 6, 10)), (150, 146, 140), 1e9),
    ("Mars", "Olympus Mons: 21.9 km", 21.9, "shield", 245, ((150, 112, 82), (214, 168, 126)), (172, 88, 54), 1e9),
    ("Vesta", "Rheasilvia peak: ~22 km", 22.0, "peak", 200, ((2, 2, 5), (6, 6, 10)), (140, 134, 126), 2600.0),
]
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
ROCK = [np.asarray(Image.fromarray((fbm(140 + i, h=CH // 2, w=CW // 2, octaves=6, base=8, wrap=False) * 255)
                                   .astype(np.uint8)).resize((CW, CH), Image.BICUBIC), np.float32) / 255 for i in range(6)]
SPR_J = body_sprite("jupiter", 150, light=(0.6, -0.3, 0.75))
SPR_S = body_sprite("saturn", 46, light=(0.6, -0.3, 0.75), ring_tilt=18)
RNG = np.random.default_rng(5)
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(0, 230)), float(RNG.uniform(60, 170))) for _ in range(80)]


def cell_origin(i):
    return X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH


def heights(i):
    name, lab, km, form, half, sky, rock, rc = WORLDS[i]
    x = np.arange(CW, dtype=np.float32)
    u = (x - CW / 2) / half
    a = np.abs(u)
    n = np.interp(x, np.linspace(0, CW, 256), fbm(160 + i, h=4, w=256, octaves=6, base=10, wrap=False)[0])
    if form == "jagged":
        p = np.clip(1 - a ** 0.85, 0, 1) + 0.10 * (n - 0.5) * (a < 1)
    elif form == "plateau":
        p = np.clip(1.25 * (1 - a ** 2.6), 0, 1) * 0.92 + 0.04 * (n - 0.5)
    elif form == "steep":
        p = np.clip(1 - a ** 1.2, 0, 1) ** 0.8 + 0.05 * (n - 0.5) * (a < 1)
    elif form == "ridge":
        p = np.clip(1 - a ** 3, 0, 1) ** 0.6 * 0.94 + 0.06 * n * (a < 1)
    elif form == "shield":
        p = 0.74 * np.clip(1 - a ** 1.3, 0, 1) + 0.26 * (a < 0.96) - 0.05 * np.exp(-(u / 0.08) ** 2)
    else:
        p = np.clip(1 - a ** 1.5, 0, 1) + 0.04 * (n - 0.5)
    p = np.clip(p, 0, 1.0)
    curve = (x - CW / 2) ** 2 / (2 * rc)                              # gekruemmter Horizont (Vesta)
    return BASE + curve - p * km * PXK


TOPS = [heights(i) for i in range(6)]


def cell_image(i, t):
    name, lab, km, form, half, (top, bot), rock, rc = WORLDS[i]
    tt = np.clip(YY / BASE, 0, 1)[..., None]
    sky = np.array(top, np.float32) * (1 - tt) + np.array(bot, np.float32) * tt
    if name in ("Io", "Iapetus", "Vesta"):
        for x, y, b in STARS:
            sky[y, x] += b
    im = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))
    if name == "Io":
        paste_center(im, SPR_J, 400, 110)
    if name == "Iapetus":
        paste_center(im, SPR_S, 390, 120)
    a = np.asarray(im, np.float32).copy()
    prof = TOPS[i]
    mask = np.clip(YY - prof[None, :] + 1, 0, 1)
    slope = np.convolve(np.gradient(prof), np.ones(25) / 25, mode="same")   # geglaettet, keine harte Gratkante
    la = 0.55 * math.sin(2 * math.pi * t / LOOP)                       # Licht wandert links <-> rechts
    relief = np.gradient(ROCK[i], axis=1) * 60                        # Gesteinsrelief aus der Textur
    shade = np.clip(1.0 - (0.9 * slope[None, :] / 3.0 - relief) * (0.6 + la), 0.4, 1.4)
    hfrac = np.clip((BASE - YY) / max(km * PXK, 1), 0, 1)
    col = np.array(rock, np.float32)[None, None] * (0.72 + 0.5 * ROCK[i])[..., None] \
        * shade[..., None] * (0.85 + 0.25 * hfrac)[..., None]
    if name in ("Earth", "Venus", "Mars"):                             # Dunst am Fuss (Atmosphaere)
        hz = np.clip(1 - hfrac / 0.35, 0, 1)[..., None] * 0.35
        col = col * (1 - hz) + np.array(bot, np.float32) * hz
    if name == "Earth":                                                # Schnee ab ~6 km
        snow = np.clip((hfrac - 0.62) / 0.08, 0, 1) * (0.6 + 0.4 * ROCK[i])
        col = col * (1 - snow[..., None]) + np.array([238, 242, 248], np.float32) * np.clip(shade, 0.6, 1.1)[..., None] * 0.95 * snow[..., None]
    a = a * (1 - mask[..., None]) + col * mask[..., None]
    # Everest-Referenzlinie (gestrichelt)
    ye = int(BASE - 8.85 * PXK)
    dash = ((XX[0] // 12) % 2 == 0)
    a[ye:ye + 2, dash] = a[ye:ye + 2, dash] * 0.3 + np.array([255, 196, 110], np.float32) * 0.7
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if name != "Earth":
        ImageDraw.Draw(out).text((CW - 96, ye - 26), "Everest", font=f(18), fill=(255, 200, 120),
                                 stroke_width=2, stroke_fill=(8, 10, 14))
    return out


def background():
    img, _ = new_frame(93)
    header_band(img, ["What the TALLEST MOUNTAIN", "looks like on other worlds"], "TALLEST MOUNTAIN")
    d = ImageDraw.Draw(img)
    foot = "Heights to scale, widths squeezed · dashed line = Everest · sky objects not to scale"
    d.text(((W * S - d.textlength(foot, font=f(21 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(21 * S), fill=SEC)
    cta = "Send this to someone who climbed a mountain"
    d.text(((W * S - d.textlength(cta, font=f(32 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta,
           font=f(32 * S, bold=True), fill=FG)
    sv = "Save it: a 525-km asteroid has a 22-km mountain"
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
