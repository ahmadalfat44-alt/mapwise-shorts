"""Tekstur film L005: kartu ringkasan, cap, dan tekstur globe (dipakai ulang dari build L004, Natural Earth).
SHORTS_ROOT=$PWD python prototype/ada_1921/film/assets.py   -> renders/ada/src/"""
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).parent))
from cards import CARDS  # noqa: E402

OUT = ROOT / "renders/ada/src"
MONO = "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"
BLACK = str(ROOT / "assets/fonts/Inter-Black.ttf")


def stamp(name, text, col, rng):
    f = ImageFont.truetype(BLACK, 92)
    w = int(f.getlength(text))
    st = Image.new("RGBA", (w + 90, 160), (0, 0, 0, 0))
    d = ImageDraw.Draw(st)
    d.rounded_rectangle([6, 6, w + 83, 153], 16, outline=col + (235,), width=10)
    d.text((45, 22), text, font=f, fill=col + (235,))
    a = np.array(st)
    a[..., 3] = (a[..., 3] * np.clip(.72 + cv2.GaussianBlur(rng.normal(0, 1, a.shape[:2]).astype(np.float32), (0, 0), 2) * 2.2, .25, 1)).astype(np.uint8)
    Image.fromarray(a).rotate(5, expand=True, resample=Image.BICUBIC).save(OUT / f"{name}.png")


def card(name, title, rows, rng, size=(1500, 900)):
    w, h = size
    base = np.array([232, 222, 198], np.float32) + cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 14)[..., None] * 60 + rng.normal(0, 3, (h, w, 1))
    im = Image.fromarray(base.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.text((84, 110), title, font=ImageFont.truetype(MONO, 76), fill=(28, 26, 30))
    d.line([(70, 217), (w - 70, 217)], fill=(178, 62, 52), width=4)
    y = 253
    for r in rows:
        font = ImageFont.truetype(MONO, 54)
        assert font.getlength(r) <= w - 150, f"baris terlalu panjang: {r}"
        d.text((84, y), r, font=font, fill=(44, 42, 50))
        y += 94
    im.save(OUT / f"{name}.jpg", quality=93)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "prototype/highjump_1947/film/build/src/earth.jpg", OUT / "earth.jpg")
    rng = np.random.default_rng(1921)
    stamp("verified", "VERIFIED", (28, 96, 52), rng)
    stamp("claim", "CLAIM", (170, 30, 24), rng)
    stamp("open", "UNPROVEN", (176, 92, 12), rng)
    for sid, (title, rows, _, _) in CARDS.items():
        card(sid, title, rows, rng)
    print(len(CARDS), "kartu")


if __name__ == "__main__":
    main()
