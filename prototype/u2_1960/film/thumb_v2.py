"""Thumbnail gaya baru (strategy/creative.md "Gambar awal"): Powers memegang model U-2 di Senat (foto arsip yang sama dengan film), latar dibuang;
globe Natural Earth dengan Sverdlovsk menyala merah dan jalur terbang dari Peshawar. python thumb_v2.py <keluaran.jpg>"""
import sys
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

F = Path(__file__).parent
sys.path.insert(0, str(F.parents[1] / "highjump_1947/film"))
import thumb as T      # noqa: E402

VIEW, SPOT = (430, 590, 680, 60.0, 44.0), (60.6, 56.8)

im = ImageEnhance.Color(T.globe(view=VIEW, base=(SPOT[0], SPOT[1] - .5))).enhance(1.15)
tx, ty = T.project(*SPOT, VIEW)
im = T.glow(im, lambda d: (T.route(d, T.project(71.5, 34.0, VIEW), (tx, ty), 90, 12), T.rings(d, tx, ty)))
man = Image.open(F / "build/thumb_powers.png")
man = man.resize((round(man.width * 690 / man.height), 690), Image.LANCZOS)
a = man.getchannel("A")
g = ImageEnhance.Contrast(man.convert("L")).enhance(1.1)
man = Image.merge("RGB", [g.point(lambda v, k=k: min(255, int(v * k))) for k in (1.04, 1.0, .95)])
pos = (T.W - man.width + 40, T.H - man.height)
halo = Image.new("L", (T.W, T.H))
halo.paste(a, pos)
im.paste((150, 195, 255), (0, 0), halo.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(13)).point(lambda v: int(v * .85)))
im.paste(man, pos, a)
T.words(im, [("HE WAS", 130, "#ffffff", 30), ("ALIVE", 180, "#ffd21f", 180)], 40)
im.save(sys.argv[1], quality=93)
