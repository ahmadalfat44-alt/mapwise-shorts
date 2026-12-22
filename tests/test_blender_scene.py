"""Pemeriksa adegan 3D dan QC-nya, tanpa Blender dan tanpa jaringan."""
import copy
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

B = Path(__file__).resolve().parents[1] / "blender3d"
sys.path.insert(0, str(B))
import qc as bqc  # noqa: E402
import scene_spec as sp  # noqa: E402

SCENES = sorted((B / "scenes").glob("*.json"))


@pytest.mark.parametrize("path", SCENES, ids=lambda p: p.stem)
def test_scenes_valid(path):
    s = sp.load(path)
    assert s["id"] == path.stem
    assert sp.camera_at(s, 0)["t"] == 0
    assert sp.camera_at(s, s["duration"])["t"] == pytest.approx(s["camera"][-1]["t"])


@pytest.mark.parametrize("change, word", [
    ({"template": "kota"}, "template"),
    ({"duration": 60}, "duration"),
    ({"size": [1280, 720]}, "size"),
    ({"markers": [[200, 10]]}, "markers"),
    ({"sources": []}, "sources"),
    ({"camera": [{"t": 1}]}, "camera"),
])
def test_bad_scene_rejected(change, word):
    s = json.loads((B / "scenes" / "B001_globe.json").read_text())
    with pytest.raises(sp.SpecError, match=word):
        sp.validate({**copy.deepcopy(s), **change})


def test_exaggeration_needs_label():
    s = json.loads((B / "scenes" / "B002_everest.json").read_text())
    with pytest.raises(sp.SpecError, match="exaggerat"):
        sp.validate({**s, "exaggeration": 2})
    sp.validate({**s, "exaggeration": 2, "note": "Relief exaggerated 2x."})


@pytest.mark.parametrize("n, k", [(150, 8), (7, 8), (1, 1), (751, 6)])
def test_shards_cover_all(n, k):
    r = [i for a, b in sp.shards(n, k) for i in range(a, b)]
    assert r == list(range(n))


def test_tile_round_trip():
    assert sp.tile_lonlat(*sp.tile_xy(86.925, 27.988, 11), 11) == pytest.approx((86.925, 27.988))


def _frames(tmp_path, n=30, flash=None, drop=None):
    s = json.loads((B / "scenes" / "B001_globe.json").read_text())
    s.update(duration=1, markers=[], camera=[{**s["camera"][0]}, {**s["camera"][1], "t": 1}])
    s.pop("route")
    spec = tmp_path / "s.json"
    spec.write_text(json.dumps(s))
    x = np.linspace(0, 12, 1920)
    for i in range(n):
        if i == drop:
            continue
        a = np.broadcast_to(100 + 60 * np.sin(x + i * .05) + (60 if i == flash else 0), (1080, 1920))
        Image.fromarray(a.astype(np.uint8)).convert("RGB").save(tmp_path / f"{i:05d}.jpg")
    return {r["check"]: r["ok"] for r in bqc.check(spec, tmp_path)[1]}


def test_qc_accepts_smooth_motion(tmp_path):
    assert all(_frames(tmp_path).values())


def test_qc_catches_flash_and_missing(tmp_path):
    assert not _frames(tmp_path, flash=15)["tanpa lompatan atau kedip"]
    (tmp_path / "b").mkdir()
    assert not _frames(tmp_path / "b", drop=4)["semua frame ada"]
