"""Mo 28.12.2026 - "6 METEOR SHOWERS in 2027. The Moon RUINS 2 of them." (Raster 2x3, 8-s-Loop, Kalender).
Variante der Winner w15-dec-dates / w16-sky-dates-2027. Mond je Nacht (Beleuchtung, Elongation, Untergang fuer 45 N):
JPL Horizons, Abruf 25.12.2026. Naechte: EarthSky Meteor Shower Guide (Snapshot Dez. 2026).
    python make-w17-meteor-showers-2027-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import f
from gridkit import CW, ST, background, compose, label, run
from reelkit import body_sprite, paste_center
from skykit import XX, YY, ground, meteor_set, meteors, sky, to_im

OUT = Path(__file__).resolve().parent
LOOP, MX, MY = 8.0, 405, 150
GOOD, MID, BAD = (110, 220, 140), (255, 178, 80), (255, 110, 100)
# Titel, Notiz, Urteil, Farbe, Elongation (Grad), zunehmend?, Beleuchtung, Meteore je Loop, Meteor-Helligkeit
CELLS = [("JAN 3-4", "QUADRANTIDS · thin Moon", "DARK SKY", GOOD, 41, False, 0.12, 24, 1.4),
         ("APR 22-23", "LYRIDS · 95% Moon", "RUINED", BAD, 154, False, 0.95, 6, 0.8),
         ("MAY 5-6", "ETA AQUARIIDS · no Moon", "PERFECT", GOOD, 7, False, 0.0, 18, 1.4),
         ("AUG 12-13", "PERSEIDS · Moon sets after midnight", "GO LATE", GOOD, 133, True, 0.84, 26, 1.4),
         ("OCT 21-22", "ORIONIDS · half Moon", "SO-SO", MID, 98, False, 0.57, 10, 1.1),
         ("DEC 13-14", "GEMINIDS · FULL Moon", "RUINED", BAD, 174, False, 1.0, 8, 0.9)]


def moon(e, waxing, k):
    e = math.radians(e)
    return body_sprite("moon", 84, lon0=180.0, light=((1 if waxing else -1) * math.sin(e), 0.0, -math.cos(e)),
                       tint=(6.0, 6.0, 5.8) if k < 0.3 else (1.5, 1.5, 1.45)) if k > 0 else None


MOONS = [moon(c[4], c[5], c[6]) for c in CELLS]
METS = [meteor_set(np.random.default_rng(40 + i), c[7], LOOP, first=1 if c[3] is BAD else 3) for i, c in enumerate(CELLS)]


def cell(i, t):
    title, note, verdict, col, e, wax, k, n, gain = CELLS[i]
    my, lit = MY, k
    if i == 3:  # Perseiden: Mond geht im Loop unter, danach dunkel; Reset am Loop-Ende
        s = min(1.0, t / 3.0) if t < 7.4 else 1 - (t - 7.4) / 0.6
        my = MY + 210 * s * s * (3 - 2 * s)
        lit = k * (1 - s)
    a = sky(t, LOOP, top=np.array([4, 7, 18]) + lit * np.array([30, 40, 62]), low=np.array([16, 24, 48]) + lit * np.array([62, 74, 96]),
            dim=0.9 - 0.75 * lit)
    if MOONS[i] is not None and my < 330:
        d = np.hypot(XX - MX, YY - my)
        a += (np.exp(-np.clip(d - 40, 0, None) / (20 + 60 * k)) * (0.10 + 0.55 * k))[..., None] * np.array([225, 230, 245], np.float32)
    meteors(a, METS[i], t, LOOP, 215, 185, gain=gain)
    im = to_im(a)
    if MOONS[i] is not None and my < 380:
        paste_center(im, MOONS[i], MX, my)
        g = to_im(ground(np.asarray(im, np.float32)))
        im = g
    else:
        im = to_im(ground(a))
    label(im, title, note)
    dr, fo = ImageDraw.Draw(im), f(34, bold=True)
    w = dr.textlength(verdict, font=fo)
    dr.rounded_rectangle([14, 238, 14 + w + 28, 286], 10, fill=(8, 10, 14), outline=col, width=3)
    dr.text((28, 239), verdict, font=fo, fill=col)
    return im


BG = background(281, ["6 METEOR SHOWERS in 2027.", "The Moon RUINS 2 of them."], "RUINS 2",
                "Real Moon phase for each peak night · meteors sped up, Moon drawn larger · simulation",
                "Send this to who you'd watch with", "Save it: your 2027 meteor calendar")


def frame(t):
    return compose(BG, [cell(i, t) for i in range(6)])


run("w17-meteor-showers-2027", OUT, frame, LOOP)
