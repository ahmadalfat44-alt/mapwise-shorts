"""Pratinjau cepat visual tiap scene (tanpa TTS/encode): PNG per scene di cache\\build\\preview\\<id>.

    python tools\\preview_scenes.py D:\\ShortsFactory\\scripts\\approved\\0002_borders.yaml
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mapwise import captions, facts, maps  # noqa: E402
from mapwise.build import _fill_deep  # noqa: E402
from mapwise.paths import BUILD_CACHE  # noqa: E402
from mapwise.spec import load_spec  # noqa: E402

spec = load_spec(sys.argv[1])
fs = facts.compute(spec["id"] + "_preview", spec.get("facts"))
fx = fs.template()
out = BUILD_CACHE / "preview" / spec["id"]
out.mkdir(parents=True, exist_ok=True)
for i, sc in enumerate(spec["scenes"], 1):
    sc = _fill_deep(sc, fx)
    segs = maps.scene_segments(sc["visual"], 5.0, fs)
    img, _ = maps.caption_layer(segs[-1][2], captions.chunk(sc["narration"])[0])
    p = out / f"scene_{i:02d}.png"
    img.convert("RGB").save(p)
    print(p, len(segs), "segmen |", sc["narration"])
