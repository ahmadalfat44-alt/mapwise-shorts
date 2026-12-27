"""Suara film L004: narasi, musik, angin, dan efek. Semua disintesis sendiri (alat dari film U-2), tanpa sampel pihak ketiga.
SHORTS_ROOT=$PWD python prototype/highjump_1947/film/sound.py   -> renders/hj/mix.wav"""
import importlib.util
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "renders/hj"
spec = importlib.util.spec_from_file_location("u2_sound", ROOT / "prototype/u2_1960/film/sound.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
SR = S.SR
UNDER = 13          # musik sekian dB di bawah narasi (25 Des: dulu ~21 dB dan nada rendah saja, tak terdengar di HP; sama dengan L005)


def up(n, k=1):
    return n[:-1] + str(int(n[-1]) + k)


def score(mus, a, chord, d, vol, cutoff):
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
CH = {"Am": ["A1", "E2", "A2", "C3", "E3"], "F": ["F1", "C2", "A2", "C3", "F3"], "Dm": ["D1", "D2", "A2", "D3", "F3"], "E": ["E1", "B1", "E2", "G#2", "B2"], "C": ["C2", "G2", "C3", "E3", "G3"],
      "G": ["G1", "D2", "G2", "B2", "D3"], "x": ["D1", "D#2", "A2", "D3", "D#3"]}


def main():
    T, F = json.loads((OUT / "timeline.json").read_text()), json.loads((OUT / "film.json").read_text())
    dur = T["duration"]
    A, E = {s["id"]: s["a"] for s in T["shots"]}, {s["id"]: s["b"] for s in T["shots"]}
    mus, fx, amb = S.Track(dur), S.Track(dur), S.Track(dur)

    def run(a, b, chords, vol, step=9.0, cutoff=850):
        n = max(1, round((b - a) / step))
        d = (b - a) / n
        for i in range(n):
            score(mus, a + i * d, chords.split()[i % len(chords.split())], d, vol, cutoff)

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

    run(0, E["whiteout"], "Am x", .10, 7)
    run(A["wreck"], E["peaks"], "Dm F", .10)
    run(A["title"], E["title"], "Am", .13, 8, 1300)
    run(A["ships"], E["little"], "F C Dm E", .095)
    run(A["cockpit"], E["burial"], "Dm Am F E", .10)
    run(A["schwab"], E["pieces"], "Am Dm x E", .09)
    run(A["argus"], E["twosides"], "Dm F Am E", .095)
    run(A["quote"], E["empty"], "Am F Dm E", .09)
    run(A["rescue"], E["walk"], "F C G", .11, 6)
    run(A["farewell"], dur - .4, "Am F", .11, 6)
    motif(.8, "A4 - E4 C5 - B4 - E4", .9)
    motif(A["title"] + 3.0, "A3 E4 A4 C5 E5", .5, .08)
    motif(A["names"] + 6.8, "E4 - D4 - C4", 1.2, .06)
    motif(A["burial"] + .4, "A4 - G4 E4 - D4 - E4", 1.2, .055)
    motif(A["schwab"] + .5, "D5 - A4 F4 - E4 - D4", 1.1, .045)
    motif(A["quote"] + .5, "C5 - B4 A4 - E4 - F4 E4", 1.1, .04)
    motif(A["rescue"] + .6, "C4 E4 G4 - C5 - D5 - E5 - G4 C5", 1.2, .055)
    motif(A["farewell"] + .6, "A4 - E4 C5 - B4 - E4 A3", 1.15, .06)
    pulse(A["whiteout"] + 3.5, A["whiteout"] + 10.6, 1.1, .12, .34)
    pulse(A["peaks"], E["peaks"], 1.2, .14, .26)
    pulse(A["orders"] + 2, E["orders"], 1.2, .12, .26)
    pulse(A["claims"], E["pieces"] - 1, 1.15, .12, .30)
    pulse(A["argus"], E["argus_map"], 1.2, .14, .26)
    pulse(A["under_ice"], E["twosides"] - 3, 1.3, .14, .28)

    for k, lo, hi, g in (("whiteout", 200, 1700, .20), ("wreck", 300, 2400, .15), ("cockpit", 300, 2200, .15), ("burial", 300, 1500, .06), ("peaks", 250, 1500, .10), ("empty", 250, 1500, .12), ("farewell", 250, 1800, .16),
                         ("descent", 120, 700, .10), ("rescue", 250, 1500, .07), ("walk", 250, 1500, .09)):
        amb.put(A[k] - .2, S.air(E[k] - A[k] + .4, lo, hi, jet=.9 if k == "whiteout" else 0, gust=.6), g)
    t = S.tm(E["under_ice"] - A["under_ice"])                       # lambung kapal selam: dengung rendah dan bunyi es
    amb.put(A["under_ice"], (.5 * np.sin(2 * np.pi * 46 * t) + .3 * np.sin(2 * np.pi * 92.4 * t) + S.filt(S.RNG.standard_normal(len(t)), "low", 260)) * S.fade(len(t), .5, .5), .10)
    for at in (1.5, 5.2, 9.0):
        p = S.tm(2.2)
        fx.put(A["under_ice"] + at, np.sin(2 * np.pi * 1130 * p) * np.exp(-p * 3.2), .05, .3)
    fx.put(A["whiteout"] + 10.4, S.whoosh(1.8, 200, 3200), .22)
    fx.put(A["cold"] + .05, S.boom(5), .45)
    amb.put(0, S.air(E["cold"] + .3, 300, 2400, gust=.6), .15)
    fx.put(A["wreck"] - .15, S.boom(5), .5)
    for at in (3.0, 5.6, 8.0):
        fx.put(A["argus"] + at, S.boom(4), .34)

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
    bed = amb.x + fx.x + .30 * S.reverb(fx.x)          # angin dan efek: sama seperti versi yang sudah disetujui
    voice, duck = np.zeros(bed.shape[1], np.float32), np.ones(bed.shape[1], np.float32)
    grid = np.arange(bed.shape[1]) / SR
    for ln in T["lines"]:
        x, sr = sf.read(OUT / "voice" / f"{ln['n']:03d}.wav", dtype="float32")
        x = S.filt(resample_poly(x, SR, sr), "high", 75)
        x *= .13 / np.sqrt(np.mean(x[np.abs(x) > .01] ** 2))
        a = int(ln["t"] * SR)
        voice[a:a + len(x)] += x
        i, j = max(0, a - SR // 3), min(len(duck), a + len(x) + int(.6 * SR))
        duck[i:j] = np.minimum(duck[i:j], np.interp(grid[i:j], [ln["t"] - .28, ln["t"], ln["t"] + len(x) / SR, ln["t"] + len(x) / SR + .55], [1, .36, .36, 1]))
    fade = np.interp(grid, [0, .6, dur - 1.8, dur], [0, 1, 1, 0]).astype(np.float32)
    bed = (.7 * duck * bed + (1 - .3 * (1 - duck) / .64) * mus.x) * fade      # musik hanya diturunkan ke 0,7 saat narasi
    v2 = np.stack([voice, voice])
    mix = np.tanh((bed + v2 + .045 * S.reverb(v2, 1.1)) * 1.1) / 1.1
    sf.write(OUT / "mix.wav", mix.T, SR, subtype="PCM_24")
    db = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)      # noqa: E731
    seg = lambda ln: slice(int(ln["t"] * SR), int((ln["t"] + ln["d"]) * SR))      # noqa: E731
    print("narasi di atas latar (dB), terendah:", sorted((round(float(db(voice[seg(x)]) - db(bed[:, seg(x)])), 1), x["shot"]) for x in T["lines"])[:6])


if __name__ == "__main__":
    main()
