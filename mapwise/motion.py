"""Gerak & suara untuk Shorts (format portrait): bikin video terasa hidup, bukan slideshow.

- Peta (hanya area MAP_BOX) pelan-pelan zoom-in tiap scene, dengan "punch" singkat di awal scene
  (mulai sedikit lebih dekat lalu mundur cepat) dan geser kiri/kanan bergantian. Judul, subjudul dan
  subtitle tidak ikut bergerak, jadi area aman teks tidak berubah.
- Scene pertama (hook) bergerak lebih cepat.
- Progress bar tipis warna aksen di tepi atas.
- Efek "whoosh" pendek di setiap pergantian scene, dibuat sendiri dari noise (tanpa lisensi pihak ketiga),
  dicampur pelan di bawah narasi sebelum normalisasi loudness.

Frame dialirkan mentah (rawvideo RGB24) ke FFmpeg lewat stdin.
"""
import logging
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from . import maps
from .paths import FFMPEG

log = logging.getLogger("mapwise")

HOOK_ZOOM, SCENE_ZOOM = 0.10, 0.05      # tambahan zoom dari awal ke akhir scene
PUNCH, PUNCH_FRAMES = 0.06, 6           # zoom ekstra di frame pertama scene, hilang dalam ~0,2 dtk
DRIFT_PX = 18                           # geser horizontal per scene (bergantian kiri/kanan)
BAR_H = 8


def _ease(p: float) -> float:
    return p * p * (3 - 2 * p)


def zoom_box(scene_i: int, k: int, n: int) -> tuple[float, float, float, float, float]:
    """Kotak sumber (x0, y0, x1, y1) di dalam MAP_BOX untuk frame k dari n pada scene_i, plus zoom-nya."""
    x0, y0, x1, y1 = maps.MAP_BOX
    w, h = x1 - x0, y1 - y0
    p = k / max(1, n - 1)
    z = 1.0 + (HOOK_ZOOM if scene_i == 0 else SCENE_ZOOM) * _ease(p)
    if k < PUNCH_FRAMES:
        z += PUNCH * (1 - k / PUNCH_FRAMES) ** 2
    bw, bh = w / z, h / z
    cx = x0 + w / 2 + (1 if scene_i % 2 else -1) * DRIFT_PX * _ease(p)
    cy = y0 + h / 2
    bx0 = min(max(cx - bw / 2, x0), x1 - bw)
    by0 = min(max(cy - bh / 2, y0), y1 - bh)
    return bx0, by0, bx0 + bw, by0 + bh, z


_LEGEND = {}


def _legend_box() -> tuple[int, int, int, int]:
    """Kotak catatan "Hatched: disputed areas" (digambar maps.py di pojok kiri atas peta); tidak ikut zoom."""
    if "box" not in _LEGEND:
        f = maps.font("Medium", 28)
        w = ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength("Hatched: disputed areas", font=f)
        y0 = maps.MAP_BOX[1]
        _LEGEND["box"] = (24, y0 + 10, int(24 + w + 28) + 1, y0 + 55)
    return _LEGEND["box"]


def _legend(d: ImageDraw.ImageDraw):
    """Sama persis dengan catatan di maps.py, digambar setelah zoom."""
    x0, y0, x1, y1 = _legend_box()
    f = maps.font("Medium", 28)
    d.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), 10, fill="#0b1220")
    d.text((38, maps.MAP_BOX[1] + 16), "Hatched: disputed areas", font=f, fill=maps.THEME["muted"])


def _cta(d: ImageDraw.ImageDraw, k: int):
    """Ajakan subscribe di scene terakhir: pil warna aksen di bawah peta, muncul dengan sedikit 'pop'."""
    f = maps.font("Black", 54)
    txt = "SUBSCRIBE for more maps"
    w = d.textlength(txt, font=f)
    s = min(1.0, k / 6)
    cx, cy = maps.W / 2, maps.MAP_BOX[3] + 80
    pw, ph = (w + 70) * (0.85 + 0.15 * s) / 2, 50
    d.rounded_rectangle((cx - pw, cy - ph, cx + pw, cy + ph), 50, fill=maps.THEME["accent"])
    d.text((cx - w / 2, cy - 34), txt, font=f, fill="#0b1220")


