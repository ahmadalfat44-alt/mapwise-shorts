"""Cek format retensi untuk Shorts (dari analisa retensi 2026-12-20, analisa/2026-12-20_retensi-audiens.md).

Data: penonton paling banyak hilang di detik 4-9 (saat hook selesai dan adegan penjelasan masuk); video hit
rata-rata ditonton 17.7 dtk; penutup ajakan komentar tidak menahan penonton.
Severity "info": tercatat di laporan QC tetapi tidak menahan upload (peringatan "warn" menahan video).
"""
import re

GROUP = "retensi"
DUR = (20.0, 27.0)       # target 20-25 dtk, toleransi sampai 27
HOOK_END_MAX = 5.0       # adegan kedua (reveal) harus mulai paling lambat detik 5
HOOK_WORDS_MAX = 14
CTA = re.compile(r"\b(comment|comments|subscribe|tell me|let me know|like this)\b", re.I)


def run(build: dict, duration: float, add):
    if build.get("format", "short") != "short":
        return
    durs = build.get("scene_durations") or []
    scenes = build.get("scenes") or []
    add(GROUP, f"durasi {DUR[0]:.0f}-{DUR[1]:.0f} dtk", DUR[0] <= duration <= DUR[1], round(duration, 2),
        f"{DUR[0]:.0f}-{DUR[1]:.0f}", "info")
    if durs:
        add(GROUP, f"reveal mulai <= detik {HOOK_END_MAX:.0f}", durs[0] <= HOOK_END_MAX, round(durs[0], 2),
            f"<= {HOOK_END_MAX}", "info")
    if scenes:
        words = len(scenes[0]["narration"].split())
        add(GROUP, f"hook <= {HOOK_WORDS_MAX} kata", words <= HOOK_WORDS_MAX, words, f"<= {HOOK_WORDS_MAX}", "info")
        last = scenes[-1]["narration"]
        m = CTA.search(last)
        add(GROUP, "penutup loop (tanpa ajakan komentar/subscribe)", not m, m.group(0) if m else "-",
            "tanpa CTA", "info")
