import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ci_run  # noqa: E402

NOW = datetime(2026, 12, 25, tzinfo=timezone.utc)


def test_planned_slot_from_plan(tmp_path, monkeypatch):
    monkeypatch.setattr(ci_run, "ROOT", tmp_path)
    (tmp_path / "plans").mkdir()
    p = tmp_path / "plans" / "L1.md"
    p.write_text("Jadwal tayang: 2027-01-01T00:00:00Z   <!-- x -->\n", encoding="utf-8")
    assert ci_run.planned_slot("L1", NOW) == "2027-01-01T00:00:00Z"
    assert ci_run.planned_slot("L1", datetime(2027, 1, 2, tzinfo=timezone.utc)) is None
    assert ci_run.planned_slot("L2", NOW) is None
