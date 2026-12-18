"""Fakta geometri tambahan dari Natural Earth (dihitung sendiri, metode tercatat di facts.json).

straight_borders : porsi panjang perbatasan darat yang berupa garis lurus panjang.
enclaves         : negara yang seluruhnya dikelilingi satu negara lain (tanpa garis pantai).
fit_count        : berapa negara terkecil yang luas gabungannya masih lebih kecil dari satu negara besar.
"""
from functools import lru_cache

import geopandas as gpd
import numpy as np
from pyproj import CRS
from shapely.geometry import LineString, MultiLineString
from shapely.ops import linemerge

from ..paths import NE_DIR
from . import EQUAL_AREA, area_km2, world

NE10 = NE_DIR.parent / "natural_earth_10m" / "ne_10m_admin_0_countries.shp"
EXCLUDE_TYPES = ("Disputed", "Indeterminate")
SRC = "natural_earth"


@lru_cache(maxsize=1)
def world10() -> gpd.GeoDataFrame:
    return gpd.read_file(NE10).to_crs("EPSG:4326")


def _lines(geom):
    if geom.is_empty:
        return []
    if isinstance(geom, LineString):
        return [geom]
    if isinstance(geom, MultiLineString):
        return list(geom.geoms)
    if hasattr(geom, "geoms"):
        return [g for x in geom.geoms for g in _lines(x)]
    return []


def _shared_borders(gdf: gpd.GeoDataFrame, crs) -> list[LineString]:
    g = gdf.to_crs(crs).reset_index(drop=True)
    g["geometry"] = g.geometry.buffer(0)
    out = []
    for i, row in g.iterrows():
        for j in g.sindex.query(row.geometry, predicate="intersects"):
            if j <= i:
                continue
            inter = row.geometry.boundary.intersection(g.geometry.iloc[j].boundary)
            m = linemerge(_lines(inter)) if _lines(inter) else None
            if m is not None:
                out += _lines(m)
    return out


def _straight_share(lines, tol_m: float, min_len_m: float):
    total = straight = 0.0
    straight_segs = []
    for ln in lines:
        total += ln.length
        s = ln.simplify(tol_m, preserve_topology=False)
        c = list(s.coords)
        for a, b in zip(c, c[1:]):
            seg = LineString([a, b])
            if seg.length >= min_len_m:
                straight += seg.length
                straight_segs.append(seg)
    return total, straight, straight_segs


def straight_borders(fs, cfg):
    tol, min_len = float(cfg.get("tolerance_km", 1)) * 1000, float(cfg.get("min_segment_km", 50)) * 1000
    w = world10()
    fs.num("tol_km", tol / 1000, source=SRC, method="parameter metode: toleransi penyederhanaan Douglas-Peucker")
    fs.num("min_seg_km", min_len / 1000, source=SRC, method="parameter metode: panjang minimum ruas lurus")
    method = (f"perbatasan darat bersama antar fitur NE 1:10m dalam benua; garis disederhanakan Douglas-Peucker "
              f"toleransi {tol / 1000:g} km; 'lurus' = ruas hasil penyederhanaan >= {min_len / 1000:g} km "
              f"(menyimpang < {tol / 1000:g} km dari garis lurus), proyeksi LAEA per benua")
    for key, (cont, lon0, lat0) in cfg["continents"].items():
        crs = CRS.from_proj4(f"+proj=laea +lat_0={lat0} +lon_0={lon0} +datum=WGS84 +units=m +no_defs")
        lines = _shared_borders(w[w["CONTINENT"] == cont], crs)
        total, straight, segs = _straight_share(lines, tol, min_len)
        fs.num(f"{key}_border_km", total, scale=1000, decimals=0, unit="ribu km", source=SRC,
               method=f"total panjang perbatasan darat ({cont}); " + method)
        fs.num(f"{key}_straight_pct", straight / total * 100, decimals=0, unit="%", source=SRC, method=method)
        fs.extra[f"{key}_straight_lines"] = gpd.GeoSeries(segs, crs=crs).to_crs("EPSG:4326")


