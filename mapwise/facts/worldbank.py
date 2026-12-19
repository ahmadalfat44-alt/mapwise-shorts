"""Peringkat indikator World Bank (WDI, CC BY 4.0) lewat API v2 gratis.

Tahun dipilih otomatis: tahun terbaru yang datanya tersedia untuk >= 95% ekonomi yang punya data 10 tahun terakhir.
"""
import json

import requests

from ..paths import RESEARCH_RAW
from . import TODAY

API = "https://api.worldbank.org/v2"
UA = {"User-Agent": "mapwise-research/0.1"}
WB_DIR = RESEARCH_RAW / "worldbank"
NAMES = {
    "Hong Kong SAR, China": "Hong Kong", "Macao SAR, China": "Macao", "Korea, Rep.": "South Korea",
    "Korea, Dem. People's Rep.": "North Korea", "Iran, Islamic Rep.": "Iran", "Egypt, Arab Rep.": "Egypt",
    "Yemen, Rep.": "Yemen", "Venezuela, RB": "Venezuela", "Lao PDR": "Laos", "Russian Federation": "Russia",
    "Slovak Republic": "Slovakia", "Kyrgyz Republic": "Kyrgyzstan", "Gambia, The": "The Gambia",
    "Bahamas, The": "The Bahamas", "Micronesia, Fed. Sts.": "Micronesia", "Congo, Dem. Rep.": "DR Congo",
    "Congo, Rep.": "Republic of the Congo", "Viet Nam": "Vietnam", "Turkiye": "Türkiye",
    "Central African Republic": "Central African Republic", "Syrian Arab Republic": "Syria",
    "Somalia, Fed. Rep.": "Somalia", "Puerto Rico (US)": "Puerto Rico", "Naoero": "Nauru",
}
WB_TO_NE = {"XKX": "KOS", "PSE": "PSX", "SSD": "SDS"}


def _get_json(url, tries=5):
    import time
    for i in range(tries):   # API WDI kadang 502/503 pada permintaan besar: coba ulang dengan jeda
        try:
            r = requests.get(url, headers=UA, timeout=120)
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


def _rows_csv(indicator: str) -> list:
    """Cadangan: file CSV massal resmi World Bank (zip) untuk indikator yang sama -> format baris API."""
    import csv
    import io
    import zipfile
    r = requests.get(f"{API}/en/indicator/{indicator}?downloadformat=csv", headers=UA, timeout=180)
    r.raise_for_status()
    (WB_DIR / f"{indicator}_csv.zip").write_bytes(r.content)
    z = zipfile.ZipFile(io.BytesIO(r.content))
    name = next(n for n in z.namelist() if n.startswith("API_"))
    lines = z.read(name).decode("utf-8-sig").splitlines()
    head = next(i for i, ln in enumerate(lines) if ln.startswith('"Country Name"'))
    out = []
    for row in csv.DictReader(io.StringIO("\n".join(lines[head:]))):
        for y in range(2014, 2026):
            v = row.get(str(y))
            out.append({"countryiso3code": row["Country Code"], "date": str(y),
                        "value": float(v) if v not in (None, "") else None})
    return out


def _rows(indicator: str) -> list:
    """Semua baris 2014-2025, diambil per halaman (permintaan kecil lebih jarang gagal)."""
    out, page = [], 1
    while True:
        meta, rows = _get_json(f"{API}/country/all/indicator/{indicator}?format=json&per_page=1000"
                               f"&date=2014:2025&page={page}", tries=2)   # gagal -> cadangan CSV
        out += rows or []
        if page >= int(meta["pages"]):
            return out
        page += 1


