"""mix.wav -> audio.m4a tepat -14 LUFS dengan true peak <= -1,6 dBTP, diukur pada hasil AAC. python loud.py <folder berisi mix.wav>..."""
import re
import subprocess
import sys


def measure(path):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    summary = err[err.rindex("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", summary)[1]), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", summary)[1])


for folder in sys.argv[1:]:
    wav, out = f"{folder}/mix.wav", f"{folder}/audio.m4a"
    gain, limit = -14 - measure(wav)[0], -2.2
    for _ in range(6):
        af = f"volume={gain:.2f}dB,aresample=192000,alimiter=limit={10 ** (limit / 20):.4f}:level=disabled:attack=2:release=60,aresample=48000"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-af", af, "-ar", "48000", "-c:a", "aac", "-b:a", "256k", out], check=True)
        i, tp = measure(out)
        if abs(i + 14) <= .2 and tp <= -1.6:
            break
        gain += -14 - i
        limit -= max(0, tp + 1.7)
    else:
        raise SystemExit(f"{folder}: loudness belum pas ({i} LUFS, {tp} dBTP)")
    print(folder, i, "LUFS", tp, "dBTP")
