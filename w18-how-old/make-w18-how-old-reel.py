"""Di 05.01.2027 - "How OLD will YOU be for these 6 SKY EVENTS?" (Raster 2x3, 8-s-Loop, Geburtsjahr wechselt alle 2 s).
Experiment: Kalender-Winner x Empfaenger "das bist du". Fakten (Abruf 29.12.2026): Apophis 13.04.2029 ~21:45 UTC 0,000256 AE vom
Erdmittelpunkt = ~32.000 km ueber der Oberflaeche (JPL Horizons); Saturn 2032 Ringneigung ~27 Grad (Horizons, Subbeobachterbreite);
12.08.2045 total 6 min 6 s, USA (NASA GSFC); Halley Perihel 28.07.2061; 22.11.2065 ~12:45 UTC Venus vor Jupiter, Abstand
der Mitten ~14 Bogensek., Elongation 8 Grad (Horizons); Venustransit 11.12.2117 (NASA GSFC, Horizons-Elongation min 0,20 Grad).
    python make-w18-how-old-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import asteroid, fbm
from brandkit import ACC, FG, S, f
from gridkit import CW, CH, ST, background, compose, label, run
from reelkit import body_sprite, paste_center
from skykit import XX, YY, ground, silhouette, sky, to_im

OUT = Path(__file__).resolve().parent
LOOP = 8.0
N = 6 if "--preview" in sys.argv else 80
YEARS = (1990, 2000, 1980, 2010)


def wave(t, k=1, ph=0.0):
    return math.sin(2 * math.pi * k * t / LOOP + ph)


def rock(j):
    b = 170
    im = Image.new("RGB", (b * S, b * S))
    asteroid(im, b * S // 2, b * S // 2, 150, seed=5, rot=360 * j / N, light=(-0.8, -0.35, 0.5), color=(158, 148, 136))
    im = im.resize((b, b), Image.LANCZOS)
    return im, im.convert("L").point(lambda v: min(255, v * 9))


ROCK = [rock(j) for j in range(N)]
EARTH = body_sprite("earth", 128, lon0=200.0, light=(-0.8, -0.35, 0.5))
SAT = [body_sprite("saturn", 128, light=(-0.35, -0.2, 0.92), ring_tilt=17 + 10 * j / (N - 1)) for j in range(N)]
JUP = [body_sprite("jupiter", 156, lon0=(200 - 60 * j / N) % 360, light=(0.0, 0.0, 1.0)) for j in range(N)]
VEN = body_sprite("venus", 50, light=(0.0, 0.0, 1.0), tint=(1.35, 1.3, 1.15))
SUN = body_sprite("sun", 190, spots=True)
FIL = fbm(44, h=CH, w=CW, octaves=6, base=6, wrap=False)


def apophis(t):
    im = to_im(sky(t, LOOP, low=(8, 12, 26)))
    paste_center(im, EARTH, 398, 132)
    paste_center(im, ROCK[int(t / LOOP * N) % N], 176 + 16 * wave(t), 190 + 6 * wave(t, 1, 1.5))
    return im


def saturn(t):
    im = to_im(sky(t, LOOP, low=(12, 16, 34)))
    k = 0.5 + 0.5 * math.cos(2 * math.pi * t / LOOP)
    paste_center(im, SAT[int(round(k * (N - 1)))], 250, 178)
    return im


def eclipse(t):
    cx, cy, r0 = 250, 172, 62.0
    k = np.clip(YY / 300, 0, 1)[..., None]
    a = np.array([10, 14, 32], np.float32) * (1 - k) + np.array([34, 34, 58], np.float32) * k + k ** 4 * np.array([150, 80, 30], np.float32)
    r, th = np.hypot(XX - cx, YY - cy), np.arctan2(YY - cy, XX - cx)
    o = np.clip(r - r0, 0, None)
    st = 1 + 0.34 * np.sin(th * 5 + 1) + 0.22 * np.sin(th * 13 + 2) + 0.3 * np.cos(th * 2)
    a += (np.exp(-o / (27 * np.clip(st, 0.3, 3) * (1 + 0.05 * wave(t, 2)))))[..., None] * np.array([230, 236, 255], np.float32)
    g = max(0.0, wave(t, 1, -math.pi / 2)) ** 6                 # Diamantring in der Loop-Mitte
    a += (np.exp(-np.hypot(XX - cx - 44, YY - cy + 44) / 13) * 2.2 * g)[..., None] * np.array([255, 250, 240], np.float32)
    m = np.clip(r0 + 0.5 - r, 0, 1)[..., None]
    return to_im(ground(a * (1 - m) + np.array([8, 9, 14], np.float32) * m))


def halley(t):
    a = sky(t, LOOP, low=(24, 34, 66), dim=0.9)
    hx, hy = 156, 226
    ux, uy = 0.86, -0.51                                        # Schweif von der (untergegangenen) Sonne weg
    s, q = (XX - hx) * ux + (YY - hy) * uy, -(XX - hx) * uy + (YY - hy) * ux
    fl = np.roll(FIL, int(t / LOOP * 0), axis=1)
    up = np.clip(s, 0, None)
    bend = q - (up / 330) ** 2 * 62                             # Staubschweif gekruemmt
    dust = np.exp(-(bend / (7 + up * 0.17)) ** 2) * np.exp(-up / 150) * (s > -4) * (0.75 + 0.5 * fl)
    ion = np.exp(-((q + up * 0.06) / (3.5 + up * 0.035)) ** 2) * np.exp(-up / 190) * (s > -4) * (0.85 + 0.15 * np.sin(up / 17 - 2 * math.pi * 3 * t / LOOP))
    c = np.hypot(XX - hx, YY - hy)
    a += (dust * 0.95)[..., None] * np.array([255, 232, 190], np.float32) + (ion * 0.6)[..., None] * np.array([120, 170, 255], np.float32)
    a += (np.exp(-(c / 7) ** 2) * 1.5 + np.exp(-c / 15) * 0.7)[..., None] * np.array([235, 250, 240], np.float32)
    return to_im(ground(a, hor=298))


def venus_jupiter(t):
    a = sky(t, LOOP, low=(14, 16, 32))
    a += (np.exp(-np.clip(np.hypot(XX - 250, YY - 164) - 78, 0, None) / 34) * 0.25)[..., None] * np.array([255, 222, 170], np.float32)
    im = to_im(a)
    paste_center(im, JUP[int(t / LOOP * N) % N], 250, 164)
    u = ((t / LOOP + 0.44) % 1)
    x = 570 - 640 * u
    paste_center(im, VEN, x, 164 + 73 - 0.25 * (x - 250))       # 31" -> 156 px, Mittenabstand 14,3" -> 72 px suedlich, Lauf nach Osten (links)
    return im


def transit(t):
    im = to_im(sky(t, LOOP, low=(8, 8, 14)) * 0.8)
    paste_center(im, SUN, 250, 178)
    u = (t / LOOP + 0.40) % 1
    x = 250 - 150 + 300 * u
    y = 178 - 68 + 0.12 * (x - 250)
    if math.hypot(x - 250, y - 178) < 95:
        d = ImageDraw.Draw(im)
        big = Image.new("L", (64, 64), 0)
        ImageDraw.Draw(big).ellipse([4, 4, 60, 60], fill=255)
        spot = big.resize((15, 15), Image.LANCZOS)
        im.paste((10, 6, 4), (int(x - 7), int(y - 7)), spot)
        del d
    return im


CELLS = [("2029: ASTEROID FLYBY", "Apophis, closer than TV satellites", 2029, apophis),
         ("2032: SATURN'S RINGS", "tilted wide open", 2032, saturn),
         ("2045: TOTAL ECLIPSE", "6 minutes, coast to coast in the US", 2045, eclipse),
         ("2061: HALLEY'S COMET", "back after 75 years", 2061, halley),
         ("2065: VENUS + JUPITER", "one planet slides over the other", 2065, venus_jupiter),
         ("2117: VENUS CROSSES THE SUN", "none since 2012", 2117, transit)]


def cell(i, t):
    title, note, year, fn = CELLS[i]
    im = fn(t)
    label(im, title, note, accent=i == 3)
    born = YEARS[int(t // 2) % 4]
    d = ImageDraw.Draw(im)
    d.text((16, 288), f"born {born}", font=f(24, bold=True), fill=FG, **ST)
    s, fo = str(year - born), f(46, bold=True)
    d.text((CW - 16 - d.textlength(s, font=fo), 264), s, font=fo, fill=ACC, **ST)
    return im


BG = background(613, ["How OLD will YOU be for", "these 6 SKY EVENTS?"], "How OLD",
                "Age you turn that year · simulation, not to scale · Sun only with eclipse glasses",
                "Send this to who's coming with you", "Save it: see you in 2061")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


if __name__ == "__main__":
    run("w18-how-old", OUT, frame, LOOP)
