"""Thumbnail 1280x720: tokoh arsip di depan, globe Antarktika dengan daerah klaim menyala merah, 3 kata besar. python thumb.py <keluaran.jpg>
Byrd: foto U.S. Navy 1947 (domain publik), latar dibuang (build/thumb_byrd.png). Globe: Natural Earth (domain publik), dibuat dengan kode."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT, F = Path(__file__).resolve().parents[3], Path(__file__).parent
W, H = 1280, 720
VIEW = (500, 330, 800, -8.0, -58.0)      # pusat cakram bumi x/y, jari-jari (px), bujur/lintang yang menghadap kamera
BASE = (6.0, -72.5)                                      # Queen Maud Land: lokasi pangkalan menurut legenda (klaim)


def project(lon, lat, v=None):
    CX, CY, R, LON0, LAT0 = v or VIEW
    lo, la, l0, p0 = np.radians(lon), np.radians(lat), np.radians(LON0), np.radians(LAT0)
    return CX + R * np.cos(la) * np.sin(lo - l0), CY - R * (np.cos(p0) * np.sin(la) - np.sin(p0) * np.cos(la) * np.cos(lo - l0))


def globe(W=W, H=H, view=VIEW, base=BASE):
    CX, CY, R, LON0, LAT0 = view
    Image.MAX_IMAGE_PIXELS = None
    tex = np.asarray(Image.open(F / "build/src/earth.jpg").convert("RGB").resize((4096, 2048), Image.LANCZOS), np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    x, y = (xx - CX) / R, (CY - yy) / R
    rho = np.sqrt(x * x + y * y)
    z = np.sqrt(np.clip(1 - rho * rho, 0, 1))
    p0 = np.radians(LAT0)
    lat = np.arcsin(np.clip(z * np.sin(p0) + y * np.cos(p0), -1, 1))
    lon = np.radians(LON0) + np.arctan2(x, z * np.cos(p0) - y * np.sin(p0))
    c = tex[((90 - np.degrees(lat)) / 180 * 2047).astype(int).clip(0, 2047), ((np.degrees(lon) + 180) % 360 / 360 * 4095).astype(int)]
    light = np.clip(.35 + .85 * (z * .8 - x * .25 + y * .35), .2, 1.08)[..., None]
    c = np.clip((c - .35) * 1.25 + .35, 0, 1) * light
    d_lon = (np.degrees(lon) - base[0] + 180) % 360 - 180                  # daerah klaim menyala merah, tepinya lembut
    heat = np.exp(-((d_lon / 26) ** 4 + ((np.degrees(lat) - base[1] + 1.5) / 7.5) ** 4))[..., None]
    c = c * (1 - .72 * heat) + np.array([1.0, .08, .03]) * .72 * heat * (.55 + .6 * light)
    space = np.zeros_like(c) + np.array([.012, .02, .045])
    rng = np.random.default_rng(7)
    for sx, sy, b in zip(rng.integers(0, W, 260), rng.integers(0, H, 260), rng.random(260)):
        space[sy, sx] = b * .8
    glow = np.exp(-np.clip(rho - 1, 0, None) * 28)[..., None] * np.array([.12, .42, .85])
    edge = np.clip((1 - rho) * R, 0, 1)[..., None]
    rim = (np.clip((rho - .9) / .1, 0, 1) ** 2)[..., None] * np.array([.1, .35, .7]) * edge
    return Image.fromarray((np.clip((space + glow) * (1 - edge) + c * edge + rim, 0, 1) * 255).astype(np.uint8))


def glow(im, draw):
    fx = Image.new("RGB", im.size)
    draw(ImageDraw.Draw(fx))
    return ImageChops.screen(ImageChops.screen(im, fx.filter(ImageFilter.GaussianBlur(13))), fx)


def route(d, a, b, lift, n=17):
    ctrl = ((a[0] + b[0]) / 2, min(a[1], b[1]) - lift)
    for t in np.linspace(0, .93, n):
        x, y = ((1 - t) ** 2 * a[i] + 2 * (1 - t) * t * ctrl[i] + t * t * b[i] for i in (0, 1))
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(255, 205, 60))


def rings(d, x, y):
    for r, w in ((34, 11), (76, 8), (124, 5)):
        d.ellipse([x - r, y - r * .62, x + r, y + r * .62], outline=(255, 214, 70), width=w)


def words(im, rows, x=None):
    """rows: (teks, ukuran, warna, y). x=None: rata tengah."""
    font = lambda z: ImageFont.truetype(str(ROOT / "assets/fonts/Inter-Black.ttf"), z)      # noqa: E731
    at = lambda t, z: x if x is not None else (im.width - font(z).getlength(t)) / 2          # noqa: E731
    shadow = Image.new("L", im.size)
    for t, z, c, y in rows:
        ImageDraw.Draw(shadow).text((at(t, z), y), t, font=font(z), fill=255, stroke_width=22, stroke_fill=255)
    im.paste((3, 6, 14), (0, 0), shadow.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * .9)))
    for t, z, c, y in rows:
        ImageDraw.Draw(im).text((at(t, z), y), t, font=font(z), fill=c, stroke_width=10, stroke_fill="#060a14")
    return im


def short(kind):
    """Sampul 9:16 untuk Short. s1: bangkai pesawat (render 3D) dan Thurston Island. s2: ledakan 1958 dan pangkalan yang diklaim."""
    w, h = 1080, 1920
    if kind == "s1":
        view, spot = (540, 660, 1150, -92.0, -55.0), (-99.0, -72.0)
        im = ImageEnhance.Color(globe(w, h, view, spot)).enhance(1.2)
        tx, ty = project(*spot, view)
        im = glow(im, lambda d: (route(d, (110, 760), (tx, ty), 60), rings(d, tx, ty)))
        wr = Image.open(F / "build/thumb_wreck.jpg").convert("RGB")
        wr = wr.resize((round(wr.width * 860 / wr.height), 860), Image.LANCZOS)
        wr = ImageEnhance.Contrast(wr).enhance(1.15).crop((250, 0, 250 + w, 860))
        fade = Image.linear_gradient("L").resize((w, 860)).point(lambda v: min(255, v * 4))
        im.paste(wr, (0, h - 860), fade)
        rows = [("13 DAYS", 232, "#ffd21f", 190), ("ON ICE", 232, "#ffffff", 440)]
        words(im, rows)
        words(im, [("3D RECONSTRUCTION", 34, "#ffffff", 1850)], 40)
    else:
        view, spot = (560, 1130, 800, -6.0, -52.0), (2.0, -70.5)
        im = ImageEnhance.Color(globe(w, h, view, spot)).enhance(1.15)
        bx, by = project(-8.0, -50.0, view)
        tx, ty = project(*spot, view)
        burst = Image.new("RGB", (w, h))
        d = ImageDraw.Draw(burst)
        for r, c in ((230, (40, 120, 110)), (120, (150, 230, 200)), (55, (255, 255, 255))):
            d.ellipse([bx - r, by - r, bx + r, by + r], fill=c)
        im = ImageChops.screen(im, burst.filter(ImageFilter.GaussianBlur(45)))

        def marks(d):
            for k in range(16):
                a, r = k * np.pi / 8, 190 if k % 2 else 270
                d.line([bx + 60 * np.cos(a), by + 60 * np.sin(a), bx + r * np.cos(a), by + r * np.sin(a)], fill=(255, 245, 210), width=7)
            d.ellipse([bx - 40, by - 40, bx + 40, by + 40], fill=(255, 255, 255))
            route(d, (bx, by), (tx, ty), -10, 11)
            rings(d, tx, ty)
        im = glow(im, marks)
        words(im, [("SECRET", 232, "#ffffff", 190), ("NUKES", 268, "#ffd21f", 440)])
        words(im, [("1958", 130, "#ffffff", 1640)])
    return im


def main(out, kind=None):
    if kind:
        return short(kind).save(out, quality=93)
    im = ImageEnhance.Color(globe()).enhance(1.2)
    fx = Image.new("RGB", (W, H))                                           # garis titik dan cincin bercahaya
    d = ImageDraw.Draw(fx)
    tx, ty = project(*BASE)
    start = (60, 420)
    ctrl = ((start[0] + tx) / 2 - 40, min(start[1], ty) - 60)
    for i, t in enumerate(np.linspace(0, .93, 17)):
        px = (1 - t) ** 2 * start[0] + 2 * (1 - t) * t * ctrl[0] + t * t * tx
        py = (1 - t) ** 2 * start[1] + 2 * (1 - t) * t * ctrl[1] + t * t * ty
        d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(255, 205, 60))
    for r, w in ((26, 9), (58, 6), (94, 4)):
        d.ellipse([tx - r, ty - r * .62, tx + r, ty + r * .62], outline=(255, 214, 70), width=w)
    im = ImageChops.screen(ImageChops.screen(im, fx.filter(ImageFilter.GaussianBlur(11))), fx)

    man = Image.open(F / "build/thumb_byrd.png")
    s = 700 / man.height
    man = man.resize((round(man.width * s), 700), Image.LANCZOS)
    a = man.getchannel("A")
    tone = ImageEnhance.Contrast(man.convert("L")).enhance(1.12)
    tone = tone.point(lambda v: min(255, int(255 * (v / 255) ** .82)))
    man = Image.merge("RGB", [tone.point(lambda v: min(255, int(v * k))) for k in (1.04, 1.0, .95)])
    pos = (W - man.width + 46, H - man.height)
    halo = Image.new("L", (W, H))
    halo.paste(a, pos)
    im.paste((150, 195, 255), (0, 0), halo.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(13)).point(lambda v: int(v * .85)))
    im.paste(man, pos, a)

    font = lambda z: ImageFont.truetype(str(ROOT / "assets/fonts/Inter-Black.ttf"), z)      # noqa: E731
    rows = [("A SECRET", 108, "#ffffff", 22), ("BASE?", 184, "#ffd21f", 128)]
    shadow = Image.new("L", (W, H))
    for t, z, c, y in rows:
        ImageDraw.Draw(shadow).text((40, y), t, font=font(z), fill=255, stroke_width=20, stroke_fill=255)
    im.paste((3, 6, 14), (0, 0), shadow.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * .9)))
    for t, z, c, y in rows:
        ImageDraw.Draw(im).text((40, y), t, font=font(z), fill=c, stroke_width=9, stroke_fill="#060a14")
    im.save(out, quality=93)


if __name__ == "__main__":
    main(*sys.argv[1:3])
