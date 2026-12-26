"""Suara film L005: narasi, musik, angin, dan efek. Semua disintesis sendiri (alat dari film U-2), tanpa sampel pihak ketiga.
SHORTS_ROOT=$PWD python prototype/ada_1921/film/sound.py   -> renders/ada/mix.wav"""
import importlib.util
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "renders/ada"
spec = importlib.util.spec_from_file_location("u2_sound", ROOT / "prototype/u2_1960/film/sound.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
SR = S.SR
CH = {"Am": ["A1", "E2", "A2", "C3", "E3"], "F": ["F1", "C2", "A2", "C3", "F3"], "Dm": ["D1", "D2", "A2", "D3", "F3"], "E": ["E1", "B1", "E2", "G#2", "B2"], "C": ["C2", "G2", "C3", "E3", "G3"],
      "G": ["G1", "D2", "G2", "B2", "D3"], "x": ["D1", "D#2", "A2", "D3", "D#3"]}
UNDER = 14          # musik sekian dB di bawah narasi; dulu ~21 dB dan nada rendah saja, tak terdengar di speaker HP


def up(n, k=1):
    return n[:-1] + str(int(n[-1]) + k)


def score(mus, a, b, chord, d, vol, cutoff):
    """Pad satu akor, lapisan satu oktaf di atasnya, dan petikan pelan supaya terdengar di speaker kecil."""
    mus.put(a - .8, S.pad(CH[chord], d + 2.6, cutoff), vol)
    mus.put(a - .8, S.pad([up(n) for n in CH[chord][2:]], d + 2.6, 2600), .7 * vol)
    notes = [up(n) for n in CH[chord][2:]]
    for i, t in enumerate(np.arange(a, a + d - .1, 1.2)):
        mus.put(t, S.keys(notes[(0, 1, 2, 1)[i % 4]], 3.0), .22 * vol, .3 * (-1) ** i)


def level(mus, voice_rms=.13, under=UNDER):
    """Samakan kekerasan musik (di atas 200 Hz, rata-rata kedua kanal) terhadap narasi."""
    hi = S.filt(mus.x.mean(0), "high", 200)
    mus.x *= voice_rms * 10 ** (-under / 20) / np.sqrt(np.mean(hi[np.abs(hi) > 1e-5] ** 2))


def main():
    T, F = json.loads((OUT / "timeline.json").read_text()), json.loads((OUT / "film.json").read_text())
    dur = T["duration"]
    A, E = {s["id"]: s["a"] for s in T["shots"]}, {s["id"]: s["b"] for s in T["shots"]}
    mus, fx, amb = S.Track(dur), S.Track(dur), S.Track(dur)

    def run(a, b, chords, vol, step=9.0, cutoff=850):
        n = max(1, round((b - a) / step))
        d = (b - a) / n
        for i in range(n):
            score(mus, a + i * d, b, chords.split()[i % len(chords.split())], d, vol, cutoff)

    def motif(a, seq, gap, v=.05):
        for i, n in enumerate(seq.split()):
            if n != "-":
                mus.put(a + i * gap, S.keys(n, 5), v, .25 * (-1) ** i)

    def pulse(a, b, step, v0, v1):
        t = a
        while t < b:
            v = v0 + (v1 - v0) * (t - a) / (b - a)
            mus.put(t, S.beat(), v)
            mus.put(t + .23, S.beat(), .45 * v)
            t += step

    starts = [s["a"] for s in T["shots"] if s["chapter"]] + [dur - .4]
    moods = ["Am x", "F C Dm E", "Am Dm x E", "Dm Am F E", "Am F Dm E", "Dm F", "Am Dm x E", "Dm F Am E", "Am F Dm E", "F C G"]
    for k, (a, b) in enumerate(zip(starts, starts[1:])):
        run(a, b, moods[k % len(moods)], .10)
    motif(.8, "A4 - E4 C5 - B4 - E4", .9)
    motif(A["s04"] + 1.0, "A3 E4 A4 C5 E5", .5, .08)
    motif(A["s31"] + .5, "A4 - G4 E4 - D4 - E4", 1.2, .055)
    motif(A["s33"] + .5, "E4 - D4 - C4", 1.2, .06)
    motif(A["s40"] + .6, "C4 E4 G4 - C5 - D5 - E5", 1.2, .055)
    motif(A["s60"] + .6, "A4 - E4 C5 - B4 - E4 A3", 1.15, .06)
    pulse(A["s02"], E["s03"], 1.2, .14, .26)
    pulse(A["s19"], E["s23"], 1.2, .12, .28)
    pulse(A["s43"], E["s45"], 1.15, .12, .30)

    amb.put(0, S.air(E["s04"] + .3, 300, 2400, gust=.6), .15)
    for sid in ("s13", "s14", "s17", "s19", "s20", "s21", "s22", "s23", "s26", "s34", "s36", "s38", "s39"):
        amb.put(A[sid] - .2, S.air(E[sid] - A[sid] + .4, 250, 1600, gust=.6), .09)
    fx.put(A["s01"] + .05, S.boom(5), .45)
    fx.put(A["s43"] - .15, S.boom(5), .4)

    for i, v in enumerate(F["shots"]):
        d = v["b"] - v["a"]
        if i and v["type"] in ("photo", "planet"):
            fx.put(v["a"] - .55, S.whoosh(1.1), .09)
        if v["type"] == "photo":                                     # proyektor pelan
            c = np.zeros(int(d * SR) + SR, np.float32)
            for k in range(int(d * 16)):
                a, q = int((k / 16 + S.RNG.uniform(0, .004)) * SR), S.tick(.35)
                c[a:a + len(q)] += q
            n = int(d * SR)
            amb.put(v["a"], S.filt(c[:n], "low", 2600) * S.fade(n, .3, .3), .03)
        if v["type"] == "desk":
            fx.put(v["a"] - .1, S.paper(.5), .10)
        for m in v.get("marks", []):
            fx.put(v["a"] + m["t"], S.marker(m["dur"]), .035)
        for m in v.get("stamps", []):
            fx.put(v["a"] + m["t"] + .12, S.stamp(), .5)
        for s in v.get("sheets", []):
            if s.get("slide"):
                fx.put(v["a"] + s["slide"][0], S.paper(.7), .13)
        for m in v.get("pins", []):
            fx.put(v["a"] + m["t"], S.beat(), .15)
        for x in v.get("texts", []):
            big = x.get("size", 60) >= 90
            fx.put(v["a"] + x["t"][0], S.boom(2.5) if big else S.beat(), .26 if big else .15)

    level(mus)
    bed = mus.x + .7 * (amb.x + fx.x) + .21 * S.reverb(fx.x)
    voice, duck = np.zeros(bed.shape[1], np.float32), np.ones(bed.shape[1], np.float32)
    grid = np.arange(bed.shape[1]) / SR
    for ln in T["lines"]:
        x, sr = sf.read(OUT / "voice" / f"{ln['n']:03d}.wav", dtype="float32")
        x = S.filt(resample_poly(x, SR, sr), "high", 75)
        x *= .13 / np.sqrt(np.mean(x[np.abs(x) > .01] ** 2))
        a = int(ln["t"] * SR)
        voice[a:a + len(x)] += x
        i, j = max(0, a - SR // 3), min(len(duck), a + len(x) + int(.6 * SR))
        duck[i:j] = np.minimum(duck[i:j], np.interp(grid[i:j], [ln["t"] - .28, ln["t"], ln["t"] + len(x) / SR, ln["t"] + len(x) / SR + .55], [1, .7, .7, 1]))
    bed *= duck * np.interp(grid, [0, .6, dur - 1.8, dur], [0, 1, 1, 0]).astype(np.float32)
    v2 = np.stack([voice, voice])
    mix = np.tanh((bed + v2 + .045 * S.reverb(v2, 1.1)) * 1.1) / 1.1
    sf.write(OUT / "mix.wav", mix.T, SR, subtype="PCM_24")
    db = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)      # noqa: E731
    seg = lambda ln: slice(int(ln["t"] * SR), int((ln["t"] + ln["d"]) * SR))      # noqa: E731
    print("narasi di atas latar (dB), terendah:", sorted((round(float(db(voice[seg(x)]) - db(bed[:, seg(x)])), 1), x["shot"]) for x in T["lines"])[:6])


if __name__ == "__main__":
    main()
