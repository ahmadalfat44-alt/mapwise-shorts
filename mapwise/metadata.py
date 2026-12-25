"""Metadata publikasi (draf). Tidak ada upload di sini."""
import json

import yaml

from .paths import PUBLISH_META, REGISTRY
from .spec import fill


def build(spec: dict, facts: dict, voice: str, encode_info: dict, narration_scenes: list[str],
          screen_texts: list[str]) -> dict:
    meta = compose(spec, facts, voice, encode_info, narration_scenes, screen_texts)
    PUBLISH_META.mkdir(parents=True, exist_ok=True)
    (PUBLISH_META / f"{spec['id']}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return meta


def compose(spec: dict, facts: dict, voice: str, encode_info: dict, narration_scenes: list[str],
            screen_texts: list[str]) -> dict:
    """Susun metadata tanpa menulis file (dipakai juga oleh preflight)."""
    reg = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
    used = spec.get("sources_used", [])
    lines = [fill(s, facts) for s in spec["sources"]]
    for s in used:
        credit = reg.get(s, {}).get("credit")
        head = credit.split("(")[0].strip().lower() if credit else ""
        if credit and not any(l.lower().startswith(head) for l in lines):  # hindari kredit ganda
            lines.append(credit)
    tags = spec.get("hashtags", [])
    desc = fill(spec.get("description", "").strip(), facts)
    desc += "\n\nSources:\n" + "\n".join(f"- {s}" for s in lines)
    if spec.get("_chapters"):   # chapter YouTube: baris 'MM:SS Judul', dimulai 00:00 (setelah Sources)
        desc += "\n\nChapters:\n" + "\n".join(f"{c['start']} {c['title']}" for c in spec["_chapters"])
    if tags:
        desc += "\n\n" + " ".join(tags)
    loc = {}
    tr = spec.get("lang_id")   # terjemahan Indonesia (judul + deskripsi YouTube); suara tetap Inggris
    if tr:
        d_id = fill(tr.get("description", "").strip(), facts)
        d_id += "\n\nSumber:\n" + "\n".join(f"- {s}" for s in lines)
        if tags:
            d_id += "\n\n" + " ".join(tags)
        loc["id"] = {"title": fill(tr["title"], facts)[:100], "description": d_id[:5000]}
    meta = {
        "id": spec["id"],
        "title": fill(spec.get("youtube_title", spec["title"]), facts)[:100],
        "description": desc,
        "hashtags": tags,
        **({"localizations": loc} if loc else {}),
        "pillar": spec.get("pillar"),
        "format": spec.get("format", "short"),
        **({"derived_from": spec["derived_from"]} if spec.get("derived_from") else {}),
        "sources_used": used,
        "narration_scenes": narration_scenes,
        "screen_texts": screen_texts,
        "voice": voice,
        "encoder": encode_info.get("encoder"),
        "ai_disclosure": {
            "altered_or_synthetic_realistic": bool(spec.get("_ai_generated")),
            "reason": spec.get("_synthetic_reason") or ("Ada adegan realistis buatan AI (diberi label 'AI recreation' di layar)."
                       if spec.get("_ai_generated") else
                       "Grafis peta/data, tidak realistis; suara AI tidak meniru orang nyata (dicantumkan di deskripsi)."),
            "flag_for_review": True,
        },
        "status": "draft - belum diupload",
        **({"data_justification": spec["data_justification"]} if spec.get("data_justification") else {}),
    }
    return meta
