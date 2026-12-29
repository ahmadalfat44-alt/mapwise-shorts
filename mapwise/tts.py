"""Narasi dengan Kokoro-82M (ONNX, lokal, Apache 2.0). Satu file WAV per scene agar timing scene tepat."""
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile as sf

from .paths import KOKORO_MODEL, KOKORO_VOICES


@lru_cache(maxsize=1)
def _engine():
    from kokoro_onnx import Kokoro
    return Kokoro(str(KOKORO_MODEL), str(KOKORO_VOICES))


def trim_silence(x: np.ndarray, sr: int, thresh_db: float = -45.0, keep: float = 0.05) -> np.ndarray:
    if x.size == 0:
        return x
    thr = 10 ** (thresh_db / 20) * max(1e-9, float(np.max(np.abs(x))))
    idx = np.where(np.abs(x) > thr)[0]
    if idx.size == 0:
        return x
    k = int(keep * sr)
    return x[max(0, idx[0] - k): min(x.size, idx[-1] + k)]


def respell(text: str, say: dict | None) -> str:
    """Ejaan khusus untuk mesin suara (spec `say`: {Nama: ejaan_bunyi}). Subtitle dan QC tetap memakai ejaan asli."""
    for name, sound in (say or {}).items():
        text = re.sub(rf"\b{re.escape(name)}\b", sound, text)
    return text


def synth(text: str, out_wav: Path, voice: str = "af_heart", speed: float = 1.0, lang: str = "en-us"):
    samples, sr = _engine().create(text, voice=voice, speed=speed, lang=lang)
    samples = trim_silence(np.asarray(samples, dtype=np.float32), sr)
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), samples, sr, subtype="PCM_16")
    return samples, sr


def voices() -> list[str]:
    return sorted(_engine().get_voices())
