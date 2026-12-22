"""Pre-flight satu video JADI sebelum upload/repost. Hanya membaca file; tidak upload, tidak mengubah apa pun.

    python tools/preflight_assets.py <video.mp4> --id L003_u2_1960 --kind long [--srt a.srt ...] [--thumb t.jpg] [--out lapor.json]

Cek teknis memakai mapwise/qc/technical.py yang sama dengan QC produksi, ditambah: sinkron audio-gambar, akhir
subtitle, thumbnail, rencana 10 langkah, dan catatan upload (belum pernah, tidak menggantung, breaker tertutup).
Status: OK, GAGAL (jangan upload), atau CEK (butuh mata manusia). Exit 0 bila tidak ada GAGAL.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("SHORTS_ROOT", str(ROOT))   # paths.py: catatan upload dibaca dari repo ini
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from ci_run import plan_ready  # noqa: E402
from mapwise.publish import uploader  # noqa: E402
from mapwise.qc import technical  # noqa: E402

DUR = {"short": (20, 27), "long": (270, 390)}   # editorial.md (Short) dan keputusan pemilik 21 Des (panjang ~5 menit)
AV_GAP_MAX = 0.15                               # dtk selisih panjang jalur gambar dan suara


def srt_end(p: Path) -> float:
    t = re.findall(r"--> (\d+):(\d+):(\d+)[,.](\d+)", p.read_text(encoding="utf-8-sig"))
    return max((int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000 for h, m, s, ms in t), default=0.0)


def run(mp4: Path, vid: str, kind: str, srts: list[Path], thumb: Path | None) -> dict:
    out = []

    def add(group, check, ok, value, expected="", severity="error"):
        out.append({"group": group, "check": check, "status": "OK" if ok else ("GAGAL" if severity == "error" else "CEK"),
                    "value": value, "expected": expected})

    technical.PROFILES[kind]["dur"] = DUR[kind]
    # posisi subtitle hanya diketahui saat build, jadi baris itu dibuang di bawah dan diganti cek manual
    stats = technical.run(str(mp4), {"format": kind, "caption_bottom_max": 0}, add)
    out[:] = [c for c in out if "subtitle di dalam" not in c["check"] and "area aman" not in c["check"]]
    add("teknis", "posisi teks di area aman", False, "tidak bisa dibaca dari MP4 jadi", "lihat frame", "warn")
    s = {x["codec_type"]: float(x.get("duration", 0)) for x in technical.probe(str(mp4))["streams"]}
    gap = abs(s.get("video", 0) - s.get("audio", 0))
    add("sinkron", f"selisih gambar-suara <= {AV_GAP_MAX} dtk", gap <= AV_GAP_MAX, round(gap, 3))
    for p in srts:
        end = srt_end(p)
        add("sinkron", f"subtitle {p.name} selesai sebelum video habis", 0 < end <= stats["duration"] + 0.1, round(end, 2),
            f"<= {stats['duration']}")
    if kind == "long":
        ok, val = False, "tidak ada"
        if thumb and thumb.exists():
            from PIL import Image
            with Image.open(thumb) as im:
                ok, val = im.size == (1280, 720) and thumb.stat().st_size < 2 * 2**20, f"{im.size} {thumb.stat().st_size} B"
        add("aset", "thumbnail 1280x720 < 2 MB", ok, val)
    add("aturan", "rencana 10 langkah SIAP PRODUKSI", plan_ready(vid), f"plans/{vid}.md")
    done, intent = uploader.QUEUE / f"{vid}.uploaded.json", uploader.intent_path(vid)
    add("upload", "belum pernah diupload", not done.exists(), done.name if done.exists() else "belum")
    add("upload", "tidak ada upload menggantung", not intent.exists(), intent.name if intent.exists() else "bersih")
    until = uploader.breaker_open()
    add("upload", "breaker upload YouTube tertutup", not until, until or "tertutup")
    n = {k: sum(c["status"] == k for c in out) for k in ("OK", "GAGAL", "CEK")}
    return {"id": vid, "kind": kind, "file": mp4.name, "sha256": hashlib.sha256(mp4.read_bytes()).hexdigest(),
            "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "verdict": "GAGAL" if n["GAGAL"] else "LOLOS, sisa cek manual", "count": n, "stats": stats, "checks": out}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4", type=Path)
    ap.add_argument("--id", required=True)
    ap.add_argument("--kind", choices=list(DUR), required=True)
    ap.add_argument("--srt", type=Path, nargs="*", default=[])
    ap.add_argument("--thumb", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    r = run(a.mp4, a.id, a.kind, a.srt, a.thumb)
    for c in r["checks"]:
        print(f"{c['status']:5} [{c['group']}] {c['check']}: {c['value']}")
    print("HASIL", r["id"], r["verdict"], r["count"])
    if a.out:
        a.out.write_text(json.dumps(r, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 1 if r["count"]["GAGAL"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
