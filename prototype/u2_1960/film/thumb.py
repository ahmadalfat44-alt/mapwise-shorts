"""Thumbnail 1280x720: foto asli Powers di Senat dan teks besar."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "renders/u2/src"
W, H = 1280, 720
im = Image.open(SRC / "senate.jpg").convert("L")
w, h = im.size
s = 1.0
crop = im.crop((0, int(h * .1), w, int(h * .1) + int(w * .82)))
photo = crop.resize((900, int(900 * .82)), Image.LANCZOS).crop((0, 0, 900, H))
a = np.array(photo).astype(np.float32) / 255
a = np.clip((a - .06) * 1.25, 0, 1) ** 1.1
rgb = np.stack([a * 1.04, a * .99, a * .90], -1)
canvas = np.zeros((H, W, 3), np.float32) + np.array([.035, .04, .055])
x0 = W - 900
mask = np.clip((np.arange(900) - 0) / 260, 0, 1)[None, :, None] ** 1.3
canvas[:, x0:] = canvas[:, x0:] * (1 - mask) + rgb * mask
out = Image.fromarray((canvas.clip(0, 1) * 255).astype(np.uint8))
d = ImageDraw.Draw(out)
F = lambda n, z: ImageFont.truetype(str(ROOT / f"assets/fonts/{n}.ttf"), z)      # noqa: E731
sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sd = ImageDraw.Draw(sh)
rows = [("HE WAS", 150, "#ffffff"), ("NOT", 150, "#ffffff"), ("DEAD", 200, "#ffc24a")]
y = 104
pos = []
for t, z, c in rows:
    pos.append((t, z, c, y))
    sd.text((44, y), t, font=F("Inter-Black", z), fill=(0, 0, 0, 255), stroke_width=16, stroke_fill=(0, 0, 0, 255))
    y += int(z * .98)
out.paste(sh.filter(ImageFilter.GaussianBlur(10)), (0, 0), sh.filter(ImageFilter.GaussianBlur(10)))
for t, z, c, yy in pos:
    d.text((44, yy), t, font=F("Inter-Black", z), fill=c, stroke_width=4, stroke_fill="#05070c")
out.save(ROOT / "renders/u2/thumbnail.jpg", quality=93)
