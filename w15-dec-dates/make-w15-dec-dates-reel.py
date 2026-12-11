"""Woche 15, Mo 14.12.2026 19:00 UTC - "4 SKY DATES before Christmas" (Remake-Idee: astrophiles._ Dezember-Himmelskalender 33,6K / 431x,
Discover 07.12.). 2x2-Raster, 8-s-Loop, eigene Grafik.
Daten (Quellen: NatGeo/PopSci/Sky at Night/Farmers' Almanac Dez 2026, EarthSky/IMO):
  Geminiden Maximum Nacht 13./14.12. (~120/h dunkler Himmel, Mond sichelfoermig, geht frueh unter); Wintersonnenwende 21.12. 20:50 UTC;
  Ursiden Maximum 21./22.12. (schwach, ~10/h, heller zunehmender Mond stoert); Vollmond 24.12. 01:28 UTC = Cold Moon, erdnaechster Vollmond 2026.
    python make-w15-dec-dates-reel.py [--preview DIR]
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import S, FG, SEC, ACC, f, downscale
from reelkit import new_frame, header_band, encode, cinematic, body_sprite, paste_center, deep_sky

OUT = Path(__file__).resolve().parent
NAME = "w15-dec-dates"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 570, 500, 470
X0 = (W - 2 * CW) // 2
MOON = body_sprite("moon", 170, lon0=180.0, light=(-0.2, -0.15, 0.97))
CELLS = [
    ("DEC 14", "Geminids", "peak night Dec 13-14: up to ~120/h", "meteor", 1),
    ("DEC 21", "Winter solstice", "20:50 UTC: shortest day up north", "sun", 2),
    ("DEC 22", "Ursids", "weak, ~10/h, bright Moon in the way", "meteor2", 3),
    ("DEC 24", "Cold Moon", "closest full Moon of 2026 (01:28 UTC)", "moon", 4),
]
BGS = []
for i in range(4):
    big = Image.new("RGB", (CW * S, CH * S), (4, 5, 9))
    deep_sky(big, 500 + i, n=900, band=None)
    BGS.append(downscale(big, CW, CH))


def streaks(d, t, seed, n, ox=0, oy=0):
    rnd = random.Random(seed)
    for k in range(n):
        ph = (t / LOOP * 2 + rnd.random()) % 1.0
        x = rnd.uniform(60, CW - 60)
        y = rnd.uniform(130, 260)
        L = rnd.uniform(60, 120)
        a = int(255 * math.sin(math.pi * ph) ** 2)
        px, py = x - 80 * ph, y + 50 * ph
        d.line([(px + ox, py + oy), (px + L * 0.8 + ox, py - L * 0.5 + oy)], fill=(255, 235, 200, a), width=3)


def cell(i, t):
    date, title, sub, kind, _ = CELLS[i]
    im = BGS[i].copy().convert("RGBA")
    ov = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t / LOOP)
    if kind in ("meteor", "meteor2"):
        streaks(d, t, 7 + i, 5 if kind == "meteor" else 1)
        d.rectangle([0, CH - 80, CW, CH], fill=(24, 30, 40, 255))
        for x in range(0, CW, 22):                                 # Baumlinie
            h = 40 + (x * 37 % 30)
            d.polygon([(x, CH - 80), (x + 11, CH - 80 - h), (x + 22, CH - 80)], fill=(24, 30, 40, 255))
    elif kind == "sun":
        ph = (t / LOOP) % 1.0
        ang = math.pi * (0.08 + 0.84 * ph)
        cx, cy = CW / 2 - math.cos(ang) * 190, 300 - math.sin(ang) * 62      # flacher Bogen, Wintersonne tief
        d.arc([CW / 2 - 190, 300 - 62, CW / 2 + 190, 300 + 62], 180, 360, fill=(255, 255, 255, 60), width=2)
        for r, a in ((46, 40), (30, 90), (18, 255)):
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 200, 110, a))
        d.rectangle([0, 310, CW, CH], fill=(24, 30, 40, 255))
    else:
        r = 85 + 6 * pulse
        im.paste(MOON[0], (int(CW / 2 - MOON[0].width / 2), 280 - MOON[0].height // 2), MOON[1])
    im = Image.alpha_composite(im, ov).convert("RGB")
    d2 = ImageDraw.Draw(im)
    st = dict(stroke_width=3, stroke_fill=(8, 10, 14))
    d2.text((20, 14), date, font=f(54, bold=True), fill=ACC, **st)
    d2.text((20, 78), title, font=f(40, bold=True), fill=FG, **st)
    d2.text((20, CH - 54), sub, font=f(22), fill=(235, 236, 240), **st)
    d2.rectangle([0, 0, CW - 1, CH - 1], outline=(8, 10, 14), width=4)
    return im


def background():
    img, _ = new_frame(216)
    header_band(img, ["4 SKY DATES", "before Christmas 2026"], "4 SKY DATES")
    d = ImageDraw.Draw(img)
    y = GRID_TOP + 2 * CH + 14
    foot = "Dates in UTC / local night · meteor rates for a dark sky · simulation"
    d.text(((W * S - d.textlength(foot, font=f(20 * S))) / 2, y * S), foot, font=f(20 * S), fill=SEC)
    cta = "Send this to who you'd watch with"
    d.text(((W * S - d.textlength(cta, font=f(34 * S, bold=True))) / 2, (y + 36) * S), cta, font=f(34 * S, bold=True), fill=FG)
    sv = "Save it: Dec 14 · 21 · 22 · 24"
    d.text(((W * S - d.textlength(sv, font=f(26 * S))) / 2, (y + 84) * S), sv, font=f(26 * S), fill=SEC)
    return downscale(img, W, H)


BG = background()


def frame(t):
    im = BG.copy()
    for i in range(4):
        im.paste(cell(i, t), (X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH))
    return im


def main():
    if "--preview" in sys.argv:
        prev = Path(sys.argv[sys.argv.index("--preview") + 1])
        prev.mkdir(parents=True, exist_ok=True)
        for t in (0.0, 3.0):
            cinematic(frame(t), 0).save(prev / f"{NAME}-{t:04.1f}.png")
        return
    encode(OUT / f"{NAME}.mp4", frame, LOOP)
    cinematic(frame(0.0), 0, grain_sigma=0).save(OUT / f"{NAME}-cover.png")


if __name__ == "__main__":
    main()
