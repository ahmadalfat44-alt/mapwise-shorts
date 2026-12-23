"""Siapkan citra satelit dan garis pulau untuk tour.js (Pulau Wrangel, L005).

Sumber: Sentinel-2 L2A Collection 1 di AWS Open Data (atribusi: "contains modified Copernicus Sentinel data")
dan Natural Earth (domain publik). Pakai: python geo3d/prepare_wrangel.py   (butuh numpy, pillow, shapely, rasterio)
Hasil: geo3d/cache/wrangel.json, wrangel_w.png, wrangel_e.png (citra dipotong di garis bujur 180).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import rasterio
import shapely.geometry as G
import shapely.ops as O
from PIL import Image, ImageFilter
from rasterio import features
from rasterio.enums import Resampling
from rasterio.fill import fillnodata
from rasterio.transform import from_bounds
from rasterio.vrt import WarpedVRT

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prepare_tiles import CACHE, countries  # noqa: E402

BUCKET = "https://e84-earth-search-sentinel-data.s3.us-west-2.amazonaws.com/sentinel-2-c1-l2a"
SCENES = [  # urutan = prioritas; dipilih yang awannya sedikit, musim panas
    "S2A_T01WDV_20190818T002610_L2A", "S2A_T01WDV_20240831T235613_L2A", "S2A_T60WWD_20240831T002604_L2A",
    "S2A_T01WDU_20200816T000617_L2A", "S2A_T01WDU_20200717T000615_L2A", "S2A_T60WWE_20190818T002610_L2A",
    "S2A_T01WCU_20240825T000608_L2A", "S2A_T01WCV_20190818T002610_L2A",
]
LON0, LON1, LAT0, LAT1 = 178.45, 182.75, 70.72, 71.68
R = 6378137
CRS = "+proj=merc +lon_0=180 +R=6378137 +units=m +no_defs"


def merc_x(lon):
    return R * np.radians(np.asarray(lon) - 180)


def merc_y(lat):
    return R * np.arcsinh(np.tan(np.radians(lat)))


def island():
    """Garis Pulau Wrangel dengan bujur 180..183 (tidak terbelah di garis tanggal)."""
    polys = []
    for code, rings in countries():
        for r in rings if code == "RUS" else []:
            x, y = r[:, 0].mean(), r[:, 1].mean()
            if 70.5 < y < 72 and (x > 178 or x < -176):
                q = r.copy()
                q[q[:, 0] < 0, 0] += 360
                polys.append(G.Polygon(q).buffer(0.001))
    return max(getattr(u := O.unary_union(polys), "geoms", [u]), key=lambda p: p.area)


def crete():
    rings = [G.Polygon(r) for code, rs in countries() if code == "GRC" for r in rs
             if 34.7 < r[:, 1].mean() < 35.8 and 23 < r[:, 0].mean() < 26.5]
    return max(rings, key=lambda p: p.area)


def mosaic(land, transform, w, h):
    out = np.zeros((h, w, 3), np.uint8)
    idx = np.full((h, w), 255, np.uint8)

    def read(url, level, bands, how):
        with rasterio.open("/vsicurl/" + url, overview_level=level) as src, WarpedVRT(
                src, crs=CRS, transform=transform, width=w, height=h, resampling=how, src_nodata=0, nodata=0) as v:
            return v.read(bands)

    for i, name in enumerate(SCENES):
        _, tile, date, _ = name.split("_")
        base = f"{BUCKET}/{int(tile[1:3])}/{tile[3]}/{tile[4:]}/{date[:4]}/{int(date[4:6])}/{name}"
        scl = read(base + "/SCL.tif", 0, 1, Resampling.nearest)
        rgb = read(base + "/TCI.tif", 1, [1, 2, 3], Resampling.bilinear)
        ok = ~np.isin(scl, [0, 1, 3, 8, 9, 10]) & (idx == 255) & (rgb.max(0) > 0)   # buang awan dan bayangan
        out[ok] = np.moveaxis(rgb, 0, -1)[ok]
        idx[ok] = i
        print(name, int((ok & land).sum()), flush=True)

    # samakan warna antar adegan memakai piksel tanah (tanpa salju dan bayangan)
    im = out.astype(np.float32)
    lum = im.mean(2)
    soil = land & (idx != 255) & (lum > 30) & (lum < 120)
    target = np.median(im[soil][::7], 0)
    for i in np.unique(idx[land & (idx != 255)]):
        m = idx == i
        s = m & soil
        if s.sum() >= 2000:
            gain = np.clip(target / np.median(im[s][::3], 0), 0.65, 1.6)
            im[m] *= 1 + (gain - 1) * 0.9
    out = np.clip(im, 0, 255).astype(np.uint8)
    for b in range(3):                                                             # tambal lubang kecil bekas awan
        out[..., b] = fillnodata(out[..., b].copy(), mask=~(land & (idx == 255)), max_search_distance=120)
    return out


def main():
    CACHE.mkdir(exist_ok=True)
    isl = island()
    w = 4096
    h = round(w * (merc_y(LAT1) - merc_y(LAT0)) / (merc_x(LON1) - merc_x(LON0)))
    transform = from_bounds(float(merc_x(LON0)), float(merc_y(LAT0)), float(merc_x(LON1)), float(merc_y(LAT1)), w, h)
    projected = G.Polygon(np.column_stack([merc_x(isl.exterior.coords.xy[0]), merc_y(isl.exterior.coords.xy[1])]))
    land = features.rasterize([(projected, 1)], out_shape=(h, w), transform=transform).astype(bool)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_MAX_RETRY=4):
        rgb = mosaic(land, transform, w, h)

    alpha = (Image.fromarray((land * 255).astype(np.uint8)).resize((w // 4, h // 4))
             .filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(5)).resize((w, h), Image.BILINEAR))
    img = Image.fromarray(rgb).filter(ImageFilter.UnsharpMask(2, 60, 2)).convert("RGBA")
    img.putalpha(alpha)
    cut = round(w * (180 - LON0) / (LON1 - LON0))
    img.crop((0, 0, cut, h)).save(CACHE / "wrangel_w.png")
    img.crop((cut, 0, w, h)).save(CACHE / "wrangel_e.png")

    other = crete()
    cx, cy = other.centroid.x, other.centroid.y
    rel = [[round((x - cx) * 111195 * math.cos(math.radians(y))), round((y - cy) * 111195)]   # meter dari pusat
           for x, y in other.simplify(0.006).exterior.coords]
    (CACHE / "wrangel.json").write_text(json.dumps({
        "outline": [[round(x, 4), round(y, 4)] for x, y in isl.simplify(0.006).exterior.coords],
        "center": [isl.centroid.x, isl.centroid.y], "crete": rel, "bounds": [LON0, LAT0, LON1, LAT1]}))


if __name__ == "__main__":
    main()
