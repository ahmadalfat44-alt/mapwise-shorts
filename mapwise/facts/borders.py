"""Jumlah negara tetangga darat.

Utama: dihitung dari geometri Natural Earth Admin 0 (1:50m), dikelompokkan per negara berdaulat (SOVEREIGNT),
tetangga = negara berdaulat lain yang poligonnya bersinggungan.
Cek silang: CIA World Factbook edisi terakhir (dihentikan 2026-02-04) lewat arsip factbook/factbook.json.
"""
import json
import re
import time

import requests

from ..paths import RESEARCH_RAW
from . import TODAY, world

UA = {"User-Agent": "mapwise-research/0.1"}
FB_DIR = RESEARCH_RAW / "factbook"
FB_RAW = "https://raw.githubusercontent.com/factbook/factbook.json/master/"
FB_TREE = "https://api.github.com/repos/factbook/factbook.json/git/trees/master?recursive=1"


EXCLUDE_TYPES = ("Disputed", "Indeterminate")   # mis. 'Kashmir' di NE bukan negara berdaulat
FB_NOT_COUNTRY = ("European Union", "World")


def neighbor_table() -> dict[str, list[str]]:
    w = world()
    w = w[~w["TYPE"].isin(EXCLUDE_TYPES)]
    d = w.dissolve(by="SOVEREIGNT")[["geometry"]].reset_index()
    d["geometry"] = d.geometry.buffer(0)
    out = {}
    for i, row in d.iterrows():
        idx = d.sindex.query(row.geometry, predicate="intersects")
        out[row["SOVEREIGNT"]] = sorted(d.loc[j, "SOVEREIGNT"] for j in idx if j != i)
    return out


def _fb_names(text: str) -> list[str]:
    names = []
    for part in text.split(";"):
        for seg in part.split(" and "):
            m = re.match(r"\s*([^\d(]+)", seg)
            if m and m.group(1).strip():
                names.append(m.group(1).strip().rstrip(","))
    return sorted(set(names))


def factbook_counts() -> dict:
    cache = FB_DIR / "land_borders_all.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    FB_DIR.mkdir(parents=True, exist_ok=True)
    tree = requests.get(FB_TREE, headers=UA, timeout=60).json()["tree"]
    paths = [t["path"] for t in tree if t["path"].endswith(".json") and "/" in t["path"]
             and not t["path"].startswith(("meta", "."))]
    out = {}
    for p in paths:
        for attempt in range(3):
            try:
                j = requests.get(FB_RAW + p, headers=UA, timeout=60).json()
                break
            except Exception:
                time.sleep(2 * (attempt + 1))
        else:
            continue
        geo = j.get("Geography", {}).get("Land boundaries", {})
        key = next((k for k in geo if k.startswith("border countries")), None)
        name = (j.get("Government", {}).get("Country name", {}).get("conventional short form", {}).get("text")
                or j.get("Government", {}).get("Country name", {}).get("conventional long form", {}).get("text")
                or p)
        if p.startswith("europe/ee") or name in FB_NOT_COUNTRY or name == p:
            continue  # entri bukan negara (EU, dunia)
        if key:
            txt = geo[key].get("text", "")
            total = geo.get("total", {}).get("text", "")
            out[name] = {"file": p, "neighbors": _fb_names(txt), "text": txt, "total": total}
    meta = {"source": "factbook/factbook.json (arsip CIA World Factbook)", "accessed": TODAY, "countries": out}
    cache.write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    return meta


def compute(fs, cfg):
    table = neighbor_table()
    fs.extra["neighbors"] = table
    ranked = sorted(table.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    fb = factbook_counts()
    fbc = {k: len(v["neighbors"]) for k, v in fb["countries"].items()
           if not v["file"].startswith("europe/ee") and k not in FB_NOT_COUNTRY and k != v["file"]}
    m_ne = "jumlah negara berdaulat lain yang poligon NE 1:50m-nya bersinggungan (dikelompokkan per SOVEREIGNT)"
    for i, (name, nb) in enumerate(ranked[: int(cfg.get("top", 5))], 1):
        fs.text(f"rank{i}_name", name, source="natural_earth", method="peringkat jumlah tetangga darat (NE)")
        fs.num(f"rank{i}_count", len(nb), source="natural_earth", method=m_ne)
    fb_ranked = sorted(fbc.items(), key=lambda kv: (-kv[1], kv[0]))
    fs.extra["factbook_top"] = fb_ranked[:8]
    fs.num("fb_top_count", fb_ranked[0][1], source="cia_factbook", accessed=fb["accessed"],
           method="maks. jumlah 'border countries' di semua entri Factbook")
    for key, (ne_name, fb_name) in cfg["targets"].items():
        fs.num(f"{key}_ne", len(table[ne_name]), source="natural_earth", method=m_ne)
        fs.num(f"{key}_fb", fbc[fb_name], source="cia_factbook", accessed=fb["accessed"],
               method=f"jumlah entri 'Land boundaries > border countries' untuk {fb_name}")
        tot = re.search(r"([\d,]+)\s*km", fb["countries"][fb_name]["total"])
        if tot:
            fs.num(f"{key}_border_km", float(tot.group(1).replace(",", "")), scale=1000, decimals=0,
                   unit="ribu km", source="cia_factbook", accessed=fb["accessed"],
                   method=f"'Land boundaries > total' untuk {fb_name}, dibulatkan ke ribuan km")
        fs.extra[f"{key}_fb_neighbors"] = fb["countries"][fb_name]["neighbors"]
    tied = [n for n, nb in ranked if len(nb) == len(ranked[0][1])]
    fs.num("tie_count", len(tied), source="natural_earth", method="jumlah negara dengan jumlah tetangga terbanyak")
