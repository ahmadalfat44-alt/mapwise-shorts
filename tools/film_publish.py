"""QC dan upload film yang sudah jadi (dirender di luar mapwise.build, mis. prototype/u2_1960/film).

    python tools/film_publish.py <id> --qc        # QC -> qc/reports/<id>.json
    python tools/film_publish.py <id> --upload    # QC, lalu upload lewat mapwise.publish.uploader (semua gerbangnya berlaku)

Masukan: renders/draft/<id>.mp4, <id>.<lang>.srt, <id>_thumb.jpg, <id>.timeline.json dan publish/metadata/<id>.json,
research/facts/<id>.json. Ceknya fungsi yang sama dengan mapwise.qc.run_all. Yang tidak berlaku ditulis di `not_run`.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.setdefault("SHORTS_ROOT", str(Path(__file__).resolve().parents[1])))
sys.path.insert(0, str(ROOT))
from mapwise import align  # noqa: E402
from mapwise.paths import FACTS_DIR, FFMPEG, PUBLISH_META, QC_REPORTS, RENDERS_DRAFT  # noqa: E402
from mapwise.publish import uploader  # noqa: E402
from mapwise.qc.policy import APPROVALS  # noqa: E402
from mapwise.qc import checks, policy, technical, to_markdown  # noqa: E402

NOT_RUN = {
    "angka dalam bentuk kata": "narasi sejarah memakai angka dalam kata; tiap klaim ditelusuri di tabel fakta plans/<id>.md",
    "retensi & longform": "mengukur struktur spec mapwise.build, yang tidak dipakai film ini",
    "pilar berbeda (hanya Short turunan)": "keputusan pemilik 2026-12-22: tiap video panjang dipotong jadi 2 Short",
    "rotasi/kesegaran econ_geo": "bukan econ_geo",
}


def whisper_scenes(mp4: Path, lines: list[dict], hotwords: bool = True) -> list[dict]:
    """Transkrip per kalimat dari audio AKHIR (dengan musik), jadi yang dinilai sama dengan yang didengar penonton."""
    # daftar nama yang panjang membuat Whisper berhalusinasi (L005: WER 12,5% dengan hotwords, 4,7% tanpa)
    hot = align.proper_nouns(" ".join(x["en"] for x in lines)) if hotwords else None
    out = []
    with tempfile.TemporaryDirectory() as d:
        for i, x in enumerate(lines):
            wav = Path(d) / f"{i}.wav"
            subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", f"{max(0, x['t'] - .1):.3f}", "-t", f"{x['d'] + .25:.3f}",
                            "-i", str(mp4), "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)
            out.append({"narration": x["en"], "whisper_words": align.transcribe(wav, hot)})
    return out


def waived(vid: str, check: str, value) -> bool:
    """Pengecualian satu cek untuk satu video, hanya bila pemilik sudah menyetujui video itu (.approved).
    <id>.waive = {"nama cek": [kata]}; semua temuan (bagian sebelum " -> " atau " (") harus terdiri dari kata-kata itu."""
    f, appr = APPROVALS / f"{vid}.waive", APPROVALS / f"{vid}.approved"
    if not f.exists() or not appr.exists():
        return False
    allowed = set(json.loads(f.read_text(encoding="utf-8")).get(check, []))
    items = value if isinstance(value, list) else [value]
    return bool(allowed and items) and all(set(str(x).split(" -> ")[0].split(" (")[0].split()) <= allowed for x in items)


def qc(vid: str) -> dict:
    mp4 = RENDERS_DRAFT / f"{vid}.mp4"
    meta = json.loads((PUBLISH_META / f"{vid}.json").read_text(encoding="utf-8"))
    facts = json.loads((FACTS_DIR / f"{vid}.json").read_text(encoding="utf-8"))
    tl = json.loads((RENDERS_DRAFT / f"{vid}.timeline.json").read_text(encoding="utf-8"))
    results = []

    def add(group, check, ok, value, expected, severity="error"):
        if check.startswith("tidak ada angka dalam bentuk kata"):
            return
        if meta.get("derived_from") and check.startswith("pilar berbeda"):
            return      # keputusan pemilik 2026-12-22: 2 Short per video panjang, jadi pilarnya pasti sama
        if not ok and waived(vid, check, value):
            ok, value = True, f"DIKECUALIKAN pemilik (qc/approvals/{vid}.waive): {value}"
        results.append({"group": group, "check": check, "ok": bool(ok), "value": value, "expected": expected,
                        "severity": severity})

    build = {"id": vid, "format": meta["format"], "caption_bottom_max": meta["caption_bottom_max"],
             "scenes": whisper_scenes(mp4, tl["lines"], meta.get("whisper_hotwords", True)),
             # peta film tidak menggambar garis batas negara, jadi tidak ada area sengketa yang ditampilkan
             "disputed_style_version": 1, "disputed": []}
    tech = technical.run(str(mp4), build, add)
    sp = checks.speech(build, add)
    fc = checks.factcheck(meta, facts, add)
    hashes, uq = checks.uniqueness(vid, meta, str(mp4), tech["duration"], add)
    checks.licensing(meta, add)
    checks.metadata(meta, add)
    policy.sensitive(vid, meta, add)
    policy.disputed(build, add)
    policy.neutrality(meta, add)
    bad = [r for r in results if not r["ok"]]
    report = {"id": vid, "file": str(mp4), "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "passed_automatic": not [r for r in bad if r["severity"] == "error"], "n_checks": len(results),
              "n_failed": sum(r["severity"] == "error" for r in bad), "n_warnings": sum(r["severity"] == "warn" for r in bad),
              "n_info": 0, "checks": results, "not_run": NOT_RUN, "technical": tech,
              "speech": {"wer": sp["wer"], "errors": sp["errors"]}, "facts": fc, "uniqueness": uq,
              "keyframe_phash": hashes, "manual_review": ["Ditonton dan disetujui pemilik (lihat qc/approvals)"],
              "format": meta["format"]}
    QC_REPORTS.mkdir(parents=True, exist_ok=True)
    (QC_REPORTS / f"{vid}.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    (QC_REPORTS / f"{vid}.md").write_text(to_markdown(report, meta), encoding="utf-8")
    for r in results:
        print("OK   " if r["ok"] else r["severity"].upper(), f"[{r['group']}] {r['check']}: {r['value']}")
    print(f"WER {sp['wer']}", json.dumps(sp["errors"], ensure_ascii=False)[:3000])
    print(f"QC {vid}: {report['n_checks']} cek, {report['n_failed']} gagal, {report['n_warnings']} peringatan")
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("id")
    ap.add_argument("--qc", action="store_true")
    ap.add_argument("--upload", action="store_true")
    a = ap.parse_args()
    if a.upload and (ROOT / "qc" / "hold" / f"{a.id}.hold").exists():
        print(f"Tidak diupload: ditahan (qc/hold/{a.id}.hold)")
        return 3
    r = qc(a.id)
    if r["n_failed"] or r["n_warnings"]:
        print("Tidak diupload: QC belum bersih")
        return 2
    if not a.upload:
        return 0
    if not uploader.scheduled_at(a.id):
        print("Tidak diupload: jadwal tayang tidak ada atau sudah lewat")
        return 3
    blocked = [g for g in uploader.gates(a.id) if not g["ok"]]
    if blocked:
        print("DITOLAK:", json.dumps(blocked, ensure_ascii=False))
        return 3
    body = uploader.build_body(a.id)
    meta = json.loads((PUBLISH_META / f"{a.id}.json").read_text(encoding="utf-8"))
    body["snippet"]["tags"] = meta.get("tags") or body["snippet"]["tags"]
    rec = uploader.upload(a.id, body)
    print(json.dumps(rec, indent=2))
    return 0 if rec["publish_at"] == rec["requested_publish_at"] else 4


if __name__ == "__main__":
    raise SystemExit(main())
