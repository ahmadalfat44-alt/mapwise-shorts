"""Memuat & memvalidasi spec video (YAML)."""
from pathlib import Path

import yaml

REQUIRED = ("id", "title", "scenes", "sources")


def load_spec(path) -> dict:
    path = Path(path)
    with open(path, encoding="utf-8") as f:
        spec = yaml.safe_load(f)
    missing = [k for k in REQUIRED if not spec.get(k)]
    if missing:
        raise ValueError(f"{path.name}: field wajib kosong: {missing}")
    for i, sc in enumerate(spec["scenes"], 1):
        if not sc.get("narration") or not sc.get("visual", {}).get("type"):
            raise ValueError(f"{path.name}: scene {i} butuh 'narration' dan 'visual.type'")
    spec.setdefault("voice", "af_heart")
    spec.setdefault("speed", 1.0)
    spec.setdefault("hashtags", [])
    spec["_path"] = str(path)
    return spec


def fill(text: str, facts: dict) -> str:
    """Isi placeholder {nama} dari hasil hitung fakta."""
    return text.format(**facts) if facts else text
