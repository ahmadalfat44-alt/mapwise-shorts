"""Siapkan tekstur film dari arsip asli: dokumen, foto (dengan peta kedalaman), dan kartu klaim.
/tmp/v/bin/python prototype/u2_1960/film/assets.py <folder arsip>   -> renders/u2/src/"""
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
ARC, OUT = Path(sys.argv[1]), ROOT / "renders/u2/src"
OUT.mkdir(parents=True, exist_ok=True)


def save(name, img, q=93):
    Image.fromarray(img).save(OUT / f"{name}.jpg", quality=q)


def docs():
    for name, pdf, page in [("cover", "5-2-60-cover-plan", 1), ("release", "5-5-60-nasa-release", 1), ("release2", "5-5-60-nasa-release", 2),
                            ("statement", "5-11-60-statement-by-president", 1)]:
        subprocess.run(["pdftoppm", "-r", "300", "-f", str(page), "-l", str(page), "-singlefile", "-png", ARC / f"{pdf}.pdf", OUT / name], check=True)
        im = Image.open(OUT / f"{name}.png").convert("RGB")
        im.thumbnail((2048, 2650))
        im.save(OUT / f"{name}.jpg", quality=93)
        (OUT / f"{name}.png").unlink()
        print(name, im.size)
    Image.open(ARC / "goodpaster.jpg").convert("RGB").resize((1920, 2521), Image.LANCZOS).save(OUT / "memo.jpg", quality=93)


