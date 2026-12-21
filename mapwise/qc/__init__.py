"""QC lanjutan Mapwise. Lolos QC otomatis != boleh upload: setiap video tetap wajib direview pemilik.

    python -m mapwise.qc <id>      # jalankan ulang QC dari artefak build
"""
import json
from datetime import datetime, timezone

from ..paths import FACTS_DIR, LOGS, PUBLISH_META, QC_REPORTS
from . import checks, longform, policy, retention, technical

MANUAL_REVIEW = [
    "Tonton video penuh dengan suara: tempo, transisi, tidak ada frame aneh",
    "Dengarkan pelafalan semua nama tempat",
    "Cocokkan angka di layar dengan facts.json dan sumbernya",
    "Pastikan peta/visual tidak menyesatkan (proyeksi, warna, skala)",
    "Judul jujur dan sesuai isi (bukan clickbait)",
    "Retensi: hook tidak membocorkan jawaban di detik pertama; detik 4-9 berisi reveal visual, bukan penjelasan",
    "Deskripsi: sumber + atribusi benar, hashtag relevan",
    "Bila ada area sengketa di peta: pastikan arsiran + label netral, tanpa klaim kepemilikan",
    "Untuk econ_geo: cek tahun data, sumber, dan bahasa netral (tanpa opini politik)",
    "Putuskan label konten AI (umumnya tidak perlu untuk grafis peta; suara AI dicantumkan di deskripsi)",
    "Setujui atau tolak untuk upload (upload hanya setelah persetujuan pemilik)",
]


def run_all(vid: str) -> dict:
    build = json.loads((LOGS / f"build_{vid}.json").read_text(encoding="utf-8"))
    meta = json.loads((PUBLISH_META / f"{vid}.json").read_text(encoding="utf-8"))
    facts_doc = json.loads((FACTS_DIR / f"{vid}.json").read_text(encoding="utf-8"))
    mp4 = build["output"]
    results = []

    def add(group, check, ok, value, expected, severity="error"):
        results.append({"group": group, "check": check, "ok": bool(ok), "value": value, "expected": expected,
                        "severity": severity})

    tech = technical.run(mp4, build, add)
    sp = checks.speech(build, add)
    fc = checks.factcheck(meta, facts_doc, add)
    hashes, uq = checks.uniqueness(vid, meta, mp4, tech["duration"], add)
    checks.licensing(meta, add)
    checks.metadata(meta, add)
    policy.rotation(vid, meta, add)
    policy.freshness(meta, facts_doc, build, add)
    policy.sensitive(vid, meta, add)
    policy.disputed(build, add)
    policy.neutrality(meta, add)
    retention.run(build, tech["duration"], add)
    if build.get("format") == "long":
        longform.run(build, meta, add)
    report = {
        "id": vid, "file": mp4, "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "passed_automatic": all(r["ok"] or r["severity"] in ("warn", "info") for r in results),
        "n_checks": len(results), "n_failed": sum(not r["ok"] and r["severity"] == "error" for r in results),
        "n_warnings": sum(not r["ok"] and r["severity"] == "warn" for r in results),
        "n_info": sum(not r["ok"] and r["severity"] == "info" for r in results),
        "checks": results, "technical": tech, "speech": {"wer": sp["wer"], "errors": sp["errors"]},
        "facts": fc, "uniqueness": uq, "keyframe_phash": hashes, "manual_review": MANUAL_REVIEW,
        "format": build.get("format", "short"),
    }
    QC_REPORTS.mkdir(parents=True, exist_ok=True)
    (QC_REPORTS / f"{vid}.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    (QC_REPORTS / f"{vid}.md").write_text(to_markdown(report, meta), encoding="utf-8")
    return report


def to_markdown(r: dict, meta: dict) -> str:
    st = ("LOLOS" if r["passed_automatic"] else f"GAGAL ({r['n_failed']} cek)") + \
        (f", {r['n_warnings']} peringatan" if r.get("n_warnings") else "")
    t = r["technical"]
    lines = [f"# QC {r['id']}: {st}", "",
             f"Judul: {meta['title']}  ", f"File: `{r['file']}`  ",
             f"Durasi {t['duration']} dtk · {t['lufs']} LUFS · true peak {t['true_peak']} dB · "
             f"WER {r['speech']['wer']:.1%} · kemiripan teks {r['uniqueness']['text_sim']} · "
             f"jarak pHash min {r['uniqueness']['phash_min_dist']}", "",
             "| Grup | Cek | Hasil | Nilai | Syarat |", "|---|---|---|---|---|"]
    for c in r["checks"]:
        val = c["value"] if not isinstance(c["value"], list) else "; ".join(map(str, c["value"])) or "-"
        res = "OK" if c["ok"] else {"warn": "**PERINGATAN**", "info": "CATATAN"}.get(c.get("severity"), "**GAGAL**")
        lines.append(f"| {c['group']} | {c['check']} | {res} | {val} | {c['expected']} |")
    if r["speech"]["errors"]:
        lines += ["", "Selisih transkrip Whisper vs naskah:"]
        lines += [f"- {e['type']}: naskah '{e['script']}' / terdengar '{e['heard']}'" for e in r["speech"]["errors"]]
    lines += ["", "## Review manual pemilik", ""] + [f"- [ ] {m}" for m in r["manual_review"]]
    return "\n".join(lines) + "\n"
