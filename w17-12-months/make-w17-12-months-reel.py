"""Do 31.12.2026 - "2027: 12 MONTHS, 12 SKY EVENTS" (Raster 3x4, 8-s-Loop, Jahreskalender).
Variante der Winner w16-jan-dates (30K) / w15-dec-dates (32K) / w16-sky-dates-2027 (13K), neuer Look: 12 Felder.
Termine: JPL Horizons 2027 (Abruf 27.12.2026, 3-h-Raster, geozentrisch): Jupiter-Opposition 11.2. ~00 UTC; Mond-Jupiter 0,9 Grad
19.3. ~09 UTC und Mond-Mars 3,9 Grad 19.3. ~15 UTC; Vollmond 20.4. ~22 UTC; Neumond 4.7. ~03 UTC; Saturn-Opposition 18.10.;
Venus-Mars 0,31 Grad 25.11. ~00 UTC (27 Grad oestl. der Sonne); Vollmond 13.12. Finsternis 2.8.: NASA GSFC.
Meteornaechte: EarthSky/IMO. Tagundnachtgleiche 23.9. ~06 UTC.
    python make-w17-12-months-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import fbm
from brandkit import ACC, FG, f
from gridkit import CW, CH, GRID_TOP, ST, background, run
from reelkit import body_sprite, paste_center
from skykit import XX, YY, glow, ground, meteor_set, meteors, sky, to_im

OUT = Path(__file__).resolve().parent
LOOP, CX, CY = 8.0, 250, 205
W3, H3 = 333, 247
FACE = (-0.25, -0.2, 0.95)
N = 6 if "--preview" in sys.argv else 120
JUP = [body_sprite("jupiter", 190, lon0=(200 - 360 * j / N) % 360, light=FACE) for j in range(N)]
SAT = body_sprite("saturn", 130, light=(0.0, 0.0, 1.0), ring_tilt=16)
FULL = body_sprite("moon", 165, lon0=180.0, light=(0.0, 0.0, 1.0), tint=(1.35, 1.3, 1.25))
SMALL = body_sprite("moon", 78, lon0=180.0, light=(0.0, 0.0, 1.0), tint=(1.4, 1.4, 1.4))
GIB = body_sprite("moon", 92, lon0=180.0, light=(0.63, 0.0, 0.78), tint=(1.4, 1.4, 1.4))   # zunehmend ~89 %, Sonne im Westen (rechts)
METS = {k: meteor_set(np.random.default_rng(s), n, LOOP, first=3) for k, s, n in (("q", 41, 24), ("e", 57, 22), ("g", 63, 12))}
RNG = np.random.default_rng(5)
TEX = fbm(12, h=CH, w=CW, octaves=6, base=5, wrap=True)
TEX = (TEX - TEX.min()) / (TEX.max() - TEX.min())
FINE = fbm(31, h=CH, w=CW, octaves=5, base=9, wrap=True)
FINE = (FINE - FINE.min()) / (FINE.max() - FINE.min())
STREAK = np.asarray(Image.fromarray(fbm(44, h=CH, w=CW, octaves=5, base=6, wrap=True)[:, :170]).resize((CW, CH), Image.BICUBIC), np.float32)  # horizontal gestreckt
MW = [(int(RNG.integers(0, CW)), int(RNG.integers(0, 300)), float(RNG.random() ** 3 * 190 + 15)) for _ in range(2600)]


def wave(t, k=1, ph=0.0):
    return math.sin(2 * math.pi * k * t / LOOP + ph)


def met(key, t, rx, ry, moon=False):
    a = sky(t, LOOP, low=(46, 52, 82) if moon else (20, 30, 58), dim=0.35 if moon else 0.9)
    if moon:
        a += (np.exp(-np.hypot(XX - 350, YY - 150) / 110) * 0.5)[..., None] * np.array([200, 205, 220], np.float32)
    meteors(a, METS[key], t, LOOP, rx, ry, gain=1.1 if moon else 1.9)
    im = to_im(ground(a))
    if moon:
        paste_center(im, SMALL, 350, 150)
    return im


def jupiter(t):
    a = sky(t, LOOP)
    a += (np.exp(-np.clip(np.hypot(XX - CX, YY - CY) - 88, 0, None) / 38) * 0.28)[..., None] * np.array([255, 222, 170], np.float32)
    im = to_im(a)
    paste_center(im, JUP[int(t / LOOP * N) % N], CX, CY)
    return im


def trio(t):
    """Mond zwischen Jupiter (rechts, westlich) und Mars, Abend des 19.3.; Mond vergroessert."""
    a = sky(t, LOOP)
    glow(a, 370, 185, 9 * (1 + 0.08 * wave(t, 2)), (255, 232, 200), strength=1.7, halo=0.5)
    glow(a, 140, 145, 7 * (1 + 0.08 * wave(t, 2, 1)), (255, 140, 90), strength=1.7, halo=0.5)
    im = to_im(ground(a))
    paste_center(im, GIB, 245, 225)
    d = ImageDraw.Draw(im)
    d.text((345, 205), "Jupiter", font=f(25, bold=True), fill=FG, **ST)
    d.text((112, 163), "Mars", font=f(25, bold=True), fill=FG, **ST)
    return im


def pink(t):
    a = sky(t, LOOP, low=(44, 40, 72), dim=0.4)
    y = CY + 8 - 6 * wave(t)
    a += (np.exp(-np.clip(np.hypot(XX - CX, YY - y) - 80, 0, None) / 45) * 0.42)[..., None] * np.array([235, 215, 215], np.float32)
    im = to_im(a)
    paste_center(im, FULL, CX, y)
    return im


def clouds(t):
    """Leuchtende Nachtwolken: feine elektrisch-blaue Wellen ueber dem Daemmerungshorizont."""
    k = np.clip(YY / CH, 0, 1)[..., None]
    a = np.array([10, 18, 48], np.float32) * (1 - k) + np.array([70, 92, 120], np.float32) * k
    a += (np.clip((YY - 230) / 80, 0, 1) ** 2)[..., None] * np.array([150, 78, 20], np.float32)
    rip = (0.5 + 0.5 * np.sin((YY + XX * 0.16 + (TEX - 0.5) * 95) / 3.6 + 2 * math.pi * t / LOOP)) ** 1.5
    tex = np.roll(STREAK, int(round(10 * wave(t))), axis=1)
    m = np.clip((tex - 0.25) * 1.7, 0, 1) * np.exp(-((YY - 185) / 58) ** 2) * (0.3 + 0.8 * rip)
    a += m[..., None] * np.array([150, 205, 245], np.float32)
    return to_im(ground(a))


def galaxy(t):
    a = sky(t, LOOP, top=(3, 5, 12), low=(12, 16, 30))
    dist = (XX - 285 + (YY - 180) * 0.55) * 0.876
    core = np.exp(-(dist / 78) ** 2) * (0.45 + 0.75 * np.exp(-((YY - 235) / 95) ** 2))
    dust = np.clip(1 - 1.5 * np.exp(-((dist + 6 + (TEX - 0.5) * 70) / 17) ** 2) * (0.5 + FINE), 0.12, 1)
    a += (core * dust * (0.45 + 0.8 * FINE))[..., None] * np.array([215, 180, 150], np.float32)
    dens = np.clip(core * dust + 0.12, 0, 1)
    for x, y, b in MW:
        a[y, x] += b * dens[y, x] * 1.3
    return to_im(ground(a))


def eclipse(t):
    R, r = 74.0, np.hypot(XX - CX, YY - CY)
    ang = np.arctan2(YY - CY, XX - CX)
    a = sky(t, LOOP, top=(3, 4, 12), low=(34, 28, 44), dim=0.4)
    streak = 1 + 0.35 * np.sin(ang * 5 + 1) + 0.25 * np.sin(ang * 11 + 2 * math.pi * t / LOOP)
    a += (np.exp(-np.clip(r - R, 0, None) / (24 * streak)) * (r > R * 0.98))[..., None] * np.array([225, 232, 255], np.float32)
    m = np.clip(R - r + 0.5, 0, 1)[..., None]
    return to_im(a * (1 - m) + np.array([5, 6, 11], np.float32) * m)


def aurora(t):
    a = sky(t, LOOP, low=(10, 26, 34), dim=0.8)
    for j, (base, amp, col, g) in enumerate(((235, 26, (70, 255, 150), 0.62), (190, 34, (60, 230, 170), 0.42), (165, 30, (190, 90, 220), 0.25))):
        y0 = base + amp * np.sin(XX / 70 + j * 2 + 0.6 * wave(t, 1, j)) + 9 * np.sin(XX / 23 + j + 2 * math.pi * t / LOOP)
        up = y0 - YY
        ray = 0.6 + 0.4 * np.sin(XX / 7.5 + 3 * np.sin(XX / 41 + j) + 2 * math.pi * t / LOOP)
        inten = np.where(up > 0, np.exp(-up / (58 + 30 * ray)), np.exp(up / 7)) * ray * g
        a += inten[..., None] * np.array(col, np.float32)
    return to_im(ground(a))


def saturn(t):
    a = sky(t, LOOP)
    a += (np.exp(-np.hypot(XX - CX, YY - CY) / 95) * 0.22)[..., None] * np.array([240, 214, 150], np.float32)
    im = to_im(a)
    paste_center(im, SAT, CX, CY + 4 * wave(t))
    return im


def pair(t):
    """Venus + Mars tief in der Abenddaemmerung, Abstand vergroessert."""
    k = np.clip(YY / CH, 0, 1)[..., None] ** 1.4
    a = np.array([12, 16, 42], np.float32) * (1 - k) + np.array([165, 92, 66], np.float32) * k
    glow(a, 240, 205, 13 * (1 + 0.08 * wave(t, 2)), (255, 250, 235), strength=1.9, halo=0.6)
    glow(a, 278, 190, 5, (255, 130, 80), strength=1.8, halo=0.35)
    im = to_im(ground(a))
    d = ImageDraw.Draw(im)
    d.text((140, 190), "Venus", font=f(25, bold=True), fill=FG, **ST)
    d.text((294, 168), "Mars", font=f(25, bold=True), fill=FG, **ST)
    return im


CELLS = [("JAN 3-4", "Quadrantid meteors", lambda t: met("q", t, 260, 190)),
         ("FEB 10-11", "Jupiter at its biggest", jupiter),
         ("MAR 19", "Moon, Jupiter + Mars", trio),
         ("APR 20", "Full \"Pink Moon\"", pink),
         ("MAY 5-6", "Eta Aquariids, no Moon", lambda t: met("e", t, 200, 215)),
         ("JUNE", "Glowing night clouds, 50°N+", clouds),
         ("JUL 3-4", "Milky Way core, no Moon", galaxy),
         ("AUG 2", "TOTAL solar eclipse", eclipse),
         ("SEP 23", "Equinox: aurora season", aurora),
         ("OCT 18", "Saturn at its brightest", saturn),
         ("NOV 24-25", "Venus almost touches Mars", pair),
         ("DEC 13-14", "Geminids vs FULL Moon", lambda t: met("g", t, 180, 170, True))]

BG = background(2027, ["2027: 12 MONTHS,", "12 SKY EVENTS. Save this."], "12 SKY EVENTS.",
                "Dates in UTC · eclipse: only with certified glasses · simulation, not to scale",
                "Send this to who you'd watch with", "Save it: your whole 2027 in one screen", y=GRID_TOP + 4 * H3)
X3 = (1080 - 3 * W3) // 2


def frame(t):
    im = BG.copy()
    for i, (title, note, fn) in enumerate(CELLS):
        c = fn(t).resize((375, 248), Image.LANCZOS).crop((21, 0, 21 + W3, H3))
        d = ImageDraw.Draw(c)
        d.rectangle([0, 0, W3 - 1, H3 - 1], outline=(8, 10, 14), width=3)
        d.text((12, 8), title, font=f(28, bold=True), fill=ACC if i == 7 else FG, **ST)
        d.text((12, 43), note, font=f(21), fill=(230, 232, 238), **ST)
        im.paste(c, (X3 + (i % 3) * W3, GRID_TOP + (i // 3) * H3))
    return im


if __name__ == "__main__":
    run("w17-12-months", OUT, frame, LOOP)
