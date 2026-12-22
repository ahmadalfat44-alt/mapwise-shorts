"""Cek kebijakan konten: rotasi pilar econ_geo, kesegaran data, topik sensitif, wilayah sengketa, netralitas."""
import json
import re
from datetime import date
from pathlib import Path

import yaml

from ..paths import APP, PUBLISH_META, ROOT
from .checks import registry

ECON = "econ_geo"
MAX_DATA_AGE = 3           # tahun
ROTATION_WINDOW = 5        # maks 1 econ_geo per 5 video berurutan
APPROVALS = ROOT / "qc" / "approvals"


def _terms(name: str) -> dict:
    user = ROOT / "config" / f"{name}.yaml"
    p = user if user.exists() else APP / "registry" / f"{name}.yaml"
    return yaml.safe_load(p.read_text(encoding="utf-8")), p


def _texts(meta: dict) -> list[tuple[str, str]]:
    out = [("judul", meta["title"]), ("deskripsi", meta["description"].split("Sources:")[0])]
    out += [(f"narasi {i}", t) for i, t in enumerate(meta.get("narration_scenes", []), 1)]
    out += [("teks layar", t) for t in meta.get("screen_texts", [])]
    return out


def _find(term: str, text: str) -> bool:
    return re.search(r"(?<![\w-])" + re.escape(term) + r"(?![\w-])", text, re.IGNORECASE) is not None


def rotation(vid: str, meta: dict, add):
    if meta.get("pillar") != ECON:
        add("kebijakan", f"rotasi econ_geo (maks 1 per {ROTATION_WINDOW} video)", True, "bukan econ_geo", "n/a")
        return
    prev = []
    for p in sorted(PUBLISH_META.glob("*.json")):
        if p.stem < vid:
            prev.append((p.stem, json.loads(p.read_text(encoding="utf-8")).get("pillar")))
    window = prev[-(ROTATION_WINDOW - 1):]
    clash = [k for k, pl in window if pl == ECON]
    add("kebijakan", f"rotasi econ_geo (maks 1 per {ROTATION_WINDOW} video)", not clash,
        clash or f"{len(window)} video sebelumnya tanpa econ_geo", "0 econ_geo di 4 video sebelumnya")


def freshness(meta: dict, facts_doc: dict, build: dict, add):
    if meta.get("pillar") != ECON:
        add("kebijakan", "kesegaran data econ_geo", True, "bukan econ_geo", "n/a")
        return
    reg = registry()
    now = date.today().year
    ts = {k: e for k, e in facts_doc["facts"].items() if reg.get(e.get("source"), {}).get("time_series")}
    missing = [k for k, e in ts.items() if not e.get("data_year")]
    add("kebijakan", "fakta deret waktu punya data_year", not missing, missing or f"{len(ts)} fakta", "semua")
    years = sorted({e["data_year"] for e in ts.values() if e.get("data_year")})
    old = [y for y in years if now - y > MAX_DATA_AGE]
    just = build.get("data_justification") or meta.get("data_justification")
    add("kebijakan", f"data tidak lebih tua dari {MAX_DATA_AGE} tahun (atau ada justifikasi)",
        not old or bool(just), f"tahun data {years}" + (f"; justifikasi: {just}" if just else ""),
        f">= {now - MAX_DATA_AGE}")
    shown = " ".join(t for _, t in _texts(meta))
    not_shown = [y for y in years if str(y) not in shown]
    add("kebijakan", "tahun data tampil di layar atau deskripsi", bool(years) and not not_shown,
        not_shown or years, "semua tahun data tampil")


def sensitive(vid: str, meta: dict, add):
    terms, src = _terms("sensitive_terms")
    hits = []
    for where, txt in _texts(meta):
        for cat, lst in terms.items():
            for t in lst:
                if _find(t, txt):
                    hits.append(f"{where}: '{t}' ({cat})")
    ok_file = APPROVALS / f"{vid}.sensitive_ok"
    ok = not hits or ok_file.exists()
    val = hits or "tidak ada"
    if hits and ok_file.exists():
        val = hits + [f"disetujui pemilik: {ok_file.name}"]
    elif hits and _history_ok(vid, hits):
        ok = True
        val = hits + ["izin tetap pemilik (automation.yaml long_history_ok): hanya istilah perang sejarah umum"]
    add("kebijakan", "topik sensitif (atau persetujuan .sensitive_ok)", ok, val, f"0 istilah dari {Path(src).name}")


HISTORY_TERMS = {"war", "invasion", "invaded", "occupation", "occupied", "annexation", "annexed", "ceasefire"}


def _history_ok(vid: str, hits: list[str]) -> bool:
    """Video panjang sejarah (L...): boleh lolos tanpa .sensitive_ok bila pemilik menyalakan long_history_ok DAN semua
    temuan hanya istilah perang umum (bukan nama konflik aktif, pemilu, atau wilayah sengketa di daftar)."""
    if not vid.startswith("L"):
        return False
    cfg_p = ROOT / "automation.yaml"
    cfg = (yaml.safe_load(cfg_p.read_text(encoding="utf-8")) or {}) if cfg_p.exists() else {}
    if not cfg.get("long_history_ok"):
        return False
    return all(re.search(r"'(.+)' \(war_conflict\)$", h) and re.search(r"'(.+)' \(", h).group(1).lower() in HISTORY_TERMS
               for h in hits)


def disputed(build: dict, add):
    scenes = build.get("disputed")
    if build.get("disputed_style_version") is None:
        # video lama: dirender sebelum gaya 'disputed' ada -> hitung ulang area yang terlihat, beri peringatan
        from .. import maps
        from ..spec import load_spec
        vis = set()
        try:
            for sc in load_spec(build["spec"])["scenes"]:
                v = sc["visual"]
                if v["type"] != "ranking":
                    vis |= set(maps._disputed_in(v.get("proj", "mercator"), v.get("view", "atlantic"))["name"])
        except Exception as e:   # spec tidak terbaca: laporkan, jangan menebak
            vis = {f"tidak bisa dihitung: {e}"}
        add("kebijakan", "area sengketa di peta diberi arsiran + label", not vis,
            sorted(vis) or "tidak ada yang terlihat", "dirender sebelum aturan ini; perlu render ulang bila dipakai lagi",
            severity="warn")
        return
    unstyled = [i for i, s in enumerate(scenes, 1) if s["visible"] and not s["styled"]]
    names = sorted({n for s in scenes for n in s["visible"]})
    add("kebijakan", "area sengketa di peta diberi arsiran + label", not unstyled,
        names or "tidak ada yang terlihat", "semua scene dengan area sengketa diberi gaya")


def neutrality(meta: dict, add):
    terms, _ = _terms("neutrality_terms")
    hits = [f"{w}: '{t}'" for w, txt in _texts(meta) for t in terms["terms"] if _find(t, txt)]
    add("kebijakan", "bahasa netral (kata opini/berpihak)", not hits, hits or "tidak ada", "0 (peringatan saja)",
        severity="warn")
