"""Fakta distorsi proyeksi peta, dihitung sendiri dari Natural Earth 1:50m + PROJ (pyproj).

- luas sebenarnya: EPSG:6933 (equal-area); Antartika: Equal Earth EPSG:8857 (EPSG:6933 tidak mencakup kutub)
- luas 'tampak' di Mercator: luas planar di EPSG:3857 (Web Mercator, skala ekuator)
- pembesaran Mercator = luas tampak / luas sebenarnya
- faktor per lintang: sel 1x1 derajat, (luas 3857 / luas 6933) dibagi nilai sel yang sama di ekuator
- persen tampak di proyeksi lain: luas planar wilayah A / luas planar wilayah B di proyeksi tersebut
"""
import geopandas as gpd
from shapely.geometry import box

from . import EQUAL_AREA, area_km2, select

SRC, SRC_PROJ = "natural_earth", "proj_lib"
MERC = "EPSG:3857"


def _cell_ratio(lat: float) -> float:
    g = gpd.GeoSeries([box(0, lat - 0.5, 1, lat + 0.5)], crs="EPSG:4326")
    return float(g.to_crs(MERC).area.iloc[0] / g.to_crs(EQUAL_AREA).area.iloc[0])


def compute(fs, cfg):
    from ..maps import PROJ
    items = {k: select(sel) for k, sel in cfg["items"].items()}
    true = {k: area_km2(g) for k, g in items.items()}
    merc = {k: area_km2(g, MERC) for k, g in items.items()}
    for k in items:
        dec = int(cfg.get("decimals_by", {}).get(k, cfg.get("decimals", 1)))
        fs.num(f"{k}_mkm2", true[k], scale=1e6, decimals=dec, unit="juta km²", source=SRC,
               method=f"luas sebenarnya: poligon NE 1:50m ({cfg['items'][k]}) di {EQUAL_AREA}")
        fs.num(f"{k}_infl", merc[k] / true[k], decimals=1, unit="x", source=SRC,
               method=f"luas tampak Web Mercator ({MERC}) / luas sebenarnya ({EQUAL_AREA})")
    for k, sel in cfg.get("polar_items", {}).items():   # mis. Antartika: Mercator tak terhingga di kutub
        g = select(sel)
        fs.num(f"{k}_mkm2", area_km2(g, "EPSG:8857"), scale=1e6, decimals=1, unit="juta km²", source=SRC,
               method=f"luas poligon NE 1:50m ({sel}) di Equal Earth EPSG:8857 (EPSG:6933 tidak mencakup kutub)")
    for a, b, dec in cfg.get("pairs", []):
        fs.num(f"{a}_{b}_merc", merc[a] / merc[b], decimals=dec, unit="x", source=SRC,
               method=f"luas tampak {a} / luas tampak {b} di Web Mercator ({MERC})")
        fs.num(f"{a}_{b}_true", true[a] / true[b], decimals=dec, unit="x", source=SRC,
               method=f"luas sebenarnya {a} / {b} di {EQUAL_AREA}")
        fs.num(f"{a}_{b}_more_pct", (true[a] / true[b] - 1) * 100, decimals=0, unit="%", source=SRC,
               method=f"(luas sebenarnya {a} / {b} - 1) x 100, {EQUAL_AREA}")
    base = _cell_ratio(0)
    for lat in cfg.get("lats", []):
        fs.num(f"lat{lat}_x", _cell_ratio(lat) / base, decimals=1, unit="x", source=SRC_PROJ,
               method=f"sel 1x1 derajat berpusat di lintang {lat}: (luas {MERC} / luas {EQUAL_AREA}) dibagi nilai di ekuator; "
                      f"dihitung dengan PROJ/pyproj")
        fs.num(f"lat{lat}", lat, unit="derajat", source=SRC_PROJ, method="lintang (parameter)")
    a, b = cfg["share_pair"]
    for name in cfg.get("projections", []):
        crs = MERC if name == "mercator" else PROJ[name]
        pa, pb = area_km2(items[a], crs), area_km2(items[b], crs)
        fs.num(f"{a}_{b}_pct_{name}", pa / pb * 100, decimals=0, unit="%", source=SRC,
               method=f"luas planar {a} / luas planar {b} di proyeksi {name} ({crs})")
    fs.num(f"{a}_{b}_pct_true", true[a] / true[b] * 100, decimals=0, unit="%", source=SRC,
           method=f"luas sebenarnya {a} / {b} di {EQUAL_AREA}")
