"""Suara adegan peta U-2: narasi Kokoro + musik dan efek yang disintesis sendiri (tanpa sampel pihak ketiga).

SHORTS_ROOT=$PWD python prototype/u2_1960/sound.py <video.mp4> <keluaran.mp4>     (butuh kokoro-onnx, soundfile, scipy, ffmpeg)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from mapwise import tts  # noqa: E402

SR, DUR, HIT, FLY = 48000, 20.0, 12.6, 4.2
N = int(SR * DUR)
T = np.arange(N) / SR
RNG = np.random.default_rng(1960)
LINES = [(0.5, "May first, 1960."),
         (3.1, "A lone American aircraft climbs out of Peshawar, Pakistan."),
         (7.3, "Its route cuts straight across the Soviet Union, all the way to Norway."),
         (13.3, "But near Sverdlovsk, a missile detonates close by."),
         (17.0, "The plane never reaches the other side.")]


def env(*pts):
    """Selubung volume dari titik (detik, nilai)."""
    return np.interp(T, *zip(*pts))


def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x)


def noise():
    return RNG.standard_normal(N)


def stereo(left, right=None):
    return np.stack([left, left if right is None else right])


def burst(at, length, fn):
    """Letakkan bunyi pendek fn(waktu lokal) pada detik `at`."""
    out, a = np.zeros(N), int(at * SR)
    n = min(int(length * SR), N - a)
    out[a:a + n] = fn(np.arange(n) / SR)
    return out


def chord(freqs, e, cutoff):
    ch = []
    for side in (0, 1):
        x = np.zeros(N)
        for f in freqs:
            for det in (-0.13, 0.05, 0.17):
                ph = 2 * np.pi * (f + det * (1 if side else -1)) * T + RNG.uniform(0, 6.28)
                x += sum(np.sin(k * ph) / k ** 1.6 for k in range(1, 7))
        ch.append(filt(x / len(freqs), "low", cutoff) * e)
    return np.stack(ch)


def music():
    before = chord([55, 110, 164.8, 220, 261.6], env((0, 0), (2.5, .8), (9, 1), (HIT - .15, 1.25), (HIT, 0), (DUR, 0)), 900)
    after = chord([43.65, 87.3, 174.6, 261.6, 349.2], env((0, 0), (HIT + .5, 0), (15, .9), (18.6, .9), (DUR, 0)), 800)
    pulse = np.zeros(N)                                   # detak yang merapat sampai ledakan
    t = 5.0
    while t < HIT - 0.2:
        g = 0.35 + 0.65 * (t - 5) / (HIT - 5)
        pulse += g * burst(t, .28, lambda s: np.sin(2 * np.pi * (52 * s + 1.1 * (1 - np.exp(-s * 40)))) * np.exp(-s * 15))
        t += 1.0 if t < 9 else 0.5
    return 0.12 * before + 0.13 * after + stereo(0.42 * pulse)


def air():
    lfo = 1 + 0.35 * np.sin(2 * np.pi * 0.23 * T) + 0.2 * np.sin(2 * np.pi * 0.61 * T + 1)
    e = env((0, .02), (1.2, .1), (3.4, .9), (5, .4), (HIT, .45), (HIT + 1, .25), (DUR - .8, .22), (DUR, 0)) * lfo
    wind = np.stack([filt(noise(), "band", [220, 900]) * e for _ in range(2)])
    j = env((0, 0), (FLY - .3, 0), (FLY + .8, 1), (7, .6), (HIT, .7), (HIT + .02, 0), (DUR, 0))
    jet = filt(noise(), "band", [70, 260]) * 1.3 + 0.05 * filt(noise(), "band", [2300, 2700]) + 0.02 * np.sin(2 * np.pi * 1180 * T + 2 * np.sin(2 * np.pi * .7 * T))
    return 0.22 * wind + stereo(0.30 * jet * j)


def effects():
    dry = np.zeros((2, N))
    for k in range(3):                                    # tiga rudal: desis yang mendekat dari kanan
        a = HIT - 1.0 + k * .12
        s = filt(burst(a, .9 - k * .04, lambda s: RNG.standard_normal(len(s)) * (s / .9) ** 2.2), "band", [900 + 300 * k, 3800])
        dry += 0.20 * np.stack([.55 * s, s])
    low = burst(HIT, 3.2, lambda s: np.sin(2 * np.pi * (30 * s + 42 / 9 * (1 - np.exp(-9 * s)))) * np.exp(-1.7 * s))
    crack = filt(burst(HIT, 2.0, lambda s: RNG.standard_normal(len(s)) * np.exp(-9 * s)), "low", 2600)
    body = [filt(burst(HIT, 3.5, lambda s: RNG.standard_normal(len(s)) * np.exp(-1.9 * s)), "low", 240) for _ in range(2)]
    dry += stereo(0.85 * low + 0.36 * crack) + 1.0 * np.stack(body)
    ping = lambda f, d: (lambda s: (np.sin(2 * np.pi * f * s) + .3 * np.sin(2 * np.pi * 2.01 * f * s)) * np.exp(-d * s) * np.minimum(1, s * 200))
    for at, f, g in ((3.6, 880, .05), (7.6, 880, .045), (18.0, 659.3, .06)):   # tanda saat label kota muncul
        dry += stereo(g * burst(at, 1.8, ping(f, 3.2)))
    return dry


def reverb(x, sec=2.6):
    n = int(sec * SR)
    out = []
    for ch in x:
        ir = filt(RNG.standard_normal(n), "low", 3200) * np.exp(-np.arange(n) / SR * 6.9 / sec)
        out.append(fftconvolve(ch, ir / np.sqrt((ir ** 2).sum()))[:N])
    return np.stack(out)


def narration(tmp):
    v, spans = np.zeros(N), []
    for i, (at, text) in enumerate(LINES):
        x, sr = tts.synth(text, tmp / f"{i}.wav", voice="am_michael", speed=0.98)
        x = resample_poly(x, SR, sr)
        a = int(at * SR)
        if a + len(x) > N or (spans and at < spans[-1][1]):
            raise SystemExit(f"narasi {i + 1} tidak muat: {at:.1f}-{at + len(x) / SR:.1f} dtk")
        v[a:a + len(x)] += x
        spans.append((at, at + len(x) / SR))
    v = filt(v, "high", 75)
    return v / np.sqrt(np.mean(v[np.abs(v) > .01] ** 2)) * 0.13, spans


def main(video, out):
    tmp = Path(tempfile.mkdtemp())
    voice, spans = narration(tmp)
    fx = effects()
    bed = music() + air() + fx + 0.22 * reverb(fx + 0.3 * music())
    duck = np.ones(N)
    for a, b in spans:
        duck = np.minimum(duck, np.interp(T, [a - .25, a, b, b + .5], [1, .55, .55, 1]))
    bed *= duck * env((0, 0), (.4, 1), (DUR - .7, 1), (DUR, 0))
    mix = bed + stereo(voice) + 0.05 * reverb(stereo(voice), 1.2)
    mix = np.tanh(mix * 1.1) / 1.1
    sf.write(tmp / "mix.wav", mix.T, SR, subtype="PCM_24")
    ln = "loudnorm=I=-14:TP=-1.5:LRA=11"
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp / "mix.wav", "-af", ln + ":print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(m[m.rindex("{"):])
    ln += f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-i", tmp / "mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", ln,
                    "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-movflags", "+faststart", out], check=True)
    rms = lambda x, a, b: 20 * np.log10(np.sqrt(np.mean(x[..., int(a * SR):int(b * SR)] ** 2)) + 1e-9)
    print("narasi vs latar (dB):", [float(round(rms(voice, a, b) - rms(bed, a, b), 1)) for a, b in spans])
    print("latar per 2 detik (dB):", [float(round(rms(bed, a, a + 2), 1)) for a in range(0, 20, 2)], "| di atas 200 Hz:", float(round(rms(filt(bed, "high", 200), 5, 12), 1)), "| ledakan:", float(round(rms(bed, HIT, HIT + .5), 1)))


if __name__ == "__main__":
    main(*sys.argv[1:])
