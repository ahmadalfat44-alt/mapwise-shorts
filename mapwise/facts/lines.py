"""Fakta garis dari Natural Earth 1:10m (dihitung sendiri, metode tercatat di facts.json).

shared_borders : panjang perbatasan darat bersama per pasangan negara berdaulat (geodesik WGS84), peringkat teratas.
one_neighbor   : negara berdaulat yang hanya punya tepat satu tetangga darat.
line_crossing  : negara yang daratannya dilintasi garis lintang tertentu (mis. ekuator) dan porsi daratnya.
"""
import geopandas as gpd
from pyproj import Geod
from shapely.geometry import LineString

from .geo_extra import EXCLUDE_TYPES, world10

SRC = "natural_earth"
GEOD = Geod(ellps="WGS84")
NAME_FIX = {"United States of America": "United States", "Republic of the Congo": "Republic of the Congo",
            "Democratic Republic of the Congo": "DR Congo"}


def _sovereigns():
    w = world10()
    w = w[~w["TYPE"].isin(EXCLUDE_TYPES)]
    d = w.dissolve(by="SOVEREIGNT")[["geometry"]].reset_index()
    d["geometry"] = d.geometry.buffer(0)
    return d


def _nice(n):
    return NAME_FIX.get(n, n)


def shared_borders(fs, cfg):
    d = _sovereigns()
    pairs = []
    for i, row in d.iterrows():
        for j in d.sindex.query(row.geometry, predicate="intersects"):
            if j <= i:
                continue
            inter = row.geometry.boundary.intersection(d.geometry.iloc[j].buffer(1e-4))
            km = GEOD.geometry_length(inter) / 1000 if not inter.is_empty else 0
            if km > 1:
                pairs.append((km, row["SOVEREIGNT"], d.loc[j, "SOVEREIGNT"], inter))
    pairs.sort(key=lambda x: -x[0])
    m = ("panjang geodesik WGS84 garis batas bersama dua negara berdaulat (termasuk wilayah seberang lautnya) "
         "di Natural Earth 1:10m, tanpa wilayah berstatus sengketa; garis peta digeneralisasi sehingga lebih pendek "
         "dari angka survei resmi")
    fs.num("n_pairs", len(pairs), source=SRC, method="jumlah pasangan negara bertetangga darat, " + m)
    for k, (km, a, b, geom) in enumerate(pairs[:int(cfg.get("top", 5))], 1):
        fs.text(f"p{k}_a", _nice(a), source=SRC, method=m)
        fs.text(f"p{k}_b", _nice(b), source=SRC, method=m)
        fs.num(f"p{k}_km", km, decimals=0, unit="km", source=SRC, method=m)
        fs.num(f"p{k}_kkm", km, scale=1000, decimals=1, unit="ribu km", source=SRC, method=m)
        fs.extra[f"p{k}_line"] = gpd.GeoSeries([geom], crs="EPSG:4326")
    tot = sum(p[0] for p in pairs)
    fs.num("total_kkm", tot, scale=1000, decimals=0, unit="ribu km", source=SRC, method="jumlah semua pasangan, " + m)
    fs.num("p1_share_pct", pairs[0][0] / tot * 100, decimals=1, unit="%", source=SRC,
           method="pasangan terpanjang / total panjang perbatasan darat dunia, " + m)


def one_neighbor(fs, cfg):
    d = _sovereigns()
    out = []
    for i, row in d.iterrows():
        nb = [d.loc[j, "SOVEREIGNT"] for j in d.sindex.query(row.geometry, predicate="intersects") if j != i]
        nb = [n for n in nb if GEOD.geometry_length(row.geometry.boundary.intersection(
            d.geometry[d["SOVEREIGNT"] == n].iloc[0].buffer(1e-4))) > 100]   # sentuhan titik/sliver < 100 m diabaikan
        if len(nb) == 1:
            out.append((row["SOVEREIGNT"], nb[0], float(d.loc[[i]].to_crs("EPSG:6933").area.iloc[0] / 1e6)))
    m = ("negara berdaulat (dengan semua wilayah seberang lautnya) di Natural Earth 1:10m, tanpa wilayah sengketa, "
         "yang perbatasan daratnya (> 100 m) hanya dengan satu negara berdaulat lain")
    fs.num("n_one", len(out), source=SRC, method=m)
    for name, nb, _ in out:
        key = "".join(c for c in name.lower() if c.isalnum())[:12]
        fs.text(f"{key}_nb", _nice(nb), source=SRC, method=m)
    fs.extra["one_list"] = sorted(out, key=lambda x: -x[2])
    w = world10()
    fs.extra["one_iso3"] = w[w["SOVEREIGNT"].isin([o[0] for o in out]) & (w["SOVEREIGNT"] == w["ADMIN"])]["ADM0_A3"].tolist()
    big = sorted(out, key=lambda x: -x[2])
    for k, (name, nb, a) in enumerate(big[:int(cfg.get("top", 6))], 1):
        fs.text(f"big{k}_name", _nice(name), source=SRC, method=m + "; diurutkan menurut luas")
        fs.text(f"big{k}_nb", _nice(nb), source=SRC, method=m)


def line_crossing(fs, cfg):
    lat = float(cfg.get("lat", 0))
    w = world10()
    w = w[~w["TYPE"].isin(EXCLUDE_TYPES)]
    line = LineString([(x / 10, lat) for x in range(-1800, 1801)])   # rapat: geodesik antar titik = lintang
    hits = []
    for _, r in w.iterrows():
        inter = r.geometry.intersection(line)
        if not inter.is_empty:
            km = GEOD.geometry_length(inter) / 1000
            if km > 0:
                hits.append((km, r["ADMIN"], r["ADM0_A3"], inter))
    hits.sort(key=lambda x: -x[0])
    total = GEOD.geometry_length(line) / 1000
    land = sum(h[0] for h in hits)
    m = (f"perpotongan garis lintang {lat:g}° dengan poligon daratan negara Natural Earth 1:10m (tanpa wilayah "
         "sengketa); panjang geodesik WGS84; pulau sangat kecil yang tidak ada di 1:10m tidak terhitung")
    fs.num("lat", lat, source=SRC, method="garis lintang yang diperiksa (parameter)")
    fs.num("n_countries", len(hits), source=SRC, method=m)
    fs.num("line_kkm", total, scale=1000, decimals=1, unit="ribu km", source=SRC, method="panjang geodesik garis lintang penuh (WGS84)")
    fs.num("land_kkm", land, scale=1000, decimals=1, unit="ribu km", source=SRC, method=m)
    fs.num("land_pct", land / total * 100, decimals=0, unit="%", source=SRC, method="porsi daratan = " + m)
    fs.num("sea_pct", 100 - land / total * 100, decimals=0, unit="%", source=SRC, method="100 - porsi daratan")
    for k, (km, name, iso, geom) in enumerate(hits, 1):
        fs.text(f"c{k}_name", _nice(name), source=SRC, method=m + "; diurutkan menurut panjang")
        fs.num(f"c{k}_km", km, decimals=0, unit="km", source=SRC, method=m)
        fs.text(f"c{k}_iso3", iso, source=SRC, method="kode negara NE")
    fs.extra["cross_iso3"] = [h[2] for h in hits]
    fs.extra["line"] = gpd.GeoSeries([line], crs="EPSG:4326")
    fs.extra["land_segments"] = gpd.GeoSeries([h[3] for h in hits], crs="EPSG:4326")
