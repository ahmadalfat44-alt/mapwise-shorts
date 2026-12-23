"""Thumbnail 1280x720: bangkai pesawat (render Blender L004_wreck frame 130) dan teks besar. python thumb.py <keluaran.jpg>"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT, F = Path(__file__).resolve().parents[3], Path(__file__).parent
im = Image.open(F / "build/thumb_wreck.jpg").crop((110, 130, 1710, 1030)).resize((1280, 720), Image.LANCZOS)
im = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.18)).enhance(1.25)
font = lambda z: ImageFont.truetype(str(ROOT / "assets/fonts/Inter-Black.ttf"), z)      # noqa: E731
rows = [("13 DAYS", 172, "#ffc24a", 350), ("ON ICE", 150, "#ffffff", 502)]
sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
for t, z, c, y in rows:
    ImageDraw.Draw(sh).text((1240, y), t, font=font(z), anchor="ra", fill=(4, 8, 18, 255), stroke_width=16, stroke_fill=(4, 8, 18, 255))
sh = sh.filter(ImageFilter.GaussianBlur(12))
im.paste(sh, (0, 0), sh)
for t, z, c, y in rows:
    ImageDraw.Draw(im).text((1240, y), t, font=font(z), anchor="ra", fill=c, stroke_width=5, stroke_fill="#05070c")
im.save(sys.argv[1], quality=93)
