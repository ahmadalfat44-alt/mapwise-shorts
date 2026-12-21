"""Ringkasan review video panjang ke qc/reports/<id>.md (dipanggil setelah build).

    python tools\\long_summary.py L001_map_projections
Isi: status QC, durasi, chapter, waktu build + beban CPU/RAM, naskah lengkap per bab, fakta + sumber (+URL), hasil QC.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mapwise.paths import FACTS_DIR, LOGS, PUBLISH_META, QC_REPORTS  # noqa: E402

vid = sys.argv[1]
qc = json.loads((QC_REPORTS / f"{vid}.json").read_text(encoding="utf-8"))
meta = json.loads((PUBLISH_META / f"{vid}.json").read_text(encoding="utf-8"))
fx = json.loads((FACTS_DIR / f"{vid}.json").read_text(encoding="utf-8"))["facts"]
b = json.loads((LOGS / f"build_{vid}.json").read_text(encoding="utf-8"))
_up = PUBLISH_META.parent / "queue" / f"{vid}.uploaded.json"
up = json.loads(_up.read_text(encoding="utf-8")) if _up.exists() else None
t = qc["technical"]
fails = [c for c in qc["checks"] if not c["ok"] and c.get("severity") not in ("warn", "info")]
warns = [c for c in qc["checks"] if not c["ok"] and c.get("severity") == "warn"]
n_ok = qc["n_checks"] - len(fails) - len(warns)
L = [f"# Review video panjang {vid}", "",
     f"Judul: **{meta['title']}**  ",
     f"MP4: `{b['output']}`  ", f"Thumbnail: `{(b.get('thumbnail') or {}).get('path')}`  ",
     f"Durasi {t['duration'] / 60:.2f} menit ({t['duration']} dtk) · {t['lufs']} LUFS · true peak {t['true_peak']} dB · "
     f"WER {qc['speech']['wer']:.1%} · kemiripan teks {qc['uniqueness']['text_sim']} ({qc['uniqueness']['text_sim_vs']})",
     "", f"**QC: {n_ok}/{qc['n_checks']} lolos, {len(fails)} GAGAL, {len(warns)} PERINGATAN.** " +
          (f"Diupload {up['privacy'].upper()}: https://youtu.be/{up['youtube_video_id']} (thumbnail kustom: {up.get('thumbnail')})" if up else "Belum diupload."), "",
     "## Chapter (otomatis di deskripsi)", ""]
L += [f"- {c['start']} {c['title']} ({c['duration_sec']:.0f} dtk)" for c in b["chapters"]]
L += ["", "## Waktu build & beban", "", "| Tahap | Waktu (dtk) | CPU rata-rata | CPU maks | RAM sistem maks | RSS Python maks |",
      "|---|---|---|---|---|---|"]
res = b.get("resources", {})
stages = res.get("stages", {})
names = {"facts": "facts", "tts": "tts", "whisper": "whisper", "visuals": "visuals", "encode": "encode", "qc": "qc"}
for k, v in b.get("timings_sec", {}).items():
    s = stages.get(names.get(k, k), {})
    L.append(f"| {k} | {v} | {s.get('cpu_avg_pct', '-')}% | {s.get('cpu_max_pct', '-')}% | "
             f"{s.get('ram_used_max_gb', '-')} GB | {s.get('python_rss_max_gb', '-')} GB |")
L += ["", f"CPU logis: {res.get('cpu_logical')}, RAM total: {res.get('ram_total_gb')} GB. CPU = beban seluruh sistem "
      "(termasuk FFmpeg/ONNX). Frame unik: " + str(b.get("unique_frames")), ""]
L += ["## Naskah lengkap", ""]
chap_at = {c["title"] for c in b["chapters"]}
spec_scenes = b["scenes"]
i_ch = 0
for i, s in enumerate(spec_scenes):
    if i_ch < len(b["chapters"]) and abs(sum(b["scene_durations"][:i]) - b["chapters"][i_ch]["start_sec"]) < 0.05:
        L += ["", f"### {b['chapters'][i_ch]['start']} {b['chapters'][i_ch]['title']}", ""]
        i_ch += 1
    L.append(f"{i + 1}. {s['narration']}")
L += ["", f"Jumlah kata: {sum(len(s['narration'].split()) for s in spec_scenes)}", "",
      "## Fakta (nilai tampil ← mentah · sumber · cara hitung)", ""]
for k, e in fx.items():
    url = f" · <{e['url']}>" if e.get("url") else ""
    raw = f" ← {e['raw']}" if e["kind"] == "number" else ""
    L.append(f"- `{k}` = **{e['display']}**{raw} · {e['source']}{url} · {e['method']}")
L += ["", "## Hasil QC", "", "| Grup | Cek | Hasil | Nilai | Syarat |", "|---|---|---|---|---|"]
for c in qc["checks"]:
    val = c["value"] if not isinstance(c["value"], list) else "; ".join(map(str, c["value"])) or "-"
    res_ = "OK" if c["ok"] else ("**PERINGATAN**" if c.get("severity") == "warn" else "**GAGAL**")
    L.append(f"| {c['group']} | {c['check']} | {res_} | {val} | {c['expected']} |")
if qc["speech"]["errors"]:
    L += ["", "Selisih transkrip Whisper vs naskah:"]
    L += [f"- {e['type']}: naskah '{e['script']}' / terdengar '{e['heard']}'" for e in qc["speech"]["errors"]]
L += ["", "## Deskripsi YouTube (draf)", "", "```", meta["description"], "```", "",
      "## Review manual pemilik", ""] + [f"- [ ] {m}" for m in qc["manual_review"]]
out = QC_REPORTS / f"{vid}.md"
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(out)
