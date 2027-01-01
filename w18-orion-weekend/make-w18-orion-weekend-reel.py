"""Fr 08.01.2027 - "You can see a STAR NURSERY this weekend. No telescope." (eine Szene, 10-s-Loop).
Part 2 des Top-Winners w6-andromeda-weekend (177K Aufrufe): gleicher Aufbau (Sternbild -> Pfeil -> Ziel -> Fernglas),
Ziel Orionnebel M42. Himmel, Projektion und Landschaft aus dem Andromeda-Generator; echte Sternorte J2000.
Fakten: Neumond 07.01.2027; M42 ~1.300 Lichtjahre (NASA), mit blossem Auge sichtbar unter dem Guertel.
    python make-w18-orion-weekend-reel.py [--preview DIR]
"""
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from bodies import fbm
from brandkit import S, FG, SEC, ACC, f, downscale
from gridkit import run
from reelkit import ease, header_band

spec = importlib.util.spec_from_file_location("andro", HERE.parent / "w6-andromeda-weekend" / "make-w6-andromeda-weekend-loop.py")
an = importlib.util.module_from_spec(spec)
spec.loader.exec_module(an)

W, H, HOR, LOOP = 1080, 1920, 1400, 10.0
BLUE, WHITE = (200, 216, 255), (240, 244, 255)
an.BRIGHT = {
    "Betelgeuse": (88.79, 7.41, 0.5, (255, 176, 120)), "Bellatrix": (81.28, 6.35, 1.64, BLUE), "Mintaka": (83.00, -0.30, 2.23, BLUE),
    "Alnilam": (84.05, -1.20, 1.69, BLUE), "Alnitak": (85.19, -1.94, 1.77, BLUE), "Rigel": (78.63, -8.20, 0.13, BLUE),
    "Saiph": (86.94, -9.67, 2.06, BLUE), "eta Ori": (81.12, -2.40, 3.35, BLUE),
    "iota Ori": (83.86, -5.91, 2.77, BLUE), "42 Ori": (83.85, -4.84, 4.6, BLUE), "sigma Ori": (84.69, -2.60, 3.8, BLUE),
    "pi3 Ori": (72.46, 6.96, 3.2, WHITE), "pi4 Ori": (72.80, 5.61, 3.7, BLUE), "Cursa": (76.96, -5.09, 2.79, WHITE),
    "Arneb": (83.18, -17.82, 2.58, WHITE), "mu Lep": (78.23, -16.21, 3.3, BLUE), "gam Mon": (93.71, -6.27, 3.98, (255, 210, 170)),
}
M42 = (83.82, -5.39)
an.M31, an.M32, an.M110 = M42, (83.82, 60.0), (83.82, 60.0)          # Begleitgalaxien aus dem Bild schieben


def field():
    rng = np.random.default_rng(43)
    n = 22000
    ra, dec = rng.uniform(40, 125, n), np.degrees(np.arcsin(rng.uniform(math.sin(math.radians(-32)), math.sin(math.radians(36)), n)))
    m = 4 + np.log10(1 + rng.random(n) * (10 ** 2.75 - 1)) / 0.5
    b, _ = an.galactic_b(np.radians(ra), np.radians(dec))
    keep = rng.random(n) < 0.35 + 0.65 * np.exp(-(b / 18) ** 2)
    return ra[keep], dec[keep], m[keep], rng.choice(4, n, p=[0.55, 0.2, 0.15, 0.1])[keep]


an.FAINT = field()
MODE = {"rgb": False}


def warp(a, dx, dy):
    h, w = a.shape
    y, x = np.mgrid[0:h, 0:w]
    return a[np.clip(y + dy, 0, h - 1).astype(int), np.clip(x + dx, 0, w - 1).astype(int)]


def _clouds():
    """Verwirbelte Gaswolken (Domain Warping) auf 640x640."""
    n = [fbm(s_, h=640, w=1280, octaves=8, base=b, wrap=False)[:, :640] for s_, b in ((8, 4), (9, 4), (10, 5), (11, 9))]
    q = warp(n[2], (n[0] - 0.5) * 260, (n[1] - 0.5) * 260)
    r = warp(n[3], (q - 0.5) * 200, (n[0] - 0.5) * 200)
    return [(v - v.min()) / np.ptp(v) for v in (q, r)]


CL = _clouds()


