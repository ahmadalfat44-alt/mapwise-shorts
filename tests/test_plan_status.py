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
