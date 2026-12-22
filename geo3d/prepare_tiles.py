"""Siapkan dasar peta gelap untuk geo3d: raster Natural Earth II (domain publik) -> ubin Mercator z0-6.

Daratan dan laut diberi grading terpisah (masker dari poligon Natural Earth 10m di repo).
Pakai: python geo3d/prepare_tiles.py            hasil: geo3d/cache/base/{z}/{x}/{y}.jpg (sekali saja, lalu cache)
Juga menulis geo3d/cache/ussr.json: gabungan 15 negara penerus Uni Soviet.
"""
import io
import json
import struct
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache"
NE = HERE.parent / "assets/data/natural_earth_10m/ne_10m_admin_0_countries"
URL = "https://naturalearth.s3.amazonaws.com/10m_raster/NE2_LR_LC_SR_W.zip"
TIF = CACHE / "NE2_LR_LC_SR_W.tif"
Z = 6
N = 256 * 2 ** Z
USSR = {"RUS", "UKR", "BLR", "KAZ", "UZB", "TKM", "KGZ", "TJK", "GEO", "ARM", "AZE", "LTU", "LVA", "EST", "MDA"}


def countries():
    """[(ADM0_A3, [ring lon/lat])] dari shapefile, tanpa dependensi tambahan."""
    d = NE.with_suffix(".dbf").read_bytes()
    n, head, rec = struct.unpack("<IHH", d[4:12])
    off, p, pos = 1, 32, None
    while d[p] != 13:
        if d[p:p + 11].split(b"\0")[0] == b"ADM0_A3":
            pos = (off, d[p + 16])
        off += d[p + 16]
        p += 32
    codes = [d[head + i * rec + pos[0]:][:pos[1]].decode().strip() for i in range(n)]
    s, p, i = NE.with_suffix(".shp").read_bytes(), 100, 0
    while p < len(s):
        size = struct.unpack(">i", s[p + 4:p + 8])[0] * 2
        r = s[p + 8:p + 8 + size]
        parts, pts = struct.unpack("<ii", r[36:44])
        idx = list(struct.unpack(f"<{parts}i", r[44:44 + 4 * parts])) + [pts]
        xy = np.frombuffer(r, "<f8", pts * 2, 44 + 4 * parts).reshape(-1, 2)
        yield codes[i], [xy[a:b] for a, b in zip(idx, idx[1:])]
        p += 8 + size
        i += 1


def merc(xy, n):
    lat = np.radians(np.clip(xy[:, 1], -85.05, 85.05))
    return np.column_stack([(xy[:, 0] + 180) / 360 * n, (1 - np.arcsinh(np.tan(lat)) / np.pi) / 2 * n])


def ussr():
    from shapely.geometry import MultiPolygon, Polygon, mapping
    from shapely.ops import unary_union
    polys = [Polygon(r).buffer(0) for c, rings in countries() if c in USSR for r in rings]
    u = unary_union(polys).buffer(0.02).buffer(-0.02).simplify(0.01)
    keep = [Polygon(g.exterior) for g in getattr(u, "geoms", [u]) if g.area > 0.05]   # tanpa lubang (danau) & pulau kecil
    (CACHE / "ussr.json").write_text(json.dumps({"type": "Feature", "properties": {}, "geometry": mapping(MultiPolygon(keep))}))


def main():
    CACHE.mkdir(exist_ok=True)
    ussr()
    if not TIF.exists():
        with urllib.request.urlopen(URL, timeout=600) as r:
            zipfile.ZipFile(io.BytesIO(r.read())).extract(TIF.name, CACHE)
    Image.MAX_IMAGE_PIXELS = None
    src = np.asarray(Image.open(TIF).convert("RGB"))
    h, w = src.shape[:2]
    mask = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(mask)
    for _, rings in countries():
        for r in rings:
            d.polygon([tuple(p) for p in merc(r, N)], fill=255)
    y = np.arange(N) + 0.5
    lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * y / N))))
    ys = np.clip(((90 - lat) / 180 * h).astype(int), 0, h - 1)
    xs = np.clip(((np.arange(N) + 0.5) / N * w).astype(int), 0, w - 1)
    out = np.empty((N, N, 3), np.uint8)
    m = np.asarray(mask)
    for a in range(0, N, 1024):
        px = src[ys[a:a + 1024]][:, xs].astype(np.float32) / 255
        lum = px @ np.array([0.30, 0.59, 0.11], np.float32)
        c = np.clip((lum - 0.45) / 0.5, 0, 1)[..., None]
        warm = (px - lum[..., None]) * 1.5
        land = np.array([0.050, 0.060, 0.070]) + c ** 1.7 * np.array([0.40, 0.385, 0.35]) + warm * 0.40
        s = np.clip((lum - 0.55) / 0.4, 0, 1)[..., None]
        sea = np.array([0.010, 0.026, 0.050]) + s ** 1.5 * np.array([0.030, 0.085, 0.135])
        k = (m[a:a + 1024] / 255.0)[..., None]
        out[a:a + 1024] = np.clip((land * k + sea * (1 - k)) * 255, 0, 255).astype(np.uint8)
    im = Image.fromarray(out)
    for z in range(Z, -1, -1):
        n = 2 ** z
        if im.width != 256 * n:
            im = im.resize((256 * n, 256 * n), Image.BOX)
        for i in range(n):
            (CACHE / f"base/{z}/{i}").mkdir(parents=True, exist_ok=True)
            for j in range(n):
                im.crop((i * 256, j * 256, i * 256 + 256, j * 256 + 256)).save(CACHE / f"base/{z}/{i}/{j}.jpg", quality=92)
    print("selesai:", CACHE / "base")


if __name__ == "__main__":
    main()
