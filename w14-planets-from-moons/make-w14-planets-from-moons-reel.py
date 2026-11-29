"""Woche 14, Mi 02.12.2026 19:00 UTC - Raster-Loop "What a PLANET looks like from its MOONS" (Typ A, 8-s-Loop, Winner-Variante
von w14-moons-sky: Blickrichtung umgedreht). 2x3-Raster, gemeinsamer Winkelmassstab (11 px pro Grad). Der Planet steht
(gebundene Rotation) fest am Himmel und dreht sich im Zeitraffer (1 Umdrehung pro Loop; im Bild "sped up").
Winkeldurchmesser = 2*asin(Planetenradius / Abstand Mond-Planetenmitte), Mond-Abstand ~ Oberflaeche:
  Erde vom Mond:     R 6.371 km / 384.400 km          = 1,90 Grad (3,7x unser Mond 0,52)
  Mars von Phobos:   R 3.390 km / 9.376 km            = 42,4 Grad (81x)
  Jupiter von Io:    R 69.911 km / 421.700 km         = 19,1 Grad (37x)
  Jupiter v. Callisto: R 69.911 km / 1.882.700 km     = 4,26 Grad (8x)
  Neptun von Triton: R 24.622 km / 354.759 km         = 7,96 Grad (15x)
  Pluto von Charon:  R 1.188 km / 19.591 km           = 6,96 Grad (13x)
Planetenkarten NASA (Mars/Jupiter/Neptun/Pluto/Erde), Farben/Himmel angenaehert. Eigene Animation, keine Fremdbilder.
Hook-Varianten: 1 "What a PLANET looks like from its MOONS" (gewaehlt) 2 "Mars fills a quarter of the sky on Phobos"
3 "Jupiter in Io's sky is 37 Moons wide" 4 "Which sky would you pick?" 5 "Rate these views 1-6"
    python make-w14-planets-from-moons-reel.py [--preview DIR]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import S, FG, SEC, ACC, f, downscale
from reelkit import new_frame, header_band, encode, cinematic, body_sprite

OUT = Path(__file__).resolve().parent
NAME = "w14-planets-from-moons"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
K = 11.0
HOR = CH - 50
FPS = 30
LIGHT = (-0.45, -0.25, 0.85)

# (Mond, Notiz, Planet-kind, Winkel-Grad, Bodenfarbe, Planet-Mitte x, y, Umdrehungen pro Loop)
CELLS = [
    ("Moon", "Earth: 3.7x our Moon", "earth", 1.90, (118, 116, 112), 330, 150, 1),
    ("Phobos", "Mars: 81x our Moon", "mars", 42.4, (86, 66, 54), 250, 200, 1),
    ("Io", "Jupiter: 37x our Moon", "jupiter", 19.1, (150, 130, 70), 250, 150, 2),
    ("Callisto", "Jupiter: 8x our Moon", "jupiter", 4.26, (82, 76, 70), 330, 140, 2),
    ("Triton", "Neptune: 15x our Moon", "neptune", 7.96, (150, 120, 118), 250, 140, 1),
    ("Charon", "Pluto: 13x our Moon", "pluto", 6.96, (96, 86, 82), 330, 130, 1),
]
LON0 = {"earth": 200.0, "mars": 0.0, "jupiter": 0.0, "neptune": 0.0, "pluto": 0.0}
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)


def cell_base(i):
    rng = np.random.default_rng(60 + i)
    sky = np.zeros((CH, CW, 3), np.float32) + np.array((2, 3, 8), np.float32)
    for _ in range(120):
        sx, sy = int(rng.integers(0, CW)), int(rng.integers(0, HOR - 4))
        sky[sy, sx] = np.clip(sky[sy, sx] + rng.uniform(60, 190), 0, 255)
    return Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8)).convert("RGBA")


def cell_ground(i):
    gcol = np.array(CELLS[i][4], np.float32)
    x = np.arange(CW, dtype=np.float32)
    r2 = np.random.default_rng(10 + i)
    a, b = r2.uniform(0.01, 0.03, 2)
    prof = HOR + 6 * np.sin(x * a + i) + 3 * np.sin(x * b * 3 + 2 * i)
    gm = np.clip(YY - prof[None, :] + 1, 0, 1)
    shade = gcol[None, None, :] * (1 - 0.55 * np.clip((YY - HOR) / 55, 0, 1))[..., None]
    shade = np.broadcast_to(shade, (CH, CW, 3))
    return Image.fromarray(np.dstack([shade, gm * 255]).astype(np.uint8), "RGBA")


BASES = [cell_base(i) for i in range(6)]
GROUNDS = [cell_ground(i) for i in range(6)]
_cache = {}


def sprite(i, t):
    mon, note, kind, deg, gc, cx, cy, revs = CELLS[i]
    step = int(round(t * FPS)) % int(LOOP * FPS)
    key = (i, step)
    if key not in _cache:
        lon = (LON0[kind] + 360.0 * revs * step / (LOOP * FPS)) % 360.0
        _cache[key] = body_sprite(kind, max(8.0, deg * K), light=LIGHT, lon0=lon)
    return _cache[key]


def background():
    img, _ = new_frame(81)
    header_band(img, ["What a PLANET looks like", "from its MOONS"], "PLANET")
    d = ImageDraw.Draw(img)
    foot = "Same scale in every panel · colors approximated · planets turn faster than real"
    d.text(((W * S - d.textlength(foot, font=f(21 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(21 * S), fill=SEC)
    cta = "Send this to someone who loves the night sky"
    d.text(((W * S - d.textlength(cta, font=f(33 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta, font=f(33 * S, bold=True), fill=FG)
    sv = "Save it: Mars fills the sky on Phobos"
    d.text(((W * S - d.textlength(sv, font=f(26 * S))) / 2, (GRID_TOP + 3 * CH + 98) * S), sv, font=f(26 * S), fill=SEC)
    return downscale(img, W, H)


BG = background()


def cell_frame(i, t):
    mon, note, kind, deg, gc, cx, cy, revs = CELLS[i]
    c = BASES[i].copy()
    rgb, m = sprite(i, t)
    c.paste(rgb, (int(cx - rgb.width / 2), int(cy - rgb.height / 2)), m)
    c = Image.alpha_composite(c, GROUNDS[i]).convert("RGB")
    dr = ImageDraw.Draw(c)
    st = dict(stroke_width=3, stroke_fill=(8, 10, 14))
    dr.text((16, 12), mon, font=f(32, bold=True), fill=ACC if i == 0 else FG, **st)
    dr.text((16, 52), note, font=f(22), fill=(230, 232, 238), **st)
    dr.rectangle([0, 0, CW - 1, CH - 1], outline=(8, 10, 14), width=4)
    return c


def frame(t):
    im = BG.copy()
    for i in range(6):
        im.paste(cell_frame(i, t), (X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH))
    return im


def main():
    if "--preview" in sys.argv:
        prev = Path(sys.argv[sys.argv.index("--preview") + 1])
        prev.mkdir(parents=True, exist_ok=True)
        for t in (0.0, 2.0, 4.5):
            cinematic(frame(t), 0).save(prev / f"{NAME}-{t:04.1f}.png")
        print("preview saved")
        return
    encode(OUT / f"{NAME}.mp4", frame, LOOP)
    cinematic(frame(0.0), 0, grain_sigma=0).save(OUT / f"{NAME}-cover.png")


if __name__ == "__main__":
    main()
