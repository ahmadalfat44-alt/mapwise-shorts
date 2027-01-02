# SPDX-License-Identifier: GPL-3.0-or-later
"""Baca, periksa, dan sampel adegan 3D (JSON). Tanpa bpy, supaya bisa dites dan dipakai penulis storyboard."""
import json
import math
import re
from pathlib import Path

TEMPLATES = {
    "globe": {"lon", "lat", "dist", "look_lon", "look_lat", "look"},
    "terrain": {"bearing", "dist_km", "height_km"},
    "climber": {"bearing", "dist", "height", "shift", "tilt"},
    "sea": {"x", "y", "z", "tx", "ty", "tz"},
    "polar": {"x", "y", "z", "tx", "ty", "tz"},
    "arctic": {"x", "y", "z", "tx", "ty", "tz"},
    "engine": {"x", "y", "z", "tx", "ty", "tz"},
}
MADE = {"sea": {"icebreaker", "submarine", "under_ice", "schooner", "drifter", "joyita",
                "glomar", "moonpool", "claw", "wreck", "subs", "rockall", "flannan"}, "arctic": {"camp"}, "engine": {"leak", "bridge"}, "polar": {"flight", "wreck"}}     # adegan buatan kode, bukan lokasi terukur
SIZES = {(1920, 1080), (1080, 1920)}
MAX_SECONDS = 15      # adegan utama pendek: biaya render CPU puluhan detik per frame


class SpecError(ValueError):
    pass


def _lonlat(p, where, err):
    if not (isinstance(p, (list, tuple)) and len(p) == 2 and -180 <= p[0] <= 180 and -90 <= p[1] <= 90):
        err.append(f"{where}: harus [lon, lat], dapat {p!r}")


