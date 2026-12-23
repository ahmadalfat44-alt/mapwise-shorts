"""python -m pytest tests/test_visual.py  (modul foto arsip; tanpa jaringan, model AI diganti tiruan)."""
import json
import pickle
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "visual"))
import enhance as en  # noqa: E402
import photo_qc as qc  # noqa: E402
import photo_sr as sr  # noqa: E402


def picture(size=(480, 320), blur=1.2):
    rng = np.random.default_rng(3)
    im = Image.fromarray(np.uint8(np.linspace(60, 190, size[0])[None].repeat(size[1], 0))).convert("RGB")
    d = ImageDraw.Draw(im)
    for _ in range(60):
        x, y = rng.integers(0, size[0]), rng.integers(0, size[1])
        d.rectangle([x, y, x + 14, y + 9], fill=(int(rng.integers(20, 230)),) * 3)
    return im.filter(ImageFilter.GaussianBlur(blur))


def good(im):
    return im.resize((im.width * 4, im.height * 4), Image.LANCZOS).filter(ImageFilter.UnsharpMask(5, 160, 0))


def liar(im):
    """Model yang mengarang: menambah kotak gelap di kiri atas."""
    out = good(im)
    ImageDraw.Draw(out).rectangle([80, 80, 400, 400], fill=(0, 0, 0))
    return out


@pytest.fixture
def job(tmp_path):
    (tmp_path / "src").mkdir()
    picture().save(tmp_path / "src/a.png")

    def make(**photo):
        p = tmp_path / "uji.json"
        p.write_text(json.dumps({"photos": {"a": {"zoom": 1.0, "protect": [], **photo}}}))
        return p, tmp_path / "src", tmp_path / "work"
    return make


def test_magnification_matches_cover_fit():
    assert en.magnification((892, 701), [0, 0, 1, 1], 1.62, (1920, 1080)) == pytest.approx(3.487, abs=.01)
    assert en.magnification((2000, 1000), [0, 0, 1, 1], 1, (1080, 1920)) == pytest.approx(1.92)     # Short: tinggi yang menentukan


@pytest.mark.parametrize("photo,mag,want", [
    ({"protect": []}, 1.5, "asli"), ({"protect": []}, 3, "ai"), ({}, 3, "asli"),
    ({"kind": "document", "protect": []}, 3, "asli"), ({"manual": "gimp"}, 1, "manual")])
def test_route(photo, mag, want):
    assert en.route(photo, mag)[0] == want


def test_ai_result_passes_and_is_cached(job):
    calls = []

    def model(im):
        calls.append(1)
        return good(im)
    first = en.run(*job(), model=model)["photos"]["a"]
    again = en.run(*job(), model=model)["photos"]["a"]
    assert first["ok"] and first["route"] == "ai" and not first["cached"]
    assert again["cached"] and len(calls) == 1
    assert not list((job()[2] / "uji/archive").iterdir())           # hasil sama tidak diarsipkan


def test_invented_detail_is_rejected_after_one_retry(job):
    p = en.run(*job(), model=liar)["photos"]["a"]
    assert (p["route"], p["ok"], p["tries"]) == ("asli", False, 2)
    assert "tanpa bagian yang berubah" in p["error"] and p["size"] == [480, 320]


def test_model_crash_falls_back_to_original(job):
    def broken(im):
        raise RuntimeError("habis memori")
    p = en.run(*job(), model=broken)["photos"]["a"]
    assert (p["route"], p["ok"], p["tries"]) == ("asli", False, 2) and "habis memori" in p["error"]


def test_protected_area_keeps_plain_enlargement():
    src = picture()
    plain = src.resize((960, 640), Image.LANCZOS)
    out = np.asarray(en.mix(liar(src), plain, [[.13, .19, .15, .22]], 1.0), np.int16)
    d = np.abs(out - np.asarray(plain, np.int16)).mean(2)
    assert d[110:130, 110:130].max() == 0 and d[400:].mean() > 0


def test_manual_waits_then_uses_the_edited_file(job):
    a = job(manual="gimp")
    p = en.run(*a)["photos"]["a"]
    assert not p["ok"] and "gimp" in p["why"]
    (a[1] / "manual").mkdir()
    picture(blur=0).save(a[1] / "manual/a.png")
    assert en.run(*a)["photos"]["a"]["route"] == "manual"


def test_changed_output_is_archived_and_source_untouched(job):
    a = job()
    before = (a[1] / "a.png").read_bytes()
    en.run(*a, model=good)
    en.run(*job(protect=[[.5, .5, .2, .2]]), model=good)
    assert len(list((a[2] / "uji/archive").iterdir())) == 1 and (a[1] / "a.png").read_bytes() == before


def test_tone_is_limited():
    dark = Image.new("RGB", (50, 50), (30, 30, 30))
    out, g = en.tone(dark, 200, 1)
    assert g == .88 and 30 < out.getpixel((0, 0))[0] < 50


def test_job_file_is_valid_and_zoom_comes_from_storyboard():
    job = en.load_job(ROOT / "visual/jobs/L004_highjump.json")
    assert en.zooms(job)["pbm"] == 1.62
    with pytest.raises(ValueError):
        bad = json.loads((ROOT / "visual/jobs/L004_highjump.json").read_text())
        bad["photos"]["pbm"]["protect"] = [[5, 5, 1, 1]]
        p = Path(__file__).parent / "_bad.json"
        try:
            p.write_text(json.dumps(bad))
            en.load_job(p)
        finally:
            p.unlink()


def test_network_has_no_tile_seams():
    ort = pytest.importorskip("onnxruntime")
    rng = np.random.default_rng(1)
    w = {"body.0.weight": rng.normal(0, .05, (8, 3, 3, 3)), "body.0.bias": np.zeros(8), "body.1.weight": np.full(8, .2),
         "body.2.weight": rng.normal(0, .05, (48, 8, 3, 3)), "body.2.bias": np.zeros(48)}
    s = ort.InferenceSession(sr.build_onnx({k: v.astype(np.float32) for k, v in w.items()}))
    im = np.asarray(picture((150, 110)))
    parts, whole = (sr.tiled(im, lambda t: s.run(None, {"x": t})[0], tile=n) for n in (64, 999))
    assert parts.shape == (440, 600, 3) and np.abs(parts.astype(int) - whole).max() <= 1


def test_weights_reader_refuses_code(tmp_path):
    class Evil:
        def __reduce__(self):
            return print, ("jalan",)
    with zipfile.ZipFile(tmp_path / "x.pth", "w") as z:
        z.writestr("m/data.pkl", pickle.dumps(Evil()))
    with pytest.raises(pickle.UnpicklingError):
        sr.read_weights(tmp_path / "x.pth")


def test_difference_points_at_the_change():
    src = picture()
    out = src.copy()
    ImageDraw.Draw(out).rectangle([240, 160, 300, 220], fill=(255, 255, 255))
    _, worst, at = qc.difference(src, out)
    assert worst > qc.LIMITS["beda_lokal"] and .48 < at[0] < .65 and .48 < at[1] < .71
