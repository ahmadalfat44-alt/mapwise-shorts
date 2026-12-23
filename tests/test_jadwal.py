"""Kalender tayang: tiap hari WIB minimal satu video (keputusan pemilik 2026-12-23)."""
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import jadwal  # noqa: E402

SHORT, LONG = ["00:00", "02:00"], ["00:00"]
NOW = datetime(2026, 12, 25, 2, tzinfo=timezone.utc)      # 25 Des 09:00 WIB


def t(s):
    return jadwal.parse(s + ":00Z")


def test_pack_is_spread_one_per_morning():
    taken = {"L003": t("2026-12-23T02:00"), "0034": t("2026-12-24T00:00"), "0035": t("2026-12-25T00:00")}
    for vid, slots, mum, want in (("L004", LONG, None, "2026-12-26T00:00"), ("0036", SHORT, "L004", "2026-12-27T00:00"),
                                  ("0037", SHORT, "L004", "2026-12-28T00:00"), ("L005", LONG, None, "2026-12-29T00:00")):
        taken[vid] = jadwal.pick_slot(vid, taken, slots, NOW, mum)
        assert taken[vid] == t(want)


def test_day_is_counted_in_wib():
    # 25 Des 17:30Z sudah 26 Des di WIB
    taken = {"x": t("2026-12-25T01:00"), "a": t("2026-12-25T17:30")}
    assert jadwal.pick_slot("c", taken, SHORT, NOW) == t("2026-12-27T00:00")


def test_short_waits_for_parent_and_full_week_doubles_up():
    taken = {"L9": t("2026-12-28T00:00")}
    assert jadwal.pick_slot("s", taken, SHORT, NOW, "L9") == t("2026-12-29T00:00")
    full = {str(d): t(f"2026-12-{d}T00:00") for d in range(25, 32)} | {"j1": t("2027-01-01T00:00")}
    assert jadwal.pick_slot("s", full, SHORT, NOW) == t("2026-12-26T02:00")


def test_calendar_lists_gaps():
    table, gaps = jadwal.calendar({"x": t("2026-12-25T13:00")}, date(2026, 12, 25), 3)
    assert gaps == [date(2026, 12, 26), date(2026, 12, 27)] and "20:00 x" in table


class FakeYT:
    def __init__(self, status, stale=0):
        self.status, self.updates, self.stale, self.old = status, 0, stale, dict(status)

    def videos(self):
        return self

    def list(self, **k):
        late = self.updates and self.stale > 0      # YouTube masih membalas status lama
        self.stale -= bool(late)
        self.res = {"items": [{"id": "yt1", "status": {
            k: v for k, v in (self.old if late else self.status).items() if k != "containsSyntheticMedia"}}]}
        return self

    def update(self, part, body):
        self.updates += 1
        self.status = dict(body["status"])      # yang tidak dikirim hilang, seperti di YouTube
        self.res = {"status": dict(self.status)}
        return self

    def execute(self):
        return self.res


def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(jadwal, "QUEUE", tmp_path)
    monkeypatch.setattr(jadwal, "META", tmp_path / "meta")
    (tmp_path / "s.uploaded.json").write_text(json.dumps(
        {"id": "s", "youtube_video_id": "yt1", "response_status": {"containsSyntheticMedia": True}, "publish_at": "2026-12-26T00:00:00Z"}), encoding="utf-8")
    (tmp_path / "o.uploaded.json").write_text(json.dumps(
        {"id": "o", "youtube_video_id": "yt2", "publish_at": "2026-12-26T13:00:00Z"}), encoding="utf-8")


def test_move_updates_youtube_and_record(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    monkeypatch.setattr(jadwal.time, "sleep", lambda s: None)
    yt = FakeYT({"privacyStatus": "private", "publishAt": "2026-12-26T00:00:00Z", "license": "youtube"}, stale=2)
    jadwal.move(yt, "s", t("2026-12-27T13:00"), NOW)
    r = json.loads((tmp_path / "s.uploaded.json").read_text(encoding="utf-8"))
    assert yt.status["publishAt"] == r["publish_at"] == "2026-12-27T13:00:00Z"
    assert yt.status["privacyStatus"] == "private" and r["publish_at_history"] == ["2026-12-26T00:00:00Z"]
    assert yt.status["containsSyntheticMedia"] is True


@pytest.mark.parametrize("status, when", [
    ({"privacyStatus": "private"}, "2026-12-27T13:00"),                                          # belum diizinkan tayang
    ({"privacyStatus": "public"}, "2026-12-27T13:00"),
    ({"privacyStatus": "private", "publishAt": "2026-12-26T00:00:00Z"}, "2026-12-26T13:00"),     # slot dipakai video lain
    ({"privacyStatus": "private", "publishAt": "2026-12-26T00:00:00Z"}, "2026-12-25T02:30"),     # terlalu dekat
])
def test_move_refuses(tmp_path, monkeypatch, status, when):
    setup(tmp_path, monkeypatch)
    yt = FakeYT(status)
    with pytest.raises(SystemExit):
        jadwal.move(yt, "s", t(when), NOW)
    assert yt.updates == 0


def test_publish_now(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    monkeypatch.setattr(jadwal.time, "sleep", lambda s: None)
    with pytest.raises(SystemExit):                       # privat tanpa jadwal = belum diizinkan
        jadwal.publish_now(FakeYT({"privacyStatus": "private"}), "s", NOW)
    yt = FakeYT({"privacyStatus": "private", "publishAt": "2026-12-26T00:00:00Z", "containsSyntheticMedia": True}, stale=1)
    jadwal.publish_now(yt, "s", NOW)
    r = json.loads((tmp_path / "s.uploaded.json").read_text(encoding="utf-8"))
    assert yt.status["privacyStatus"] == r["privacy"] == "public" and r["publish_at"] == "2026-12-25T02:00:00Z"
    assert yt.status["containsSyntheticMedia"] is True