def nebula(scale, gain=1.0):
    """M42 als nach Sueden offener Faecher: heller Kern (Trapez), Fischmaul, Gasfilamente. Farbe nur in der Kamera-Ansicht."""
    size = int(scale * 2.2) | 1
    yy, xx = (np.mgrid[0:size, 0:size].astype(np.float32) - size // 2) / scale
    q, n = (np.asarray(Image.fromarray((v * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC), np.float32) / 255 for v in CL)
    r = np.hypot(xx, yy) * (1 + 0.5 * (q - 0.5))
    th = np.arctan2(xx, yy)                                           # 0 = Sueden (unten)
    wide = 0.13 + 0.30 * np.exp(-(th / 1.5) ** 2)
    body = np.exp(-(r / wide) ** 1.7) * np.clip(0.15 + 1.6 * (0.55 * q + 0.45 * n - 0.15), 0, 2)
    bay = 1 - 0.85 * np.exp(-(((xx + 0.10) / 0.10) ** 2 + ((yy + 0.085 + 0.1 * (n - 0.5)) / 0.045) ** 2))
    core = np.exp(-(r / 0.06) ** 2) * 0.9
    i = np.clip((body * bay + core) * gain, 0, 1.3)
    if MODE["rgb"]:
        k = np.clip(np.exp(-r / 0.11), 0, 1)[..., None]
        g = np.clip((n - 0.45) * 2.2, 0, 1)[..., None]
        rgb = np.array([226, 74, 118]) * (1 - g) + np.array([118, 104, 214]) * g
        rgb = rgb * (1 - k) + np.array([255, 232, 214]) * k
        i = np.maximum(i, 0.8 * np.exp(-(np.hypot(xx - 0.03, yy + 0.26) / 0.05) ** 2))      # M43 noerdlich
    else:
        rgb = np.broadcast_to(np.array([196, 216, 218], np.float32), (size, size, 3))
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(i, 0, 1) * 255]).astype(np.uint8), "RGBA")


an.galaxy_patch = nebula
PROJ = an.Proj(83.0, 0.5, 39.0, W / 2, 925)
P = {n: PROJ.xy(v[0], v[1]) for n, v in an.BRIGHT.items()}
NX, NY = PROJ.xy(*M42)


def background():
    img = an.render_sky(W, H, PROJ, limit=6.3, ss=S)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(6)
    d.polygon([(0, H * S)] + [(W * S * i / 40, (HOR + math.sin(i * 0.3 + 1) * 18 + rng.uniform(-7, 7)) * S) for i in range(41)] + [(W * S, H * S)], fill=(3, 4, 6))
    for x, h in ((0.05, 150), (0.14, 190), (0.90, 170), (0.97, 130)):
        for k in range(5):
            w, y = (46 - k * 8) * h / 190, HOR + 14 - k * h * 0.19
            d.polygon([(x * W * S - w * S, y * S), (x * W * S + w * S, y * S), (x * W * S, (y - h * 0.32) * S)], fill=(3, 4, 6))
    shade = Image.new("L", img.size, 0)
    ImageDraw.Draw(shade).rectangle([0, 0, W * S, 540 * S], fill=130)
    img.paste(Image.new("RGB", img.size, (5, 7, 12)), (0, 0), shade.filter(ImageFilter.GaussianBlur(50 * S)))
    y = header_band(img, ["You can see a STAR NURSERY", "this weekend. No telescope."], "STAR NURSERY")
    d = ImageDraw.Draw(img)
    for txt, yy, fo, col in (("Jan 8-10 · no bright Moon · 9 to 11 PM, look south", y + 6 * S, f(30 * S), SEC),
                             ("Send this to who you'd show it to", (HOR + 118) * S, f(40 * S, bold=True), FG),
                             ("Save it for Saturday night", (HOR + 174) * S, f(32 * S), SEC)):
        d.text(((W * S - d.textlength(txt, font=fo)) / 2, yy), txt, font=fo, fill=col)
    return downscale(img, W, H)


def inset(rgb):
    """Kreis-Ansicht 1,5 Grad: Fernglas (grau) bzw. Kamera (rosa)."""
    MODE["rgb"] = rgb
    r, d = 160, 320
    p = an.Proj(83.85, -5.45, d / 1.5, r, r)
    img = an.render_sky(d, d, p, limit=9.0, ss=2, mw=False, horizon_glow=False, star_k=0.6, gal_gain=1.35 if rgb else 0.75).resize((d, d), Image.LANCZOS)
    MODE["rgb"] = False
    m = Image.new("L", (d * 4, d * 4), 0)
    ImageDraw.Draw(m).ellipse([0, 0, d * 4 - 1, d * 4 - 1], fill=255)
    return img, m.resize((d, d), Image.LANCZOS)


BG, BINO, CAM = background(), inset(False), inset(True)
BX, BY, BR = 868, 985, 160
STEPS = [("1 · Find Orion's Belt: 3 stars in a row", 0.0, 2.2), ("2 · Look just below it", 2.2, 4.0), ("3 · That soft glow = Orion Nebula", 4.0, 5.8),
         ("Stars are being BORN in there", 5.8, 9.4)]