def figure(img, rect, it=5):
    """Masker subjek depan (GrabCut) dari kotak x0,y0,x1,y1 (pecahan)."""
    small = cv2.resize(img, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    h, w = small.shape[:2]
    m = np.zeros((h, w), np.uint8)
    x0, y0, x1, y1 = (int(a * b) for a, b in zip(rect, (w, h, w, h)))
    cv2.grabCut(small, m, (x0, y0, x1 - x0, y1 - y0), np.zeros((1, 65)), np.zeros((1, 65)), it, cv2.GC_INIT_WITH_RECT)
    f = np.isin(m, (1, 3)).astype(np.uint8)
    f = cv2.morphologyEx(f, cv2.MORPH_CLOSE, np.ones((9, 9)))
    f = cv2.morphologyEx(f, cv2.MORPH_OPEN, np.ones((7, 7)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(f)
    keep = [i for i in range(1, n) if st[i, 4] > .01 * h * w]
    return cv2.resize(np.isin(lab, keep).astype(np.float32), img.shape[1::-1])


def polygon(shape, pts):
    m = np.zeros(shape[:2], np.uint8)
    cv2.fillPoly(m, [np.array([(x * shape[1], y * shape[0]) for x, y in pts], np.int32)], 1)
    return m.astype(np.float32)


KELLY = [(.04, .97), (.06, .7), (.13, .5), (.27, .44), (.27, .3), (.31, .23), (.38, .24), (.4, .32), (.4, .46), (.46, .5), (.51, .75), (.5, .9), (.3, .97)]
GARY = [(.55, .85), (.58, .56), (.62, .5), (.59, .4), (.6, .25), (.66, .2), (.73, .24), (.75, .36), (.83, .46), (.85, .62), (.83, .88)]
IKE = [(.1, 1), (.18, .92), (.32, .82), (.31, .66), (.25, .56), (.26, .44), (.29, .3), (.33, .15), (.42, .08), (.58, .08), (.68, .15), (.73, .3), (.75, .46), (.72, .58), (.66, .72), (.63, .84), (.78, .95), (.82, 1)]
ABEL = [(0, 1), (.02, .7), (.12, .6), (.3, .53), (.2, .4), (.17, .24), (.24, .06), (.35, 0), (.62, 0), (.74, .1), (.77, .28), (.72, .42), (.68, .55), (.9, .66), (1, .78), (1, 1)]
FULL = lambda pts: [((x - .03) / .95, (y - .3) / .56) for x, y in pts]      # noqa: E731  koordinat foto penuh -> potongan
FGP = FULL([(.3, .86), (.36, .72), (.28, .62), (.33, .57), (.44, .53), (.42, .46), (.42, .38), (.47, .345), (.57, .343), (.65, .38), (.66, .47), (.61, .52),
            (.63, .55), (.8, .6), (.86, .7), (.89, .86)])
MODEL = FULL([(.03, .645), (.3, .625), (.22, .575), (.3, .5), (.33, .56), (.41, .56), (.36, .58), (.4, .62), (.71, .615), (.71, .635), (.42, .665), (.42, .77), (.33, .68), (.03, .672)])
HULL = [(0, 1), (0, .45), (.03, .36), (.2, .29), (.5, .28), (.6, .2), (.66, .12), (.78, .16), (.9, .48), (.88, .62), (1, .7), (1, 1)]


def photo(name, src, crop, layers, ground=None, up=1):
    """Potong foto dan buat peta kedalaman: lantai miring + subjek. Isi foto tidak diubah."""
    im = np.array(Image.open(ARC / src).convert("RGB"))
    h, w = im.shape[:2]
    x0, y0, x1, y1 = (int(a * b) for a, b in zip(crop, (w, h, w, h)))
    im = im[y0:y1, x0:x1]
    if up > 1:
        im = cv2.resize(im, None, fx=up, fy=up, interpolation=cv2.INTER_LANCZOS4)
    h, w = im.shape[:2]
    d = np.zeros((h, w), np.float32)
    if ground:
        a, z = ground
        d = np.repeat((np.clip((np.linspace(0, 1, h) - a) / (1 - a), 0, 1) * z).astype(np.float32)[:, None], w, 1)
    for rect, depth in layers:
        d = np.maximum(d, (polygon(im.shape, rect) if isinstance(rect, list) else figure(im, rect)) * depth)
    k = max(3, w // 90) | 1
    d = cv2.dilate(d, np.ones((k, k)))
    d = cv2.GaussianBlur(d, (0, 0), w / 160)
    save(name, im)
    Image.fromarray((d * 255).clip(0, 255).astype(np.uint8)).save(OUT / f"{name}_d.png")
    print(name, im.shape)


def cards():
    mono = "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"
    rng = np.random.default_rng(3)
    items = [("c1", "DOCUMENTED", (28, 96, 52), "THE FALSE WEATHER STORY", ["Cover plan, 2 May 1960", "NASA press release, 5 May 1960", "President's statement, 11 May 1960"]),
             ("c2", "DOCUMENTED", (28, 96, 52), "BROUGHT DOWN BY A MISSILE", ["CIA history of the U-2 program:", "a near miss disabled the aircraft.", "The salvo also hit a Soviet fighter."]),
             ("c3", "DISPUTED", (176, 92, 12), "HOW HIGH WAS HE?", ["Powers: at about 70,500 feet", "NSA report: had come down lower", "Board of inquiry: kept its findings"]),
             ("c4", "UNPROVEN", (170, 30, 24), "FLIPPED BY A JET'S WAKE", ["Claimed in 1996 by Soviet pilot", "Igor Mentyukov.", "No public evidence confirms it."])]
    for name, stamp, col, title, rows in items:
        w, h = 1500, 900
        base = np.array([232, 222, 198], np.float32) + cv2.GaussianBlur(rng.normal(0, 1, (h, w, 1)).astype(np.float32), (0, 0), 14)[..., None] * 60 + rng.normal(0, 3, (h, w, 1))
        im = Image.fromarray(base.clip(0, 255).astype(np.uint8))
        dr = ImageDraw.Draw(im)
        dr.line([(70, 236), (w - 70, 236)], fill=(178, 62, 52), width=4)
        for i in range(5):
            dr.line([(70, 330 + i * 100), (w - 70, 330 + i * 100)], fill=(168, 178, 190), width=2)
        dr.text((84, 134), title, font=ImageFont.truetype(mono, 76), fill=(28, 26, 30))
        for i, r in enumerate(rows):
            dr.text((84, 268 + i * 100), r, font=ImageFont.truetype(mono, 52), fill=(44, 42, 50))
        f = ImageFont.truetype(str(ROOT / "assets/fonts/Inter-Black.ttf"), 92)
        tw = int(dr.textlength(stamp, font=f))
        st = Image.new("RGBA", (tw + 90, 160), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([6, 6, tw + 83, 153], 16, outline=col + (235,), width=10)
        sd.text((45, 22), stamp, font=f, fill=col + (235,))
        a = np.array(st)
        a[..., 3] = (a[..., 3] * np.clip(.72 + cv2.GaussianBlur(rng.normal(0, 1, a.shape[:2]).astype(np.float32), (0, 0), 2) * 2.2, .25, 1)).astype(np.uint8)
        Image.fromarray(a).rotate(5, expand=True, resample=Image.BICUBIC).save(OUT / f"{name}_stamp.png")
        im.save(OUT / f"{name}.jpg", quality=93)


if __name__ == "__main__":
    if sys.argv[2:] == ["cards"]:
        raise SystemExit(cards())
    docs()
    photo("article", "article.jpg", (0, .12, 1, .86), [((.05, .3, .97, .62), .5)], (.52, .75))
    photo("kelly", "kelly.jpg", (0, .06, 1, .99), [(KELLY, .75), (GARY, .7)], None)
    photo("ike", "ike.jpg", (0, .0, 1, .62), [(IKE, .7)], None)
    photo("nasa", "nasa.jpg", (0, .1, 1, .84), [((.1, .27, .9, .56), .45)], (.46, .8))
    photo("wreck", "wreck.jpg", (0, 0, 1, 1), [(HULL, .45), ((.62, .58, .87, .96), .8)], (.3, .6))
    photo("khru", "khru_paris.jpg", (0, 0, 1, .92), [], None)
    photo("trial", "trial.jpg", (.16, .18, .85, .72), [], (.45, .6), 2)
    photo("sa2", "sa2.jpg", (0, .13, 1, 1), [((.1, .02, .99, .86), .5)], (.6, .6))
    g = np.array(Image.open(OUT / "sa2.jpg").convert("L").convert("RGB"))
    save("sa2", g)
    photo("abel", "abel.jpg", (0.01, .01, .54, .99), [(ABEL, .6)], None, 2)
    photo("senate", "senate.jpg", (.03, .3, .98, .86), [(FGP, .6), (MODEL, .8)], None, 1.6)
    cards()
