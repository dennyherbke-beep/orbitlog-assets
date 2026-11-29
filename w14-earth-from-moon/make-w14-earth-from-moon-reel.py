"""Woche 14, Do 03.12.2026 19:00 UTC - Einzelszene "What EARTH looks like from the MOON" (Typ A, 8-s-Loop).
Erde vom Mond aus: Winkeldurchmesser 2 * asin(6.371 km / 384.400 km) = 1,90 Grad = 3,7x unser Mond (0,52 Grad). Auf der erdzugewandten
Seite steht die Erde (gebundene Rotation) fest am Himmel (Librationswackeln +-7 Grad ignoriert), sie geht dort nie auf oder unter.
Die Erde dreht sich im Zeitraffer (24 h in 8 s), Phase fest (nur Beleuchtung). Referenz: unser Mond im Massstab 0,52/1,90.
Erdkarte + Mondkarte NASA (gemeinfrei). Eigene Animation, "Illustration, time-lapse" im Bild.
Hook-Varianten: 1 "What EARTH looks like from the MOON" (gewaehlt) 2 "Earth is 3.7x bigger than the Moon in YOUR sky"
3 "Earth never rises on the Moon" 4 "24 hours of Earth in 8 seconds"
    python make-w14-earth-from-moon-reel.py [--preview DIR]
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
NAME = "w14-earth-from-moon"
W, H, LOOP, FPS = 1080, 1920, 8.0, 30
D_EARTH = 560
D_MOON = int(D_EARTH * 0.52 / 1.90)
EX, EY = 540, 900
GROUND_Y = 1300
LIGHT = (0.55, -0.15, 0.82)


def background():
    img, _ = new_frame(91)
    header_band(img, ["What EARTH looks like", "from the MOON"], "EARTH")
    d = ImageDraw.Draw(img)
    foot = "Illustration · Earth turns 24 h in 8 s · near side of the Moon"
    d.text(((W * S - d.textlength(foot, font=f(22 * S))) / 2, 1478 * S), foot, font=f(22 * S), fill=SEC)
    cta = "Send this to someone who loves Earth"
    d.text(((W * S - d.textlength(cta, font=f(36 * S, bold=True))) / 2, 1520 * S), cta, font=f(36 * S, bold=True), fill=FG)
    sv = "Save it: Earth never rises on the Moon"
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
    col = np.dstack([shade * 150, shade * 146, shade * 140])
    return Image.fromarray(np.dstack([np.clip(col, 0, 255), a * 255]).astype(np.uint8), "RGBA")


BG = background()
GROUND = ground_layer()
MOON = body_sprite("moon", D_MOON, light=LIGHT, lon0=180.0)
_cache = {}


def earth(step):
    if step not in _cache:
        _cache[step] = body_sprite("earth", D_EARTH, light=LIGHT, lon0=(200.0 + 360.0 * step / (LOOP * FPS)) % 360.0)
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
    d.text((540 - d.textlength("Earth: 3.7x wider than our Moon", font=f(32, bold=True)) / 2, 1215), "Earth: 3.7x wider than our Moon", font=f(32, bold=True), fill=ACC, **st)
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
