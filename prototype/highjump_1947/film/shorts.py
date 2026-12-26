"""Dua Short 9:16 dari film L004. Masing-masing berhenti pada pertanyaan yang dijawab di video panjang.
SHORTS_ROOT=$PWD python prototype/highjump_1947/film/shorts.py -> renders/hj/s1, s2 (voice, timeline.json, film.json, mix.wav)"""
import json
import re

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

import storyboard as B
import sound
import voice as V
from mapwise import dual_subs

M, FPS, BASE = sound.S, 30, V.OUT
END = dict(s="FULL STORY", sub="on Mapwise", size=120, x=.5, y=.12, ty=.12, align="center", color="#ffc24a", subsize=46, tk=.85)
HOT = r"will die|nine men|white|three names|nuclear|secret|bombs|real|Nazi|get out|how far"
# (adegan, jeda awal, [(Inggris, Indonesia, jeda)], jeda akhir)
S1 = [
    ("cold", .15, [("Three of the nine men on this plane will die here.", "Tiga dari sembilan orang di pesawat ini akan mati di sini.", .2)], .15),
    ("white", .15, [("They are flying along the coast of Antarctica.", "Mereka sedang terbang menyusuri pantai Antarktika.", .25),
                    ("Then everything outside turns white.", "Lalu semua di luar jendela menjadi putih.", .1)], .5),
    ("wreck", .25, [("The plane hits the ice and breaks apart.", "Pesawat menghantam es dan hancur.", .3),
                    ("On the wing, the others paint three names. Lopez. Hendersin. Williams.", "Di sayap, yang lain menulis tiga nama. Lopez. Hendersin. Williams.", .2)], .2),
    ("globe", .3, [("Nobody knows where the six survivors are.", "Tidak ada yang tahu di mana enam orang yang selamat itu.", .3),
                   ("So how did they get out?", "Jadi bagaimana mereka bisa keluar?", .2)], 2.3),
]
S2 = [
    ("argus", .15, [("In 1958, America secretly set off three nuclear bombs in space.", "Tahun 1958, Amerika diam-diam meledakkan tiga bom nuklir di luar angkasa.", .3)], .1),
    ("claims", .2, [("Later, a story said those bombs destroyed a secret Nazi base in Antarctica.", "Belakangan, muncul cerita bahwa bom itu menghancurkan pangkalan rahasia Nazi di Antarktika.", .2)], .4),
    ("pieces", .15, [("The bombs were real.", "Bomnya nyata.", .3), ("And the public was not told until the next year.", "Dan publik baru diberi tahu tahun berikutnya.", .2)], .1),
    ("map", .3, [("But how far away was that base supposed to be?", "Tapi seberapa jauh pangkalan itu seharusnya berada?", .3)], 2.4),
]


WEAK = set("a an the of on in to and with from for at by is are was were be that this three nine so but its their".split())
BREAK = set("of on in to and with from for at by that the a high until".split())


def caps(lines):
    """Teks layar per frasa (tidak putus di "the", "of", dst.); waktunya dibagi menurut jumlah huruf."""
    out = []
    for x in lines:
        chunks = []
        for clause in re.split(r"(?<=[.,?])\s+", x["en"]):          # pecah per anak kalimat, lalu di batas frasa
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


def end(d, **kw):
    return dict(END, t=[d - 2.2, d + 1], **kw)


HITS = (1.8, 2.6, 3.4)      # detik (dalam shot) saat tiap garis "bom" tiba di pangkalan yang diklaim


def claim(d):
    """Isi klaim sebagai gambar bergerak: tiga garis dari lokasi ledakan 1958 menghantam titik yang diklaim. Label CLAIM selalu terlihat."""
    base = (2.0, -70.5)
    arcs = [{"pts": [list(a), list(base)], "t": [t - 1.6, t], "color": B.RED, "h": h, "w": .0035} for a, t, h in zip(((-14, -46), (-6, -49), (-11, -52)), HITS, (.22, .16, .10))]
    cam = [(0, -10, -52, 1.45, 8, 0), (HITS[0], -3, -63, 1.0, 26, -10)]
    for i, t in enumerate(HITS):                                   # sentakan kamera tiap hantaman
        cam += [(t + .12, -1 + 1.5 * i, -68 - i, .86 - .1 * i, 34 + 4 * i, -4 + 9 * i)]
    cam += [(d, 3, -71, .5, 46, 26)]
    pins = [B.pin(base, t, "", color=B.RED, size=1, dx=0, dy=0) for t in HITS[:2]]
    pins.append(B.pin(base, HITS[2], "Secret Nazi base?", "Claimed, never found", color=B.RED, bare=True, dx=0, dy=130, size=56, subsize=38))
    return B.planet(cam, pins, arcs, badge="ILLUSTRATION OF A CLAIM", src="NO EVIDENCE OFFERED · POLAR RECORD, 2007",
                    texts=[B.text("CLAIM", .15, d + 1, size=150, x=.5, y=.17, ty=.19, align="center", color=B.RED)])