def frame(img: Image.Image, scene_i: int, k: int, n: int, progress: float, last: bool = False,
          legend: bool = False) -> bytes:
    x0, y0, x1, y1 = maps.MAP_BOX
    bx0, by0, bx1, by1, _ = zoom_box(scene_i, k, n)
    out = img.copy()
    region = img.resize((x1 - x0, y1 - y0), Image.BILINEAR, box=(bx0, by0, bx1, by1))
    out.paste(region, (x0, y0))
    d = ImageDraw.Draw(out)
    if legend:
        _legend(d)
    if last:
        _cta(d, k)
    d.rectangle([0, 0, maps.W, BAR_H - 1], fill=maps.THEME["grid"])
    d.rectangle([0, 0, int(round(maps.W * progress)), BAR_H - 1], fill=maps.THEME["accent"])
    return out.tobytes()


def whoosh(sr: int, dur: float = 0.38, seed: int = 7) -> np.ndarray:
    """Whoosh sintetis: noise dengan low-pass yang menyapu naik lalu turun, amplop halus."""
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    noise = rng.standard_normal(n).astype(np.float32)
    t = np.linspace(0, 1, n, dtype=np.float32)
    cutoff = 300 + 5200 * np.sin(np.pi * t) ** 2          # Hz
    a = np.exp(-2 * np.pi * cutoff / sr).astype(np.float32)
    y = np.empty_like(noise)
    acc = 0.0
    for i in range(n):                                      # low-pass satu kutub, koefisien berubah
        acc = a[i] * acc + (1 - a[i]) * noise[i]
        y[i] = acc
    env = np.sin(np.pi * t) ** 1.5
    y = y * env
    return (y / (np.abs(y).max() + 1e-9)).astype(np.float32)


def mix_sfx(voice: np.ndarray, sr: int, cut_secs: list[float], level_db: float = -24.0) -> np.ndarray:
    """Taruh whoosh di tiap pergantian scene (puncak tepat di titik potong)."""
    w = whoosh(sr) * (10 ** (level_db / 20)) * float(np.abs(voice).max() or 1.0)
    out = voice.astype(np.float32).copy()
    peak_at = int(len(w) * 0.6)
    for c in cut_secs:
        s = int(c * sr) - peak_at
        a, b = max(0, s), min(len(out), s + len(w))
        if b > a:
            out[a:b] += w[a - s:b - s]
    return out


def encode(plan: list[tuple], total_frames: int, audio_wav: str, out_mp4: str, venc: list[str], af: str):
    """plan: [(path_png, nframes, scene_i, k0_in_scene, scene_frames, legend)] berurutan."""
    cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{maps.W}x{maps.H}", "-r", str(maps.FPS), "-i", "-", "-i", audio_wav,
           *venc, "-af", af, "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-movflags", "+faststart", "-shortest", out_mp4]
    log.debug("RUN %s", " ".join(cmd))
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    done, cur_path, cur_img = 0, None, None
    last_scene = max(x[2] for x in plan)
    try:
        for path, nf, si, k0, sn, lg in plan:
            if path != cur_path:
                cur_img, cur_path = Image.open(path).convert("RGB"), path
            for j in range(nf):
                p.stdin.write(frame(cur_img, si, k0 + j, sn, (done + 1) / total_frames, si == last_scene, lg))
                done += 1
        p.stdin.close()
    except BrokenPipeError:
        pass
    err = p.stderr.read().decode("utf-8", "replace")
    rc = p.wait()
    if rc != 0:
        log.error("ffmpeg (motion) gagal (%s):\n%s", rc, err[-3000:])
    return rc
