"""Woche 15, Sa 12.12.2026 19:00 UTC - Raster-Loop "What the BIGGEST CRATER looks like on other worlds" (Typ A, Variante
des Winners w14-mountains: groesstes X auf 6 Welten + Ueberraschung am Ende; 8-s-Loop).
Alle Welten gleich gross gezeigt, Krater massstabsgetreu zur jeweiligen Welt (Kleinkreis auf der Kugel, pulsierend markiert).
Daten (Mitte, Durchmesser; Radius des Koerpers):
  Erde:    Vredefort, 27,0 S / 27,5 E, ~300 km urspruenglich (stark erodiert); R 6.371 km -> 2 %.
  Merkur:  Caloris, 30,5 N / 170,2 E, ~1.550 km (NASA MESSENGER); R 2.440 km -> 32 %.
  Mars:    Hellas, 42,4 S / 70,5 E, ~2.300 km (NASA); R 3.390 km -> 34 %.
  Pluto:   Sputnik Planitia, ~20 N / 180 E, ~1.000 km, vermutlich altes Einschlagbecken (NASA New Horizons) -> "likely".
  Mond:    Suedpol-Aitken, 53 S / 169 W, ~2.500 km (NASA); R 1.737 km -> 72 %.
  Vesta:   Rheasilvia am Suedpol, ~505 km auf einem ~525 km grossen Asteroiden (NASA Dawn) -> 96 %.
Vesta ohne Karte: prozeduraler Asteroid (bodies.asteroid), Kraterlage schematisch. Karten NASA, Merkur Solar System Scope (CC BY 4.0).
Hook-Varianten: 1 "What the BIGGEST CRATER looks like on other worlds" (gewaehlt) 2 "This asteroid survived a hit 96% its size"
3 "Pluto's heart is probably a crater" 4 "Rank these impacts"
    python make-w15-craters-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bodies import asteroid
from brandkit import S, FG, SEC, ACC, f, downscale
from reelkit import new_frame, header_band, encode, cinematic, body_sprite, paste_center

OUT = Path(__file__).resolve().parent
NAME = "w15-craters"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
D = 226                                   # Kugeldurchmesser (Ausgabe-px)
CX, CY = 352, 196
LIGHT = (-0.6, -0.45, 0.66)

# Name, Krater-Label, kind, Breite, Laenge (Ost), Winkelradius (Grad), Ansicht lon0 (Textur), Blick-Breite fuer Vesta
WORLDS = [
    ("Earth", "Vredefort: 300 km = 2%", "earth", -27.0, 27.5, math.degrees(150 / 6371)),
    ("Mercury", "Caloris: 1,550 km = 32%", "mercury", 30.5, 170.2, math.degrees(775 / 2440)),
    ("Mars", "Hellas: 2,300 km = 34%", "mars", -42.4, 70.5, math.degrees(1150 / 3390)),
    ("Phobos", "Stickney: 9 km = 40%", "phobos", -8.0, 0.0, math.degrees(4.5 / 11.2)),
    ("Moon", "South Pole-Aitken: 2,500 km = 72%", "moon", -53.0, -169.0, math.degrees(1250 / 1737)),
    ("Vesta", "Rheasilvia: 505 km = 96%", "vesta", -62.0, 0.0, math.degrees(252.5 / 262.7)),
]
ROCKY = {"phobos": (27,(92, 86, 80)), "vesta": (12, (150, 142, 130))}     # seed, Farbe (Phobos dunkel, Albedo ~0,07)


def cell_origin(i):
    return X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH


def view_lon0(lat, lon):
    """Textur-lon0 so, dass die Kraterlaenge in der Bildmitte liegt (Konvention bodies: lon0 = Ost + 180)."""
    return (lon + 180.0) % 360.0


def crater_mask(lat, theta, sx=1.0, sy=1.0):
    """Maske (D x D) der Kugelpunkte innerhalb des Kraters; Kratermitte auf der Mittellinie (Laenge zentriert).
    sx/sy: Halbachsen relativ zu D/2 (abgeplattete Asteroiden)."""
    yy, xx = np.mgrid[0:D, 0:D].astype(np.float32)
    nx = (xx - D / 2 + 0.5) / (D / 2 * sx)
    ny = (yy - D / 2 + 0.5) / (D / 2 * sy)
    rr = nx ** 2 + ny ** 2
    nz = np.sqrt(np.clip(1 - rr, 0, 1))
    phi = math.radians(lat)
    c = np.array([0.0, -math.sin(phi), math.cos(phi)])               # (x rechts, y unten, z zum Betrachter)
    cosd = nx * c[0] + ny * c[1] + nz * c[2]
    inside = (cosd > math.cos(math.radians(theta))) & (rr < 1)
    edge = inside & (cosd < math.cos(math.radians(theta * 0.93 if theta > 5 else theta * 0.5)))
    return inside.astype(np.float32), edge.astype(np.float32)


def rock_sprite(kind):
    seed, color = ROCKY[kind]
    box = int(D * 1.2) // 2 * 2
    img = Image.new("RGB", (box * S, box * S), (0, 0, 0))
    asteroid(img, box * S // 2, box * S // 2, D, seed=seed, light=LIGHT, color=color)
    sil = Image.new("RGB", (box * S, box * S), (0, 0, 0))                 # Silhouette: voll beleuchtet
    asteroid(sil, box * S // 2, box * S // 2, D, seed=seed, light=(0, 0, 1), color=(255, 255, 255))
    m = downscale(sil, box, box).convert("L").point(lambda v: 255 if v > 3 else 0)
    return downscale(img, box, box), m


SPRITES, MASKS, ALPHA = [], [], []
for name, lab, kind, lat, lon, th in WORLDS:
    if kind in ROCKY:
        spr = rock_sprite(kind)
        MASKS.append(crater_mask(lat, th, sx=0.82, sy=0.82 * 0.82))       # Form wie bodies._asteroid_fields
    else:
        spr = body_sprite(kind, D, lon0=view_lon0(lat, lon), light=LIGHT)
        MASKS.append(crater_mask(lat, th))
    SPRITES.append(spr)
    al = Image.new("L", (CW, CH), 0)
    rgb, m = spr
    al.paste(m, (int(CX - rgb.width / 2), int(CY - rgb.height / 2)))
    ALPHA.append(np.asarray(al, np.float32)[int(CY - D / 2):int(CY - D / 2) + D, int(CX - D / 2):int(CX - D / 2) + D] / 255)


def cell_image(i, t):
    from reelkit import deep_sky
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t / LOOP)
    big = Image.new("RGB", (CW * S, CH * S), (4, 5, 9))
    deep_sky(big, 400 + i, n=900, band=None)
    im = downscale(big, CW, CH)
    paste_center(im, SPRITES[i], CX, CY)
    a = np.asarray(im, np.float32).copy()
    inside, edge = MASKS[i]
    inside, edge = inside * ALPHA[i], edge * ALPHA[i]
    x0, y0 = int(CX - D / 2), int(CY - D / 2)
    sub = a[y0:y0 + D, x0:x0 + D]
    acc = np.array(ACC, np.float32)
    k_in = (0.16 + 0.22 * pulse) * inside[..., None]
    k_ed = (0.75 + 0.25 * pulse) * edge[..., None]
    sub = sub * (1 - k_in) + acc * k_in
    sub = sub * (1 - k_ed) + acc * k_ed
    a[y0:y0 + D, x0:x0 + D] = sub
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if WORLDS[i][0] == "Earth":                                         # winziger Krater: Zeiger-Ring
        cy = CY + (D / 2) * math.sin(math.radians(27.0))
        r = 12 + 6 * pulse
        ImageDraw.Draw(out).ellipse([CX - r, cy - r, CX + r, cy + r], outline=ACC, width=3)
    return out


def background():
    img, _ = new_frame(212)
    header_band(img, ["What the BIGGEST CRATER", "looks like on other worlds"], "BIGGEST CRATER")
    d = ImageDraw.Draw(img)
    foot = "Worlds shown same size · % = crater width vs. the world's width · illustration"
    d.text(((W * S - d.textlength(foot, font=f(21 * S))) / 2, (GRID_TOP + 3 * CH + 16) * S), foot, font=f(21 * S), fill=SEC)
    cta = "Send this to someone who had a rough week"
    d.text(((W * S - d.textlength(cta, font=f(32 * S, bold=True))) / 2, (GRID_TOP + 3 * CH + 52) * S), cta,
           font=f(32 * S, bold=True), fill=FG)
    sv = "Save it: Vesta survived a hit 96% of its own width"
    d.text(((W * S - d.textlength(sv, font=f(26 * S))) / 2, (GRID_TOP + 3 * CH + 98) * S), sv, font=f(26 * S), fill=SEC)
    return downscale(img, W, H)


BG = background()
CELLS = None


def frame(t):
    im = BG.copy()
    st = dict(stroke_width=3, stroke_fill=(8, 10, 14))
    for i, w in enumerate(WORLDS):
        x0, y0 = cell_origin(i)
        c = cell_image(i, t)
        d = ImageDraw.Draw(c)
        d.text((16, 12), w[0], font=f(32, bold=True), fill=ACC if w[0] == "Vesta" else FG, **st)
        d.text((16, 52), w[1], font=f(21), fill=(230, 232, 238), **st)
        d.rectangle([0, 0, CW - 1, CH - 1], outline=(8, 10, 14), width=4)
        im.paste(c, (x0, y0))
    return im


def main():
    if "--preview" in sys.argv:
        prev = Path(sys.argv[sys.argv.index("--preview") + 1])
        prev.mkdir(parents=True, exist_ok=True)
        for t in (0.0, 2.0):
            cinematic(frame(t), 0).save(prev / f"{NAME}-{t:04.1f}.png")
        print("preview saved")
        return
    encode(OUT / f"{NAME}.mp4", frame, LOOP)
    cinematic(frame(0.0), 0, grain_sigma=0).save(OUT / f"{NAME}-cover.png")


if __name__ == "__main__":
    main()
