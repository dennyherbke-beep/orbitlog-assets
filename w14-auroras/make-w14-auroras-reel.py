"""Woche 14, So 06.12.2026 14:00 UTC - Raster-Loop "What an AURORA looks like on other worlds" (Typ A, 8-s-Loop).
2x3-Raster, in jedem Feld wabert ein Polarlicht ueber dem Horizont.

Fakten:
  Erde:     gruener Sauerstoff (557,7 nm), darueber rot (630 nm) - NASA/NOAA.
  Mars:     erstes sichtbares (gruenes) Polarlicht von der Oberflaeche, Perseverance, 18.03.2024 (Knutsen et al.,
            Science Advances 2025; NASA JPL Mai 2025): diffus ueber den ganzen Himmel, schwach, fuer Astronauten sichtbar.
  Jupiter:  staendige Polarlichter, groesser als die Erde, vor allem im UV (Hubble/Juno, NASA) -> Falschfarbe.
  Saturn:   Polarlichter im UV/IR (Hubble/Cassini) -> Falschfarbe.
  Uranus:   Polarlichter weit vom Pol entfernt, weil Magnetfeld ~59 Grad gegen die Drehachse gekippt (Hubble 2011/2017) -> Falschfarbe.
  Ganymed:  einziger Mond mit eigenem Magnetfeld; das Schaukeln seiner Polarlicht-Ovale verriet 2015 einen Salzwasser-Ozean
            unter dem Eis (Hubble, NASA 12.03.2015) -> Falschfarbe.
Farben bei Jupiter/Saturn/Uranus/Ganymed = Falschfarbe (UV unsichtbar), im Bild gekennzeichnet. Eigene Animation.
Hook-Varianten: 1 "What an AURORA looks like on other worlds" (gewaehlt) 2 "Mars has green auroras too"
3 "Ganymede's aurora revealed a hidden OCEAN" 4 "Jupiter's aurora is bigger than Earth"
    python make-w14-auroras-reel.py [--preview DIR]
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
NAME = "w14-auroras"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
HOR = 262

# Name, Notiz, Farbe unten, Farbe oben, Stil, Intensitaet, Himmel, Boden (None = Wolken)
WORLDS = [
    ("Earth", "green oxygen, red on top", (70, 255, 140), (255, 60, 90), "curtain", 1.0, (4, 8, 18), (14, 18, 22)),
    ("Mars", "faint green glow (seen 2024)", (120, 230, 150), (120, 230, 150), "diffuse", 0.42, (10, 8, 12), (52, 30, 22)),
    ("Jupiter*", "always on, bigger than Earth", (120, 150, 255), (200, 120, 255), "oval", 1.15, (6, 6, 14), None),
    ("Ganymede", "its aurora revealed an OCEAN", (110, 190, 255), (160, 140, 255), "oval", 0.75, (2, 2, 6), (120, 116, 112)),
    ("Saturn*", "glows in ultraviolet", (150, 120, 255), (255, 120, 220), "curtain", 1.0, (8, 8, 14), None),
    ("Uranus*", "far from the pole: tilted field", (100, 220, 255), (150, 160, 255), "patch", 1.1, (6, 12, 20), None),
]
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
RNG = np.random.default_rng(31)
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(0, HOR)), float(RNG.uniform(50, 160))) for _ in range(90)]
RAYS = []
for i in range(6):
    n = fbm(200 + i, h=8, w=256, octaves=5, base=8, wrap=True)[0]
    RAYS.append(np.interp(np.linspace(0, 255, CW), np.arange(256), n).astype(np.float32))


def cell_origin(i):
    return X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH


def terrain(i, ground):
    x = np.arange(CW, dtype=np.float32)
    if ground is None:
        n = fbm(80 + i, h=CH // 2, w=CW // 2, octaves=4, base=3, wrap=False)
        n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((CW, CH), Image.BICUBIC), np.float32) / 255
        return np.clip((YY - HOR + 36 * (n - 0.5)) / 24, 0, 1) * 0.92
    rng = np.random.default_rng(60 + i)
    a, b = rng.uniform(0.008, 0.02, 2)
    prof = HOR + 6 + 10 * np.sin(x * a + i) + 5 * np.sin(x * b * 3 + 2 * i)
    if i == 0:                                                    # Erde: Bergsilhouette
        prof = HOR - 6 + 22 * np.abs(np.sin(x * 0.011 + 0.4)) + 8 * np.sin(x * 0.05)
    return np.clip(YY - prof[None, :] + 1, 0, 1)


TERR = [terrain(i, w[7]) for i, w in enumerate(WORLDS)]


def aurora(i, t):
    name, note, c_lo, c_hi, style, inten, sky_c, ground = WORLDS[i]
    w = 2 * math.pi * t / LOOP
    x = XX[0]
    if style == "diffuse":                                         # Mars: grossflaechiger Schimmer
        g = np.exp(-((YY - 150) / 120) ** 2) * (0.75 + 0.25 * math.sin(w))
        g = g * (0.8 + 0.2 * np.sin(XX * 0.01 + w))
        return g * inten, np.zeros_like(g)
    if style == "oval":                                            # Ausschnitt eines Ovals: Bogen ueber dem Horizont
        base = 150 + 70 * ((x - CW / 2) / (CW / 2)) ** 2 + 8 * np.sin(x * 0.02 + w)
    elif style == "patch":
        base = 120 + 30 * np.sin(x * 0.012 + 1.3) + 10 * np.sin(x * 0.03 - w)
    else:
        base = 130 + 40 * np.sin(x * 0.009 + w) + 14 * np.sin(x * 0.027 - 2 * w)
    ray = RAYS[i]
    sh = int((t / LOOP) * CW) % CW                                 # Strahlen wandern einmal pro Loop durchs Bild
    ray = np.roll(ray, sh)
    ray = 0.45 + 0.9 * np.clip(ray - 0.35, 0, 1) ** 1.2
    d = YY - base[None, :]                                         # >0 unterhalb der Unterkante
    g = np.where(d < 0, np.exp(np.minimum(d, 0) / 75), np.exp(-np.maximum(d, 0) / 5)) * ray[None, :]   # Strahlen nach oben
    g = g * (1 + 0.6 * np.exp(-np.abs(d) / 8))                      # helle Unterkante
    hi = np.where(d < -45, np.exp(np.minimum(d + 45, 0) / 80), 0) * ray[None, :] * 0.7
    if style == "patch":
        g = g * np.exp(-((XX - CW * 0.4) / 170) ** 2)
        hi = hi * np.exp(-((XX - CW * 0.4) / 170) ** 2)
    return g * inten, hi * inten


def cell_image(i, t):
    name, note, c_lo, c_hi, style, inten, sky_c, ground = WORLDS[i]
    tt = np.clip(YY / HOR, 0, 1)[..., None]
    sky = np.array(sky_c, np.float32) * (0.6 + 0.8 * tt)
    for x, y, b in STARS:
        sky[y, x] += b
    g, hi = aurora(i, t)
    hik = 1.1 if name == "Earth" else 0.6
    sky = sky + g[..., None] * np.array(c_lo, np.float32) * 0.85 * (1 - 0.6 * np.clip(hi, 0, 1)[..., None] * (name == "Earth")) \
        + hi[..., None] * np.array(c_hi, np.float32) * hik
    if name == "Ganymede":                                        # Jupiter am Himmel (Halbmond, oben rechts)
        r = np.hypot(XX - 410, YY - 70)
        disc = np.clip(46 - r, 0, 1)
        lit = np.clip((XX - 410 + 20) / 50, 0, 1) * disc
        sky = sky * (1 - disc[..., None]) + (np.array([30, 24, 20], np.float32) + lit[..., None] * np.array([190, 160, 120], np.float32)) * disc[..., None]
    tm = TERR[i]
    if ground is None:
        gcol = np.array([40, 36, 46], np.float32) + g.max() * 0
    else:
        gcol = np.array(ground, np.float32)
    glow = np.clip(g[HOR - 20:HOR].mean(), 0, 1) if HOR > 20 else 0
    gcol = gcol * (0.5 + 0.3 * glow) + np.array(c_lo, np.float32) * 0.08 * glow
    sky = sky * (1 - tm[..., None]) + gcol[None, None] * tm[..., None]
    return Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))


def background():
    img, _ = new_frame(66)
    header_band(img, ["What an AURORA looks like", "on other worlds"], "AURORA")
    d = ImageDraw.Draw(img)
    foot = "*cloud tops · Jupiter, Saturn, Uranus, Ganymede: ultraviolet in false color"
    d.text(((W * S - d.textlength(foot, font=f(21 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(21 * S), fill=SEC)
    cta = "Send this to someone who chases northern lights"
    d.text(((W * S - d.textlength(cta, font=f(32 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta,
           font=f(32 * S, bold=True), fill=FG)
    sv = "Save it: Mars has green auroras too"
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
