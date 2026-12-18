"""Fakta luas (equal-area) dan luas 'tampak' di Mercator dari Natural Earth."""
from pyproj import Geod

from . import EQUAL_AREA, EQUAL_AREA_CHECK, area_km2, select, union

SRC = "natural_earth"


def compute(fs, cfg):
    items = {k: select(sel) for k, sel in cfg["items"].items()}
    areas = {k: area_km2(g) for k, g in items.items()}
    merc = {k: area_km2(g, "EPSG:3857") for k, g in items.items()}
    for k, g in items.items():
        fs.num(f"{k}_km2", areas[k], unit="km²", source=SRC,
               method=f"jumlah luas poligon NE ({len(g)} fitur) di {EQUAL_AREA}")
        fs.num(f"{k}_km2_check", area_km2(g, EQUAL_AREA_CHECK), unit="km²", source=SRC,
               method=f"cek silang di {EQUAL_AREA_CHECK}")
    for v in cfg.get("values", []):
        fs.num(v["key"], areas[v["item"]], scale=float(v.get("scale", 1)), decimals=int(v.get("decimals", 0)),
               unit=v.get("unit", "km²"), source=SRC, method=f"luas {v['item']} di {EQUAL_AREA}, dibulatkan")
    for c in cfg.get("counts", []):
        g = items[c["item"]]
        col = "name" if "name" in g.columns else "NAME"
        n = int((~g[col].isin(c.get("not_counted", []))).sum())
        fs.num(c["key"], n, unit="wilayah", source=SRC,
               method=f"jumlah fitur NE di '{c['item']}' tanpa {c.get('not_counted', [])}")
    spans(fs, cfg, items)
    overlays(fs, cfg)
    for r in cfg.get("ratios", []):
        src = merc if r.get("apparent") else areas
        raw = src[r["num"]] / src[r["den"]] * (100 if r.get("percent") else 1)
        how = "luas tampak di Web Mercator EPSG:3857" if r.get("apparent") else f"luas {EQUAL_AREA}"
        fs.num(r["key"], raw, decimals=int(r.get("decimals", 0)), unit="%" if r.get("percent") else "x",
               source=SRC, method=f"{r['num']} / {r['den']} ({how})")


def _extreme_points(geom, axis):
    """Titik verteks paling barat/timur (axis=ew) atau paling utara/selatan (axis=ns), lon/lat WGS84."""
    pts = []
    for poly in getattr(geom, "geoms", [geom]):
        pts += list(poly.exterior.coords)
    k = 0 if axis == "ew" else 1
    a, b = min(pts, key=lambda p: p[k]), max(pts, key=lambda p: p[k])
    return a, b


def spans(fs, cfg, items):
    """Rentang geodesik (WGS84) antara titik ekstrem wilayah, dan lebar rata-rata = luas / rentang."""
    geod = Geod(ellps="WGS84")
    for sp in cfg.get("spans", []):
        g = union(items[sp["item"]])
        a, b = _extreme_points(g, sp.get("axis", "ns"))
        dist_km = geod.inv(a[0], a[1], b[0], b[1])[2] / 1000
        side = "barat-timur" if sp.get("axis") == "ew" else "utara-selatan"
        how = (f"jarak geodesik WGS84 antara titik verteks paling {side} poligon NE 1:50m "
               f"({a[0]:.2f},{a[1]:.2f}) -> ({b[0]:.2f},{b[1]:.2f})")
        fs.num(sp["key"], dist_km, scale=float(sp.get("scale", 1)), decimals=int(sp.get("decimals", 0)),
               unit="km", source=SRC, method=how)
        if sp.get("width_key"):
            area = area_km2(items[sp["item"]])
            fs.num(sp["width_key"], area / dist_km, decimals=0, unit="km", source=SRC,
                   method=f"lebar rata-rata = luas {EQUAL_AREA} ({area:.0f} km²) / rentang {side} ({dist_km:.0f} km)")
            if sp.get("ratio_key"):
                fs.num(sp["ratio_key"], dist_km / (area / dist_km), decimals=0, unit="x", source=SRC,
                       method=f"rentang {side} / lebar rata-rata")


def overlays(fs, cfg):
    """Pindahkan bentuk wilayah ke pusat wilayah lain (ukuran sebenarnya, sama dengan visual true_size) lalu catat
    negara yang memuat titik ujungnya. Bila ujung jatuh di laut: dicatat negara terdekat (jarak di proyeksi lokal)."""
    import geopandas as gpd
    from shapely.geometry import Point

    from .. import maps
    from . import world
    w = world()
    for ov in cfg.get("overlays", []):
        lon, lat = maps.target_lonlat(ov["to"])
        g = maps.true_size_at(ov["select"], lon, lat, "EPSG:4326").iloc[0]
        a, b = _extreme_points(g, ov.get("axis", "ns"))
        ends = (("w", a), ("e", b)) if ov.get("axis") == "ew" else (("s", a), ("n", b))
        for tag, p in ends:
            pt = Point(p)
            hit = w[w.contains(pt)]
            if len(hit):
                name, how = hit.iloc[0]["NAME"], "negara NE 1:50m yang memuat titik ujung"
            else:
                loc = maps.aeqd(p[0], p[1])
                d = w.to_crs(loc).distance(gpd.GeoSeries([pt], crs="EPSG:4326").to_crs(loc).iloc[0])
                name = w.loc[d.idxmin(), "NAME"]
                how = f"titik ujung di laut; negara terdekat ({d.min() / 1000:.0f} km)"
                fs.text(f"{ov['key']}_{tag}_sea", "sea", source=SRC, method=how)
            fs.text(f"{ov['key']}_{tag}", name, source=SRC,
                    method=f"{ov['select']} dipindah (ukuran sebenarnya, AEQD lokal) ke pusat {ov['to']}; "
                           f"ujung {tag} di ({p[0]:.1f},{p[1]:.1f}); {how}")
