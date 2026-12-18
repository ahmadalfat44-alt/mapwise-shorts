"""Cek khusus video panjang: chapter, visual diam, thumbnail, porsi isi baru vs Short asal."""
import json
import re

from PIL import Image

from ..paths import PUBLISH_META
from .checks import _tokens

VISUAL_HOLD_MAX = 8.0     # dtk visual (tanpa subtitle) tidak berubah
NEW_CONTENT_MIN = 0.60    # porsi kalimat baru dibanding Short asal
SENT_SIM_MAX = 0.5        # kalimat dianggap 'mirip' bila Jaccard token >= ini


def _sentences(texts):
    return [s for t in texts for s in re.split(r"(?<=[.!?])\s+", t) if s.strip()]


def run(build: dict, meta: dict, add):
    ch = build.get("chapters", [])
    desc = meta["description"]
    lines = re.findall(r"^(\d{1,2}:\d{2}(?::\d{2})?) (.+)$", desc, re.M)
    problems = []
    if not ch or ch[0]["start"] != "00:00":
        problems.append("tidak mulai 00:00")
    if len(ch) < 3:
        problems.append(f"hanya {len(ch)} chapter")
    short = [c["title"] for c in ch if c["duration_sec"] < 10]
    if short:
        problems.append(f"< 10 dtk: {short}")
    if [l[0] for l in lines] != [c["start"] for c in ch]:
        problems.append("baris chapter di deskripsi tidak cocok")
    add("video panjang", "chapter valid (00:00, >= 3, tiap >= 10 dtk, ada di deskripsi)", not problems,
        problems or f"{len(ch)} chapter", "valid")
    holds = build.get("visual_holds", [])
    worst = max(holds, key=lambda h: h["max_hold_sec"]) if holds else {"scene": None, "max_hold_sec": 0}
    add("video panjang", f"visual tidak diam > {VISUAL_HOLD_MAX:g} dtk (subtitle tidak dihitung)",
        worst["max_hold_sec"] <= VISUAL_HOLD_MAX, f"{worst['max_hold_sec']} dtk (scene {worst['scene']})",
        f"<= {VISUAL_HOLD_MAX:g}")
    th = build.get("thumbnail") or {}
    ok = False
    if th.get("path"):
        with Image.open(th["path"]) as im:
            ok = im.size == (1280, 720) and th["bytes"] < 2 * 2**20
            val = f"{im.size[0]}x{im.size[1]}, {th['bytes'] // 1024} KB"
    else:
        val = "tidak ada"
    add("video panjang", "thumbnail 1280x720 < 2 MB", ok, val, "1280x720")
    src = build.get("derived_from")
    if src and (PUBLISH_META / f"{src}.json").exists():
        old = [set(_tokens(s)) for s in _sentences(json.loads((PUBLISH_META / f"{src}.json")
                                                             .read_text(encoding="utf-8"))["narration_scenes"])]
        new = _sentences(meta["narration_scenes"])
        fresh = 0
        for s in new:
            t = set(_tokens(s))
            sim = max((len(t & o) / len(t | o) for o in old if t | o), default=0)
            fresh += sim < SENT_SIM_MAX
        share = fresh / max(1, len(new))
        add("video panjang", f"isi baru vs {src} >= {NEW_CONTENT_MIN:.0%} kalimat", share >= NEW_CONTENT_MIN,
            f"{share:.0%} ({fresh}/{len(new)} kalimat)", f">= {NEW_CONTENT_MIN:.0%}")
    else:
        add("video panjang", "isi baru vs Short asal", not src, src or "tidak diturunkan dari Short", "n/a")
