"""python -m pytest tests/test_upload_safety.py  (tanpa jaringan: YouTube dan TikTok dipalsukan)."""
import json
import sys
import types

import pytest

from mapwise.publish import uploader as up

VID = "0099_uji"


class FakeHttpError(Exception):
    def __init__(self, status, msg):
        super().__init__(msg)
        self.resp, self.reason = types.SimpleNamespace(status=status), msg


class FakeYT:
    def __init__(self, insert_error=None, thumb_error=None):
        self.insert_error, self.thumb_error, self.inserts = insert_error, thumb_error, 0
        self._http = types.SimpleNamespace(credentials=None)

    def videos(self):
        return self

    def thumbnails(self):
        return types.SimpleNamespace(set=lambda **k: types.SimpleNamespace(execute=self._thumb))

    def _thumb(self):
        raise self.thumb_error

    def insert(self, **k):
        return self

    def next_chunk(self):
        self.inserts += 1
        if self.insert_error:
            raise self.insert_error
        return None, {"id": "YT123", "status": {"privacyStatus": "private"}, "snippet": {}}


@pytest.fixture
def env(tmp_path, monkeypatch):
    for name in ("QUEUE", "RENDERS_DRAFT", "APPROVALS"):
        d = tmp_path / name
        d.mkdir()
        monkeypatch.setattr(up, name, d)
    monkeypatch.setattr(up, "BREAKER", up.QUEUE / "_breaker.json")
    monkeypatch.setattr(up, "_credentials", lambda: None)
    (up.RENDERS_DRAFT / f"{VID}.mp4").write_bytes(b"video")

    def go(yt):
        mods = {"googleapiclient": {}, "googleapiclient.discovery": {"build": lambda *a, **k: yt},
                "googleapiclient.http": {"MediaFileUpload": lambda *a, **k: None},
                "googleapiclient.errors": {"HttpError": FakeHttpError}}
        for n, attrs in mods.items():
            m = types.ModuleType(n)
            m.__dict__.update(attrs)
            monkeypatch.setitem(sys.modules, n, m)
        body = {"snippet": {"title": "t", "description": "d"}, "status": {"privacyStatus": "private"}}
        return up.upload(VID, body)
    return go


def files():
    return sorted(p.name for p in up.QUEUE.iterdir())


def test_sukses(env):
    assert env(FakeYT())["youtube_video_id"] == "YT123"
    assert files() == [f"{VID}.uploaded.json"]
    assert "partial" not in json.loads((up.QUEUE / f"{VID}.uploaded.json").read_text())


def test_thumbnail_putus_tetap_tercatat(env):
    (up.RENDERS_DRAFT / f"{VID}_thumb.jpg").write_bytes(b"x")
    with pytest.raises(ConnectionError):
        env(FakeYT(thumb_error=ConnectionError("putus")))
    rec = json.loads((up.QUEUE / f"{VID}.uploaded.json").read_text())
    assert rec["youtube_video_id"] == "YT123" and rec["partial"]
    assert not next(g for g in up.gates(VID) if g["gate"] == "belum pernah diupload")["ok"]


def test_jaringan_putus_menahan_upload_ulang(env):
    with pytest.raises(ConnectionError):
        env(FakeYT(insert_error=ConnectionError("putus")))
    assert files() == [f"{VID}.intent.json"]
    assert not next(g for g in up.gates(VID) if "belum pasti" in g["gate"])["ok"]
    assert up.breaker_open() is None


def test_batas_upload_membuka_breaker(env):
    with pytest.raises(FakeHttpError):
        env(FakeYT(insert_error=FakeHttpError(400, "uploadLimitExceeded")))
    assert files() == ["_breaker.json"] and up.breaker_open()
    up.BREAKER.write_text(json.dumps({"youtube_upload": {"open_until": "2020-01-01T00:00:00+00:00"}}))
    assert up.breaker_open() is None


@pytest.mark.parametrize("login_error,upload_error,attempts,code", [
    ("invalid_grant", None, None, 1),
    (None, "spam_risk_too_many_pending_share", None, 0),
    (None, "video rusak", 1, 1)])
def test_tiktok_jatah_percobaan(tmp_path, monkeypatch, login_error, upload_error, attempts, code):
    from tools import crosspost as cp

    class TT:
        def ready(self):
            return True

        def login(self):
            if login_error:
                raise RuntimeError(login_error)

        def upload(self, *a):
            raise RuntimeError(upload_error)

    cfg = {**cp.load_cfg(), "enabled": True, "tiktok": "inbox", "instagram": "off"}
    monkeypatch.setattr(cp, "RECORDS", tmp_path)
    monkeypatch.setattr(cp, "META", tmp_path)
    (tmp_path / f"{VID}.json").write_text("{}")
    monkeypatch.setattr(cp, "TikTok", TT)
    monkeypatch.setattr(cp, "load_cfg", lambda: cfg)
    monkeypatch.setattr(cp, "candidates", lambda *a, **k: [VID])
    monkeypatch.setattr(cp, "get_video", lambda v: (tmp_path / "x.mp4", "uji"))
    monkeypatch.setattr("mapwise.publish.social_captions.caption", lambda *a: "c")
    monkeypatch.setattr(sys, "argv", ["crosspost.py"])
    assert cp.main() == code
    assert json.loads((tmp_path / f"{VID}.json").read_text()).get("tiktok", {}).get("attempts") == attempts


def test_antrean_video_panjang_melewati_upload_tak_pasti(tmp_path, monkeypatch):
    from tools import ci_run
    for name in ("SPECS", "QUEUE", "HOLD"):
        (tmp_path / name).mkdir()
        monkeypatch.setattr(ci_run, name, tmp_path / name)
    monkeypatch.setattr(ci_run, "plan_ready", lambda vid: True)
    monkeypatch.setattr(ci_run, "release_ok", lambda vid: True)
    monkeypatch.setattr(ci_run.blender_clips, "problems", lambda spec: [])   # aturan Blender diuji di test_blender_clips.py
    (tmp_path / "SPECS" / "L099_uji.yaml").write_text("anim: true\n")
    assert ci_run.pending_long() == ["L099_uji"]
    (tmp_path / "QUEUE" / "L099_uji.intent.json").write_text("{}")
    assert ci_run.pending_long() == []
