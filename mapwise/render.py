"""Encode FFmpeg: urutan frame (concat) + narasi -> MP4 1080x1920 30 fps.

Video: h264_qsv ~8 Mbps (fallback libx264 veryfast).
Audio: kompresor cepat -> gain iteratif ke -14 LUFS -> limiter oversampled 4x (-2,5 dBTP), AAC 48 kHz 192k.
"""
import json
import logging
import re
import subprocess

from .paths import FFMPEG

log = logging.getLogger("mapwise")
TARGET_I, TARGET_TP, TARGET_LRA = -14.0, -1.5, 11.0


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    log.debug("RUN %s", " ".join(cmd))
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        log.error("ffmpeg gagal (%s):\n%s", p.returncode, p.stderr[-3000:])
    return p


# Narasi Kokoro punya crest factor ~20 dB (puncak tajam). Kompresor cepat menurunkannya ke ~16 dB,
# lalu limiter pada audio 4x oversampled (~limiter true-peak) menangani sisa ~4 dB.
COMP = "acompressor=threshold=0.02:ratio=6:attack=1:release=60:knee=4"
LIMIT = "aresample=192000,alimiter=limit=0.75:attack=1:release=60:level=false,aresample=48000"   # <= -2.5 dBTP
TOL = 0.2


def chain(gain: float, comp: bool = True) -> str:
    return (f"{COMP}," if comp else "") + f"volume={gain:.2f}dB,{LIMIT}"


def compress(wav: str, out: str) -> None:
    """Kompresor narasi saja. Dipakai sebelum musik dicampur, supaya musik tidak ikut terangkat di jeda bicara."""
    r = run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", wav, "-af", COMP, "-c:a", "pcm_f32le", out])
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-2000:])


def measure_chain(wav: str, gain: float, comp: bool = True) -> tuple[float, float]:
    p = run([FFMPEG, "-hide_banner", "-nostats", "-i", wav, "-af", f"{chain(gain, comp)},ebur128=peak=true",
             "-f", "null", "-"])
    s = p.stderr[p.stderr.rfind("Summary:"):]
    return (float(re.search(r"I:\s+(-?[\d.]+) LUFS", s).group(1)),
            float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", s).group(1)))


def fit_gain(wav: str, comp: bool = True) -> dict:
    """Cari gain agar keluaran rantai = -14 LUFS (limiter non-linear -> iterasi)."""
    gain, hist = 10.0, []
    for _ in range(6):
        i, tp = measure_chain(wav, gain, comp)
        hist.append((round(gain, 2), i, tp))
        if abs(i - TARGET_I) <= TOL:
            break
        gain += (TARGET_I - i) * (1.0 if not hist[:-1] else 1.15)
    return {"gain_db": round(gain, 2), "lufs_pre_aac": i, "tp_pre_aac": tp, "iterations": hist}


def measure_loudness(wav: str, pre: str = "") -> dict:
    p = run([FFMPEG, "-hide_banner", "-nostats", "-i", wav, "-af",
             f"{pre + ',' if pre else ''}loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}:print_format=json",
             "-f", "null", "-"])
    m = re.findall(r"\{[^{}]*\}", p.stderr, re.S)
    if not m:
        raise RuntimeError("loudnorm: hasil pengukuran tidak ditemukan")
    return json.loads(m[-1])


def encode(concat_list: str, audio_wav: str, out_mp4: str, encoder: str = "qsv", motion_plan=None, comp: bool = True) -> dict:
    """motion_plan=(plan, total_frames): frame dialirkan lewat mapwise.motion (zoom, progress bar)."""
    m = fit_gain(audio_wav, comp)
    gain = m["gain_db"]
    af = chain(gain, comp)
    venc = {
        "qsv": ["-vf", "fps=30,format=nv12", "-c:v", "h264_qsv", "-b:v", "8M", "-maxrate", "8M", "-bufsize", "16M"],
        "x264": ["-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
                 "-b:v", "8M", "-maxrate", "8M", "-bufsize", "16M"],
    }
    order = [encoder] + [e for e in ("qsv", "x264") if e != encoder]
    for enc in order:
        if motion_plan:
            from . import motion
            vf = [x if x not in ("fps=30,format=nv12", "fps=30,format=yuv420p") else x.replace("fps=30,", "")
                  for x in venc[enc]]
            if motion.encode(motion_plan[0], motion_plan[1], audio_wav, out_mp4, vf, af) == 0:
                return {"encoder": enc, "loudness_pre": m, "gain_db": round(gain, 2), "audio_chain": af,
                        "fallback_used": enc != encoder, "motion": True}
            log.warning("encoder %s (motion) gagal, coba berikutnya", enc)
            continue
        cmd = [FFMPEG, "-y", "-hide_banner", "-f", "concat", "-safe", "0", "-i", concat_list, "-i", audio_wav,
               *venc[enc], "-af", af, "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
               "-movflags", "+faststart", "-shortest", out_mp4]
        p = run(cmd)
        if p.returncode == 0:
            return {"encoder": enc, "loudness_pre": m, "gain_db": round(gain, 2), "audio_chain": af,
                    "fallback_used": enc != encoder}
        log.warning("encoder %s gagal, coba berikutnya", enc)
    raise RuntimeError("semua encoder gagal (lihat log)")
