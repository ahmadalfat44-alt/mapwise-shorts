import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import dual_subs  # noqa: E402


def test_kedua_bahasa_selalu_berpasangan_dan_muat():
    en = "The closest blast was more than two thousand kilometers from the supposed base."
    idn = "Ledakan terdekat berjarak lebih dari dua ribu kilometer dari pangkalan yang dituduhkan."
    out = dual_subs.pairs([{"t": 1, "d": 4, "en": en, "id": idn}, {"t": 5.2, "d": 1, "en": "Look.", "id": "Lihat."}])
    assert [bool(x["en"] and x["id"]) for x in out] == [True] * 3
    assert " ".join(x["en"] for x in out[:2]) == en and " ".join(x["id"] for x in out[:2]) == idn
    assert all(len(x[k]) <= dual_subs.LIMIT for x in out for k in ("en", "id"))
    assert all(a["t1"] <= b["t0"] for a, b in zip(out, out[1:]))
    assert not out[0]["en"].endswith("two") and not out[0]["id"].endswith("dua")


def test_tanpa_terjemahan_ditolak():
    with pytest.raises(ValueError):
        dual_subs.pairs([{"t": 0, "d": 1, "en": "Hello.", "id": ""}])
