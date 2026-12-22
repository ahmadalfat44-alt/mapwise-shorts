"""Subtitle EN dan ID dari timeline.json: python3 prototype/u2_1960/film/subs.py -> renders/u2/u2_en.srt, u2_id.srt, bab.txt"""
import json
import re
import sys
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3] / "renders/u2"     # Short: build_s1, build_s2
T = json.loads((OUT / "timeline.json").read_text())


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def split(text, limit=76):
    """Potong di akhir kalimat, lalu di koma, sampai muat dua baris."""
    text = text.replace("C.I.A.", "CIA").replace("N.S.A.", "NSA")
    parts = re.split(r'(?<=[.?!"])\s+(?=[A-Z"])', text)
    out = []
    for p in parts:
        if out and len(out[-1]) + len(p) + 1 <= limit:
            out[-1] += " " + p
        elif len(p) <= limit:
            out.append(p)
        else:
            words, cur = p.split(), ""
            n = -(-len(p) // limit)
            for w in words:
                if cur and len(cur) + len(w) + 1 > limit or (cur.endswith(",") and len(cur) > len(p) / n * .72):
                    out.append(cur)
                    cur = w
                else:
                    cur = f"{cur} {w}".strip()
            out.append(cur)
    return out


def wrap(s, w=42):
    if len(s) <= w:
        return s
    words = s.split()
    i = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:]))))
    return " ".join(words[:i]) + "\n" + " ".join(words[i:])


for lang in ("en", "id"):
    cues = []
    for x in T["lines"]:
        ps = split(x[lang])
        total, t = sum(map(len, ps)), x["t"]
        for p in ps:
            d = x["d"] * len(p) / total
            cues.append([t, t + d, p])
            t += d
    for a, b in zip(cues, cues[1:]):
        a[1] = min(a[1] + .35, b[0] - .02)
    (OUT / f"u2_{lang}.srt").write_text("\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{wrap(p)}\n" for i, (a, b, p) in enumerate(cues, 1)))
    cps = max((len(p) / (b - a), p) for a, b, p in cues)
    print(lang, len(cues), "kartu, tercepat %.1f huruf/dtk:" % cps[0], cps[1])
if len(sys.argv) > 1:
    sys.exit()
(OUT / "bab.txt").write_text("\n".join(f"{int(s['a']) // 60}:{int(s['a']) % 60:02d} {s['chapter']}" for s in T["shots"] if s["chapter"]) + "\n")
print((OUT / "bab.txt").read_text())
