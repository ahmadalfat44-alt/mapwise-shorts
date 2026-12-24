import json

from tools import film_publish as fp


def test_waive_hanya_dengan_persetujuan_dan_kata_yang_tercatat(tmp_path, monkeypatch):
    monkeypatch.setattr(fp, "APPROVALS", tmp_path)
    (tmp_path / "v.waive").write_text(json.dumps({"nama": ["lopez", "hendersin"]}), encoding="utf-8")
    found = ["lopez hendersin -> bells (… three names …)"]
    assert not fp.waived("v", "nama", found)                     # belum ada .approved
    (tmp_path / "v.approved").write_text("ok", encoding="utf-8")
    assert fp.waived("v", "nama", found)
    assert not fp.waived("v", "nama", found + ["ice -> eyes"])   # temuan baru tetap menahan
    assert not fp.waived("v", "cek lain", found)