def enclaves(fs, cfg):
    w = world10()
    w = w[~w["TYPE"].isin(EXCLUDE_TYPES)].copy()
    d = w.dissolve(by="SOVEREIGNT")[["geometry"]].reset_index()
    d = d.to_crs(EQUAL_AREA)
    d["geometry"] = d.geometry.buffer(0)
    found = []
    for i, row in d.iterrows():
        idx = [j for j in d.sindex.query(row.geometry, predicate="intersects") if j != i]
        if len(idx) != 1:
            continue
        per = row.geometry.boundary.length
        shared = row.geometry.boundary.intersection(d.geometry.iloc[idx[0]].buffer(50)).length
        if per > 0 and shared / per > 0.99:   # >99% keliling berbatasan dengan satu negara = terkurung
            found.append((row["SOVEREIGNT"], d.loc[idx[0], "SOVEREIGNT"], float(row.geometry.area / 1e6)))
    found.sort(key=lambda x: -x[2])
    m = ("negara berdaulat NE 1:10m (tanpa wilayah sengketa) yang punya tepat 1 tetangga darat dan >99% "
         "kelilingnya berbatasan dengan tetangga itu (tanpa garis pantai)")
    fs.num("n_enclaved", len(found), source=SRC, method=m)
    for k, (name, host, a) in enumerate(found, 1):
        fs.text(f"enc{k}_name", name, source=SRC, method=m)
        fs.text(f"enc{k}_host", host, source=SRC, method=m)
        fs.num(f"enc{k}_km2_ne10", a, decimals=1, unit="km²", source=SRC, method=f"luas poligon NE 1:10m di {EQUAL_AREA}")
    fs.extra["enclaved"] = found
    areas = d.assign(a=d.geometry.area / 1e6).sort_values("a")
    fs.text("smallest_name", areas.iloc[0]["SOVEREIGNT"], source=SRC,
            method=f"negara berdaulat dengan poligon terkecil di NE 1:10m ({EQUAL_AREA})")
    # luas resmi dari World Bank (AG.SRF.TOTL.K2), cek silang dengan NE
    from .worldbank import fetch
    wb = fetch("AG.SRF.TOTL.K2")
    latest = {}
    for r in wb["rows"]:
        if r["value"] is not None:
            iso = r["countryiso3code"]
            if iso not in latest or int(r["date"]) > latest[iso][0]:
                latest[iso] = (int(r["date"]), float(r["value"]))
    for key, iso in cfg.get("wb_area", {}).items():
        yr, val = latest[iso]
        fs.num(f"{key}_km2", val, decimals=0, unit="km²", source="world_bank_wdi", accessed=wb["accessed"],
               method=f"WDI AG.SRF.TOTL.K2 (luas permukaan), tahun {yr}")
    for r in cfg.get("ratios", []):
        a, b = fs.entries[r["num"]]["raw"], fs.entries[r["den"]]["raw"]
        fs.num(r["key"], a / b, decimals=int(r.get("decimals", 0)), scale=float(r.get("scale", 1)), unit="x",
               source=r.get("source", "world_bank_wdi"),
               accessed=wb["accessed"], method=f"{r['num']} / {r['den']}")


def fit_count(fs, cfg):
    w = world()
    w = w[(w["CONTINENT"] != "Antarctica") & ~w["TYPE"].isin(EXCLUDE_TYPES)]
    d = w.dissolve(by="SOVEREIGNT")[["geometry", "ADM0_A3"]].reset_index()
    d["km2"] = d.to_crs(EQUAL_AREA).geometry.area / 1e6
    big = cfg["big"]
    big_a = float(d.loc[d["SOVEREIGNT"] == big, "km2"].iloc[0])
    rest = d[d["SOVEREIGNT"] != big].sort_values("km2")
    cum = np.cumsum(rest["km2"].to_numpy())
    n_fit = int((cum < big_a).sum())
    src_m = f"negara berdaulat NE 1:50m tanpa Antartika & wilayah sengketa, luas di {EQUAL_AREA}"
    fs.num("big_mkm2", big_a, scale=1e6, decimals=1, unit="juta km²", source=SRC, method=f"luas {big}; {src_m}")
    fs.num("n_sovereign", len(d), source=SRC, method=f"jumlah negara berdaulat; {src_m}")
    fs.num("n_fit", n_fit, source=SRC,
           method=f"jumlah negara terkecil (urut naik) yang luas gabungannya < {big}; {src_m}")
    fs.num("land_share_pct", big_a / d["km2"].sum() * 100, decimals=0, unit="%", source=SRC,
           method=f"luas {big} / total luas semua negara berdaulat (tanpa Antartika)")
    largest_fit = rest.iloc[n_fit - 1]
    fs.text("largest_in_fit", largest_fit["SOVEREIGNT"], source=SRC, method="negara terbesar di dalam kelompok tersebut")
    for key, name in cfg.get("compare", {}).items():
        a = float(d.loc[d["SOVEREIGNT"] == name, "km2"].iloc[0])
        fs.num(f"{key}_times", big_a / a, decimals=0, unit="x", source=SRC, method=f"luas {big} / luas {name}")
    fs.extra["fit_iso3"] = rest.iloc[:n_fit]["ADM0_A3"].tolist()
    fs.extra["fit_sovereigns"] = rest.iloc[:n_fit]["SOVEREIGNT"].tolist()
