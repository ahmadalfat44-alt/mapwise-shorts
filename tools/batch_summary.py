"""Ringkasan review satu batch video ke qc/reports/batch_<tanggal>.md.

    python tools\\batch_summary.py 2026-12-13 0005_african_borders 0006_internet ...
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mapwise.paths import FACTS_DIR, LOGS, PUBLISH_META, QC_REPORTS, ROOT  # noqa: E402

day, ids = sys.argv[1], sys.argv[2:]
L = [f"# Batch review {day}", "",
     "| Video | Judul | Durasi | QC | LUFS | True peak | WER | Kemiripan maks | pHash min | Build |",
     "|---|---|---|---|---|---|---|---|---|---|"]
details = []
for vid in ids:
    qc = json.loads((QC_REPORTS / f"{vid}.json").read_text(encoding="utf-8"))
    meta = json.loads((PUBLISH_META / f"{vid}.json").read_text(encoding="utf-8"))
    fx = json.loads((FACTS_DIR / f"{vid}.json").read_text(encoding="utf-8"))["facts"]
    b = json.loads((LOGS / f"build_{vid}.json").read_text(encoding="utf-8"))
    t, u = qc["technical"], qc["uniqueness"]
    ok = qc["n_checks"] - qc["n_failed"] - qc.get("n_warnings", 0)
    warn = f" ({qc['n_warnings']} peringatan)" if qc.get("n_warnings") else ""
    L.append(f"| {vid} | {meta['title']} | {t['duration']:.1f} dtk | {ok}/{qc['n_checks']}{warn} | {t['lufs']} | "
             f"{t['true_peak']} | {qc['speech']['wer']:.1%} | {u['text_sim']} ({u['text_sim_vs']}) | "
             f"{u['phash_min_dist']} | {b.get('timings_sec', {}).get('total', '?')} dtk |")
    d = [f"## {vid}: {meta['title']}", "", f"- MP4: `{b['output']}`", f"- Pilar: {meta.get('pillar')}",
         f"- Sumber: {', '.join(meta.get('sources_used', []))}", "- Narasi:"]
    d += [f"  {i}. {n}" for i, n in enumerate(meta["narration_scenes"], 1)]
    d += ["- Fakta (nilai tampil ← mentah · sumber · cara hitung):"]
    for k, e in fx.items():
        if e["kind"] == "number":
            d.append(f"  - `{k}` = **{e['display']}** ← {e['raw']} · {e['source']} · {e['method']}")
        elif not k.endswith("_iso3"):
            d.append(f"  - `{k}` = **{e['display']}** · {e['source']}")
    failed = [c for c in qc["checks"] if not c["ok"] and c.get("severity") not in ("warn", "info")]
    warns = [c for c in qc["checks"] if not c["ok"] and c.get("severity") == "warn"]
    d += ["- QC gagal: " + ("; ".join(f"{c['check']} ({c['value']})" for c in failed) if failed else "tidak ada"),
          "- QC peringatan: " + ("; ".join(f"{c['check']} ({c['value']})" for c in warns) if warns else "tidak ada"),
          f"- File persetujuan: `{ROOT / 'qc' / 'approvals' / (vid + '.approved')}` "
          f"({'ADA' if (ROOT / 'qc' / 'approvals' / (vid + '.approved')).exists() else 'belum ada'})", ""]
    details += d
L += ["", "Checklist review pemilik per video: tonton penuh, cek pelafalan nama, cek angka vs fakta, judul jujur, "
      "label AI (rekomendasi: tidak perlu untuk grafis peta), lalu setujui dengan membuat file .approved.", ""]
out = QC_REPORTS / f"batch_{day}.md"
out.write_text("\n".join(L + details) + "\n", encoding="utf-8")
print(out)
