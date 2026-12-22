# SPDX-License-Identifier: GPL-3.0-or-later
"""Unduh data bebas pakai dan siapkan tekstur di blender3d/cache (sekali, lalu dari cache).

Globe: raster Natural Earth II (domain publik). Terrain: ubin elevasi Terrain Tiles di AWS (atribusi wajib).
Awan dan bintang dibuat dengan kode, bukan citra nyata.
"""
import io
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import scene_spec as sp

CACHE = Path(__file__).resolve().parent / "cache"
NE2 = "https://naturalearth.s3.amazonaws.com/10m_raster/NE2_LR_LC_SR_W.zip"
DEM = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
Image.MAX_IMAGE_PIXELS = None


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return r.read()
        except OSError:
            if i == tries - 1:
                raise


def fbm(rng, w, h, octaves, base):
    """Noise berlapis yang menyambung di tepi kiri dan kanan."""
    out, amp = np.zeros((h, w), np.float32), 1.0
    for o in range(octaves):
        gw, gh = base * 2 ** (o + 1), base * 2 ** o
        g = rng.random((gh + 1, gw), dtype=np.float32)
        g = np.hstack([g[:, -2:], g, g[:, :2]])
        s = w / gw
        im = Image.fromarray(g).resize((w, h), Image.BICUBIC, box=(2, 0, gw + 2, gh + 1)) if s >= 1 else None
        if im is None:
            break
        out += np.asarray(im) * amp
        amp *= 0.55
    return (out - out.min()) / (out.max() - out.min())


def save(arr, path, **k):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(path, **k)


def globe():
    CACHE.mkdir(exist_ok=True)
    earth, clouds, stars, ocean = (CACHE / n for n in ("earth.jpg", "clouds.png", "stars.png", "ocean.png"))
    if not (earth.exists() and ocean.exists()):
        z = zipfile.ZipFile(io.BytesIO(get(NE2)))
        im = Image.open(io.BytesIO(z.read("NE2_LR_LC_SR_W.tif"))).convert("RGB").resize((8192, 4096), Image.LANCZOS)
        a = np.asarray(im).astype(np.int16)
        sea = np.clip((a[..., 2] - a[..., 0] - 5) * 10, 0, 255)      # laut: biru jauh di atas merah
        save(sea, ocean)
        im.save(earth, quality=94)
    rng = np.random.default_rng(3)
    w, h = 4096, 2048
    if not clouds.exists():
        a, b, n = fbm(rng, w, h, 4, 4), fbm(rng, w, h, 4, 4), fbm(rng, w, h, 8, 8)
        yy, xx = np.mgrid[0:h, 0:w]
        c = n[np.clip(yy + (b - .5) * 220, 0, h - 1).astype(int), ((xx + (a - .5) * 420) % w).astype(int)]
        fade = np.clip(np.minimum(yy, h - 1 - yy) / (h * .08), 0, 1)  # kutub: hindari tekstur terjepit
        save(np.clip((c - .54) / .26, 0, 1) ** 1.3 * fade * 225, clouds)
    if not stars.exists():
        s = np.zeros((h, w), np.float32)
        k = 5000
        y = (np.arccos(1 - 2 * rng.random(k)) / np.pi * (h - 1)).astype(int)
        s[y, rng.integers(0, w, k)] = rng.random(k) ** 5 * 255
        save(s, stars)


def terrain(s):
    """Kembalikan (elevasi meter, x0, y0): mosaik ubin mengelilingi center."""
    z, k = s["zoom"], s["tiles"]
    cx, cy = sp.tile_xy(*s["center"], z)
    x0, y0 = round(cx - k / 2), round(cy - k / 2)
    d = CACHE / "dem"
    d.mkdir(parents=True, exist_ok=True)

    def one(xy):
        p = d / f"{z}-{xy[0]}-{xy[1]}.png"
        if not p.exists():
            p.write_bytes(get(DEM.format(z=z, x=xy[0] % 2 ** z, y=xy[1])))
        a = np.asarray(Image.open(p).convert("RGB")).astype(np.float32)
        return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768

    xy = [(x0 + i, y0 + j) for j in range(k) for i in range(k)]
    with ThreadPoolExecutor(8) as ex:
        t = list(ex.map(one, xy))
    return np.vstack([np.hstack(t[j * k:j * k + k]) for j in range(k)]), x0, y0


def terrain_albedo(h, m_px, snowline, path, up=3):
    """Warna dari ketinggian dan kemiringan, detail halus dari noise. Ini warna buatan, bukan citra satelit."""
    rng = np.random.default_rng(5)
    n = h.shape[0] * up
    big = np.asarray(Image.fromarray(h).resize((n, n), Image.BICUBIC))
    a, d = fbm(rng, n, n, 8, 12), fbm(rng, n, n, 5, 96)
    fine = fbm(rng, n, n, 4, 288)
    rough = big + (d - .5) * 90 + (fine - .5) * 45         # tonjolan batu di bawah resolusi data, hanya untuk warna
    gy, gx = np.gradient(rough, m_px / up)
    flat = 1 / np.sqrt(1 + gx ** 2 + gy ** 2)
    snow = np.clip((big + (a - .5) * 1600 + (d - .5) * 700 - snowline) / 350, 0, 1) * np.clip((flat - .5) / .13, 0, 1)
    snow = snow[..., None]
    band = .5 + .5 * np.sin((big + (a - .5) * 260) / 34)   # lapisan batu mendatar
    tone = (.45 + .55 * d + .35 * fine + .22 * band)[..., None]
    rock = np.array([50, 43, 38]) * tone + np.clip((snowline - 500 - big) / 1500, 0, 1)[..., None] * np.array([12, 14, 3])
    white = np.array([226, 231, 240]) * (.9 + .1 * fine[..., None])
    save(rock * (1 - snow) + white * snow, path, quality=94)


if __name__ == "__main__":
    import sys
    for f in sys.argv[1:]:
        spec = sp.load(f)
        globe() if spec["template"] == "globe" else terrain(spec)
        print("tekstur siap:", spec["id"])
