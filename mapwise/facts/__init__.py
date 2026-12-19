"""Fakta terstruktur dari data publik (tidak ada angka yang diketik manual di naskah).

Setiap fakta disimpan dengan nilai mentah, aturan pembulatan, cara hitung, sumber (id registri), dan tanggal akses
ke research/facts/<id>.json. Naskah YAML hanya merujuk lewat placeholder {kunci}.
"""
import json
import re
from datetime import date, datetime, timezone
from functools import lru_cache

import geopandas as gpd
import pandas as pd

from ..paths import FACTS_DIR, NE_ADMIN1, NE_COUNTRIES, NE_DISPUTED, NE_TINY

EQUAL_AREA = "EPSG:6933"        # WGS 84 / NSIDC EASE-Grid 2.0 Global (equal-area)
EQUAL_AREA_CHECK = "EPSG:8857"  # Equal Earth
TODAY = date.today().isoformat()


@lru_cache(maxsize=1)
def world() -> gpd.GeoDataFrame:
    return gpd.read_file(NE_COUNTRIES).to_crs("EPSG:4326")


@lru_cache(maxsize=1)
def tiny() -> gpd.GeoDataFrame:
    """Titik negara/wilayah mikro (Monaco, San Marino, dst.) yang tidak punya poligon di 1:50m."""
    return gpd.read_file(NE_TINY).to_crs("EPSG:4326")


DISPUTED_ADM0 = ("SAH", "PSX", "KOS", "FLK", "IOT", "KAS")   # wilayah admin-0 NE berstatus sengketa/belum ditetapkan
# Sengaja TIDAK memakai seluruh negara yang NE tandai 'Disputed' (mis. Israel): mengarsir seluruh negara akan
# menjadi pernyataan politik; area yang disengketakan sendiri sudah ada di dataset breakaway/disputed NE.


@lru_cache(maxsize=1)
def disputed_areas() -> gpd.GeoDataFrame:
    """Area sengketa/breakaway: NE 'breakaway & disputed areas' 1:50m + wilayah admin-0 di DISPUTED_ADM0."""
    b = gpd.read_file(NE_DISPUTED).to_crs("EPSG:4326")[["BRK_NAME", "geometry"]].rename(columns={"BRK_NAME": "name"})
    w = world()
    a = w[w["ADM0_A3"].isin(DISPUTED_ADM0)][["NAME", "geometry"]].rename(columns={"NAME": "name"})
    return gpd.GeoDataFrame(pd.concat([b, a], ignore_index=True), crs="EPSG:4326")


@lru_cache(maxsize=1)
def admin1() -> gpd.GeoDataFrame:
    return gpd.read_file(NE_ADMIN1).to_crs("EPSG:4326")


def _as_list(x):
    return x if isinstance(x, list) else [x]


def select(sel: dict) -> gpd.GeoDataFrame:
    """Selector: name | sovereign | continent | iso3 | admin1 (+country) | admin1_country; opsional exclude, clip,
    res (10 = Natural Earth 1:10m, untuk wilayah kecil seperti Point Roberts)."""
    if sel.get("res") == 10:
        from .geo_extra import world10
        w = world10()
    else:
        w = world()
    if "admin1" in sel:
        a = admin1()
        out = a[a["name"].isin(_as_list(sel["admin1"]))]
        if "country" in sel:
            out = out[out["admin"] == sel["country"]]
    elif "admin1_country" in sel:
        a = admin1()
        out = a[a["admin"] == sel["admin1_country"]]
    elif "name" in sel:
        names = _as_list(sel["name"])
        out = w[w["NAME"].isin(names) | w["ADMIN"].isin(names)]
    elif "sovereign" in sel:
        out = w[w["SOVEREIGNT"].isin(_as_list(sel["sovereign"]))]
    elif "continent" in sel:
        out = w[w["CONTINENT"] == sel["continent"]]
    elif "iso3" in sel:
        out = w[w["ADM0_A3"].isin(_as_list(sel["iso3"]))]
    else:
        raise ValueError(f"selector tidak dikenal: {sel}")
    if "clip" in sel:   # [lon0, lat0, lon1, lat1]: hanya bagian di kotak ini (mis. daratan utama tanpa pulau jauh)
        from shapely.geometry import box
        out = out.clip(box(*sel["clip"]))
    if sel.get("minus_disputed"):   # luas tanpa area sengketa/breakaway NE (mis. agar tidak memihak klaim wilayah)
        d = disputed_areas()
        out = gpd.overlay(out, d[["geometry"]], how="difference", keep_geom_type=True)
    if "exclude" in sel:
        col = "name" if ("admin1" in sel or "admin1_country" in sel) else "NAME"
        out = out[~out[col].isin(_as_list(sel["exclude"]))]
    if out.empty:
        raise ValueError(f"tidak ada wilayah cocok: {sel}")
    return out


