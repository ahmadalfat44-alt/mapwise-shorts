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


def test_climber_needs_reconstruction_label():
    s = json.loads((B / "scenes" / "B004_climber.json").read_text())
    with pytest.raises(sp.SpecError, match="reconstruction"):
        sp.validate({**s, "note": "Climber on Everest."})
    with pytest.raises(sp.SpecError, match="look_at"):
        sp.validate({**s, "look_at": None})


def test_imagery_needs_credit_and_valid_name():
    s = json.loads((B / "scenes" / "B002_everest.json").read_text())
    with pytest.raises(sp.SpecError, match="Copernicus Sentinel"):
        sp.validate({**s, "sources": ["Terrain Tiles"]})
    with pytest.raises(sp.SpecError, match="imagery"):
        sp.validate({**s, "imagery": ["../lain"]})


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


def test_plan_limits_servers_and_covers_frames():
    import plan
    r = plan.make({"scenes": ["B001_globe", "B002_everest"], "shards": 99, "film": "T003_everest_blender"})
    m = json.loads(r["matrix"])
    assert r["parallel"] == plan.MAX_SHARDS and all(0 < j["to"] - j["from"] <= plan.CHUNK for j in m)
    for x in ("B001_globe", "B002_everest"):
        got = [i for j in m if j["scene"] == x for i in range(j["from"], j["to"])]
        assert got == list(range(sp.n_frames(sp.load(B / "scenes" / f"{x}.json"))))
    with pytest.raises(ValueError):
        plan.make({"scenes": ["B001_globe"], "film": "L003_u2_1960"})


def test_made_up_scenes_must_say_reconstruction():
    cam = [dict.fromkeys(("t", "x", "y", "z", "tx", "ty", "tz"), 0), {**dict.fromkeys(("x", "y", "z", "tx", "ty", "tz"), 1), "t": 5}]
    s = {"id": "x", "template": "polar", "scene": "wreck", "duration": 5, "camera": cam, "sources": ["x"],
         "sun": {"azimuth": 0, "elevation": 9}, "note": "3D reconstruction."}
    sp.validate(s)
    for bad in ({"note": "3D."}, {"scene": "under_ice"}, {"markers": [[0, 0]]}):
        with pytest.raises(sp.SpecError):
            sp.validate({**s, **bad})


def test_arctic_items_are_checked():
    s = sp.load(B / "scenes" / "L005_s03.json")
    for bad in ([], [{"kind": "naga", "at": [0, 0]}], [{"kind": "tent"}], [{"kind": "tracks", "from": [0, 0]}]):
        with pytest.raises(sp.SpecError):
            sp.validate({**s, "items": bad})


def test_flash_is_allowed_only_where_the_scene_has_a_burst():
    import qc
    rng = np.random.default_rng(1)
    base = rng.uniform(20, 60, (27, 48))
    imgs = [np.roll(base, i, 1) + (90 if i == 20 else 0) for i in range(40)]
    assert qc.motion_checks(imgs)[1] > qc.LIMITS["lonjakan"] > qc.motion_checks(imgs, set(range(16, 24)))[1]


def test_models_are_finite_and_symmetric():
    import plane
    import ships
    for co, faces, mats in (plane.whole().mesh(), ships.submarine()[0].mesh(), ships.icebreaker()[0].mesh(),
                            ships.schooner()[0].mesh(), ships.drifter()[0].mesh(),
                            ships.joyita()[0].mesh(), ships.joyita(True)[0].mesh(), ships.carley()[0].mesh()):
        assert np.isfinite(co).all() and len(faces) == len(mats) and max(map(max, faces)) < len(co)
        assert abs(co[:, 0].min() + co[:, 0].max()) < 1


def test_noise_ignores_camera_motion_but_catches_flicker():
    rng = np.random.default_rng(2)
    big = np.asarray(Image.fromarray(rng.normal(120, 40, (60, 100)).astype(np.float32)).resize((1000, 600), Image.BICUBIC))
    a, b = big[100:370, 100:580], big[103:373, 107:587]      # kamera bergeser 7, 3 piksel
    assert np.abs(a - b).mean() > 5
    assert bqc.noise_level(a, b) < 0.5
    blot = np.asarray(Image.fromarray(rng.normal(0, 4, (34, 60)).astype(np.float32)).resize((480, 270), Image.BICUBIC))
    assert bqc.noise_level(a + blot, b) > bqc.LIMITS["noise"] / 2
    assert bqc.noise_level(a + rng.normal(0, 4, a.shape), b) > bqc.LIMITS["noise"]
