"""Cek teknis: format, durasi, hitam/beku, hening, clipping, loudness, area aman teks."""
import json
import re
import subprocess

from ..maps import SAFE_BOTTOM
from ..paths import FFMPEG, FFPROBE

FREEZE_MAX = 3.0     # dtk tanpa perubahan gambar sama sekali
SILENCE_MAX = 1.5    # dtk
# Profil video: Shorts (default lama) dan video panjang 16:9.
PROFILES = {
    "short": dict(res=(1080, 1920), dur=(20, 27), freeze=FREEZE_MAX),
    "long": dict(res=(1920, 1080), dur=(600, 720), freeze=8.0),   # 10-12 menit, keputusan pemilik 2026-12-23
}
# Video panjang yang disetujui saat aturannya masih sekitar 5 menit.
LONG_5_MIN = ("L003_", "L004_")


def duration_range(kind: str, vid: str = "") -> tuple:
    if kind == "long" and vid.startswith(LONG_5_MIN):
        return 270, 390
    return PROFILES[kind]["dur"]


def _ff(args):
    p = subprocess.run([FFMPEG, "-hide_banner", "-nostats", *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.stderr


def probe(mp4):
    out = subprocess.run([FFPROBE, "-v", "error", "-show_format", "-show_streams", "-of", "json", mp4],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def run(mp4: str, build: dict, add):
    prof = PROFILES[build.get("format", "short")]
    rw, rh = prof["res"]
    d0, d1 = duration_range(build.get("format", "short"), build.get("id", ""))
    freeze_max = prof["freeze"]
    pr = probe(mp4)
    v = next((s for s in pr["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in pr["streams"] if s["codec_type"] == "audio"), None)
    dur = float(pr["format"]["duration"])
    add("teknis", f"resolusi {rw}x{rh}", (v.get("width"), v.get("height")) == (rw, rh),
        f"{v.get('width')}x{v.get('height')}", f"{rw}x{rh}")
    add("teknis", "30 fps", v.get("r_frame_rate") == "30/1", v.get("r_frame_rate"), "30/1")
    add("teknis", "codec h264", v.get("codec_name") == "h264", v.get("codec_name"), "h264")
    add("teknis", "audio AAC 48 kHz", bool(a) and a["codec_name"] == "aac" and a["sample_rate"] == "48000",
        a and f"{a['codec_name']} {a['sample_rate']}", "aac 48000")
    add("teknis", f"durasi {d0}-{d1} dtk", d0 <= dur <= d1, round(dur, 2), f"{d0}-{d1}")

    vlog = _ff(["-i", mp4, "-an", "-vf", f"blackdetect=d=0.3:pic_th=0.98:pix_th=0.10,"
                f"freezedetect=n=-60dB:d={freeze_max}", "-f", "null", "-"])
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", vlog)
    freezes = [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", vlog)]
    add("teknis", "tanpa frame hitam", not blacks, len(blacks), "0 segmen")
    add("teknis", f"tanpa gambar beku >= {freeze_max:g} dtk", not freezes,
        max(freezes) if freezes else 0, f"< {freeze_max:g} dtk")

    alog = _ff(["-i", mp4, "-vn", "-af", f"silencedetect=n=-45dB:d={SILENCE_MAX},volumedetect,ebur128=peak=true",
                "-f", "null", "-"])
    sil = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", alog)]
    add("teknis", f"tanpa jeda hening > {SILENCE_MAX:g} dtk", not sil, max(sil) if sil else 0, f"<= {SILENCE_MAX:g}")
    mx = re.search(r"max_volume: (-?[\d.]+) dB", alog)
    mxv = float(mx.group(1)) if mx else None
    add("teknis", "tanpa clipping", mxv is not None and mxv < -0.1, mxv, "< -0.1 dBFS")
    summ = alog[alog.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", summ)
    tp = re.search(r"Peak:\s+(-?[\d.]+) dBFS", summ)
    lufs = float(i.group(1)) if i else None
    peak = float(tp.group(1)) if tp else None
    add("teknis", "loudness -14 ±0,5 LUFS", lufs is not None and abs(lufs + 14) <= 0.5, lufs, "-14.5..-13.5")
    add("teknis", "true peak <= -1,5 dBTP", peak is not None and peak <= -1.5, peak, "<= -1.5")
    cb = build.get("caption_bottom_max", 9999)
    if build.get("format") == "long":
        add("teknis", "subtitle di dalam frame", cb <= rh - 8, cb, f"<= {rh - 8}px")
    else:
        add("teknis", "teks di area aman (di atas 15% bawah)", cb < SAFE_BOTTOM, cb, f"< {SAFE_BOTTOM}px")
    return {"duration": round(dur, 3), "lufs": lufs, "true_peak": peak, "max_volume": mxv,
            "size_bytes": int(pr["format"]["size"]), "bit_rate": int(pr["format"].get("bit_rate", 0))}
