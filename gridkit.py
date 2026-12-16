"""Raster-Loop-Grundgeruest (ab Woche 16): Kopfzeile, 6 Felder 500x330, Fusszeile mit CTA, Export.
Aufbau wie make-w15-geminids-tonight-reel.py."""
import sys
from pathlib import Path

from PIL import ImageDraw

from brandkit import S, FG, SEC, ACC, f, downscale
from reelkit import new_frame, header_band, encode, cinematic

W, H = 1080, 1920
GRID_TOP, CW, CH = 540, 500, 330
X0 = (W - 2 * CW) // 2
ST = dict(stroke_width=3, stroke_fill=(8, 10, 14))


def background(seed, lines, accent, foot, cta, save, y=GRID_TOP + 3 * CH):
    img, _ = new_frame(seed)
    header_band(img, lines, accent)
    d = ImageDraw.Draw(img)
    for text, dy, size, bold, fill in ((foot, 16, 20, False, SEC), (cta, 52, 34, True, FG), (save, 98, 26, False, SEC)):
        fo = f(size * S, bold=bold)
        d.text(((W * S - d.textlength(text, font=fo)) / 2, (y + dy) * S), text, font=fo, fill=fill)
    return downscale(img, W, H)


def label(cell, title, note="", accent=False):
    d = ImageDraw.Draw(cell)
    d.text((16, 12), title, font=f(30, bold=True), fill=ACC if accent else FG, **ST)
    if note:
        d.text((16, 50), note, font=f(21), fill=(230, 232, 238), **ST)


def compose(bg, cells):
    im = bg.copy()
    for i, c in enumerate(cells):
        ImageDraw.Draw(c).rectangle([0, 0, CW - 1, CH - 1], outline=(8, 10, 14), width=4)
        im.paste(c, (X0 + (i % 2) * CW, GRID_TOP + (i // 2) * CH))
    return im


def run(name, out, frame, seconds):
    """--preview DIR speichert zwei Stichproben statt zu rendern."""
    if "--preview" in sys.argv:
        prev = Path(sys.argv[sys.argv.index("--preview") + 1])
        prev.mkdir(parents=True, exist_ok=True)
        for t in (0.0, seconds * 0.45):
            cinematic(frame(t), 0).save(prev / f"{name}-{t:04.1f}.png")
        print("preview saved")
        return
    encode(out / f"{name}.mp4", frame, seconds)
    cinematic(frame(0.0), 0, grain_sigma=0).save(out / f"{name}-cover.png")