def visuals(name, d, ln):
    if name == "s1":
        return {"cold": B.clip("L004_wreck_v", 3.0, xf=0),
                "white": B.clip("L004_whiteout_v", xf=.25),
                "wreck": B.clip("L004_wreck_v", xf=.25),
                "globe": B.planet([(0, -96, -66, 1.5, -8, 0), (d["globe"], B.THURSTON[0], B.THURSTON[1] - 1, .72, -20, 0)], [B.pin(B.THURSTON, .6, "Thurston Island", "Six survivors", dx=-40, dy=-110, size=52, subsize=36)], fadeOut=.3, texts=[end(d["globe"])])}
    return {"argus": B.clip("L004_argus_v", .1, badge="3D RECONSTRUCTION", xf=0, src="U.S. DEFENSE NUCLEAR AGENCY REPORT DNA 6039F", texts=[B.text("1958", 1.0, 3.6, size=130, x=.5, y=.17, align="center")]),
            "claims": claim(d["claims"]),
            "pieces": B.desk([B.sheet("r3", 0, 0, 2, 1.0)], [(0, -.05, .12, 2.1, 25, 6, 0), (d["pieces"], .02, .2, 1.72, 20, -3, 0)], stamps=[B.st("real", 0, ln["pieces"][0] + .7, v=.82, w=.4)], xf=.25),
            "map": B.planet([(0, -8, -63, 1.15, -6, 0), (d["map"], -4, -66, 1.3, -14, 0)], [B.pin((-8, -50), .3, "Closest blast", "30 August 1958", dx=50, dy=-80, size=50, subsize=36), B.pin((2, -70.5), 1.5, "Supposed base", "Claim", color=B.RED, dx=-50, dy=-90, size=50, subsize=36)], fadeOut=.3, texts=[end(d["map"])])}


def build(name, plan):
    out = BASE / name
    (out / "voice").mkdir(parents=True, exist_ok=True)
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
    vis = visuals(name, d, ln)
    F = {"fps": FPS, "duration": t, "capY": .70, "caps": caps(L), "subs": dual_subs.pairs(L, 72, .1), "shots": [dict(vis[s["id"]], id=s["id"], a=s["a"], b=s["b"]) for s in S]}
    (out / "film.json").write_text(json.dumps(F, ensure_ascii=False, indent=1))
    (out / "timeline.json").write_text(json.dumps({"fps": FPS, "duration": t, "shots": S, "lines": L}, ensure_ascii=False, indent=1))
    mix(name, out, F, L)
    print(name, round(t, 2), "dtk", {k: round(v, 1) for k, v in d.items()}, {k: [round(x, 1) for x in v] for k, v in ln.items()})


def mix(name, out, F, L):
    dur, A = F["duration"], {s["id"]: s for s in F["shots"]}
    mus, fx, amb = M.Track(dur), M.Track(dur), M.Track(dur)
    for i, c in enumerate(("Am", "F", "Dm", "E")):
        sound.score(mus, i * dur / 4, c, dur / 4, .115, 950)
    last, t = F["shots"][-1], .3
    while t < last["a"] - .3:
        k = t / last["a"]
        mus.put(t, M.beat(), .16 + .2 * k)
        mus.put(t + .22, M.beat(), .07 + .1 * k)
        t += 1.1 - .3 * k
    for i, nn in enumerate(["A4", "C5", "E5", "D5"]):
        mus.put(last["b"] - 2.6 + i * .5, M.keys(nn, 3), .07)
    for s in F["shots"][1:]:
        fx.put(s["a"] - .5, M.whoosh(1.0), .13)
    for s in F["shots"]:
        for m in s.get("stamps", []):
            fx.put(s["a"] + m["t"] + .12, M.stamp(), .45)
    if name == "s1":
        for k, g in (("white", .20), ("wreck", .15)):
            amb.put(A[k]["a"], M.air(A[k]["b"] - A[k]["a"] + .3, 250, 2000, jet=.9 if k == "white" else 0, gust=.6), g)
        fx.put(.05, M.boom(4), .45)
        fx.put(A["wreck"]["a"] - .1, M.boom(4), .55)
    else:
        for at in (0, 2.4, 4.9):
            fx.put(A["argus"]["a"] + at, M.boom(4), .36)
        for k, at in enumerate(HITS):
            fx.put(A["claims"]["a"] + at, M.boom(3), .3 + .1 * k)
    sound.level(mus)
    bed = amb.x + fx.x + .3 * M.reverb(fx.x, 2.2)
    v, duck, grid = np.zeros(bed.shape[1], np.float32), np.ones(bed.shape[1], np.float32), np.arange(bed.shape[1]) / M.SR
    for x in L:
        w, sr = sf.read(out / "voice" / f"{x['n']:03d}.wav", dtype="float32")
        w = M.filt(resample_poly(w, M.SR, sr), "high", 75)
        w *= .13 / np.sqrt(np.mean(w[np.abs(w) > .01] ** 2))
        a = int(x["t"] * M.SR)
        v[a:a + len(w)] += w
        duck = np.minimum(duck, np.interp(grid, [x["t"] - .2, x["t"], x["t"] + x["d"], x["t"] + x["d"] + .4], [1, .5, .5, 1])).astype(np.float32)
    bed = (.8 * duck * bed + (1 - .25 * (1 - duck) / .5) * mus.x) * np.interp(grid, [0, .1, dur - .5, dur], [0, 1, 1, 0]).astype(np.float32)
    sf.write(out / "mix.wav", (np.tanh((bed + v) * 1.1) / 1.1).T, M.SR, subtype="PCM_24")


if __name__ == "__main__":
    build("s1", S1)
    build("s2", S2)
