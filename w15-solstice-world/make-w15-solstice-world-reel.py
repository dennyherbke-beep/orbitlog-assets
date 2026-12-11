"""Woche 15, Di 15.12.2026 19:00 UTC - Raster-Loop "What the SOLSTICE looks like around the world" (Typ A, Blick von anderen Orten;
Anlass Wintersonnenwende 21.12.2026 20:50 UTC). 6 Orte, Sonnenbahn ueber 24 h im Zeitraffer (8 s), Tageslaenge aus Formel
(Deklination -23,44 Grad, Refraktion -0,833 Grad) -> Ueberraschung: Suedpol 24 h Sonne, Tromsoe 0 h.
    python make-w15-solstice-world-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import S, FG, SEC, ACC, f, downscale
from reelkit import new_frame, header_band, encode, cinematic, deep_sky

OUT = Path(__file__).resolve().parent
NAME = "w15-solstice-world"
W, H, LOOP = 1080, 1920, 8.0
GRID_TOP, CW, CH = 560, 500, 330
X0 = (W - 2 * CW) // 2
DEC = math.radians(-23.44)
PLACES = [("Equator", 0.0), ("New York", 40.7), ("Berlin", 52.5), ("Tromsø, Norway", 69.7), ("Sydney", -33.9), ("South Pole", -90.0)]


def alt(lat, hdeg):
    p, h = math.radians(lat), math.radians(hdeg)
    return math.degrees(math.asin(math.sin(p) * math.sin(DEC) + math.cos(p) * math.cos(DEC) * math.cos(h)))


def daylight_hours(lat):
    n = sum(1 for k in range(1440) if alt(lat, k / 4 - 180) > -0.833)
    return n / 60.0


HOURS = [daylight_hours(l) for _, l in PLACES]
for (n, l), h in zip(PLACES, HOURS):
    print(f"{n:16s} {l:6.1f}  {int(h)} h {round((h % 1) * 60):02d} min")
BGS = []
for i in range(6):
    big = Image.new("RGB", (CW * S, CH * S), (4, 5, 9))
    deep_sky(big, 600 + i, n=700, band=None)
    BGS.append(downscale(big, CW, CH))
HOR = 250                        # Horizont-y in der Zelle
K = 2.0                          # px je Grad Hoehe


def cell(i, t):
    name, lat = PLACES[i]
    hh = HOURS[i]
    hang = -180 + 360 * ((t / LOOP) % 1.0)              # 0 = Mitternacht unten; Mittag bei +-180? -> Mittag bei 0
    hang = hang                                            # Stundenwinkel: 0 = Sonne im Sueden (Mittag)
    a = alt(lat, hang)
    sky = BGS[i].copy().convert("RGBA")
    ov = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    day = max(0.0, min(1.0, (a + 6) / 12.0)) if lat != -90 else 1.0
    d.rectangle([0, 0, CW, HOR], fill=(70, 110, 170, int(120 * day)))
    x = CW / 2 + hang / 180 * (CW / 2 - 40)
    y = HOR - a * K
    if a > -0.833:
        for r, al in ((44, 25), (28, 70), (16, 255)):
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 235, 170, al))
    d.rectangle([0, HOR, CW, CH], fill=(24, 30, 40, 255))
    d.line([(0, HOR), (CW, HOR)], fill=(255, 255, 255, 90), width=2)
    im = Image.alpha_composite(sky, ov).convert("RGB")
    d2 = ImageDraw.Draw(im)
    st = dict(stroke_width=3, stroke_fill=(8, 10, 14))
    d2.text((16, 10), name, font=f(32, bold=True), fill=FG, **st)
    if hh >= 23.99:
        lab = "24 h of Sun"
    elif hh <= 0.01:
        lab = "0 h: no sunrise"
    else:
        lab = f"{int(hh)} h {round((hh % 1) * 60):02d} min of Sun"
    d2.text((16, HOR + 18), lab, font=f(34, bold=True), fill=ACC, **st)
    d2.text((CW - 90, 14), f"{abs(lat):.0f}°{chr(78) if lat > 0 else chr(83) if lat < 0 else chr(32)}", font=f(24), fill=(225, 228, 234), **st)
    d2.rectangle([0, 0, CW - 1, CH - 1], outline=(8, 10, 14), width=4)
    return im


def background():
    img, _ = new_frame(217)
    header_band(img, ["What the SOLSTICE looks", "like around the world"], "SOLSTICE")
    d = ImageDraw.Draw(img)
    y = GRID_TOP + 3 * CH + 12
    foot = "Dec 21 · Sun path over 24 h in 8 s · daylight incl. refraction · illustration"
    d.text(((W * S - d.textlength(foot, font=f(20 * S))) / 2, y * S), foot, font=f(20 * S), fill=SEC)
    cta = "Send this to someone who hates dark winters"
    d.text(((W * S - d.textlength(cta, font=f(32 * S, bold=True))) / 2, (y + 36) * S), cta, font=f(32 * S, bold=True), fill=FG)
    sv = "Save it: Dec 21, the Sun never sets at the South Pole"
    d.text(((W * S - d.textlength(sv, font=f(26 * S))) / 2, (y + 82) * S), sv, font=f(26 * S), fill=SEC)
    return downscale(img, W, H)


BG = background()


def frame(t):
    im = BG.copy()
    for i in range(6):
        im.paste(cell(i, t), (X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH))
    return im


def main():
    if "--preview" in sys.argv:
        prev = Path(sys.argv[sys.argv.index("--preview") + 1])
        prev.mkdir(parents=True, exist_ok=True)
        for t in (0.0, 4.0):
            cinematic(frame(t), 0).save(prev / f"{NAME}-{t:04.1f}.png")
        return
    encode(OUT / f"{NAME}.mp4", frame, LOOP)
    cinematic(frame(4.0), 0, grain_sigma=0).save(OUT / f"{NAME}-cover.png")


if __name__ == "__main__":
    main()
