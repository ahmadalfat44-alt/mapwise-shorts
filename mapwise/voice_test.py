"""Buat sampel beberapa suara Kokoro dengan kalimat yang sama untuk dibandingkan.

    python -m mapwise.voice_test af_heart af_bella am_michael
"""
import sys
import time

import numpy as np

from . import tts
from .paths import AUDIO_VOICE

SAMPLE = ("On most maps, Greenland looks as big as Africa. It's not even close. "
          "Measured on an equal-area map, Africa is roughly fourteen times bigger.")


def main(argv=None):
    names = (argv or sys.argv[1:]) or ["af_heart", "af_bella", "am_michael"]
    avail = set(tts.voices())
    out_dir = AUDIO_VOICE / "samples"
    for v in names:
        if v not in avail:
            print(f"{v}: tidak tersedia"); continue
        t = time.perf_counter()
        x, sr = tts.synth(SAMPLE, out_dir / f"{v}.wav", voice=v)
        el = time.perf_counter() - t
        dur = len(x) / sr
        rms = float(np.sqrt(np.mean(x ** 2)))
        print(f"{v}: {dur:.2f} dtk audio, {len(SAMPLE.split()) / dur * 60:.0f} kata/menit, "
              f"synth {el:.2f} dtk (RTF {el / dur:.2f}), RMS {20 * np.log10(rms + 1e-9):.1f} dBFS")
    print(f"tersedia {len(avail)} suara; sampel di {out_dir}")


if __name__ == "__main__":
    main()