def frame(t):
    im = BG.copy()
    ov = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    intro = 1 - ease((t - 1.5) / 0.6)                                # Ergebnis in Sekunde 0 zeigen, dann Schritt fuer Schritt
    fade = 1.0
    arrow = max(intro if t < 2.2 else 0, ease((t - 2.3) / 1.0))
    ringp, bino = max(intro, ease((t - 3.4) / 0.6)), max(intro, ease((t - 4.4) / 0.7))
    cam = 1.0 if t < 2.3 else ease((t - 6.4) / 0.9)
    two = lambda p: (p[0] * 2, p[1] * 2)
    fig = ["Betelgeuse", "Bellatrix", "Mintaka", "Rigel", "Saiph", "Alnitak", "Betelgeuse"]
    d.line([two(P[n]) for n in fig], fill=(150, 170, 215, 95), width=4)
    belt = [P["Alnitak"], P["Alnilam"], P["Mintaka"]]
    pul = 0.75 + 0.25 * math.sin(2 * math.pi * t / 2.5)
    for x, y in belt:                                                 # Guertel ab Frame 0 markiert
        r = 24
        d.ellipse([(x - r) * 2, (y - r) * 2, (x + r) * 2, (y + r) * 2], outline=ACC + (int(210 * pul),), width=5)
    d.text((two((belt[0][0] - 220, belt[0][1] - 24))), "Orion's Belt", font=f(60, bold=True), fill=FG + (235,), stroke_width=5, stroke_fill=(8, 10, 14, 255))
    if arrow > 0:
        fade = intro if t < 2.2 else 1.0
        arrow = 1.0 if t < 2.2 else arrow
        ax, ay = P["Alnilam"][0], P["Alnilam"][1] + 32
        bx, by = NX, NY - 52
        ex, ey = ax + (bx - ax) * arrow, ay + (by - ay) * arrow
        c = ACC + (int(235 * fade),)
        d.line([ax * 2, ay * 2, ex * 2, ey * 2], fill=c, width=8)
        for s in (-1, 1):
            d.line([ex * 2, ey * 2, ex * 2 + s * 20, ey * 2 - 26], fill=c, width=8)
    if ringp > 0:
        r, c = 46, ACC + (int(235 * ringp),)
        d.ellipse([(NX - r) * 2, (NY - r) * 2, (NX + r) * 2, (NY + r) * 2], outline=c, width=6)
        fo = f(64, bold=True)
        s = "Orion Nebula"
        d.text(((NX - r - 16) * 2 - d.textlength(s, font=fo), NY * 2 - 40), s, font=fo, fill=c, stroke_width=5, stroke_fill=(8, 10, 14, int(255 * ringp)))
        d.text(((NX - r - 16) * 2 - d.textlength("1,300 light-years", font=f(48)), NY * 2 + 36), "1,300 light-years", font=f(48),
               fill=FG + (int(235 * ringp),), stroke_width=4, stroke_fill=(8, 10, 14, int(255 * ringp)))
    for i, (txt, a, b) in enumerate(STEPS):
        al = (1 if i == 0 and t < b - 0.3 else ease((t - a) / 0.3)) * (1 - ease((t - b + 0.3) / 0.3))
        if i == 0:
            al = max(al, ease((t - 9.5) / 0.5))
        if al > 0:
            fo = f(92, bold=True)
            d.text((W - d.textlength(txt, font=fo) / 2, (HOR + 30) * 2), txt, font=fo, fill=(ACC if i == 3 else FG) + (int(255 * al),),
                   stroke_width=4, stroke_fill=(3, 4, 6, int(255 * al)))
    if bino > 0:
        c = ACC + (int(255 * bino),)
        d.line([(NX + 44) * 2, (NY - 14) * 2, (BX - BR * 0.86) * 2, (BY + BR * 0.52) * 2], fill=c, width=5)
        pic = Image.blend(BINO[0], CAM[0], cam)
        im.paste(pic, (BX - BR, BY - BR), BINO[1].point(lambda v: int(v * bino)))
        d.ellipse([(BX - BR) * 2, (BY - BR) * 2, (BX + BR) * 2, (BY + BR) * 2], outline=c, width=6)
        for s, al in (("in binoculars", 1 - 2 * cam), ("camera view, illustrated", 2 * cam - 1)):
            if al * bino < 0.05:
                continue
            fo = f(50, bold=True)
            d.text((BX * 2 - d.textlength(s, font=fo) / 2, (BY + BR + 10) * 2), s, font=fo, fill=FG + (int(255 * al * bino),), stroke_width=4,
                   stroke_fill=(8, 10, 14, int(255 * al * bino)))
    im = im.convert("RGBA")
    im.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    return im.convert("RGB")


if __name__ == "__main__":
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        for t in (0.0, 3.2, 5.6, 8.0):
            frame(t).save(out / f"orion-{t:04.1f}.png")
    else:
        run("w18-orion-weekend", HERE, frame, LOOP)
        frame(8.0).save(HERE / "w18-orion-weekend-cover.png")
