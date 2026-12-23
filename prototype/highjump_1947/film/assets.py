"""Tekstur film L004: foto arsip berkedalaman, kartu bukti, tekstur globe.
/tmp/v/bin/python prototype/highjump_1947/film/assets.py <folder arsip> <folder cache blender>   -> renders/hj/src/"""
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
ARC, OUT = Path(sys.argv[1]), ROOT / "renders/hj/src"
OUT.mkdir(parents=True, exist_ok=True)
MONO = "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"
BLACK = str(ROOT / "assets/fonts/Inter-Black.ttf")


def photo(name, crop, layers=(), ground=None, up=1.0):
    """Potong foto dan buat peta kedalaman: tanah miring + poligon subjek (pecahan potongan). Isi foto tidak diubah."""
    im = np.array(Image.open(ARC / f"{name}.jpg").convert("RGB"))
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
    for pts, z in layers:
        m = np.zeros((h, w), np.uint8)
        cv2.fillPoly(m, [np.array([(x * w, y * h) for x, y in pts], np.int32)], 1)
        d = np.maximum(d, m.astype(np.float32) * z)
    d = cv2.GaussianBlur(d, (0, 0), w / 110)
    Image.fromarray(im).save(OUT / f"{name}.jpg", quality=93)
    Image.fromarray((d * 255).clip(0, 255).astype(np.uint8)).save(OUT / f"{name}_d.png")
    print(name, im.shape)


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


def card(name, title, rows, rng, size=(1500, 900), ts=76, rs=52):
    w, h = size
    base = np.array([232, 222, 198], np.float32) + cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 14)[..., None] * 60 + rng.normal(0, 3, (h, w, 1))
    im = Image.fromarray(base.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    y = 110
    for t in title.split("\n"):
        d.text((84, y), t, font=ImageFont.truetype(MONO, ts), fill=(28, 26, 30))
        y += int(ts * 1.2)
    d.line([(70, y + 16), (w - 70, y + 16)], fill=(178, 62, 52), width=4)
    y += 52
    for r in rows:
        d.text((84, y), r, font=ImageFont.truetype(MONO, rs), fill=(44, 42, 50))
        y += int(rs * 1.75)
    im.save(OUT / f"{name}.jpg", quality=93)


def cards():
    rng = np.random.default_rng(1947)
    green, red, amber = (28, 96, 52), (170, 30, 24), (176, 92, 12)
    stamp("verified", "VERIFIED", green, rng)
    stamp("claim", "CLAIM", red, rng)
    stamp("real", "REAL", green, rng)
    stamp("open", "UNEXPLAINED", amber, rng)
    card("orders", "THE MISSION'S STATED GOALS", ["Train men, test equipment.", "\"Consolidating and extending", "United States sovereignty over", "the largest practicable area of", "the Antarctic continent.\"", "", "Publicly denied as a goal."], rng, (1500, 1080))
    card("n1", "ENS. MAXWELL A.\nLOPEZ", ["Navigator", "30 December 1946"], rng, (1100, 700), 82, 50)
    card("n2", "WENDELL K.\nHENDERSIN", ["Radioman", "30 December 1946"], rng, (1100, 700), 82, 50)
    card("n3", "FREDERICK W.\nWILLIAMS", ["Flight engineer", "30 December 1946"], rng, (1100, 700), 82, 50)
    card("p1", "BUENOS AIRES\n16 JULY 1945", ["La Critica", "Claim: Hitler escaped", "to Antarctica."], rng)
    card("p2", "TORONTO\n18 JULY 1945", ["Toronto Daily Star", "Headline:", "\"Hitler's on Ice in Antarctic\""], rng)
    card("k1", "CLAIM 1", ["Byrd's fleet attacked", "a secret German base."], rng)
    card("k2", "CLAIM 2", ["Secret weapons shot", "down his men."], rng)
    card("k3", "CLAIM 3", ["Three atomic bombs", "destroyed it in 1958."], rng)
    card("r1", "THE SHIP", ["MS Schwabenland", "Queen Maud Land coast", "January to February 1939"], rng)
    card("r2", "THE SUBMARINES", ["U-530: 10 July 1945", "U-977: 17 August 1945", "Mar del Plata, Argentina"], rng)
    card("r3", "THE BOMBS", ["Operation Argus", "Three nuclear tests", "August to September 1958"], rng)
    card("b1", "WHAT BYRD SAID\n5 MARCH 1947", ["\"...planes flying over one", "or both poles.\""], rng)
    card("b2", "LATER VERSIONS", ["\"flying objects\"", "", "A mistranslation, or a", "deliberate change, says", "the 2007 study."], rng)


if __name__ == "__main__":
    shutil.copy(Path(sys.argv[2]) / "earth.jpg", OUT / "earth.jpg")
    cards()
    photo("ships", (.02, .02, .98, .97), [([(.36, .72), (.42, .62), (.6, .58), (.99, .63), (.98, .69), (.68, .75), (.44, .75)], .75), ([(.44, .4), (.47, .29), (.56, .29), (.58, .4), (.5, .43)], .35)], (.38, .85))
    photo("byrd", (0, .02, 1, .72), [([(.42, 1), (.43, .62), (.5, .4), (.46, .22), (.5, .05), (.6, .05), (.63, .2), (.75, .3), (.86, .5), (.93, .85), (.92, 1)], .7)])
    photo("camera", (0, .02, 1, .97), [([(.06, .97), (.07, .7), (.02, .55), (.05, .38), (.16, .33), (.2, .5), (.18, .94)], .85)], (.4, .6), 2)
    photo("little", (0, .06, 1, .98), [], (.1, .8))
    photo("pbm", (0, 0, 1, 1), [([(.36, .85), (.38, .7), (.48, .45), (.0, .33), (0, .24), (.45, .33), (.58, .15), (.64, .15), (.62, .34), (1, .4), (1, .5), (.74, .5), (.73, .65), (.62, .68), (.55, .52), (.47, .88)], .6)], None, 2)
    photo("sled", (0, .1, 1, 1), [([(.25, .36), (.3, .2), (.53, .22), (.54, .36)], .2), ([(.66, .37), (.7, .24), (.9, .24), (.91, .37)], .2)], (.36, .9), 2)
    if (ARC / "schwab.jpg").exists():
        photo("schwab", (0, 0, 1, .94), [], (.45, .5), 1.4)
