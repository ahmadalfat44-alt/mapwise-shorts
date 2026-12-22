"""Suara film U-2: narasi, musik, dan efek. Semua musik dan efek disintesis sendiri, tanpa sampel pihak ketiga.
SHORTS_ROOT=$PWD python prototype/u2_1960/film/sound.py   -> renders/u2/mix.wav (butuh voice.py dan storyboard.py lebih dulu)"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "renders/u2"
spec = importlib.util.spec_from_file_location("map_sound", Path(__file__).parents[1] / "sound.py")
MAP = importlib.util.module_from_spec(spec)
spec.loader.exec_module(MAP)
SR = 48000
RNG = np.random.default_rng(1960)
NOTE = {n: i for i, n in enumerate("C C# D D# E F F# G G# A A# B".split())}


def hz(n):
    return 440 * 2 ** ((NOTE[n[:-1]] + 12 * (int(n[-1]) + 1) - 69) / 12)


def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x).astype(np.float32)


class Track:
    def __init__(self, dur):
        self.x = np.zeros((2, int(dur * SR)), np.float32)

    def put(self, at, s, gain=1.0, pan=0.0):
        s = np.asarray(s, np.float32)
        s = np.stack([s, s]) if s.ndim == 1 else s
        a = int(at * SR)
        if a < 0:
            s, a = s[:, -a:], 0
        n = min(s.shape[1], self.x.shape[1] - a)
        if n > 0:
            self.x[:, a:a + n] += s[:, :n] * gain * np.array([[min(1, 1 - pan)], [min(1, 1 + pan)]], np.float32)


def tm(d):
    return np.arange(int(d * SR), dtype=np.float32) / SR


def fade(n, a, b):
    e = np.ones(n, np.float32)
    a, b = min(int(a * SR), n), min(int(b * SR), n)
    e[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    e[n - b:] *= np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    return e


def pad(notes, d, cutoff=850, a=2.2, b=2.6):
    t, ch = tm(d), []
    for side in (-1, 1):
        x = np.zeros(len(t), np.float32)
        for n in notes:
            for det in (-.14, .04, .19):
                p = 2 * np.pi * (hz(n) + det * side) * t + RNG.uniform(0, 6.28)
                x += sum(np.sin(k * p) / k ** 1.7 for k in range(1, 6))
        ch.append(filt(x / len(notes), "low", cutoff))
    return np.stack(ch) * fade(len(t), a, b) * (1 + .08 * np.sin(2 * np.pi * .11 * t))


def keys(n, d=4.5, v=1.0):
    t, f = tm(d), hz(n)
    x = sum(np.sin(2 * np.pi * f * k * (1 + .0004 * k * k) * t) * np.exp(-t * (.7 + .55 * k)) / k ** (1.5 + .5 * (1 - v)) for k in range(1, 8))
    thump = filt(RNG.standard_normal(len(t)) * np.exp(-t * 60), "low", 500) * .25
    return (x + thump) * np.minimum(1, t * 250) * np.minimum(1, (d - t) * 4) * v


def beat(v=1.0):
    t = tm(.5)
    return np.sin(2 * np.pi * (48 * t + 1.2 * (1 - np.exp(-t * 38)))) * np.exp(-t * 11) * v


def tick(v=1.0):
    t = tm(.09)
    return (filt(RNG.standard_normal(len(t)) * np.exp(-t * 130), "band", [1500, 5200]) + .5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 70)) * v


def whoosh(d=1.1, lo=250, hi=2600):
    t = tm(d)
    n, e = RNG.standard_normal(len(t)), np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2.4
    return np.stack([filt(n, "band", [lo, hi]) * e * np.linspace(1, .5, len(t)), filt(RNG.standard_normal(len(t)), "band", [lo, hi]) * e * np.linspace(.5, 1, len(t))])


def paper(d=.45):
    t = tm(d)
    g = np.interp(t, np.linspace(0, d, 26), RNG.uniform(.1, 1, 26))
    return filt(RNG.standard_normal(len(t)), "band", [1800, 7500]) * g * np.sin(np.pi * t / d)


def marker(d):
    t = tm(d)
    return filt(RNG.standard_normal(len(t)), "band", [2600, 6000]) * (.6 + .4 * np.sin(2 * np.pi * 23 * t)) * fade(len(t), .05, .12)


def stamp():
    t = tm(.9)
    return .9 * np.sin(2 * np.pi * (70 * t + 1.5 * (1 - np.exp(-t * 45)))) * np.exp(-t * 14) + .7 * filt(RNG.standard_normal(len(t)) * np.exp(-t * 45), "low", 1800)


def boom(d=5):
    t = tm(d)
    low = np.sin(2 * np.pi * (28 * t + 5 * (1 - np.exp(-7 * t)))) * np.exp(-1.0 * t)
    return np.stack([low + 1.3 * filt(RNG.standard_normal(len(t)) * np.exp(-1.6 * t), "low", 220) + .3 * filt(RNG.standard_normal(len(t)) * np.exp(-7 * t), "low", 1500) for _ in range(2)]) * np.minimum(1, t * 90)


def air(d, lo=160, hi=800, jet=0.0, gust=.35):
    t = tm(d)
    g = 1 + gust * np.sin(2 * np.pi * .23 * t + RNG.uniform(0, 6)) + .2 * np.sin(2 * np.pi * .61 * t)
    w = np.stack([filt(RNG.standard_normal(len(t)), "band", [lo, hi]) * g for _ in range(2)])
    if jet:
        w += jet * (filt(RNG.standard_normal(len(t)), "band", [60, 240]) * 1.4 + .02 * np.sin(2 * np.pi * 1180 * t + 2 * np.sin(2 * np.pi * .7 * t)))
    return w * fade(len(t), .5, .5)


def reverb(x, sec=2.8, cut=3000):
    n = int(sec * SR)
    out = []
    for ch in x:
        ir = filt(RNG.standard_normal(n), "low", cut) * np.exp(-np.arange(n) / SR * 6.9 / sec)
        out.append(fftconvolve(ch, ir / np.sqrt((ir ** 2).sum()))[:x.shape[1]].astype(np.float32))
    return np.stack(out)


def main():
    T, F = json.loads((OUT / "timeline.json").read_text()), json.loads((OUT / "film.json").read_text())
    dur, S = T["duration"], {s["id"]: s for s in F["shots"]}
    A = {k: v["a"] for k, v in S.items()}
    E = {k: v["b"] for k, v in S.items()}
    mus, fx, amb = Track(dur), Track(dur), Track(dur)

    # ---- musik: (mulai, akhir, akor, volume) dengan silang-pudar 2 detik
    Am, F_, Dm, E_ = ["A1", "E2", "A2", "C3", "E3"], ["F1", "C2", "A2", "C3", "F3"], ["D1", "D2", "A2", "D3", "F3"], ["E1", "B1", "E2", "G#2", "B2"]
    C_, G_, Bm = ["C2", "G2", "C3", "E3", "G3"], ["G1", "D2", "G2", "B2", "D3"], ["B1", "F#2", "B2", "D3", "F#3"]

    def run(a, b, chords, vol, step=9.0, cutoff=850):
        n = max(1, round((b - a) / step))
        d = (b - a) / n
        for i in range(n):
            mus.put(a + i * d - .8, pad(chords[i % len(chords)], d + 2.6, cutoff), vol)

    run(0, E["release_open"], [Am, F_], .10)
    run(A["wreck_tease"], E["wreck_tease"], [Dm], .11, 11)
    run(A["title"], E["title"], [["A1", "A2", "E3", "A3", "C4"]], .17, 4, 1400)
    run(A["article"], E["memo"] - .4, [F_, C_, Dm, E_], .10)
    run(A["hit"], A["hit"] + 6.0, [Dm], .10, 7)
    run(A["spin"], E["spin"], [["D1", "D#2", "A2", "D3", "D#3"], ["C#1", "G#1", "D2", "A2", "C#3"]], .11, 7, 1100)
    run(A["chute"], E["chute"], [["D2", "A2", "D3", "F3", "A3"]], .10, 9)
    run(A["cover"], E["release"], [Am, Dm, E_, F_], .095)
    run(A["nasa"], E["map_lie"], [F_, E_], .10)
    run(A["khru"], E["wreck"], [Dm, Bm, E_], .10)
    run(A["statement"], E["statement"], [Am, F_], .10)
    run(A["claims"], E["claims"], [Am, Dm, F_, E_], .085, 10)
    run(A["trial"], E["abel"], [Dm, F_], .095)
    run(A["senate"], E["senate"], [C_, G_], .10, 7)
    run(A["end_doc"], dur - .5, [Am, F_, C_, E_, Am], .105, 5.5)

    def motif(a, seq, gap, v=.055):
        for i, n in enumerate(seq):
            if n:
                mus.put(a + i * gap, keys(n, 5), v, .25 * (-1) ** i)

    motif(1.0, ["A4", None, "E4", "C5", None, "B4", None, "E4"], .8)
    motif(A["title"] + .1, ["A3", "E4", "A4", "C5"], .55, .09)
    motif(A["article"], ["C5", "A4", None, "G4", None, "E4", "A4", None, "C5", None, "D5", None, "A4"], 1.2, .042)
    motif(A["chute"] + .6, ["D5", None, "A4", "F4", None, "E4", "D4"], .95, .055)
    motif(A["ike_assume"] + .5, ["A4", "B4", None, "C5", None, "G#4"], 1.25, .045)
    motif(A["statement"] + 7.5, ["C5", "B4", "A4", None, "E4", None, "F4", "E4"], 1.15, .042)
    motif(A["senate"] + .3, ["E4", "G4", "C5", None, "D5", "B4", "G4", None, "E5", None, "C5"], 1.15, .055)
    motif(A["end_doc"] + .5, ["A4", None, "E4", "C5", None, "B4", None, "E4", "A4", None, "G4", "E4", None, "A3", None, "C5", "A4"], 1.1, .055)

    def pulse(a, b, step, v0, v1):
        t = a
        while t < b:
            k = (t - a) / (b - a)
            mus.put(t, beat(), v0 + (v1 - v0) * k)
            mus.put(t + .23, beat(), .45 * (v0 + (v1 - v0) * k))
            t += step

    pulse(A["release_open"], E["wreck_tease"] - 1.2, 1.2, .12, .30)
    pulse(A["memo"] + 7, E["memo"], 1.1, .10, .26)
    pulse(A["hit"], A["hit"] + 5.8, .95, .16, .34)
    pulse(A["cover"] + 4, E["cover"], 1.25, .12, .22)
    pulse(A["release"], E["map_lie"] - 5, 1.2, .12, .24)
    pulse(A["khru"] + 3, A["wreck"] + 5.5, 1.1, .12, .34)
    pulse(A["claims"] + 1, E["claims"] - 3, 1.35, .10, .18)

    # ---- suasana
    for k, jet, g in (("cruise", 1.0, .20), ("title", .5, .15), ("hit", 1.0, .22), ("end_sky", .5, .12)):
        amb.put(A[k] - .2, air(E[k] - A[k] + .5, jet=jet), g)
    amb.put(A["spin"], air(E["spin"] - A["spin"] + .3, 300, 2200, .5, .7), .2)
    amb.put(A["chute"], air(E["chute"] - A["chute"] + .3, 200, 1000, 0, .5), .17)
    for k, v in S.items():
        d = v["b"] - v["a"]
        if v["type"] == "desk":                                  # ruang arsip: dengung lampu dan ruang
            t = tm(d)
            amb.put(v["a"], (filt(RNG.standard_normal(len(t)), "low", 400) * .5 + .05 * np.sin(2 * np.pi * 100 * t) + .02 * np.sin(2 * np.pi * 200 * t)) * fade(len(t), .3, .3), .05)
        if v["type"] == "photo":                                 # proyektor film pelan
            t, c = tm(d), np.zeros(int(d * SR) + SR, np.float32)
            for i in range(int(d * 16)):
                a = int((i / 16 + RNG.uniform(0, .004)) * SR)
                q = tick(.35)
                c[a:a + len(q)] += q
            amb.put(v["a"], filt(c[:len(t)], "low", 2600) * fade(len(t), .3, .3), .035)
    t = tm(E["khru"] - A["khru"])
    amb.put(A["khru"], (np.sin(2 * np.pi * 50 * t) * .3 + filt(RNG.standard_normal(len(t)), "band", [2500, 7000]) * .22) * fade(len(t), .1, .15), .07)

    # ---- efek yang mengikuti gambar
    for i, v in enumerate(F["shots"]):
        if i and v["type"] == "photo":
            fx.put(v["a"] - .55, whoosh(1.1), .10)
        if i and v["type"] == "desk":
            fx.put(v["a"] - .1, paper(.5), .10)
        for m in v.get("marks", []):
            fx.put(v["a"] + m["t"], marker(m["dur"]), .035)
        for m in v.get("stamps", []):
            fx.put(v["a"] + m["t"] + .12, stamp(), .55)
        for s in v.get("sheets", []):
            if s.get("slide"):
                fx.put(v["a"] + s["slide"][0], paper(.7), .13)
        for x in v.get("texts", []):
            big = x.get("size", 60) >= 80 and v["id"] not in ("title", "end_sky")
            fx.put(v["a"] + x["t"][0], boom(2.5) if big else beat(), .30 if big else .16)
    for k in ("cover", "release"):                                # mesin tik di latar
        a = A[k] + (0 if k == "release" else .2)
        while a < A[k] + (8 if k == "release" else 4.6):
            fx.put(a, tick(), RNG.uniform(.03, .075), RNG.uniform(-.5, .5))
            a += RNG.choice([.09, .12, .15, .21, .4], p=[.3, .3, .2, .12, .08])
    fx.put(A["title"], boom(4), .34)
    h = A["hit"] + S["hit"]["hit"]
    fx.put(h - 1.4, whoosh(1.5, 300, 4200), .20)
    fx.put(h, boom(6), .5)
    fx.put(A["spin"] + S["spin"]["breakup"] - .05, boom(3), .34)
    for i in range(9):
        fx.put(A["spin"] + S["spin"]["breakup"] + RNG.uniform(0, 1.6), filt(tick(1), "low", 3500), .35, RNG.uniform(-.8, .8))
    fx.put(A["chute"] + .05, filt(whoosh(.7, 120, 1200)[0], "low", 1200), .55)
    fx.put(A["map_lie"] + 6.0, whoosh(2.4, 200, 1800), .16)
    fx.put(A["map_lie"] + 8.5, boom(2.5), .30)

    # ---- adegan peta yang sudah disetujui: musik dan efeknya dipakai apa adanya
    mfx = MAP.effects()
    bed20 = MAP.music() + MAP.air() + mfx + .22 * MAP.reverb(mfx + .3 * MAP.music())
    bed20 *= fade(bed20.shape[1], .4, .6)

    bed = mus.x + amb.x + fx.x + .30 * reverb(fx.x + .55 * mus.x)
    M = Track(dur)
    M.put(A["map_route"], bed20)
    bed += M.x

    voice = np.zeros(bed.shape[1], np.float32)
    duck = np.ones(bed.shape[1], np.float32)
    grid = np.arange(bed.shape[1]) / SR
    for ln in T["lines"]:
        x, sr = sf.read(OUT / "voice" / f"{ln['n']:02d}.wav", dtype="float32")
        x = filt(resample_poly(x, SR, sr), "high", 75)
        x *= .13 / np.sqrt(np.mean(x[np.abs(x) > .01] ** 2))      # setiap kalimat sama keras
        a = int(ln["t"] * SR)
        voice[a:a + len(x)] += x
        i, j = max(0, a - SR // 3), min(len(duck), a + len(x) + int(.6 * SR))
        duck[i:j] = np.minimum(duck[i:j], np.interp(grid[i:j], [ln["t"] - .28, ln["t"], ln["t"] + len(x) / SR, ln["t"] + len(x) / SR + .55], [1, .5, .5, 1]))
    bed *= duck * np.interp(grid, [0, .6, dur - 1.8, dur], [0, 1, 1, 0]).astype(np.float32)
    v2 = np.stack([voice, voice])
    mix = np.tanh((bed + v2 + .045 * reverb(v2, 1.1)) * 1.1) / 1.1
    sf.write(OUT / "mix.wav", mix.T, SR, subtype="PCM_24")
    db = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)      # noqa: E731
    gaps = [(round(ln["t"], 1), round(float(db(voice[int(ln["t"] * SR):int((ln["t"] + ln["d"]) * SR)]) - db(bed[:, int(ln["t"] * SR):int((ln["t"] + ln["d"]) * SR)])), 1)) for ln in T["lines"]]
    print("narasi di atas latar (dB) terendah:", sorted(gaps, key=lambda g: g[1])[:6])
    print("latar per shot (dB):", {s["id"]: round(float(db(bed[:, int(s["a"] * SR):int(s["b"] * SR)])), 1) for s in T["shots"]})


if __name__ == "__main__":
    main()
