"""python -m pytest tests/test_blender_clips.py  (aturan adegan Blender di video panjang dan pengambilan klip; tanpa jaringan)."""
import io
import json
import sys
import zipfile
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import blender_clips as bc  # noqa: E402
import ci_run  # noqa: E402


def _spec(*names, words=5):
    return {"anim": True, "scenes": [
        {"narration": "word " * words,
         "visual": {"type": "footage", "media": {"source": "local", "path": f"blender3d/out/{n}.mp4"}} if n else {"type": "anim"}}
        for n in names]}


NAMES = [f"L999_{i}" for i in range(24)]
GOOD = (*NAMES[:4], None, None, *NAMES[4:6])


@pytest.fixture(autouse=True)
def _scenes(monkeypatch):
    """Adegan L999_* dianggap ada, 9 detik; yang lain dibaca dari disk."""
    load = bc.scene_spec.load
    monkeypatch.setattr(bc.scene_spec, "load", lambda p: {"duration": 9} if p.stem.startswith("L999_") else load(p))


def test_good_long_video_passes():
    assert bc.problems(_spec(*GOOD)) == []


@pytest.mark.parametrize("spec, word", [
    (_spec(None, None, None, None), "minimal 6"),
    (_spec(*NAMES[:5], NAMES[0]), "minimal 6"),          # adegan yang diulang tidak dihitung dua kali
    (_spec(*NAMES[:11]), "maksimal 10"),
    (_spec(*NAMES[:11]), "maksimal 90"),
    (_spec(None, None, *NAMES[:6]), "pembuka"),
    (_spec(*NAMES[:6], *[None] * 7), "paruh kedua"),
    (_spec("B001_globe", None, "B999_tidak_ada", None, "B004_climber"), "B999_tidak_ada"),
    (_spec(*GOOD, words=40), "mengulang"),
])
def test_rule_violations(spec, word):
    assert any(word in p for p in bc.problems(spec))


def test_longer_video_needs_more_blender():
    talk = lambda *names: {"anim": True, "scenes": [{**s, "narration": "word " * 20} for s in _spec(*names)["scenes"]] +
                           [{"narration": "word " * 1300, "visual": {"type": "anim"}}] * 1 + _spec(names[0])["scenes"]}
    assert any("minimal 10" in p for p in bc.problems(talk(*NAMES[:6])))
    assert bc.problems(talk(*NAMES[:18])) == []
    assert any("maksimal 180" in p for p in bc.problems(talk(*NAMES[:21])))


def test_limits_match_the_render_workflow():
    import plan
    assert bc.LONG_LIMITS[1] == plan.MAX_SCENES


def test_waiver_is_only_for_the_named_video():
    assert set(bc.WAIVERS) == {"L007_glomar"}


def test_queued_long_specs_follow_the_rule():
    for p in (ROOT / "scripts" / "approved").glob("L*.yaml"):
        if not (ROOT / "publish" / "queue" / f"{p.stem}.uploaded.json").exists():
            assert bc.problems(yaml.safe_load(p.read_text(encoding="utf-8"))) == [], p.stem


def _art(i, expired=False, head=1, at="2026-12-22"):
    return {"id": i, "expired": expired, "created_at": at, "workflow_run": {"repository_id": 1, "head_repository_id": head}}


def test_find_ignores_forks_and_expired(monkeypatch):
    rows = [_art(1), _art(2, head=9, at="2026-12-30"), _art(3, expired=True, at="2026-12-29"), _art(4, at="2026-12-23")]
    monkeypatch.setattr(bc, "_api", lambda path: json.dumps({"artifacts": rows}).encode())
    assert bc.find("B001_globe") == 4


def test_missing_clip_waits_without_hold(tmp_path, monkeypatch):
    for name in ("SPECS", "HOLD"):
        monkeypatch.setattr(ci_run, name, tmp_path / name)
    (tmp_path / "SPECS").mkdir()
    (tmp_path / "SPECS" / "L999_uji.yaml").write_text(yaml.safe_dump(_spec(*GOOD)), encoding="utf-8")
    monkeypatch.setattr(bc, "find", lambda s: None)
    monkeypatch.setattr(ci_run.subprocess, "run", lambda *a, **k: pytest.fail("tidak boleh build"))
    assert ci_run.run_one("L999_uji", True, True)["build"].startswith("menunggu klip Blender")
    assert not (tmp_path / "HOLD").exists()


def test_fetch_writes_clip(tmp_path, monkeypatch):
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("B001_globe.mp4", b"video")
    spec = tmp_path / "s.yaml"
    spec.write_text(yaml.safe_dump(_spec("B001_globe")), encoding="utf-8")
    monkeypatch.setenv("GITHUB_REPOSITORY", "a/b")
    monkeypatch.setattr(bc, "ROOT", tmp_path)
    monkeypatch.setattr(bc, "find", lambda s: 7)
    monkeypatch.setattr(bc, "_api", lambda path: z.getvalue())
    assert bc.fetch(spec) == []
    assert (tmp_path / "blender3d/out/B001_globe.mp4").read_bytes() == b"video"
