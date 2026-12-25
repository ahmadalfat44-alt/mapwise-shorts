"""Diagnosa sementara: WER film dengan dan tanpa hotwords Whisper."""
import json, subprocess, sys, tempfile
from pathlib import Path
F = Path(__file__).parent
sys.path.insert(0, str(F.parents[2]))
from mapwise import align
from mapwise.paths import FFMPEG
lines = json.loads((F / "build/timeline.json").read_text())["lines"]
ref = " ".join(x["en"] for x in lines)
hot = align.proper_nouns(ref)
print("hot:", hot)
with tempfile.TemporaryDirectory() as d:
    wavs = []
    for i, x in enumerate(lines):
        w = Path(d) / f"{i}.wav"
        subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", f"{max(0, x['t'] - .1):.3f}", "-t", f"{x['d'] + .25:.3f}",
                        "-i", str(F / "build/audio.m4a"), "-vn", "-ac", "1", "-ar", "16000", str(w)], check=True)
        wavs.append(w)
    for name, h in (("tanpa hotwords", None),):
        words = [t["word"] for w in wavs for t in align.transcribe(w, h)]
        r = align.wer(ref, words)
        print(name, "WER", r["wer"])
        for e in r["errors"]:
            print(f"  {e['type']} | {e['script']} | {e['heard']} | nama={e['proper_noun']}")
