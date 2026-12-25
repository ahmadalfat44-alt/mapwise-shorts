"""Musik latar sintetis (tanpa sampel pihak ketiga, numpy saja) untuk video dengan `music: true` di spec.

Level diukur terhadap narasi: bed berada `below_db` desibel di bawah RMS suara saat bicara (13 dB, setara L005 yang
disetujui pemilik 2026-12-25). Nada ditaruh di register tengah (220-880 Hz) supaya terdengar di speaker HP."""
import numpy as np

A4 = 440.0
# progresi minor yang tenang; tiap akor dalam semiton relatif A4
CHORDS = [(-12, -9, -5, 0), (-16, -12, -9, -4), (-21, -9, -5, -2), (-14, -10, -7, -2),
          (-12, -9, -5, 0), (-19, -16, -12, -7), (-16, -12, -9, -4), (-17, -13, -10, -5)]
CHORD_SEC = 8.0
NOTE_SEC = 0.667      # petikan pelan


def _hz(semi: float) -> float:
    return A4 * 2 ** (semi / 12)


def _pad(chord, sr: int, dur: float) -> np.ndarray:
    t = np.arange(int(dur * sr)) / sr
    y = np.zeros(len(t), np.float32)
    for semi in chord:
        f = _hz(semi)
        for det in (-0.6, 0.6):
            ph = 2 * np.pi * (f + det) * t
            y += (np.sin(ph) + .35 * np.sin(2 * ph) + .12 * np.sin(3 * ph)).astype(np.float32)
    ramp = int(1.5 * sr)
    env = np.ones(len(t), np.float32)
    env[:ramp] = np.linspace(0, 1, ramp)
    env[-ramp:] = np.linspace(1, 0, ramp)
    return y * env / (len(chord) * 2)


def _pluck(semi: float, sr: int) -> np.ndarray:
    t = np.arange(int(1.4 * sr)) / sr
    f = _hz(semi)
    y = np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t) * np.exp(-t * 6)
    return (y * np.exp(-t * 3.2) * np.minimum(1, t * 150)).astype(np.float32)


def bed(n: int, sr: int) -> np.ndarray:
    """Musik sepanjang n sampel, level belum diatur."""
    out = np.zeros(n + int(4 * sr), np.float32)

    def put(at: float, x: np.ndarray, gain: float):
        a = int(at * sr)
        b = min(len(out), a + len(x))
        if b > a:
            out[a:b] += gain * x[:b - a]

    total = n / sr
    for i in range(int(total // CHORD_SEC) + 1):
        chord = CHORDS[i % len(CHORDS)]
        put(i * CHORD_SEC, _pad(chord, sr, CHORD_SEC + 1.5), .8)
        order = (0, 2, 3, 2, 1, 3, 2, 1, 0, 2, 3, 1)
        for k in range(int(CHORD_SEC / NOTE_SEC)):
            put(i * CHORD_SEC + k * NOTE_SEC, _pluck(chord[order[k % len(order)]] + 12, sr), .42 if k % 3 == 0 else .28)
    out = out[:n]
    fade = min(n // 2, int(1.5 * sr))
    out[:fade // 3] *= np.linspace(0, 1, fade // 3)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out


def speech_rms(x: np.ndarray) -> float:
    active = x[np.abs(x) > 0.01]
    return float(np.sqrt(np.mean(active ** 2))) if len(active) else 0.0


def add(mix: np.ndarray, voice: np.ndarray, sr: int, below_db: float = 13.0) -> np.ndarray:
    """mix (narasi + efek) + musik yang RMS-nya `below_db` di bawah RMS narasi."""
    m = bed(len(mix), sr)
    ref, have = speech_rms(voice), float(np.sqrt(np.mean(m ** 2)))
    if not ref or not have:
        return mix
    return mix + m * (ref * 10 ** (-below_db / 20) / have)


def with_music(wav: str, out: str) -> str:
    """Kompres narasi + efek dulu, baru tambahkan musik. Hasilnya dinormalisasi TANPA kompresor lagi (comp=False)."""
    import soundfile as sf
    from . import render
    render.compress(wav, out)
    x, sr = sf.read(out, dtype="float32")
    sf.write(out, add(x, x, sr), sr, subtype="FLOAT")
    return out