def validate(s: dict) -> dict:
    err = []
    for k in ("id", "template", "duration", "camera", "sources"):
        if not s.get(k):
            err.append(f"'{k}' wajib diisi")
    if err:
        raise SpecError("; ".join(err))
    s = {"fps": 30, "size": [1920, 1080], "samples": 12, "markers": [], **s}
    tpl = s["template"]
    if tpl not in TEMPLATES:
        raise SpecError(f"template '{tpl}' tidak dikenal, pilihan: {sorted(TEMPLATES)}")
    if not 0 < s["duration"] <= MAX_SECONDS:
        err.append(f"duration harus 0-{MAX_SECONDS} detik")
    if s["fps"] != 30:
        err.append("fps harus 30, sama dengan pipeline")
    if tuple(s["size"]) not in SIZES:
        err.append(f"size harus salah satu dari {sorted(SIZES)}")
    if not 1 <= s["samples"] <= 128:
        err.append("samples harus 1-128")
    cam = s["camera"]
    if [c.get("t") for c in cam] != sorted({c.get("t", -1) for c in cam}) or cam[0].get("t") != 0:
        err.append("camera: 't' harus mulai dari 0 dan naik")
    for i, c in enumerate(cam):
        miss = TEMPLATES[tpl] - set(c)
        extra = set(c) - TEMPLATES[tpl] - {"t"}
        if miss or extra:
            err.append(f"camera[{i}]: kurang {sorted(miss)}, tidak dikenal {sorted(extra)}")
        elif tpl == "globe" and c["dist"] < 1.15:
            err.append(f"camera[{i}]: dist minimal 1.15 jari-jari bumi")
    if tpl == "globe":
        if not {"lon", "lat"} <= set(s.get("sun", {})):
            err.append("sun: butuh lon dan lat (titik di bumi yang tepat di bawah matahari)")
        if s.get("route"):
            if len(s["route"].get("points", [])) < 2 or len(s["route"].get("draw", [])) != 2:
                err.append("route: butuh minimal 2 points dan draw [mulai, selesai]")
            for i, p in enumerate(s["route"].get("points", [])):
                _lonlat(p, f"route.points[{i}]", err)
        for b in s.get("burst", []):
            _lonlat([b.get("lon", 999), b.get("lat", 999)], "burst", err)
            if not 80 <= b.get("km", 0) <= 1000 or not 0 <= b.get("at", -1) < s["duration"]:
                err.append("burst: km harus 80-1000 dan at di dalam durasi")
            if "reconstruction" not in s.get("note", "").lower():
                err.append("burst: 'note' wajib menyebut reconstruction")
    elif tpl in MADE:
        if s.get("scene") not in MADE[tpl]:
            err.append(f"scene harus salah satu dari {sorted(MADE[tpl])}")
        if "reconstruction" not in s.get("note", "").lower():
            err.append(f"{tpl}: 'note' wajib menyebut reconstruction, isinya buatan")
        if not {"azimuth", "elevation"} <= set(s.get("sun", {})):
            err.append("sun: butuh azimuth dan elevation")
        if tpl == "arctic":
            kinds = {"tent", "person", "child", "bear", "cub", "sled", "trap", "tracks", "cabin", "papers", "wood_pile"}
            for i, it in enumerate(s.get("items") or [{}]):
                if it.get("kind") not in kinds:
                    err.append(f"items[{i}]: kind harus salah satu dari {sorted(kinds)}")
                elif it["kind"] == "tracks":
                    if not (len(it.get("from", [])) == 2 and len(it.get("to", [])) == 2):
                        err.append(f"items[{i}]: tracks butuh from dan to [x, y]")
                elif len(it.get("at", [])) != 2:
                    err.append(f"items[{i}]: butuh at [x, y]")
        if s.get("scene") == "rockall":
            kinds = {"box", "pod", "barrels", "plaque", "flag", "person", "spy", "helicopter", "dinghy", "vessel", "reef"}
            need = {"helicopter": ("from", "to"), "dinghy": ("from",), "vessel": ("from",), "reef": ("at",)}
            for i, it in enumerate(s.get("items", [])):
                if it.get("kind") not in kinds:
                    err.append(f"items[{i}]: kind harus salah satu dari {sorted(kinds)}")
                elif not all(k in it for k in need.get(it["kind"], ())):
                    err.append(f"items[{i}]: {it['kind']} butuh {need[it['kind']]}")
        if s.get("scene") == "flannan":
            rooms = {"kitchen", "entry", "lamp", "desk", "slate", "coat"}
            if s.get("room") is not None and s["room"] not in rooms:
                err.append(f"room harus salah satu dari {sorted(rooms)}")
            for i, it in enumerate(s.get("items", [])):
                if it.get("kind") != "vessel" or "from" not in it:
                    err.append(f"items[{i}]: flannan hanya menerima vessel dengan from")
            if not all(len(p) >= 3 for p in s.get("people", [])):
                err.append("people: tiap orang butuh [x, y, z]")
        if s["markers"]:
            err.append(f"{tpl}: markers tidak didukung, adegannya bukan lokasi terukur")
    else:
        _lonlat(s.get("center"), "center", err)
        if tpl == "climber":
            _lonlat(s.get("look_at"), "look_at", err)
            if "reconstruction" not in s.get("note", "").lower():
                err.append("climber: 'note' wajib menyebut reconstruction, orangnya buatan")
        if not {"azimuth", "elevation"} <= set(s.get("sun", {})):
            err.append("sun: butuh azimuth dan elevation")
        s.setdefault("zoom", 11)
        s.setdefault("tiles", 6)
        s.setdefault("exaggeration", 1.0)
        if s["exaggeration"] != 1 and "exaggerat" not in s.get("note", "").lower():
            err.append("exaggeration bukan 1: 'note' wajib menyebut relief exaggerated untuk label di layar")
        for m in s.get("imagery", []):
            if not re.fullmatch(r"S2[A-D]_\d{1,2}[A-Z]{3}_\d{8}_\d_L2A", str(m)):
                err.append(f"imagery: '{m}' bukan nama citra Sentinel-2 L2A")
        if s.get("imagery") and not any("Copernicus Sentinel" in x for x in s["sources"]):
            err.append("imagery: 'sources' wajib menyebut Copernicus Sentinel data")
    for i, m in enumerate(s["markers"]):
        _lonlat(m, f"markers[{i}]", err)
    if err:
        raise SpecError("; ".join(err))
    return s


def load(path) -> dict:
    return validate(json.loads(Path(path).read_text(encoding="utf-8")))


def n_frames(s) -> int:
    return round(s["duration"] * s["fps"])


def smooth(p):
    p = min(1.0, max(0.0, p))
    return p * p * p * (p * (6 * p - 15) + 10)


def camera_at(s, t) -> dict:
    ks = s["camera"]
    if t <= ks[0]["t"]:
        return dict(ks[0])
    for a, b in zip(ks, ks[1:]):
        if t <= b["t"]:
            p = smooth((t - a["t"]) / (b["t"] - a["t"]))
            return {k: a[k] + (b[k] - a[k]) * p for k in a}
    return dict(ks[-1])


def shards(n, k):
    """Bagi n frame ke k pekerjaan: [(awal, akhir), ...] tanpa celah dan tanpa tumpang tindih."""
    k = max(1, min(k, n))
    cut = [round(i * n / k) for i in range(k + 1)]
    return list(zip(cut, cut[1:]))


def tile_xy(lon, lat, z):
    """Posisi pecahan ubin Web Mercator."""
    r = math.radians(lat)
    n = 2 ** z
    return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(r)) / math.pi) / 2 * n


def tile_lonlat(x, y, z):
    n = 2 ** z
    return x / n * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
