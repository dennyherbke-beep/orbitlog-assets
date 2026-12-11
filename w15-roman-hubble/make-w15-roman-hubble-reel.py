"""Woche 15, Sa 12.12.2026 19:00 UTC - Maßstab-Reel "NASA's NEW telescope sees 100x more sky than HUBBLE".
Anlass: erste Bilder des Nancy Grace Roman Space Telescope (NASA, 07.12.2026); staerkster Ausreisser des Discover-Laufs 10.12.
(Roman-Bilder bei astro.alexandra 423K, nasagoddard 156K, spacedotcom 95x Median). Eigene Grafik, kein Fremdbild.
Massstab: Vollmond (0,52 Grad) als Referenz, 1 Grad = 1000 px. Roman-Feld ~0,28 Quadratgrad (NASA/SVS: ~100x das Gesichtsfeld
von Hubble), als Rechteck 700x400 px gezeichnet (Form schematisch). Hubble-Feld als 56-px-Quadrat (~0,056 Grad, ACS ~3,4'; NASA-Rundwert 100x).
8-s-Loop: Hubble-Kacheln fuellen das Roman-Feld.
Hook-Varianten: 1 "NASA's NEW telescope sees 100x more sky than HUBBLE" (gewaehlt) 2 "One Roman shot = 100 Hubble shots"
3 "This is bigger than the full Moon" 4 "Hubble just got a huge little brother"
    python make-w15-roman-hubble-reel.py [--preview DIR]
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from brandkit import S, FG, SEC, ACC, f, downscale
from reelkit import new_frame, header_band, encode, cinematic, body_sprite, paste_center, ease, stext

OUT = Path(__file__).resolve().parent
NAME = "w15-roman-hubble"
W, H, LOOP = 1080, 1920, 8.0
CX, CY, D = 540, 1010, 520                     # Mond
RW, RH = 700, 400                              # Roman-Feld
TILE = 56                                      # Hubble-Feld
RX0, RY0 = CX - RW // 2, CY - RH // 2
COLS, ROWS = math.ceil(RW / TILE), math.ceil(RH / TILE)
NT = COLS * ROWS
MOON = body_sprite("moon", D, lon0=180.0, light=(-0.2, -0.15, 0.97))


def background():
    img, _ = new_frame(215)
    header_band(img, ["NASA's NEW telescope sees", "100x more sky than HUBBLE"], "100x")
    d = ImageDraw.Draw(img)
    foot = "Full Moon for scale · same sky scale · Roman field shape simplified · illustration"
    d.text(((W * S - d.textlength(foot, font=f(20 * S))) / 2, 1546 * S), foot, font=f(20 * S), fill=SEC)
    cta = "Send this to a Hubble fan"
    d.text(((W * S - d.textlength(cta, font=f(34 * S, bold=True))) / 2, 1584 * S), cta, font=f(34 * S, bold=True), fill=FG)
    sv = "Save it: 1 Roman shot ≈ the sky area of the full Moon"
    d.text(((W * S - d.textlength(sv, font=f(26 * S))) / 2, 1634 * S), sv, font=f(26 * S), fill=SEC)
    return downscale(img, W, H)


BG = background()


def frame(t):
    im = BG.copy()
    paste_center(im, MOON, CX, CY)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Roman-Feld
    d.rectangle([RX0, RY0, RX0 + RW, RY0 + RH], fill=(*ACC, 34), outline=(*ACC, 255), width=5)
    # Hubble-Kacheln
    fade = 1.0 - ease((t - 7.2) / 0.8)
    n = 1 + int((NT - 1) * ease((t - 0.2) / 6.2))
    for k in range(NT):
        if k >= n:
            break
        r, c = divmod(k, COLS)
        x0, y0 = RX0 + c * TILE, RY0 + r * TILE
        x1, y1 = min(x0 + TILE, RX0 + RW), min(y0 + TILE, RY0 + RH)
        a = int((200 if k else 255) * fade) if k else 255
        d.rectangle([x0, y0, x1, y1], fill=(255, 255, 255, int(40 * fade) if k else 70), outline=(255, 255, 255, a), width=2)
    base = im.convert("RGBA")
    im = Image.alpha_composite(base, ov).convert("RGB")
    # Beschriftung
    stext(im, "ROMAN: one shot", 38, RY0 - 62, fill=ACC)
    stext(im, "white square = 1 Hubble shot", 26, RY0 + RH + 20, fill=(255, 255, 255), a=1.0)
    stext(im, "1 Roman shot = about 100 of these", 44, CY + D // 2 + 70, fill=FG)
    stext(im, "Full Moon", 24, CY - D // 2 - 40, fill=SEC, stroke=3)
    return im


def main():
    if "--preview" in sys.argv:
        prev = Path(sys.argv[sys.argv.index("--preview") + 1])
        prev.mkdir(parents=True, exist_ok=True)
        for t in (0.0, 3.5, 6.5):
            cinematic(frame(t), 0).save(prev / f"{NAME}-{t:04.1f}.png")
        print("preview saved")
        return
    encode(OUT / f"{NAME}.mp4", frame, LOOP)
    cinematic(frame(0.0), 0, grain_sigma=0).save(OUT / f"{NAME}-cover.png")


if __name__ == "__main__":
    main()