def fetch(indicator: str) -> dict:
    WB_DIR.mkdir(parents=True, exist_ok=True)
    cache = WB_DIR / f"{indicator}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    try:
        rows = _rows(indicator)
    except requests.RequestException:
        rows = _rows_csv(indicator)   # API JSON gagal: unduhan massal resmi (CSV) dari sumber yang sama
    countries = _get_json(f"{API}/country?format=json&per_page=400")[1]
    data = {"indicator": indicator, "accessed": TODAY, "url": f"{API}/country/all/indicator/{indicator}",
            "rows": rows, "countries": countries}
    cache.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def compute(fs, cfg):
    ind = cfg["indicator"]
    data = fetch(ind)
    acc = data["accessed"]
    econ = {c["id"]: c["name"] for c in data["countries"] if c["region"]["id"] != "NA"}
    vals = {}
    for r in data["rows"]:
        if r["value"] is not None:
            vals.setdefault(int(r["date"]), {})[r["countryiso3code"]] = float(r["value"])
    have = {iso for y in vals.values() for iso in y if iso in econ}
    min_cov = float(cfg.get("min_coverage", 0.95))
    year = next((y for y in sorted(vals, reverse=True)
                 if sum(1 for iso in vals[y] if iso in econ) >= min_cov * len(have)), None)
    if year is None:
        raise ValueError(f"{ind}: tidak ada tahun dengan cakupan >= {min_cov:.0%}; turunkan min_coverage")
    unit = cfg.get("unit", "tahun")
    vscale, vdec = float(cfg.get("scale", 1)), int(cfg.get("decimals", 1))   # mis. PDB dalam triliun USD
    yv = {iso: v for iso, v in vals[year].items() if iso in econ}
    ranked = sorted(yv.items(), key=lambda kv: -kv[1])
    src, m = "world_bank_wdi", f"WDI {ind}, tahun {year}"
    fs.num("year", year, source=src, accessed=acc, data_year=year,
           method=f"tahun terbaru dengan cakupan >= {min_cov:.0%} ekonomi ({len([i for i in vals[year] if i in econ])}"
                  f" dari {len(have)} yang punya data 10 tahun terakhir)")
    fs.num("n_economies", len(yv), source=src, accessed=acc, method=f"jumlah ekonomi ber-data tahun {year}",
           data_year=year)
    top_n = int(cfg.get("top", 5))
    for i, (iso, v) in enumerate(ranked[:top_n], 1):
        fs.text(f"top{i}_name", NAMES.get(econ[iso], econ[iso]), source=src, accessed=acc, method=m, data_year=year)
        fs.num(f"top{i}_value", v, decimals=vdec, scale=vscale, unit=unit, source=src, accessed=acc, method=m,
               data_year=year)
        fs.text(f"top{i}_iso3", WB_TO_NE.get(iso, iso), source=src, accessed=acc,
                method="kode negara (untuk penanda peta)", data_year=year)
    for i, (iso, v) in enumerate(reversed(ranked[-top_n:]), 1):
        fs.text(f"low{i}_name", NAMES.get(econ[iso], econ[iso]), source=src, accessed=acc, method=m, data_year=year)
        fs.num(f"low{i}_value", v, decimals=vdec, scale=vscale, unit=unit, source=src, accessed=acc, method=m,
               data_year=year)
        fs.text(f"low{i}_iso3", WB_TO_NE.get(iso, iso), source=src, accessed=acc,
                method="kode negara (untuk penanda peta)", data_year=year)
    for alt in cfg.get("alt_units", []):   # nilai yang sama dalam satuan lain, mis. PDB terkecil dalam juta USD
        for pre, lst in (("top", ranked[:top_n]), ("low", list(reversed(ranked[-top_n:])))):
            for i, (iso, v) in enumerate(lst, 1):
                fs.num(f"{pre}{i}_value{alt['suffix']}", v, decimals=int(alt.get("decimals", 0)),
                       scale=float(alt["scale"]), unit=alt.get("unit", ""), source=src, accessed=acc,
                       method=f"{m}, satuan {alt.get('unit', alt['scale'])}", data_year=year)
    for k, iso in cfg.get("pick", {}).items():   # nilai negara tertentu (bukan peringkat), mis. pembanding
        if iso not in yv:
            raise ValueError(f"{ind}: tidak ada data {iso} tahun {year}")
        fs.text(f"{k}_name", NAMES.get(econ[iso], econ[iso]), source=src, accessed=acc, method=m, data_year=year)
        fs.num(f"{k}_value", yv[iso], decimals=vdec, scale=vscale, unit=unit, source=src, accessed=acc, method=m,
               data_year=year)
        fs.text(f"{k}_iso3", WB_TO_NE.get(iso, iso), source=src, accessed=acc,
                method="kode negara (untuk penanda peta)", data_year=year)
    for k, val in cfg.get("defs", {}).items():   # angka dari definisi indikator, mis. batas umur 0-14
        fs.text(k, str(val), source=src, accessed=acc, method=f"definisi indikator {ind}", data_year=year)
    world = vals[year].get("WLD")
    if world is not None:
        fs.num("world_value", world, decimals=vdec, scale=vscale, unit=unit, source=src, accessed=acc,
               method=f"{m}, agregat WLD", data_year=year)
    fs.num("gap", ranked[0][1] - ranked[-1][1], decimals=0, scale=vscale, unit=unit, source=src, accessed=acc, data_year=year,
           method="selisih nilai tertinggi dan terendah (mentah), dibulatkan")
    if cfg.get("share_of_world") and world:
        n = int(cfg["share_of_world"])
        fs.num("share_n", n, source=src, accessed=acc, method="jumlah negara teratas yang dijumlahkan (parameter)",
               data_year=year)
        fs.num(f"top{n}_share_pct", sum(v for _, v in ranked[:n]) / world * 100, decimals=0, unit="%", source=src,
               accessed=acc, method=f"jumlah {n} teratas / agregat WLD, {m}", data_year=year)
    if cfg.get("count_to_share") and world:
        # berapa ekonomi teratas yang jumlahnya mencapai X% agregat dunia (WLD)
        target = float(cfg["count_to_share"])
        cum, n_reach = 0.0, None
        for i, (_, v) in enumerate(ranked, 1):
            cum += v
            if cum / world * 100 >= target:
                n_reach = i
                break
        fs.num("share_target_pct", target, unit="%", source=src, accessed=acc, data_year=year,
               method="ambang persentase (parameter)")
        fs.num("n_to_share", n_reach, unit="ekonomi", source=src, accessed=acc, data_year=year,
               method=f"jumlah ekonomi teratas (urut turun) yang totalnya >= {target:g}% agregat WLD, {m}")
        fs.num("n_to_share_pct", sum(v for _, v in ranked[:n_reach]) / world * 100, decimals=0, unit="%",
               source=src, accessed=acc, data_year=year,
               method=f"jumlah {n_reach} ekonomi teratas / agregat WLD, {m}")
        fs.num("world_bn", world, scale=1e9, decimals=1, unit="miliar", source=src, accessed=acc, data_year=year,
               method=f"{m}, agregat WLD, dalam miliar")
        fs.extra["share_iso3"] = [WB_TO_NE.get(k, k) for k, _ in ranked[:n_reach]]
    if "count_ge" in cfg:   # jumlah ekonomi dengan nilai >= ambang (mis. akses listrik 100%)
        thr = float(cfg["count_ge"])
        fs.num("ge_threshold", thr, source=src, accessed=acc, data_year=year, method="ambang (parameter)")
        fs.num("n_ge", sum(1 for v in yv.values() if v >= thr), source=src, accessed=acc, data_year=year,
               method=f"jumlah ekonomi dengan nilai >= {thr:g}, {m}")
    for g in cfg.get("groups", []):   # jumlah nilai sekelompok negara (mis. anggota G20) dan porsinya dari WLD
        miss = [i for i in g["iso3"] if i not in yv]
        if miss:
            raise ValueError(f"{ind}: tidak ada data {miss} tahun {year}")
        tot = sum(yv[i] for i in g["iso3"])
        fs.num(f"{g['key']}_n", len(g["iso3"]), source=src, accessed=acc, data_year=year,
               method=f"jumlah negara dalam kelompok {g['key']}: {', '.join(g['iso3'])}")
        fs.num(f"{g['key']}_total", tot, decimals=vdec, scale=vscale, unit=unit, source=src, accessed=acc,
               data_year=year, method=f"jumlah {m} untuk {len(g['iso3'])} negara kelompok {g['key']}")
        if world:
            fs.num(f"{g['key']}_share_pct", tot / world * 100, decimals=int(g.get("decimals", 0)), unit="%",
                   source=src, accessed=acc, data_year=year, method=f"jumlah kelompok {g['key']} / agregat WLD, {m}")
            fs.num(f"{g['key']}_rest_pct", 100 - tot / world * 100, decimals=int(g.get("decimals", 0)), unit="%",
                   source=src, accessed=acc, data_year=year, method=f"100 - porsi kelompok {g['key']}")
        fs.extra[f"{g['key']}_iso3"] = [WB_TO_NE.get(i, i) for i in g["iso3"]]
    fs.extra["values_by_iso3"] = {WB_TO_NE.get(k, k): v for k, v in yv.items()}
    fs.extra["top_iso3"] = [WB_TO_NE.get(k, k) for k, _ in ranked[:top_n]]
    fs.extra["low_iso3"] = [WB_TO_NE.get(k, k) for k, _ in ranked[-top_n:]]