def union(gdf):
    gs = gdf.geometry
    return gs.union_all() if hasattr(gs, "union_all") else gs.unary_union


def area_km2(gdf, crs=EQUAL_AREA) -> float:
    return float(gdf.to_crs(crs).geometry.area.sum() / 1e6)


def fmt(raw: float, scale: float = 1, decimals: int = 0) -> str:
    return f"{raw / scale:.{decimals}f}"


class FactSet:
    def __init__(self, vid: str):
        self.vid, self.entries, self.extra = vid, {}, {}

    def num(self, key, raw, *, method, source, decimals=0, scale=1, unit="", accessed=TODAY, note=None,
            data_year=None):
        self.entries[key] = {"kind": "number", "raw": raw, "scale": scale, "decimals": decimals,
                             "display": fmt(raw, scale, decimals), "unit": unit, "method": method,
                             "source": source, "accessed": accessed, **({"note": note} if note else {}),
                             **({"data_year": int(data_year)} if data_year else {})}

    def text(self, key, value, *, method, source, accessed=TODAY, data_year=None):
        self.entries[key] = {"kind": "text", "raw": value, "display": value, "method": method,
                             "source": source, "accessed": accessed,
                             **({"data_year": int(data_year)} if data_year else {})}

    def template(self) -> dict:
        return {k: e["display"] for k, e in self.entries.items()}

    def save(self):
        FACTS_DIR.mkdir(parents=True, exist_ok=True)
        data = {"id": self.vid, "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "facts": self.entries}
        (FACTS_DIR / f"{self.vid}.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def cited(fs: FactSet, items: list[dict]):
    """Fakta dari sumber tertulis (mis. tahun sejarah). Wajib: source (id registri), url, dan frasa pendukung."""
    for it in items:
        if not it.get("url") or not it.get("phrase"):
            raise ValueError(f"fakta kutipan {it.get('key')} butuh url + phrase")
        how = f"dikutip dari {it['url']} (diverifikasi {it.get('verified', TODAY)}): \"{it['phrase']}\""
        if isinstance(it["value"], (int, float)):
            fs.num(it["key"], it["value"], decimals=int(it.get("decimals", 0)), source=it["source"], method=how)
        else:
            fs.text(it["key"], it["value"], source=it["source"], method=how)
        fs.entries[it["key"]]["url"] = it["url"]


def compute(vid: str, cfg: dict | None) -> FactSet:
    fs = FactSet(vid)
    if not cfg:
        return fs
    if cfg.get("type") == "multi":   # beberapa jenis fakta dalam satu video (video panjang)
        for part in cfg.get("parts", []):
            sub = compute(vid, part)
            fs.entries.update(sub.entries)
            fs.extra.update(sub.extra)
        cited(fs, cfg.get("cited", []))
        derive(fs, cfg.get("derive", []))
        return fs
    _dispatch(fs, cfg)
    cited(fs, cfg.get("cited", []))
    derive(fs, cfg.get("derive", []))
    return fs


def derive(fs: FactSet, items: list[dict]):
    """Fakta turunan dari fakta lain (nilai mentah), mis. harga per km² = harga / luas. Rumus dicatat di method."""
    import math
    for d in items:
        env = {k: e["raw"] for k, e in fs.entries.items() if e["kind"] == "number"}
        raw = eval(d["expr"], {"__builtins__": {}, "math": math, "abs": abs, "min": min, "max": max}, env)
        used = [k for k in env if re.search(rf"\b{re.escape(k)}\b", d["expr"])]
        srcs = sorted({fs.entries[k]["source"] for k in used})
        years = [fs.entries[k]["data_year"] for k in used if fs.entries[k].get("data_year")]
        fs.num(d["key"], raw, decimals=int(d.get("decimals", 0)), scale=float(d.get("scale", 1)),
               unit=d.get("unit", ""), source=d.get("source", srcs[0] if srcs else "natural_earth"),
               method=f"turunan: {d['expr']}" + (f" ({d['note']})" if d.get("note") else ""),
               data_year=max(years) if years else None)


def _dispatch(fs: FactSet, cfg: dict):
    t = cfg.get("type")
    if t == "areas":
        from .area import compute as f
    elif t == "borders":
        from .borders import compute as f
    elif t == "worldbank_rank":
        from .worldbank import compute as f
    elif t == "projection_distortion":
        from .projection import compute as f
    elif t in ("straight_borders", "enclaves", "fit_count"):
        from . import geo_extra
        f = getattr(geo_extra, t)
    elif t in ("shared_borders", "one_neighbor", "line_crossing"):
        from . import lines
        f = getattr(lines, t)
    elif t == "cited_only":
        f = lambda fs, cfg: None   # noqa: E731 - hanya fakta kutipan + turunan
    else:
        raise ValueError(f"tipe fakta tidak dikenal: {t}")
    f(fs, cfg)
