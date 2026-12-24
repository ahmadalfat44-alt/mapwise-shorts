"""Narasi per kalimat + garis waktu. SHORTS_ROOT=$PWD python prototype/ada_1921/film/voice.py -> renders/ada/voice/*.wav, timeline.json"""
import json
import re
import sys
from pathlib import Path

import soundfile as sf

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(Path(__file__).parent)]
from mapwise import tts  # noqa: E402
from script import CHAPTERS, SHOTS  # noqa: E402

OUT, FPS, GAP = ROOT / "renders/ada", 30, .32
SAY = {"Inupiaq": "Inyoopee-ack", "Vilhjalmur": "Vill-hyahl-mur", "Noice": "Noyss"}      # ejaan khusus untuk mesin suara, subtitle tetap memakai ejaan asli
cut = lambda s: re.split(r'(?<=[.?!])\s+(?=[A-Z0-9"])', s)      # noqa: E731


def say(n, text):
    f = OUT / "voice" / f"{n:03d}.wav"
    note = f.with_suffix(".txt")
    if not (f.exists() and note.exists() and note.read_text() == text):
        for a, b in SAY.items():
            text = text.replace(a, b)
        tts.synth(text, f, voice="am_michael", speed=0.98)
        note.write_text(text)
    return sf.info(str(f)).duration


def main():
    t, n, shots, lines = 0.0, 0, [], []
    for sid, pre, en, idn, post in SHOTS:
        a, E, I = t, cut(en), cut(idn)
        same = len(E) == len(I)
        t += pre
        rows = []
        for k, s in enumerate(E):
            d = say(n, s)
            rows.append({"n": n, "shot": sid, "t": round(t, 3), "d": round(d, 3), "en": s, "id": I[k] if same else ""})
            n, t = n + 1, t + d + GAP
        if not same:
            print("jumlah kalimat beda:", sid, len(E), len(I))
        lines += rows
        t = round((t - GAP + post) * FPS) / FPS
        shots.append({"id": sid, "a": round(a, 4), "b": round(t, 4), "chapter": CHAPTERS.get(sid)})
    (OUT / "timeline.json").write_text(json.dumps({"fps": FPS, "duration": t, "shots": shots, "lines": lines}, indent=1, ensure_ascii=False))
    for s in shots:
        print(f"{s['a']:7.2f} {s['b'] - s['a']:6.2f} {s['id']}", [round(x["t"] - s["a"], 1) for x in lines if x["shot"] == s["id"]])
    print("total", round(t, 1), "kata", sum(len(x["en"].split()) for x in lines))


if __name__ == "__main__":
    main()
