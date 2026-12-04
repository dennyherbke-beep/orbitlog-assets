"""Woche 15, Di 08.12.2026 14:00 UTC - Raster-Loop "What an ERUPTION looks like on other worlds" (Typ A, 8-s-Loop).
2x3-Raster, in jedem Feld laeuft eine Eruption als Partikel-Fontaene (Hoehe je Feld beschriftet, Massstab je Feld
verschieden -> im Bild "not to scale between panels").

Fakten:
  Erde:      Hunga Tonga-Hunga Ha'apai, 15.01.2022: Aschesaeule bis ~57 km, hoechste je gemessene (NASA Earth Observatory).
  Io:        Vulkan Pele: Schwefel-Schirm bis ~300 km hoch (Voyager/Galileo, NASA); Teilchen fliegen ballistisch (keine Luft).
  Enceladus: Eis-Fontaenen am Suedpol, Wolke reicht Hunderte km ins All (Cassini, NASA).
  Triton:    Stickstoff-Geysire ~8 km hoch, dann vom Wind bis ~150 km zur Seite geweht (Voyager 2, 1989, NASA).
  Europa:    MOEGLICHE Wasserfontaenen bis ~200 km (Hubble 2012/2016), nicht bestaetigt -> "possible".
  Erde:      Old Faithful (Yellowstone) ~30-55 m, alle ~60-110 min (NPS) - zum Vergleich im Alltag.
Farben angenaehert, eigene Animation.
Hook-Varianten: 1 "What an ERUPTION looks like on other worlds" (gewaehlt) 2 "Io's volcano shoots 300 km into space"
3 "Triton has ice geysers" 4 "Rate these eruptions 1-6"
    python make-w15-eruptions-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm
from brandkit import S, FG, SEC, ACC, f, downscale
from reelkit import new_frame, header_band, encode, cinematic, body_sprite, paste_center

OUT = Path(__file__).resolve().parent
NAME = "w15-eruptions"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
GND = 286

# Name, Notiz, Stil, Partikelfarbe, Himmel (oben, unten), Boden, Hoehen-Label
WORLDS = [
    ("Earth", "Hunga Tonga 2022: record", "ash", (150, 140, 130), ((58, 112, 205), (170, 205, 236)), (40, 60, 90), "57 km"),
    ("Io", "Pele volcano", "umbrella", (255, 190, 90), ((2, 2, 5), (8, 6, 6)), (176, 150, 70), "300 km"),
    ("Enceladus", "ice geysers at the south pole", "jets", (210, 230, 255), ((2, 2, 5), (6, 6, 10)), (220, 226, 234), "100s of km"),
    ("Triton", "nitrogen geysers, blown sideways", "plume", (60, 54, 52), ((4, 6, 14), (20, 30, 60)), (190, 168, 160), "8 km"),
    ("Europa", "POSSIBLE water plumes", "faint", (190, 220, 255), ((2, 2, 5), (6, 6, 10)), (186, 174, 150), "~200 km?"),
    ("Earth", "Old Faithful geyser", "geyser", (240, 244, 250), ((58, 112, 205), (170, 205, 236)), (96, 104, 76), "~50 m"),
]
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
RNG = np.random.default_rng(3)
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(0, GND)), float(RNG.uniform(60, 170))) for _ in range(70)]
SPR_J = body_sprite("jupiter", 130, light=(-0.6, -0.3, 0.75))
SPR_S = body_sprite("saturn", 60, light=(-0.6, -0.3, 0.75), ring_tilt=12)
SPR_N = body_sprite("neptune", 70, light=(-0.6, -0.3, 0.75))


def cell_origin(i):
    return X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH


def particles(i, n):
    rng = np.random.default_rng(400 + i)
    return rng.uniform(0, LOOP, n), rng.normal(0, 1, n), rng.uniform(0.6, 1.0, n), rng.uniform(0, 1, n)


P = [particles(i, 6000) for i in range(6)]
ASHN = np.asarray(Image.fromarray((fbm(77, h=CH // 2, w=CW // 2, octaves=5, base=6, wrap=False) * 255).astype(np.uint8))
                  .resize((CW, CH), Image.BICUBIC), np.float32) / 255


def positions(i, t):
    style = WORLDS[i][2]
    t0, gx, v, r = P[i]
    a = (t - t0) % LOOP                                          # Alter jedes Teilchens (nahtlos)
    cx = CW / 2
    if style == "umbrella":                                       # ballistisch: Schirm ~240 px hoch
        T = 3.2
        ang = gx * 0.28
        vy = 2 * 240 / (T / 2) * v
        g = 2 * vy / T
        x = cx + math.tan(0.0) + np.sin(ang) * vy * a
        y = GND - (np.cos(ang) * vy * a - g * a * a / 2)
        alive = (a < T * np.cos(ang) + 0.05) & (y <= GND)
        return x, y, alive, 1.0
    if style == "jets":                                           # mehrere schmale Fontaenen, verlieren sich nach oben
        k = (r * 4).astype(int)
        base = cx - 150 + k * 100
        x = base + gx * 4 + a * gx * 10
        y = GND - a * 95 * v
        alive = y > 0
        return x, y, alive, np.clip(1 - a / 3.2, 0, 1)
    if style == "plume":                                          # Saeule ~8 km, dann seitlich verweht
        rise = np.minimum(a, 1.4)
        x = cx - 120 + gx * 3 + np.maximum(a - 1.4, 0) * 85
        y = GND - rise * 120 * v + np.maximum(a - 1.4, 0) * 2
        alive = x < CW + 10
        return x, y, alive, np.clip(1 - a / 7, 0, 1)
    if style == "faint":
        x = cx + gx * (6 + a * 14)
        y = GND - a * 80 * v
        alive = y > 30
        return x, y, alive, 0.35 * np.clip(1 - a / 3, 0, 1)
    if style == "geyser":
        T = 2.4
        x = cx + gx * (3 + a * 6)
        vy = 230 * v
        y = GND - (vy * a - 190 * a * a / 2)
        alive = (y <= GND) & (a < T)
        return x, y, alive, np.clip(1 - a / T, 0, 1)
    # ash: auftreibende Saeule mit Pilz oben
    h = 220 * (1 - np.exp(-a / 1.8))
    spread = 8 + a * 10 + np.clip(a - 2.5, 0, None) * 30
    x = cx + gx * spread
    y = GND - h * v
    return x, y, np.ones_like(x, bool), 1.0


def cell_image(i, t):
    name, note, style, pcol, (top, bot), ground, hl = WORLDS[i]
    tt = np.clip(YY / GND, 0, 1)[..., None]
    sky = np.array(top, np.float32) * (1 - tt) + np.array(bot, np.float32) * tt
    if top[0] < 10:
        for x, y, b in STARS:
            sky[y, x] += b
    im = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))
    if name == "Io":
        paste_center(im, SPR_J, 400, 100)
    if name == "Enceladus":
        paste_center(im, SPR_S, 410, 110)
    if name == "Triton":
        paste_center(im, SPR_N, 410, 100)
    x, y, alive, alpha = positions(i, t)
    acc = np.zeros((CH, CW), np.float32)
    xi, yi = np.round(x).astype(int), np.round(y).astype(int)
    ok = alive & (xi >= 0) & (xi < CW) & (yi >= 0) & (yi < CH)
    wgt = (np.broadcast_to(alpha, x.shape))[ok]
    np.add.at(acc, (yi[ok], xi[ok]), wgt)
    thick = style in ("ash", "plume")
    blur = 4.0 if thick else 1.3
    lay = np.asarray(Image.fromarray(np.clip(acc * 160, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)),
                     np.float32) / 255
    lay = np.clip(lay * (6.0 if thick else 3.5), 0, 1)
    if thick:                                                      # Volumen: Rauschen + weiche Kante
        lay = np.clip(lay * (0.75 + 0.5 * ASHN), 0, 1)
    a = np.asarray(im, np.float32)
    if style in ("ash", "plume"):                                  # deckend
        a = a * (1 - lay[..., None] * 0.9) + np.array(pcol, np.float32) * lay[..., None] * 0.9
    else:                                                          # leuchtend (Gegenlicht)
        a = a + lay[..., None] * np.array(pcol, np.float32)
    gx = np.arange(CW, dtype=np.float32)
    prof = GND + 6 * np.sin(gx * 0.02 + i) + 3 * np.sin(gx * 0.07)
    if name == "Earth" and style == "ash":
        prof = GND + 0 * gx                                         # Meer
    gm = np.clip(YY - prof[None, :] + 1, 0, 1)
    a = a * (1 - gm[..., None]) + np.array(ground, np.float32) * (1 - 0.35 * np.clip((YY - GND) / 40, 0, 1))[..., None] * gm[..., None]
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(out)
    d.text((16, CH - 38), hl, font=f(24, bold=True), fill=ACC, stroke_width=3, stroke_fill=(8, 10, 14))
    return out


def background():
    img, _ = new_frame(95)
    header_band(img, ["What an ERUPTION looks like", "on other worlds"], "ERUPTION")
    d = ImageDraw.Draw(img)
    foot = "Not to scale between panels · colors approximated · Europa plumes unconfirmed"
    d.text(((W * S - d.textlength(foot, font=f(22 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(22 * S), fill=SEC)
    cta = "Send this to someone who loves volcanoes"
    d.text(((W * S - d.textlength(cta, font=f(34 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta,
           font=f(34 * S, bold=True), fill=FG)
    sv = "Save it: Io's volcano throws sulfur 300 km high"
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
        d.text((16, 12), w[0], font=f(32, bold=True), fill=ACC if i == 0 else FG, **st)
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
