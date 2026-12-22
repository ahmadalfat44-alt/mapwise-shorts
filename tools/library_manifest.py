"""Daftar file berat di folder proyek: ukuran, sha256, kelas retensi. Hanya membaca; tidak memindah/menghapus.

    python tools/library_manifest.py /mnt/project-files --out manifest.json
"""
import argparse
import hashlib
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN_BYTES = 1_000_000
ID = re.compile(r"\b(L?\d{3,4}_[a-z0-9_]+?)(?=_frames|\.|/|$)")


def classify(rel: str, vid: str | None, uploaded: dict | None) -> tuple[str, str]:
    if "/arsip/" in rel:
        return "SUMBER", "bukti riset: simpan selamanya"
    if rel.startswith("uploads/"):
        return "KIRIMAN", "kiriman pemilik: jangan disentuh"
    if rel.startswith("branding/"):
        return "MERK", "simpan selamanya"
    if vid and uploaded:
        return "TAYANG", "boleh dihapus 30 hari setelah publik, dengan OK pemilik"
    if vid:
        return "AKTIF", "belum diupload: jangan disentuh"
    return "CONTOH", "boleh dihapus 14 hari setelah keputusan pemilik, dengan OK pemilik"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    files, by_sha, total = [], defaultdict(list), 0
    for p in sorted(x for x in a.root.rglob("*") if x.is_file()):
        size, rel = p.stat().st_size, p.relative_to(a.root).as_posix()
        total += size
        if size < MIN_BYTES and "/arsip/" not in rel:
            continue
        m = ID.search(rel)
        vid = m.group(1) if m else None
        rec = ROOT / "publish" / "queue" / f"{vid}.uploaded.json"
        up = json.loads(rec.read_text(encoding="utf-8")) if vid and rec.exists() else None
        cls, rule = classify(rel, vid, up)
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        by_sha[sha].append(rel)
        files.append({"path": rel, "bytes": size, "sha256": sha, "video_id": vid, "class": cls, "retention": rule,
                      "youtube_video_id": up and up.get("youtube_video_id"),
                      "same_as_uploaded": up and up.get("sha256") == sha})
    per = defaultdict(int)
    for f in files:
        per[f["class"]] += f["bytes"]
    doc = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "total_bytes_all_files": total,
           "listed_bytes_per_class": dict(per), "duplicates": [v for v in by_sha.values() if len(v) > 1], "files": files}
    a.out.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: doc[k] for k in ("total_bytes_all_files", "listed_bytes_per_class", "duplicates")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
