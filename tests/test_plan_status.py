"""python -m pytest tests/test_plan_status.py  (hanya status SIAP PRODUKSI di baris Status yang boleh masuk produksi)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import ci_run  # noqa: E402

STEPS = "\n".join(f"## STEP {n} — x" for n in range(1, 11))


@pytest.mark.parametrize("status, ready", [
    ("Status: SIAP PRODUKSI   <!-- disetujui -->", True),
    ("Status: IDEA", False),
    ("Status: REVIEW", False),
    ('Status: DRAF   <!-- ganti ke "Status: SIAP PRODUKSI" bila siap -->', False),
])
def test_plan_ready_only_reads_status_line(tmp_path, monkeypatch, status, ready):
    monkeypatch.setattr(ci_run, "ROOT", tmp_path)
    (tmp_path / "plans").mkdir()
    (tmp_path / "plans" / "L999_uji.md").write_text(f"# Rencana\n{status}\n{STEPS}\n", encoding="utf-8")
    assert ci_run.plan_ready("L999_uji") is ready


def test_existing_approved_plan_still_ready():
    assert ci_run.plan_ready("0033_tunguska")
    assert not ci_run.plan_ready("TEMPLATE")


@pytest.mark.parametrize("line, ok", [
    ("Izin tayang: 2026-12-30   <!-- Alfath -->", True),
    ("Izin tayang: BELUM   <!-- diganti tanggal YYYY-MM-DD -->", False),
    ("", False),
])
def test_queue_needs_owner_release(tmp_path, monkeypatch, line, ok):
    for name in ("SPECS", "QUEUE", "HOLD", "APPROVALS"):
        monkeypatch.setattr(ci_run, name, tmp_path / name)
        (tmp_path / name).mkdir()
    monkeypatch.setattr(ci_run, "ROOT", tmp_path)
    (tmp_path / "plans").mkdir()
    (tmp_path / "automation.yaml").write_text("auto_public_schedule: true\n", encoding="utf-8")
    for vid in ("0999_uji", "L999_uji"):
        (tmp_path / "plans" / f"{vid}.md").write_text(f"Status: SIAP PRODUKSI\n{line}\n{STEPS}\n", encoding="utf-8")
        (tmp_path / "SPECS" / f"{vid}.yaml").write_text("anim: true\n", encoding="utf-8")
    monkeypatch.setattr(ci_run.blender_clips, "problems", lambda spec: [])   # aturan Blender diuji di test_blender_clips.py
    assert ci_run.pending() == (["0999_uji"] if ok else [])
    assert ci_run.pending_long() == (["L999_uji"] if ok else [])
    assert bool(ci_run.maybe_schedule("0999_uji", {"n_failed": 0, "n_warnings": 0})) is ok


def test_parent_release_does_not_cover_short(tmp_path, monkeypatch):
    monkeypatch.setattr(ci_run, "ROOT", tmp_path)
    (tmp_path / "plans").mkdir()
    (tmp_path / "plans" / "L999_uji.md").write_text(f"Status: SIAP PRODUKSI\nIzin tayang: 2026-12-30\n{STEPS}\n", encoding="utf-8")
    (tmp_path / "plans" / "0999_uji.md").write_text("Status: SIAP PRODUKSI\nRencana induk: plans/L999_uji.md\n", encoding="utf-8")
    assert ci_run.plan_ready("0999_uji") and not ci_run.release_ok("0999_uji")
