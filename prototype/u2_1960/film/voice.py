"""Narasi per kalimat + garis waktu film. SHORTS_ROOT=$PWD python prototype/u2_1960/film/voice.py  -> renders/u2/voice/*.wav, timeline.json"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(Path(__file__).parent)]
from mapwise import tts  # noqa: E402
from script import CHAPTERS, MAP_LINES, SHOTS  # noqa: E402

OUT = ROOT / "renders/u2"
FPS = 30


def say(n, text):
    f = OUT / "voice" / f"{n:02d}.wav"
    note = f.with_suffix(".txt")
    if not (f.exists() and note.exists() and note.read_text() == text):
        tts.synth(text.replace("C.I.A.", "CIA").replace("N.S.A.", "NSA"), f, voice="am_michael", speed=0.98)
        note.write_text(text)
    import soundfile as sf
    return sf.info(str(f)).duration


def main():
    t, n, shots, lines = 0.0, 0, [], []
    for sid, pre, rows, post in SHOTS:
        a = t
        if rows == "MAP":
            for at, en, idn in MAP_LINES:
                d = say(n, en)
                lines.append({"n": n, "shot": sid, "t": round(a + at, 3), "d": round(d, 3), "en": en, "id": idn})
                n += 1
            t = a + 20
        else:
            t += pre
            for en, idn, gap in rows:
                d = say(n, en)
                lines.append({"n": n, "shot": sid, "t": round(t, 3), "d": round(d, 3), "en": en, "id": idn})
                n, t = n + 1, t + d + gap
            t += post
        t = round(t * FPS) / FPS
        shots.append({"id": sid, "a": round(a, 4), "b": round(t, 4), "chapter": CHAPTERS.get(sid)})
    (OUT / "timeline.json").write_text(json.dumps({"fps": FPS, "duration": t, "shots": shots, "lines": lines}, indent=1, ensure_ascii=False))
    for s in shots:
        print(f"{s['a']:7.2f} {s['b'] - s['a']:6.2f} {s['id']}", [round(x["t"] - s["a"], 1) for x in lines if x["shot"] == s["id"]])
    print("total", round(t, 1), "kata", sum(len(x["en"].split()) for x in lines))


if __name__ == "__main__":
    main()
