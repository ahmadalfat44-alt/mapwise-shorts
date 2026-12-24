"""Ambil klip Blender yang sudah lolos QC dari artifact GitHub, lalu pecah jadi frame untuk geo3d/film.html.
GITHUB_REPOSITORY=... GH_TOKEN=... python prototype/highjump_1947/film/clips.py <film.json> <folder src>"""
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import blender_clips as bc  # noqa: E402

film, src = json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2])
need = {}
for s in film["shots"]:
    if s["type"] == "frames":
        need[s["dir"]] = max(need.get(s["dir"], 0), round((s["from"] + (s["b"] - s["a"]) * s.get("rate", 1)) * 30))
bad = []
for name, frames in need.items():
    d = src / name
    if not d.exists():
        a = bc.find(name)
        if a is None:
            bad.append(f"{name}: belum dirender atau belum lolos QC")
            continue
        with zipfile.ZipFile(io.BytesIO(bc._api(f"actions/artifacts/{a}/zip"))) as z:
            mp4 = src / f"{name}.mp4"
            mp4.write_bytes(z.read(f"{name}.mp4"))
        d.mkdir()
        subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-q:v", "2", "-start_number", "0", d / "%05d.jpg"], check=True)
        mp4.unlink()
    n = len(list(d.glob("*.jpg")))
    print(name, n, "frame, dipakai", frames)
    if n < frames - 1:
        bad.append(f"{name}: {n} frame, butuh {frames}")
if bad:
    raise SystemExit("\n".join(bad))
