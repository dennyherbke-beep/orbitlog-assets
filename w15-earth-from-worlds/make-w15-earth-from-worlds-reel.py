"""Woche 15, Fr 11.12.2026 19:00 UTC - Raster-Loop "What EARTH looks like from other worlds" (Typ A, Regel 14, 8-s-Loop).
Themenpool "Erde von jeder Welt aus"; Discover-Extra 04.12.: nasaearth Pale-Blue-Dot-Post 56x Median.
Fakten (Winkel geometrisch, NASA Fact Sheets):
  Mond:     Erde 12.742 km / 384.400 km = 1,9 Grad = 3,7x so breit wie der Vollmond von der Erde (0,52 Grad).
  Mars:     Erde + Mond als heller Abend-/Morgenstern (Curiosity-Foto 31.01.2014, NASA PIA17936).
  Europa:   Erde hoechstens ~11 Grad von der Sonne entfernt (arcsin 1/5,2), ein schwacher Punkt.
  Titan:    dichter orangefarbener Dunst, Erde vom Boden aus nicht zu sehen (Sonne nur als Schimmer).
  Triton:   Erde hoechstens ~1,9 Grad von der Sonne (arcsin 1/30), im Glanz der Sonne verloren.
  Voyager 1: "Pale Blue Dot" 14.02.1990 aus ~6 Mrd. km, Erde 0,12 Pixel (NASA/JPL). Eigene Illustration, nicht das Foto.
Abstaende Erde-Punkt zur Sonne im Bild symbolisch (Markierungsring). Erddrehung im Mond-Feld beschleunigt.
Hook-Varianten: 1 "What EARTH looks like from other worlds" (gewaehlt) 2 "From Titan you can't see Earth at all"
3 "This dot is everyone you know" 4 "How far can you go and still see home?"
    python make-w15-earth-from-worlds-reel.py [--preview DIR]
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
NAME = "w15-earth-from-worlds"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
HOR = 262

PANELS = [("From the MOON", "Earth: 3.7x wider than our full Moon"),
          ("From MARS", "Earth + Moon: an evening \"star\""),
          ("From EUROPA", "a faint dot near the Sun"),
          ("From TITAN", "hidden by orange haze"),
          ("From TRITON", "lost in the Sun's glare"),
          ("From VOYAGER 1", "6 billion km: a pale blue dot")]

YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
RNG = np.random.default_rng(11)
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(0, CH)), float(RNG.uniform(50, 190))) for _ in range(110)]
NOISE = [np.asarray(Image.fromarray((fbm(300 + i, h=CH // 2, w=CW // 2, octaves=6, base=6, wrap=False) * 255)
                                    .astype(np.uint8)).resize((CW, CH), Image.BICUBIC), np.float32) / 255 for i in range(6)]
SPR_NEP = body_sprite("neptune", 84, light=(0.75, -0.2, 0.6))


def cell_origin(i):
    return X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH


def sky_grad(top, bot, hor=HOR, p=1.3):
    t = np.clip(YY / hor, 0, 1)[..., None] ** p
    return np.array(top, np.float32) * (1 - t) + np.array(bot, np.float32) * t


def add_stars(a, k=1.0, ymax=HOR):
    for x, y, b in STARS:
        if y < ymax:
            a[y, x] += b * k
    return a


def ground(a, i, color, hor=HOR, amp=10, rough=0.5):
    x = np.arange(CW, dtype=np.float32)
    prof = hor + amp * np.sin(x * 0.011 + i) + amp * 0.5 * np.sin(x * 0.037 + 2 * i)
    m = np.clip(YY - prof[None, :] + 1, 0, 1)[..., None]
    g = np.array(color, np.float32) * (0.7 + rough * NOISE[i][..., None])
    g = g * (0.75 + 0.35 * np.clip((YY - hor) / (CH - hor), 0, 1))[..., None]
    return a * (1 - m) + g * m


def point(a, x, y, color, r, k=1.0):
    d = np.hypot(XX - x, YY - y)
    g = np.exp(-(d / r) ** 2)[..., None] * k + 0.25 * k * np.exp(-d / (r * 4))[..., None]
    return a + g * np.array(color, np.float32)


def sun(a, x, y, core, glow):
    d = np.hypot(XX - x, YY - y)
    a = a + np.exp(-d / glow)[..., None] * np.array([255, 236, 200], np.float32) * 0.9
    a = a + np.exp(-(d / core) ** 2)[..., None] * np.array([255, 252, 244], np.float32) * 1.4
    return a


def ring(im, x, y, r, color=(120, 200, 255), width=2):
    d = ImageDraw.Draw(im)
    d.ellipse([x - r, y - r, x + r, y + r], outline=color, width=width)


def cell_image(i, t):
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t / LOOP)
    if i == 0:                                                           # Mond
        a = add_stars(sky_grad((2, 2, 5), (5, 5, 9)))
        a = ground(a, i, (128, 126, 122), amp=6, rough=0.6)
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        spr = body_sprite("earth", 96, lon0=200 + 360 * t / LOOP, light=(-0.75, -0.25, 0.6))
        paste_center(im, spr, 340, 140)
        dd = ImageDraw.Draw(im)                                          # Vollmond-Referenz (gleicher Massstab)
        dd.ellipse([62, 190, 62 + 26, 190 + 26], outline=(200, 200, 205), width=2)
        dd.text((96, 192), "our Moon from Earth", font=f(17), fill=(200, 200, 205))
        return im
    if i == 1:                                                           # Mars, Daemmerung (blauer Sonnenuntergang)
        a = sky_grad((22, 20, 30), (110, 120, 150), p=1.8)
        glow = np.exp(-np.hypot(XX - 120, (YY - HOR) * 1.6) / 120)[..., None]
        a = a + glow * np.array([70, 110, 170], np.float32)
        a = add_stars(a, 0.5, ymax=150)
        a = point(a, 310, 110, (150, 200, 255), 3.2, 1.0 + 0.15 * pulse)
        a = point(a, 328, 103, (235, 235, 230), 1.9, 0.75)
        a = ground(a, i, (92, 50, 34), amp=12)
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if i == 2:                                                           # Europa
        a = add_stars(sky_grad((2, 2, 5), (6, 6, 12)))
        a = sun(a, 400, 210, 4.5, 22)
        a = point(a, 330, 175, (150, 190, 255), 1.4, 0.9)
        a = ground(a, i, (196, 190, 182), amp=5, rough=0.4)
        cracks = (np.abs(np.sin(XX * 0.05 + NOISE[i] * 9)) < 0.05) & (YY > HOR + 8)
        a[cracks] = a[cracks] * 0.6 + np.array([150, 90, 60], np.float32) * 0.4
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        ring(im, 330, 175, 12 + 6 * pulse)
        return im
    if i == 3:                                                           # Titan
        a = sky_grad((120, 72, 24), (206, 140, 62), p=1.0)
        a = a + (NOISE[i][..., None] - 0.5) * 30
        d = np.hypot(XX - 300, YY - 120)
        a = a + np.exp(-d / 90)[..., None] * np.array([60, 44, 20], np.float32) * (0.8 + 0.2 * pulse)
        a = ground(a, i, (62, 44, 24), amp=8)
        lake = ((XX - 170) / 150) ** 2 + ((YY - (HOR + 44)) / 16) ** 2 < 1      # Methansee, flache Ellipse
        a[lake] = a[lake] * 0.25 + np.array([150, 96, 44], np.float32) * 0.35
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if i == 4:                                                           # Triton
        a = add_stars(sky_grad((2, 2, 5), (6, 6, 12)))
        a = sun(a, 360, 150, 2.6, 30)
        a = point(a, 372, 144, (150, 190, 255), 1.1, 0.7)
        a = ground(a, i, (176, 156, 150), amp=7, rough=0.5)
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        paste_center(im, SPR_NEP, 110, 140)
        ring(im, 372, 144, 14 + 6 * pulse)
        return im
    # Voyager 1: Streulicht-Baender, winziger blauer Punkt
    a = add_stars(sky_grad((1, 1, 3), (3, 3, 6), hor=CH), 0.6, ymax=CH)
    for k, (x0, wdt, col) in enumerate(((170, 26, (90, 70, 50)), (280, 34, (70, 80, 100)), (390, 22, (100, 60, 70)))):
        dx = XX - (x0 + (YY - CH / 2) * 0.32)
        a = a + np.exp(-(dx / wdt) ** 2)[..., None] * np.array(col, np.float32) * 0.6
    a = point(a, 286, 170, (140, 180, 255), 1.3, 0.85)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    ring(im, 286, 170, 13 + 7 * pulse)
    return im


def background():
    img, _ = new_frame(171)
    header_band(img, ["What EARTH looks like", "from other worlds"], "EARTH")
    d = ImageDraw.Draw(img)
    foot = "Illustration · rings mark Earth · Earth's spin sped up"
    d.text(((W * S - d.textlength(foot, font=f(22 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(22 * S), fill=SEC)
    cta = "Send this to someone far from home"
    d.text(((W * S - d.textlength(cta, font=f(34 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta,
           font=f(34 * S, bold=True), fill=FG)
    sv = "Save it: every human who ever lived is in that dot"
    d.text(((W * S - d.textlength(sv, font=f(26 * S))) / 2, (GRID_TOP + 3 * CH + 98) * S), sv, font=f(26 * S), fill=SEC)
    return downscale(img, W, H)


BG = background()


def frame(t):
    im = BG.copy()
    st = dict(stroke_width=3, stroke_fill=(8, 10, 14))
    for i, (name, note) in enumerate(PANELS):
        x0, y0 = cell_origin(i)
        c = cell_image(i, t)
        d = ImageDraw.Draw(c)
        d.text((16, 12), name, font=f(30, bold=True), fill=ACC if i == 5 else FG, **st)
        d.text((16, 50), note, font=f(22), fill=(230, 232, 238), **st)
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
