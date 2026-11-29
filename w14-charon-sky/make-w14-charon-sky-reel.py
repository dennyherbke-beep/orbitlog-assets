"""Woche 14, Do 03.12.2026 14:00 UTC - Einzelszene "CHARON in Pluto's sky is 7x our Moon" (Typ A, 8-s-Loop).
Charon von Pluto aus: 2 * asin(606 km / 19.591 km) = 3,5 Grad = 6,7x unser Mond (0,52 Grad). Gebundene Rotation (beide zeigen sich immer
dieselbe Seite): Charon steht auf der Charon-zugewandten Plutohalbkugel fest am Himmel und geht nie auf oder unter; nur die Phase
wechselt (Periode 6,4 Tage, im Zeitraffer 8 s = Loop). Pluto-Himmel: schwarz mit blauem Dunst am Horizont (New Horizons 2015).
Charon-Karte NASA (gemeinfrei), Mondkarte NASA als Referenz. Eigene Animation, "Illustration, time-lapse" im Bild.
Hook-Varianten: 1 "CHARON in Pluto's sky is 7x our Moon" (gewaehlt) 2 "Pluto's moon never moves" 3 "Pluto has the biggest Moon in the sky"
    python make-w14-charon-sky-reel.py [--preview DIR]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm
from brandkit import S, FG, SEC, ACC, f, downscale
from reelkit import new_frame, header_band, encode, cinematic, body_sprite

OUT = Path(__file__).resolve().parent
NAME = "w14-charon-sky"
W, H, LOOP, FPS = 1080, 1920, 8.0, 30
D_EARTH = 600
D_MOON = int(D_EARTH * 0.52 / 3.5)
EX, EY = 540, 900
GROUND_Y = 1300
import math
LIGHT = (0.55, -0.15, 0.82)


def background():
    img, _ = new_frame(91)
    header_band(img, ["CHARON in Pluto's sky", "is 7x our MOON"], "CHARON")
    d = ImageDraw.Draw(img)
    foot = "Illustration · phases sped up (6.4 days in 8 s) · Charon-facing side of Pluto"
    d.text(((W * S - d.textlength(foot, font=f(22 * S))) / 2, 1478 * S), foot, font=f(22 * S), fill=SEC)
    cta = "Send this to someone who thinks the Moon is big"
    d.text(((W * S - d.textlength(cta, font=f(36 * S, bold=True))) / 2, 1520 * S), cta, font=f(36 * S, bold=True), fill=FG)
    sv = "Save it: Charon never moves in Pluto's sky"
    d.text(((W * S - d.textlength(sv, font=f(27 * S))) / 2, 1572 * S), sv, font=f(27 * S), fill=SEC)
    return downscale(img, W, H)


def ground_layer():
    h = 1450 - GROUND_Y
    n = np.asarray(Image.fromarray((fbm(7, h=h // 2, w=W // 2, octaves=5, base=6, wrap=False) * 255).astype(np.uint8)).resize((W, h), Image.BICUBIC), np.float32) / 255
    n2 = np.asarray(Image.fromarray((fbm(8, h=h, w=W, octaves=6, base=24, wrap=False) * 255).astype(np.uint8)), np.float32) / 255
    x = np.arange(W, dtype=np.float32)
    prof = 26 + 9 * np.sin(x * 0.006) + 5 * np.sin(x * 0.021 + 1.3) + 2.5 * np.sin(x * 0.07)
    y = np.arange(h, dtype=np.float32)[:, None]
    a = np.clip(y - (30 + (prof[None, :] - 26)), 0, 1) * np.clip((h - y) / 40, 0, 1)
    shade = (0.34 + 0.55 * n + 0.18 * (n2 - 0.5))
    # Erdlicht von rechts oben: Boden heller, nach vorn dunkler
    shade = shade * (0.9 - 0.45 * np.clip((y - 30) / (h - 30), 0, 1))
    col = np.dstack([shade * 160, shade * 124, shade * 108])
    return Image.fromarray(np.dstack([np.clip(col, 0, 255), a * 255]).astype(np.uint8), "RGBA")


BG = background()
_yy = np.arange(H, dtype=np.float32)[:, None]
_ha = np.exp(-((_yy - GROUND_Y + 15) / 70.0) ** 2) * 0.55 * np.ones((1, W), np.float32)
HAZE = Image.fromarray(np.dstack([np.full((H, W), 70, np.uint8), np.full((H, W), 120, np.uint8), np.full((H, W), 200, np.uint8), (_ha * 255).astype(np.uint8)]), "RGBA")
BG = Image.alpha_composite(BG.convert("RGBA"), HAZE).convert("RGB")
GROUND = ground_layer()
MOON = body_sprite("moon", D_MOON, light=(0.35, -0.15, 0.9), lon0=180.0)
_cache = {}


def earth(step):
    if step not in _cache:
        a = math.radians(20 + 110 * (0.5 - 0.5 * math.cos(2 * math.pi * step / (LOOP * FPS))))    # Phase: fast voll -> schmale Sichel -> zurueck
        _cache[step] = body_sprite("charon", D_EARTH, light=(math.sin(a), -0.12, math.cos(a)), lon0=180.0, tint=(1.9, 1.8, 1.75))
    return _cache[step]


def frame(t):
    im = BG.copy()
    step = int(round(t * FPS)) % int(LOOP * FPS)
    rgb, m = earth(step)
    im.paste(rgb, (int(EX - rgb.width / 2), int(EY - rgb.height / 2)), m)
    # Referenz: unser Mond im selben Himmel
    mx, my = 880, 640
    rgb2, m2 = MOON
    im.paste(rgb2, (int(mx - rgb2.width / 2), int(my - rgb2.height / 2)), m2)
    d = ImageDraw.Draw(im)
    st = dict(stroke_width=4, stroke_fill=(8, 10, 14))
    d.text((mx - d.textlength("our Moon", font=f(26, bold=True)) / 2, my + D_MOON / 2 + 10), "our Moon", font=f(26, bold=True), fill=FG, **st)
    d.text((mx - d.textlength("same sky", font=f(22)) / 2, my + D_MOON / 2 + 42), "same sky", font=f(22), fill=(230, 232, 238), **st)
    d.text((540 - d.textlength("Charon: 6.7x wider than our Moon", font=f(32, bold=True)) / 2, 1215), "Charon: 6.7x wider than our Moon", font=f(32, bold=True), fill=ACC, **st)
    im.paste(GROUND, (0, GROUND_Y), GROUND)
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
