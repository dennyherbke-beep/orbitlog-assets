"""Woche 14, Sa 05.12.2026 14:00 UTC - Raster-Zeitraffer "What ONE EARTH DAY looks like on other worlds" (Typ A, 8 s).
2x3-Raster, in jedem Feld laeuft die Sonne 24 Erdstunden lang ueber den Himmel (8 s = 24 h, gleicher Zeitraffer).

Sonnentage (NASA Planetary Fact Sheet, "length of day"): Erde 24 h, Mars 24 h 39 min (24,7 h), Jupiter 9 h 56 min (9,9 h),
Mond 708,7 h (29,5 Tage), Merkur 4.222,6 h (176 Erdtage), Venus 2.802 h (116,75 Erdtage) und retrograd -> die Sonne zieht
rueckwaerts (geht im Westen auf). In 24 h: Mond 12,2 Grad, Merkur 2,0 Grad, Venus 3,1 Grad rueckwaerts, Jupiter 2,4 Umlaeufe.
Sonnengroesse wie in Sunrises (Erde 26 px; Merkur 2,6x, Mars 0,66x, Jupiter 0,19x). Venus: Sonne hinter Wolken nur als Glow.
Kein nahtloser Loop (Jupiter 2,4 Umlaeufe); Uhr laeuft 00:00 -> 24:00. Farben angenaehert. Eigene Animation.
Hook-Varianten: 1 "What ONE EARTH DAY looks like on other worlds" (gewaehlt) 2 "On Venus the Sun moves BACKWARDS"
3 "Jupiter fits 2.4 days into yours" 4 "A day on Mercury lasts 176 of ours"
    python make-w14-day-length-reel.py [--preview DIR]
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
NAME = "w14-day-length"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
HOR = 252
RARC = 205
TH0 = 0.42                                    # Startwinkel (Morgen), Rad ueber dem Osthorizont

# Name, Notiz, Tageslaenge h (negativ = rueckwaerts), Tag (oben, Horizont), Daemmerung Horizont, Sonnen-d px, Atmosphaere, Boden
WORLDS = [
    ("Earth", "1 day = 24 h", 24.0, ((58, 112, 205), (160, 200, 238)), (246, 128, 56), 26, True, (24, 30, 26)),
    ("Mars", "1 day = 24 h 39 min", 24.66, ((150, 112, 82), (206, 160, 118)), (120, 150, 210), 17, True, (96, 50, 30)),
    ("Jupiter*", "1 day = 9 h 56 min", 9.93, ((104, 122, 150), (206, 190, 156)), (220, 140, 80), 5, True, None),
    ("Moon", "1 day = 29.5 Earth days", 708.7, ((2, 2, 4), (4, 4, 6)), (4, 4, 6), 26, False, (90, 88, 86)),
    ("Venus*", "1 day = 117 Earth days, BACKWARDS", -2802.0, ((150, 108, 46), (206, 152, 78)), (112, 62, 26), 0, True, (54, 34, 18)),
    ("Mercury", "1 day = 176 Earth days", 4222.6, ((2, 2, 4), (4, 4, 6)), (4, 4, 6), 68, False, (118, 102, 90)),
]
YY, XX = np.mgrid[0:CH, 0:CW].astype(np.float32)
RNG = np.random.default_rng(9)
STARS = [(int(RNG.integers(0, CW)), int(RNG.integers(0, HOR)), float(RNG.uniform(60, 170))) for _ in range(80)]


def cell_origin(i):
    return X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH


def terrain(i, ground):
    x = np.arange(CW, dtype=np.float32)
    if ground is None:
        n = fbm(70 + i, h=CH // 2, w=CW // 2, octaves=4, base=3, wrap=False)
        n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((CW, CH), Image.BICUBIC), np.float32) / 255
        return np.clip((YY - HOR - 4 + 36 * (n - 0.5)) / 26, 0, 1) * 0.9
    rng = np.random.default_rng(40 + i)
    a, b = rng.uniform(0.008, 0.02, 2)
    prof = HOR + 8 + 10 * np.sin(x * a + i) + 5 * np.sin(x * b * 3 + 2 * i)
    if i == 0:
        prof = HOR + 10 + 0 * x
    return np.clip(YY - prof[None, :] + 1, 0, 1)


TERR = [terrain(i, w[7]) for i, w in enumerate(WORLDS)]


def sun_angle(i, t):
    dl = WORLDS[i][2]
    return TH0 + 2 * math.pi * (t / LOOP) * (24.0 / abs(dl)) * (1 if dl > 0 else -1) + (math.pi - 2 * TH0 if dl < 0 else 0)


def cell_image(i, t):
    name, note, dl, day, dusk_h, sun_d, atmo, ground = WORLDS[i]
    th = sun_angle(i, t)
    e = math.sin(th)                                                  # Sonnenhoehe -1..1
    sx, sy = CW / 2 - RARC * math.cos(th), HOR - RARC * 0.78 * math.sin(th)
    tt = np.clip(YY / HOR, 0, 1)[..., None] ** 1.4
    if atmo:
        light = float(np.clip((e + 0.12) / 0.35, 0, 1))               # 0 Nacht, 1 Tag
        dusk = float(np.clip(1 - abs(e) / 0.25, 0, 1))                # Daemmerung um den Horizont
        top = np.array(day[0], np.float32) * light + np.array([4, 5, 12], np.float32) * (1 - light)
        hor = np.array(day[1], np.float32) * light + np.array([8, 10, 20], np.float32) * (1 - light)
        hor = hor * (1 - 0.7 * dusk) + np.array(dusk_h, np.float32) * 0.7 * dusk
        sky = top * (1 - tt) + hor * tt
    else:
        light = 1.0
        sky = np.zeros((CH, CW, 3), np.float32) + np.array(day[0], np.float32)
    if not atmo or light < 0.5:
        for x, y, b in STARS:
            sky[y, x] += b * (1 if not atmo else (0.5 - light) * 2)
    r = np.hypot(XX - sx, YY - sy)
    if name.startswith("Venus"):
        g = np.exp(-r / 150) * 0.6 * float(np.clip((e + 0.2) / 0.4, 0, 1))
        sky = sky + g[..., None] * np.array([236, 160, 80], np.float32)
    else:
        g = np.exp(-r / (sun_d * 1.4 + 18)) * (0.55 if atmo else 0.35)
        sky = sky + g[..., None] * np.array([255, 214, 150], np.float32)
        if sun_d >= 6:
            m = np.clip(sun_d / 2 - r + 0.5, 0, 1)
            sky = sky * (1 - m[..., None]) + np.array([255, 250, 238], np.float32) * m[..., None]
        else:
            sky = sky + np.exp(-(r / (sun_d * 0.6 + 1)) ** 2)[..., None] * np.array([255, 248, 236], np.float32)
    tm = TERR[i]
    gl = 0.35 + 0.65 * (light if atmo else float(np.clip((e + 0.05) / 0.2, 0, 1)))
    gcol = np.array(ground if ground is not None else (200, 170, 130), np.float32) * gl
    sky = sky * (1 - tm[..., None]) + gcol[None, None] * tm[..., None]
    return Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))


def background():
    img, _ = new_frame(61)
    header_band(img, ["What ONE EARTH DAY looks", "like on other worlds"], "ONE EARTH DAY")
    d = ImageDraw.Draw(img)
    foot = "Same time-lapse in every panel · colors approximated · *cloud tops"
    d.text(((W * S - d.textlength(foot, font=f(22 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(22 * S), fill=SEC)
    cta = "Send this to someone who needs more hours"
    d.text(((W * S - d.textlength(cta, font=f(33 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta,
           font=f(33 * S, bold=True), fill=FG)
    sv = "Save it: on Venus the Sun moves BACKWARDS"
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
    hrs = (6.0 + TH0 / math.pi * 12.0 + 24.0 * t / LOOP) % 24        # Erdsonne startet TH0 nach Sonnenaufgang (06:00)
    clock = f"Earth clock  {int(hrs):02d}:{int((hrs % 1) * 60):02d}"
    fc = f(30, bold=True)
    d.text(((W - d.textlength(clock, font=fc)) / 2, GRID_TOP + 3 * CH + 148), clock, font=fc, fill=ACC,
           stroke_width=3, stroke_fill=(8, 10, 14))
    return im


def main():
    if "--preview" in sys.argv:
        prev = Path(sys.argv[sys.argv.index("--preview") + 1])
        prev.mkdir(parents=True, exist_ok=True)
        for t in (0.0, 2.6, 5.3):
            cinematic(frame(t), 0).save(prev / f"{NAME}-{t:04.1f}.png")
        print("preview saved")
        return
    encode(OUT / f"{NAME}.mp4", frame, LOOP)
    cinematic(frame(0.0), 0, grain_sigma=0).save(OUT / f"{NAME}-cover.png")


if __name__ == "__main__":
    main()
