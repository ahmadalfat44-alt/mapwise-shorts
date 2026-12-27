"""Klip Blender untuk produksi: aturan isi video panjang, cari klip yang sudah dirender, dan unduh ke blender3d/out.

    python tools/blender_clips.py check scripts/approved/L004_x.yaml   # aturan adegan Blender untuk video panjang
    python tools/blender_clips.py fetch scripts/approved/L004_x.yaml   # unduh klip dari artifact GitHub Actions

Keputusan pemilik 2026-12-22 ("Ya, pasang di produksi"): tiap video panjang baru punya adegan Blender di pembuka, lokasi
kejadian, dan klimaks; Shorts dipotong dari situ. Klip dirender workflow blender-render dan disimpan sebagai artifact
`klip-<adegan>-<sidik>`. Sidik dihitung dari isi JSON adegan, jadi adegan yang tidak berubah tidak dirender ulang.
"""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import yaml

ROOT = Path(os.environ.get("SHORTS_ROOT", Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender3d"))
import scene_spec  # noqa: E402

CLIP = re.compile(r"blender3d/out/([\w-]+)\.mp4")
# (minimal adegan, maksimal adegan, maksimal detik). Pemilik 2026-12-23: "Gunakan blender lebih banyak lagi", "Ubah sekarang";
# batas kedua untuk video 10-12 menit, dipakai bila narasinya diperkirakan 8 menit atau lebih.
LIMITS, LONG_LIMITS, LONG_SECONDS = (6, 10, 90), (10, 20, 180), 480
# Pengecualian per video, hanya atas persetujuan pemilik lewat kartu. L007: "Ya, khusus L007" (Alfath, 27 Des 2026),
# agar tiap klip dipakai sekali. Batas untuk video lain tidak berubah.
WAIVERS = {"L007_glomar": (54, 600)}   # (maksimal adegan, maksimal detik)
SEC_PER_WORD = .4        # suara Kokoro sekitar 150 kata per menit


def _clip(scene: dict) -> str | None:
    v = scene.get("visual") or {}
    m = CLIP.fullmatch(str((v.get("media") or {}).get("path", ""))) if v.get("type") == "footage" else None
    return m.group(1) if m else None


def _load(spec_path) -> dict:
    return yaml.safe_load(Path(spec_path).read_text(encoding="utf-8")) or {}


def scenes_of(spec: dict) -> list[str]:
    """Id adegan Blender yang dipakai spec, urut dan tanpa ulangan."""
    return list(dict.fromkeys(c for c in map(_clip, spec.get("scenes") or []) if c))


def scene_file(name: str) -> Path:
    return ROOT / "blender3d" / "scenes" / f"{name}.json"


def problems(spec: dict) -> list[str]:
    """Alasan video panjang belum memenuhi aturan Blender. Kosong = boleh diproduksi."""
    sc = spec.get("scenes") or []
    at = [i for i, s in enumerate(sc) if _clip(s)]
    names, out = scenes_of(spec), []
    talk = sum(len(str(s.get("narration", "")).split()) for s in sc) * SEC_PER_WORD
    low, high, most = LONG_LIMITS if talk >= LONG_SECONDS else LIMITS
    high, most = WAIVERS.get(spec.get("id"), (high, most))
    if len(names) < low:
        out.append(f"butuh minimal {low} adegan Blender berbeda, baru ada {len(names)}")
    if len(names) > high:
        out.append(f"maksimal {high} adegan Blender, ada {len(names)}")
    if not at or at[0] > 1:
        out.append("adegan Blender pertama harus di pembuka (scene 1 atau 2)")
    if not at or at[-1] < len(sc) / 2:
        out.append("butuh adegan Blender di paruh kedua (klimaks)")
    secs = {}
    for n in names:
        try:
            secs[n] = scene_spec.load(scene_file(n))["duration"]
        except (OSError, ValueError) as e:
            out.append(f"{n}: {e}")
    total = sum(secs.values())
    if total > most:
        out.append(f"total klip Blender {total:g} detik, maksimal {most}")
    for i in at:
        n, need = _clip(sc[i]), len(str(sc[i].get("narration", "")).split()) * SEC_PER_WORD
        if n in secs and need > secs[n]:
            out.append(f"scene {i + 1}: narasi sekitar {need:.0f} detik, klip {n} hanya {secs[n]:g} detik (klip akan mengulang)")
    return out


def artifact_name(scene: str) -> str:
    s = json.dumps(json.loads(scene_file(scene).read_text(encoding="utf-8")), sort_keys=True)
    return f"klip-{scene}-{hashlib.sha256(s.encode()).hexdigest()[:10]}"


def _api(path: str) -> bytes:
    return subprocess.run(["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}"], check=True, capture_output=True).stdout


def find(scene: str) -> int | None:
    """Id artifact terbaru untuk adegan ini. Artifact dari fork diabaikan: namanya bisa ditiru siapa saja."""
    rows = json.loads(_api(f"actions/artifacts?per_page=100&name={artifact_name(scene)}"))["artifacts"]
    ok = [a for a in rows if not a["expired"]
          and a["workflow_run"]["head_repository_id"] == a["workflow_run"]["repository_id"]]
    return max(ok, key=lambda a: a["created_at"])["id"] if ok else None


def missing(spec_path) -> list[str]:
    return [n for n in scenes_of(_load(spec_path)) if find(n) is None]


def fetch(spec_path) -> list[str]:
    """Unduh klip yang belum ada di disk. Kembalikan adegan yang klipnya belum dirender."""
    left, out = [], ROOT / "blender3d" / "out"
    for n in scenes_of(_load(spec_path)):
        if (out / f"{n}.mp4").exists():
            continue
        a = find(n) if os.environ.get("GITHUB_REPOSITORY") else None
        if a is None:
            left.append(n)
            continue
        out.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(_api(f"actions/artifacts/{a}/zip"))) as z:
            (out / f"{n}.mp4").write_bytes(z.read(f"{n}.mp4"))
    return left


if __name__ == "__main__":
    cmd, path = sys.argv[1:3]
    bad = {"check": lambda p: problems(_load(p)), "fetch": fetch}[cmd](path)
    print("\n".join(bad) or "OK")
    raise SystemExit(1 if bad else 0)
