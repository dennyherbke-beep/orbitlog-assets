"""Woche 15, Mo 07.12.2026 14:00 UTC - Raster-Zeitraffer "What a MOONRISE looks like on other worlds" (Typ A, 8 s = 12 h).
Gemeinsamer Winkelmassstab 100 px pro Grad, gleicher Zeitraffer in allen Feldern.

Bewegung am Himmel (synodische Periode fuer den Beobachter = 1 / (1/Rotation - 1/Umlauf), NASA Fact Sheets):
  Erde/Mond:      ~24,8 h zwischen zwei Mondaufgaengen, Aufgang im Osten. Mond 0,52 Grad.
  Mars/Phobos:    Umlauf 7,65 h < Marstag -> Phobos geht im WESTEN auf, ~2x pro Tag (alle ~11 h), ~4 h am Himmel.
                  Groesse vom Aequator ~0,14-0,2 Grad (22 km aus ~6.000-9.000 km).
  Mars/Deimos:    synodisch ~131 h, Aufgang im Osten, ~2,5 Tage am Himmel; 0,04 Grad = Lichtpunkt.
  Pluto/Charon:   gebundene Rotation beider Koerper -> Charon steht still (von der zugewandten Seite), 3,8 Grad (~7x Mond).
  Jupiter*/Io:    Rotation 9,93 h, Umlauf 42,5 h -> ~13 h, Aufgang Osten; 0,6 Grad aus Wolkenhoehe.
  Saturn*/Titan:  Rotation 10,56 h, Umlauf 382,7 h -> ~10,9 h; 0,25 Grad.
  Neptun*/Triton: Umlauf rueckwaerts (retrograd, 5,88 d), Rotation 16,1 h -> ~14,5 h; 0,47 Grad.
Io/Titan/Triton/Phobos: keine eingebundene Karte -> Mondkarte bzw. Venuswolken eingefaerbt (klein dargestellt).
Farben angenaehert. Eigene Animation.
Hook-Varianten: 1 "What a MOONRISE looks like on other worlds" (gewaehlt) 2 "On Mars, a moon rises in the WEST"
3 "Pluto's moon never moves" 4 "Rate these moonrises 1-6"
    python make-w15-moonrise-reel.py [--preview DIR]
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
NAME = "w15-moonrise"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
HOR = 262
RARC = 215
LIGHT = (-0.35, -0.25, 0.90)

# Name, Notiz, Himmel (oben, Horizont), Boden (None = Wolken)
WORLDS = [
    ("Earth", "Moon rises in the east", ((6, 10, 26), (30, 44, 80)), (22, 28, 26)),
    ("Mars", "Phobos rises in the WEST", ((8, 7, 12), (52, 36, 32)), (96, 54, 36)),
    ("Pluto", "Charon NEVER moves", ((2, 2, 6), (10, 16, 36)), (90, 76, 66)),
    ("Jupiter*", "Io: as big as our Moon", ((6, 6, 12), (24, 20, 22)), None),
    ("Saturn*", "Titan rises every 11 h", ((6, 6, 10), (26, 24, 20)), None),
    ("Neptune*", "Triton orbits BACKWARDS", ((2, 6, 18), (10, 24, 60)), None),
]
SPR = {
    "moon": body_sprite("moon", 52, light=LIGHT),
    "phobos": body_sprite("moon", 18, light=LIGHT, tint=(0.62, 0.56, 0.5)),
    "charon": body_sprite("charon", 378, light=LIGHT),
    "io": body_sprite("moon", 60, light=LIGHT, tint=(1.25, 1.08, 0.55)),
    "titan": body_sprite("venus", 26, light=LIGHT, tint=(1.15, 0.82, 0.45)),
    "triton": body_sprite("moon", 46, light=LIGHT, tint=(1.08, 0.98, 0.96)),
}
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
RNG = np.random.default_rng(17)
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(0, HOR)), float(RNG.uniform(60, 180))) for _ in range(110)]


def cell_origin(i):
    return X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH


def terrain(i, ground):
    x = np.arange(CW, dtype=np.float32)
    if ground is None:
        n = fbm(110 + i, h=CH // 2, w=CW // 2, octaves=4, base=3, wrap=False)
        n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((CW, CH), Image.BICUBIC), np.float32) / 255
        return np.clip((YY - HOR + 30 * (n - 0.5)) / 20, 0, 1)
    rng = np.random.default_rng(70 + i)
    a, b = rng.uniform(0.008, 0.02, 2)
    prof = HOR + 6 + 9 * np.sin(x * a + i) + 5 * np.sin(x * b * 3 + 2 * i)
    return np.clip(YY - prof[None, :] + 1, 0, 1)


TERR = [terrain(i, w[3]) for i, w in enumerate(WORLDS)]
CLOUD = [None, None, None, (92, 78, 64), (96, 86, 66), (30, 56, 120)]


def arc(th):
    return CW / 2 - RARC * math.cos(th), HOR + 4 - RARC * 0.8 * math.sin(th)


def east_rise(t, synodic_h, t_rise=0.25):
    """Aufgang im Osten zur Zeit t_rise (s), Himmelswinkel 0..pi bei halber synodischer Periode ueber dem Horizont."""
    hours = (t - t_rise) * 12.0 / LOOP
    return math.pi * hours / (synodic_h / 2)


def moons(i, t):
    """Liste (sprite-key | 'point', x, y) fuer Zelle i zur Zeit t."""
    out = []
    if i == 0:
        out.append(("moon",) + arc(east_rise(t, 24.84, -1.2)))
    elif i == 1:
        p = ((t + 0.7) % 7.4) / 7.4                                       # Phobos: alle ~11,1 h, ~4,2 h sichtbar
        vis = 4.2 / 11.1
        if p < vis:
            out.append(("phobos",) + arc(math.pi * (1 - p / vis)))        # Westen -> Osten
        out.append(("point",) + arc(0.9 + east_rise(t, 131.0, 0.0)))      # Deimos kriecht nach Westen
    elif i == 2:
        out.append(("charon", 300.0, 250.0))
    elif i == 3:
        out.append(("io",) + arc(east_rise(t, 12.96, -1.0)))
    elif i == 4:
        out.append(("titan",) + arc(east_rise(t, 10.86, -0.6)))
    elif i == 5:
        out.append(("triton",) + arc(east_rise(t, 14.5, -0.8)))
    return out


def cell_image(i, t):
    name, note, (top, hor), ground = WORLDS[i]
    tt = np.clip(YY / HOR, 0, 1)[..., None] ** 1.3
    sky = np.array(top, np.float32) * (1 - tt) + np.array(hor, np.float32) * tt
    rot = (t / LOOP) * 0.6                                             # Sterne drehen langsam mit
    for x, y, b in STARS:
        xs = int((x + rot * 120 * (1 if i != 1 else 1)) % CW)
        sky[y, xs] += b
    im = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))
    for key, x, y in moons(i, t):
        if key == "point":
            if y < HOR + 4:
                d = ImageDraw.Draw(im)
                d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(236, 228, 214))
        else:
            paste_center(im, SPR[key], x, y)
        lab = {"phobos": "Phobos", "point": "Deimos", "io": "Io", "titan": "Titan", "triton": "Triton"}.get(key)
        if lab and y < HOR - 6:
            off = {"point": 8, "phobos": 14, "titan": 18}.get(key, 30)
            ImageDraw.Draw(im).text((x + off, y - 10), lab, font=f(18), fill=(200, 204, 214),
                                    stroke_width=2, stroke_fill=(8, 10, 14))
    a = np.asarray(im, np.float32)
    tm = TERR[i]
    gcol = np.array(ground if ground is not None else CLOUD[i], np.float32)
    gshade = gcol[None, None] * (1 - 0.4 * np.clip((YY - HOR) / 60, 0, 1))[..., None]
    a = a * (1 - tm[..., None]) + gshade * tm[..., None]
    if i == 2:                                                         # Pluto: blauer Dunst am Horizont
        a = a + (np.exp(-np.abs(YY - HOR) / 14) * 0.5)[..., None] * np.array([60, 110, 200], np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def background():
    img, _ = new_frame(91)
    header_band(img, ["What a MOONRISE looks like", "on other worlds"], "MOONRISE")
    d = ImageDraw.Draw(img)
    foot = "Same time-lapse: 8 s = 12 hours · moon sizes to scale (2x zoom) · *cloud tops"
    d.text(((W * S - d.textlength(foot, font=f(22 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(22 * S), fill=SEC)
    cta = "Send this to a night owl"
    d.text(((W * S - d.textlength(cta, font=f(36 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta,
           font=f(36 * S, bold=True), fill=FG)
    sv = "Save it: on Mars, Phobos rises in the WEST"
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
    d = ImageDraw.Draw(im)
    hrs = 12.0 * t / LOOP
    clock = f"+{int(hrs):02d}:{int((hrs % 1) * 60):02d} h"
    fc = f(30, bold=True)
    d.text(((W - d.textlength(clock, font=fc)) / 2, GRID_TOP + 3 * CH + 148), clock, font=fc, fill=ACC,
           stroke_width=3, stroke_fill=(8, 10, 14))
    return im


def main():
    if "--preview" in sys.argv:
        prev = Path(sys.argv[sys.argv.index("--preview") + 1])
        prev.mkdir(parents=True, exist_ok=True)
        for t in (0.0, 1.5, 4.0):
            cinematic(frame(t), 0).save(prev / f"{NAME}-{t:04.1f}.png")
        print("preview saved")
        return
    encode(OUT / f"{NAME}.mp4", frame, LOOP)
    cinematic(frame(0.0), 0, grain_sigma=0).save(OUT / f"{NAME}-cover.png")


if __name__ == "__main__":
    main()
