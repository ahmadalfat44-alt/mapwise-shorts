"""Dua Short 9:16 dari film L005. Keduanya berhenti sebelum jawabannya (ada di video panjang).
python prototype/ada_1921/film/shorts.py -> renders/ada/{s1,s2} (suara, mix.wav) dan film/build_{s1,s2} (film.json, timeline.json)"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[3]
F = Path(__file__).parent
sys.path[:0] = [str(ROOT), str(F), str(ROOT / "blender3d")]
import scene_spec  # noqa: E402
import voice as V  # noqa: E402
from cards import CARDS  # noqa: E402
from mapwise import dual_subs  # noqa: E402
from sound import S as M, level, score  # noqa: E402

FPS, OUT = 30, ROOT / "renders/ada"
GOLD, RED = "#ffab2e", "#ff5a43"
HOT = r"polar bear|cub|afraid|fired|accused|claim|starve|tore|pages|diary|alone"
WEAK = set("a an the of on in to and with from for at by is are was were be that this so but its their her his she he".split())
BREAK = set("of on in to and with from for at by that until".split())

# (adegan, jeda awal, [(Inggris, Indonesia, jeda)], jeda akhir)
S1 = [
    ("bear", .15, [("A polar bear and her cub are right outside this camp.", "Induk beruang kutub dan anaknya tepat di luar perkemahan ini.", .2)], .1),
    ("door", .15, [("And the woman inside is terrified of bears.", "Dan perempuan di dalamnya sangat takut pada beruang.", .2)], .2),
    ("map", .2, [("Her name is Ada Blackjack. She is stranded on an Arctic island.", "Namanya Ada Blackjack. Ia terjebak di sebuah pulau Arktik.", .25),
                 ("The man she was caring for has just died.", "Pria yang ia rawat baru saja meninggal.", .2)], .2),
    ("sew", .2, [("She never came here to hunt. She came to sew and cook.", "Ia tidak datang untuk berburu. Ia datang untuk menjahit dan memasak.", .2)], .2),
    ("aim", .15, [("But she taught herself to shoot.", "Tapi ia belajar sendiri menembak.", .3)], .25),
    ("diary", .2, [("So she raises the rifle and fires over their heads.", "Lalu ia mengangkat senapan dan menembak ke atas kepala mereka.", .3),
                   ("Would she ever make it home?", "Apakah ia akan bisa pulang?", .2)], 2.3),
]
S2 = [
    ("papers", .15, [("This woman survived the Arctic. Then she was accused of letting a man die.", "Perempuan ini selamat dari Arktik. Lalu ia dituduh membiarkan seorang pria meninggal.", .2)], .2),
    # jawaban muncul di detik 5-10 (cek retensi 26 Des: penonton paling banyak pergi di detik 4-9)
    ("retract", .15, [("That claim is not proven fact.", "Tuduhan itu bukan fakta yang terbukti.", .2),
                      ("The man who made it later took it back.", "Orang yang menuduh belakangan menariknya.", .2)], .35),
    ("accuser", .2, [("He was Harold Noice, the man who rescued her.", "Ia Harold Noice, orang yang menyelamatkannya.", .2)], .3),
    ("gun", .2, [("He had claimed she could shoot, but did not hunt to save Lorne Knight.", "Ia menuduh Ada bisa menembak, tapi tidak berburu untuk menyelamatkan Lorne Knight.", .25),
                 ("He called her healthy, while Knight was terribly thin.", "Ia menyebut Ada sehat, sementara Knight sangat kurus.", .2)], .3),
    ("pages", .2, [("And he said she tore pages from the man's diary.", "Dan katanya, Ada merobek halaman dari buku harian pria itu.", .2)], .3),
    ("diary", .2, [("Ada also kept a diary of her own.", "Ada juga punya buku harian sendiri.", .3),
                   ("So what did it say?", "Jadi apa isinya?", .2)], 2.3),
]


def caps(lines):
    out = []
    for x in lines:
        chunks = []
        for clause in re.split(r"(?<=[.,?])\s+", x["en"]):
            ws = clause.split()
            while len(ws) > 4 or len(" ".join(ws)) > 24:
                ok = [i for i in range(2, min(6, len(ws) - 1)) if ws[i - 1].lower() not in WEAK and len(" ".join(ws[:i])) <= 24]
                if not ok:
                    break
                k = min(ok, key=lambda i: (ws[i].lower() not in BREAK, abs(len(" ".join(ws[:i])) - 16)))
                chunks.append(" ".join(ws[:k]))
                ws = ws[k:]
            chunks.append(" ".join(ws))
        total, t = sum(len(c) + 2 for c in chunks), x["t"]
        for c in chunks:
            d, ws = x["d"] * (len(c) + 2) / total, c.upper().split()
            k = min(range(1, len(ws)), key=lambda i: abs(len(" ".join(ws[:i])) - len(" ".join(ws[i:])))) if len(c) > 15 and len(ws) > 1 else 0
            out.append({"t0": round(t, 3), "t1": round(t + d, 3), "s": " ".join(ws[:k]) + "\n" + " ".join(ws[k:]) if k else c.upper().rstrip(",."), "hot": bool(re.search(HOT, c, re.I))})
            t += d
    return out


def clip(name, d, badge="3D RECONSTRUCTION", **kw):
    spec = ROOT / f"blender3d/scenes/{name}.json"
    n = scene_spec.n_frames(scene_spec.load(spec))
    v = {"type": "frames", "dir": name, "count": n, "fps": 30, "from": 0, "badge": badge, **kw}
    have = (n - 1) / 30
    if have < d * .93:
        raise SystemExit(f"klip {name} kurang panjang: {have:.1f} < {d:.1f}")
    if have < d:
        v["rate"] = round(have / d, 4)
    return v


def card(sid, d, stamp_at=None, turn=1, **kw):
    _, _, mark, src = CARDS[sid]
    keys = [(0, .03 * turn, -.1, 3.05, 30, 7 * turn, 0), (d, 0, .1, 2.65, 22, -3 * turn, 0)]
    stamps = [{"tex": f"{mark}.png", "sheet": 0, "u": .72, "v": .84, "w": .42, "t": round(stamp_at, 2)}] if mark and stamp_at is not None else []
    return {"type": "desk", "sheets": [{"tex": f"{sid}.jpg", "w": 1.2, "x": 0, "z": 0, "rot": 1.6 * turn, "curl": .02}],
            "cam": [dict(zip(("t", "x", "z", "d", "tilt", "az", "roll"), r)) for r in keys], "marks": [], "stamps": stamps,
            "light": {"follow": 1, "power": 90, "angle": .8}, "src": kw.pop("source", src), **kw}


def end(d):
    return {"s": "FULL STORY", "sub": "on Mapwise", "size": 120, "x": .5, "y": .12, "ty": .12, "align": "center", "color": "#ffc24a", "subsize": 46, "tk": .85, "t": [d - 2.2, d + 1]}


def claim(a, b, sub):
    return {"s": "CLAIM", "t": [a, b], "size": 140, "subsize": 52, "color": RED, "bar": RED, "sub": sub, "x": .5, "y": .16, "ty": .16, "align": "center"}


def visuals(name, d, ln):
    if name == "s1":
        keys = [(0, -165, 62, 2.2, 0, 0), (d["map"], -179.4, 71.2, .9, 16, 0)]
        return {"bear": clip("L005_s38_v", d["bear"], xf=0), "door": clip("L005_s03_v", d["door"]),
                "map": {"type": "planet", "cam": [dict(zip(("t", "lon", "lat", "d", "tilt", "az"), r)) for r in keys], "arcs": [], "note": "",
                        "pins": [{"lon": -179.4, "lat": 71.2, "t": round(ln["map"][0] + 1.6, 2), "label": "Wrangel Island", "sub": "June 1923", "dx": -40, "dy": -110, "size": 52, "subsize": 36}]},
                "sew": card("s09", d["sew"]), "aim": clip("L005_s30_v", d["aim"]),
                "diary": card("s38", d["diary"], .6, -1, source="ADA'S DIARY, DARTMOUTH COLLEGE", texts=[end(d["diary"])])}
    # Short kedua memakai adegan dan penutup sendiri (Alfath, 26 Des: jangan ada yang sama dengan Short lain)
    return {"papers": clip("L005_s01_v", d["papers"], xf=0, texts=[claim(1.0, d["papers"], "She let a man die")]),
            "accuser": clip("L005_s40_v", d["accuser"], texts=[claim(1.2, d["accuser"], "Harold Noice, 1924")]),
            "gun": clip("L005_s25_v", d["gun"], texts=[claim(1.0, d["gun"], "She did not hunt for him")]),
            "pages": card("s45", d["pages"], 1.0),
            "retract": clip("L005_s41_v", d["retract"], texts=[{"s": "WITHDRAWN", "t": [.4, d["retract"]], "size": 120, "color": "#7fe0a0", "bar": "#7fe0a0", "sub": "Later taken back", "subsize": 52, "x": .5, "y": .16, "ty": .16, "align": "center"}]),
            "diary": clip("L005_s34_v", d["diary"], texts=[{"s": "HER OWN DIARY", "sub": "Watch the full story on Mapwise", "size": 92, "x": .5, "y": .14, "ty": .14, "align": "center", "color": "#8fc7ff", "subsize": 44, "t": [d["diary"] - 2.6, d["diary"] + 1]}])}


def mix(out, shots, lines, dur):
    A = {s["id"]: s for s in shots}
    mus, fx, amb = M.Track(dur), M.Track(dur), M.Track(dur)
    for i, c in enumerate(("Am", "F", "Dm", "E")):
        score(mus, i * dur / 4, dur, c, dur / 4, .115, 950)
    last, t = shots[-1], .3
    while t < last["a"] - .3:
        k = t / last["a"]
        mus.put(t, M.beat(), .16 + .2 * k)
        mus.put(t + .22, M.beat(), .07 + .1 * k)
        t += 1.1 - .3 * k
    for i, nn in enumerate(["A4", "C5", "E5", "D5"]):
        mus.put(last["b"] - 2.6 + i * .5, M.keys(nn, 3), .07)
    for s in shots[1:]:
        fx.put(s["a"] - .5, M.whoosh(1.0), .12)
    for s in shots:
        for m in s.get("stamps", []):
            fx.put(s["a"] + m["t"] + .12, M.stamp(), .45)
    for k in ("bear", "door", "aim", "papers"):
        if k in A:
            amb.put(A[k]["a"], M.air(A[k]["b"] - A[k]["a"] + .3, 250, 1800, gust=.6), .13)
    fx.put(.05, M.boom(4), .45)
    level(mus, under=13)
    bed = mus.x + .7 * (amb.x + fx.x) + .2 * M.reverb(fx.x, 2.2)
    v, duck, grid = np.zeros(bed.shape[1], np.float32), np.ones(bed.shape[1], np.float32), np.arange(bed.shape[1]) / M.SR
    for x in lines:
        w, sr = sf.read(out / "voice" / f"{x['n']:03d}.wav", dtype="float32")
        w = M.filt(resample_poly(w, M.SR, sr), "high", 75)
        w *= .13 / np.sqrt(np.mean(w[np.abs(w) > .01] ** 2))
        a = int(x["t"] * M.SR)
        v[a:a + len(w)] += w
        duck = np.minimum(duck, np.interp(grid, [x["t"] - .2, x["t"], x["t"] + x["d"], x["t"] + x["d"] + .4], [1, .75, .75, 1])).astype(np.float32)
    bed *= duck * np.interp(grid, [0, .1, dur - .5, dur], [0, 1, 1, 0]).astype(np.float32)
    sf.write(out / "mix.wav", (np.tanh((bed + v) * 1.1) / 1.1).T, M.SR, subtype="PCM_24")


def build(name, plan):
    out, B = OUT / name, F / f"build_{name}"
    (out / "voice").mkdir(parents=True, exist_ok=True)
    B.mkdir(exist_ok=True)
    V.OUT = out
    t, n, S, L = 0.0, 0, [], []
    for sid, pre, rows, post in plan:
        a, t = t, t + pre
        for en, idn, gap in rows:
            d = V.say(n, en)
            L.append({"n": n, "shot": sid, "t": round(t, 3), "d": round(d, 3), "en": en, "id": idn})
            n, t = n + 1, t + d + gap
        t = round((t + post) * FPS) / FPS
        S.append({"id": sid, "a": round(a, 4), "b": round(t, 4), "chapter": None})
    d = {s["id"]: s["b"] - s["a"] for s in S}
    ln = {s["id"]: [x["t"] - s["a"] for x in L if x["shot"] == s["id"]] for s in S}
    print(name, round(t, 2), "dtk", {k: round(v, 1) for k, v in d.items()})
    if "--durasi" in sys.argv:
        return
    vis = visuals(name, d, ln)
    shots = [dict(vis[s["id"]], id=s["id"], a=s["a"], b=s["b"]) for s in S]
    film = {"fps": FPS, "duration": t, "capY": .70, "caps": caps(L), "subs": dual_subs.pairs(L, 72, .1), "shots": shots}
    (B / "film.json").write_text(json.dumps(film, ensure_ascii=False, indent=1))
    (B / "timeline.json").write_text(json.dumps({"fps": FPS, "duration": t, "shots": S, "lines": L}, ensure_ascii=False, indent=1))
    mix(out, shots, L, t)


if __name__ == "__main__":
    build("s1", S1)
    build("s2", S2)
