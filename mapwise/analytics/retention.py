"""Retensi audiens (read-only) dari YouTube Analytics API v2 untuk semua video publik di publish/queue.

    python -m mapwise.analytics.retention

Per video: views, engagedViews, rata-rata durasi & % ditonton, kurva retensi 100 titik (audienceWatchRatio,
relativeRetentionPerformance), sumber trafik. Hasil: analytics/retention/<tanggal>.json dan .md.
Hanya membaca; tidak mengubah video/channel.
"""
import json
from datetime import date, datetime, timedelta, timezone

from . import QUEUE, _clients, _err
from ..paths import ROOT

OUT = ROOT / "analytics" / "retention"
BASE = "views,engagedViews,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,shares,subscribersGained"


def _rows(r):
    cols = [h["name"] for h in r.get("columnHeaders", [])]
    return [dict(zip(cols, row)) for row in r.get("rows", [])]


def _pt_start(day: str) -> str:
    """Analytics membagi hari menurut waktu Pasifik; video yang tayang dini hari UTC masih "kemarin" di sana."""
    return (date.fromisoformat(day) - timedelta(days=1)).isoformat()


def one(ya, vid: str, start: str, end: str) -> dict:
    from googleapiclient.errors import HttpError
    out = {}
    f = f"video=={vid}"
    for key, kw in (
        ("totals", dict(metrics=BASE)),
        ("curve", dict(metrics="audienceWatchRatio,relativeRetentionPerformance", dimensions="elapsedVideoTimeRatio")),
        ("traffic", dict(metrics="views,engagedViews,averageViewPercentage", dimensions="insightTrafficSourceType",
                         sort="-views")),
        ("days", dict(metrics="views,engagedViews", dimensions="day", sort="day")),
        ("countries", dict(metrics="views,engagedViews,averageViewPercentage", dimensions="country", sort="-views", maxResults=10)),
    ):
        try:
            rows = _rows(ya.reports().query(ids="channel==MINE", startDate=start, endDate=end, filters=f, **kw).execute())
            out[key] = (rows[0] if rows else {}) if key == "totals" else rows
        except HttpError as e:
            out[key + "_error"] = _err(e)
    return out


def run() -> dict:
    end = date.today().isoformat()
    yt, ya = _clients()
    recs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(QUEUE.glob("*.uploaded.json"))]
    ids = [r["youtube_video_id"] for r in recs]
    meta = {}
    for i in range(0, len(ids), 50):
        for it in yt.videos().list(part="status,snippet,contentDetails,statistics", id=",".join(ids[i:i + 50])).execute().get("items", []):
            meta[it["id"]] = it
    videos = []
    for r in recs:
        m = meta.get(r["youtube_video_id"])
        if not m or m["status"].get("privacyStatus") != "public":
            continue
        v = {"id": r["id"], "youtube_video_id": r["youtube_video_id"], "title": m["snippet"]["title"],
             "publishedAt": m["snippet"]["publishedAt"], "duration": m["contentDetails"]["duration"],
             "statistics": m.get("statistics", {})}
        v.update(one(ya, r["youtube_video_id"], _pt_start(m["snippet"]["publishedAt"][:10]), end))
        videos.append(v)
    channel = {}
    start = _pt_start(min((v["publishedAt"][:10] for v in videos), default=end))
    for key, kw in (("days", dict(metrics="views,engagedViews,averageViewPercentage,subscribersGained", dimensions="day", sort="day")),
                    ("days_by_type", dict(metrics="views,engagedViews", dimensions="day,insightTrafficSourceType", sort="day")),
                    ("countries", dict(metrics="views,engagedViews,averageViewPercentage,subscribersGained", dimensions="country",
                                       sort="-views", maxResults=25))):
        try:
            channel[key] = _rows(ya.reports().query(ids="channel==MINE", startDate=start, endDate=end, **kw).execute())
        except Exception as e:  # noqa: BLE001
            channel[key + "_error"] = _err(e)
    try:   # jumlah saat ini, tidak telat 24-72 jam seperti Analytics
        channel["statistics"] = yt.channels().list(part="statistics", mine=True).execute()["items"][0]["statistics"]
    except Exception as e:  # noqa: BLE001
        channel["statistics_error"] = _err(e)
    s = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "end": end, "channel": channel, "videos": videos}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{end}.json").write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
    return s


if __name__ == "__main__":
    s = run()
    print("SUBSCRIBER", s["channel"].get("statistics", {}).get("subscriberCount"))
    for v in s["videos"]:
        t = v.get("totals", {})
        print(v["id"], t.get("views"), t.get("engagedViews"), t.get("averageViewDuration"), t.get("averageViewPercentage"),
              len(v.get("curve", [])), {k: v[k][:80] for k in v if k.endswith("_error")})
    print("RETENTION_JSON " + json.dumps(s, separators=(",", ":"), ensure_ascii=False))
