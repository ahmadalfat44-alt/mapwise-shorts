import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mapwise import dual_subs  # noqa: E402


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


EN = "Some countries hide a piece of another country. Did you know that Italy has two of them inside?"
ID = "Beberapa negara menyimpan potongan negara lain. Tahukah kamu, Italia punya dua di dalamnya?"


@pytest.mark.parametrize("long_form", [True, False])
def test_mesin_utama_menampilkan_semua_terjemahan(long_form):
    n = len(EN.split())
    caps = dual_subs.timed(EN, ID, [(i * .35, i * .35 + .3) for i in range(n)], n * .35 + .5, long_form)
    shown = list(dict.fromkeys(c[2] for _, _, c in caps))
    assert " ".join(shown) == ID
    assert all(b > a for a, b, _ in caps) and caps[0][0] == 0
    if not long_form:
        assert len(caps) == n      # tiap kata Inggris tetap menyala bergantian


@pytest.mark.parametrize("layout", ["portrait", "landscape"])
def test_dua_baris_muat_di_area_aman(layout):
    maps = pytest.importorskip("mapwise.maps")
    from PIL import Image
    maps.set_layout(layout)
    try:
        en, idn = ("INTERNATIONAL BORDERS", "Kapal selam pertama tiba tanpa buku log, dan kaptennya tidak bisa") if layout == "portrait" else ("a German submarine appeared in Argentina, far from home", ID[:54])
        _, bottom = maps.caption_layer(Image.new("RGBA", (maps.W, maps.H)), (en, None, idn))
        assert maps.CAPTION_TOP < bottom <= maps.SAFE_BOTTOM - 20
    finally:
        maps.set_layout("portrait")
