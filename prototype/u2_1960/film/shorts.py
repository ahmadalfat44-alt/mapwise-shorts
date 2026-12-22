"""Dua Short 9:16 dari film U-2. Masing-masing berhenti pada pertanyaan yang dijawab di video panjang.
SHORTS_ROOT=$PWD python prototype/u2_1960/film/shorts.py -> renders/u2/s1, s2 (voice, film.json, mix.wav, srt)"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

sys.path.insert(0, str(Path(__file__).parent))
import sound as M  # noqa: E402
import storyboard as B  # noqa: E402
import voice as V  # noqa: E402

FPS, BASE = 30, V.OUT
REC = "3D RECONSTRUCTION"
END = dict(s="FULL STORY", sub="on Mapswise World", size=120, x=.5, y=.40, ty=.40, align="center", color="#ffc24a", subsize=46, tk=.85)

S1 = [
    ("cover", .15, [("This page was typed one day after an American plane vanished.", "Halaman ini diketik sehari setelah sebuah pesawat Amerika menghilang.", .15),
                    ("It says the plane was on a weather mission. It even gives the pilot's last radio call.", "Isinya: pesawat itu sedang misi cuaca. Bahkan ada panggilan radio terakhir pilotnya.", .15)], .1),
    ("spin", .05, [("None of that happened. It was a spy plane, hit deep inside the Soviet Union.", "Semua itu tidak terjadi. Itu pesawat mata-mata, terkena jauh di dalam Uni Soviet.", .2)], .1),
    ("ike", .05, [("But officials were sure of one thing. No pilot could have survived.", "Tapi para pejabat yakin satu hal. Tak ada pilot yang bisa selamat.", .5)], .1),
    ("chute", .3, [("They were wrong.", "Mereka salah.", .3)], 2.6),
]
S2 = [
    ("cruise", .15, [("High over the Soviet Union, an American pilot feels a push from behind.", "Jauh di atas Uni Soviet, seorang pilot Amerika merasakan dorongan dari belakang.", .1)], 0),
    ("hit", .1, [("Then, an orange glare.", "Lalu, cahaya jingga.", .3)], .2),
    ("spin", .05, [("The nose drops. He believes the wings are gone. And ejecting could badly injure him.", "Hidungnya menukik. Ia yakin sayapnya hilang. Dan kursi lontar bisa melukainya parah.", .2)], .1),
    ("release", .1, [("Four days later, Washington says he was lost on a weather flight, over Turkey.", "Empat hari kemudian, Washington bilang ia hilang dalam penerbangan cuaca, di atas Turki.", .3)], .1),
    ("senate", .1, [("So how did he end up standing here, holding a model of that same plane?", "Jadi bagaimana ia bisa berdiri di sini, memegang model pesawat yang sama?", .3)], 2.4),
]


def caps(lines):
    """Teks layar 2 sampai 4 kata; waktunya dibagi menurut jumlah huruf."""
    out = []
    for x in lines:
        chunks, cur = [], []
        for w in x["en"].split():
            cur.append(w)
            if len(cur) >= 4 or len(" ".join(cur)) >= 17 or re.search(r"[.,?]$", w):
                chunks.append(" ".join(cur))
                cur = []
        if cur:
            chunks.append(" ".join(cur))
        total, t = sum(len(c) + 2 for c in chunks), x["t"]
        for c in chunks:
            d = x["d"] * (len(c) + 2) / total
            ws = c.upper().split()
            k = min(range(1, len(ws)), key=lambda i: abs(len(" ".join(ws[:i])) - len(" ".join(ws[i:])))) if len(c) > 15 and len(ws) > 1 else 0
            out.append({"t0": round(t, 3), "t1": round(t + d, 3), "s": " ".join(ws[:k]) + "\n" + " ".join(ws[k:]) if k else c.upper().rstrip(",."),
                        "hot": bool(re.search(r"spy|wrong|alive|orange|vanished|survived|weather", c, re.I))})
            t += d
    return out


def visuals(name, d, ln):
    d, ln = defaultdict(lambda: 5, d), defaultdict(lambda: [0, 0], ln)
    v1 = {"cover": B.desk([{"tex": "cover.jpg", "w": 1.5, "rot": -2}, {"tex": "memo.jpg", "w": 1.4, "x": -1.45, "z": -.3, "rot": -13}],
                          [(0, .0, -.55, 1.15, 30, -14, 0), (3.4, .0, -.5, .98, 26, -5, 0), (d["cover"], -.02, -.42, .82, 24, 5, 0)],
                          [B.mark(.15, .82, .19, ln["cover"][1] + .5, 2.0), B.mark(.15, .37, .298, ln["cover"][1] + 3.6, .7, color="#ff9a5a")], src="COVER PLAN, 2 MAY 1960 · EISENHOWER LIBRARY", xf=0, tall=2.5),
          "spin": dict(B.V["spin"], texts=[], src=None),
          "ike": B.photo("ike", [(0, .5, .52, 1.02, 0, .01, 0), (d["ike"], .5, .48, 1.2, .12, -.02, 0)], mono=.55, src="PRESIDENT EISENHOWER, 1959 · WHITE HOUSE PHOTO"),
          "chute": B.flight([(0, 30, -8, 26, 0, -3, 0, 7.5, 34, 0, 0), (d["chute"], 58, 6, 36, 0, -3, 0, 6.4, 34, 0, 0)], [(0, 0, 1.0, 0, 0, 0, 0), (d["chute"], 0, -1, 0, 0, 0, 0)], chute=True, badge=REC, xf=.15, speed=.25, at=[80, 40], cover=.45, fadeOut=.3,
                            texts=[dict(END, t=[d["chute"] - 2.5, d["chute"] + 1], y=.16, ty=.16)])}
    v2 = {"cruise": B.flight([(0, -140, 8, 40, 0, 0, 0, 16, 34, 0, .1), (d["cruise"], -60, 10, 48, 0, 0, 0, 16, 34, 0, .3)], [(0, 0, 0, 0, 0, 0, 0), (d["cruise"], 0, 0, 0, 0, 0, 1)], badge=REC, xf=0),
          "hit": B.flight([(0, -60, 7, 47, 0, 0, 0, 16, 34, 0, .3), (d["hit"], -76, 4, 42, 0, 0, 2, 16, 34, 2, .6)], [(0, 0, 0, 0, 0, 0, 1), (.7, 0, .3, -1.5, 4, 0, 5), (d["hit"], 0, .4, -2, 1, 2, -7)], hit=.12, badge=REC, xf=0),
          "spin": dict(B.V["spin"], texts=[]),
          "release": B.desk([{"tex": "release.jpg", "w": 1.5, "rot": -3}], [(0, 0, -.7, 1.25, 32, 10, 0), (d["release"], .0, -.5, .8, 24, 2, 0)], [B.mark(.13, .57, .1215, .5, .8), B.mark(.13, .83, .2525, 2.6, 1.5)], src="NASA PRESS RELEASE, 5 MAY 1960 · EISENHOWER LIBRARY", tall=2.5),
          "senate": B.photo("senate", [(0, .48, .56, 1.2, 0, .02, 0), (d["senate"], .58, .47, 1.02, .1, -.01, 0)], tint="#f3ead9", src="U.S. SENATE, 6 MARCH 1962 · LIBRARY OF CONGRESS", fadeOut=.3,
                            texts=[dict(END, t=[d["senate"] - 2.3, d["senate"] + 1], y=.7, ty=.7)])}
    return v1 if name == "s1" else v2


def build(name, shots):
    out = BASE / name
    (out / "voice").mkdir(parents=True, exist_ok=True)
    V.OUT = out
    t, n, S, L = 0.0, 0, [], []
    for sid, pre, rows, post in shots:
        a, t = t, t + pre
        for en, idn, gap in rows:
            d = V.say(n, en)
            L.append({"n": n, "shot": sid, "t": round(t, 3), "d": round(d, 3), "en": en, "id": idn})
            n, t = n + 1, t + d + gap
        t = round((t + post) * FPS) / FPS
        S.append({"id": sid, "a": round(a, 4), "b": round(t, 4)})
    d = {s["id"]: s["b"] - s["a"] for s in S}
    ln = {s["id"]: [x["t"] - s["a"] for x in L if x["shot"] == s["id"]] for s in S}
    vis = visuals(name, d, ln)
    F = {"fps": FPS, "duration": t, "caps": caps(L), "shots": [dict(vis[s["id"]], **s) for s in S]}
    (out / "film.json").write_text(json.dumps(F, ensure_ascii=False, indent=1))
    (out / "timeline.json").write_text(json.dumps({"fps": FPS, "duration": t, "shots": [dict(s, chapter=None) for s in S], "lines": L}, ensure_ascii=False, indent=1))
    mix(out, F, L)
    print(name, round(t, 2), "dtk", [(s["id"], round(s["b"] - s["a"], 1)) for s in S])


def mix(out, F, L):
    dur = F["duration"]
    mus, fx, amb = M.Track(dur), M.Track(dur), M.Track(dur)
    A = {s["id"]: s for s in F["shots"]}
    chords = [["A1", "E2", "A2", "C3", "E3"], ["F1", "C2", "A2", "C3", "F3"], ["D1", "D2", "A2", "D3", "F3"], ["E1", "B1", "E2", "G#2", "B2"]]
    for i in range(4):
        mus.put(i * dur / 4 - .6, M.pad(chords[i], dur / 4 + 2, 950, 1.0, 1.6), .115)
    last = F["shots"][-1]
    t = .3
    while t < last["a"] - .3:
        k = t / last["a"]
        mus.put(t, M.beat(), .16 + .2 * k)
        mus.put(t + .22, M.beat(), .07 + .1 * k)
        t += 1.1 - .3 * k
    for i, nn in enumerate(["A4", "C5", "E5", "D5"]):
        mus.put(last["b"] - 2.6 + i * .5, M.keys(nn, 3), .07)
    for i, s in enumerate(F["shots"]):
        a, d = s["a"], s["b"] - s["a"]
        if s["type"] == "flight":
            amb.put(a, M.air(d + .2, *((300, 2200, .5, .7) if s["id"] == "spin" else (160, 800, 0 if s.get("chute") else 1.0))), .19)
        if i:
            fx.put(a - .5, M.whoosh(1.0), .13)
        if s.get("hit") is not None:
            fx.put(a + s["hit"], M.boom(4), .6)
        if s.get("breakup"):
            fx.put(a + s["breakup"], M.boom(3), .3)
        for m in s.get("marks", []):
            fx.put(a + m["t"], M.marker(m["dur"]), .04)
    if "cover" in A:
        t = 0
        while t < 3:
            fx.put(t, M.tick(), M.RNG.uniform(.04, .09), M.RNG.uniform(-.5, .5))
            t += M.RNG.choice([.09, .12, .15, .21])
    bed = mus.x + amb.x + fx.x + .3 * M.reverb(fx.x + .5 * mus.x, 2.2)
    v, duck, grid = np.zeros(bed.shape[1], np.float32), np.ones(bed.shape[1], np.float32), np.arange(bed.shape[1]) / M.SR
    for x in L:
        w, sr = sf.read(out / "voice" / f"{x['n']:02d}.wav", dtype="float32")
        w = M.filt(resample_poly(w, M.SR, sr), "high", 75)
        w *= .13 / np.sqrt(np.mean(w[np.abs(w) > .01] ** 2))
        a = int(x["t"] * M.SR)
        v[a:a + len(w)] += w
        duck = np.minimum(duck, np.interp(grid, [x["t"] - .2, x["t"], x["t"] + x["d"], x["t"] + x["d"] + .4], [1, .5, .5, 1])).astype(np.float32)
    bed *= duck * np.interp(grid, [0, .1, dur - .5, dur], [0, 1, 1, 0]).astype(np.float32)
    sf.write(out / "mix.wav", (np.tanh((bed + v) * 1.1) / 1.1).T, M.SR, subtype="PCM_24")


if __name__ == "__main__":
    build("s1", S1)
    build("s2", S2)
