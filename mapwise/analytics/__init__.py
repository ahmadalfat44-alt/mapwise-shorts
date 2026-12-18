"""Analytics read-only: metrik per video dari YouTube Analytics API v2 + statistik channel dari Data API v3.

    python -m mapwise.analytics            # semua video di publish/queue/*.uploaded.json
Hasil mentah: analytics/raw/<tanggal>_<id>.json · ringkasan: analytics/reports/<tanggal>.md
Hanya membaca; tidak ada perubahan pada video/channel.
"""
import json
from datetime import date, datetime, timezone

from ..paths import ROOT

QUEUE = ROOT / "publish" / "queue"
RAW = ROOT / "analytics" / "raw"
REPORTS = ROOT / "analytics" / "reports"
METRICS = ("views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,"
           "likes,comments,subscribersGained")


def _clients():
    from googleapiclient.discovery import build
    from ..google_auth import credentials
    c = credentials(interactive=False)
    return (build("youtube", "v3", credentials=c, cache_discovery=False),
            build("youtubeAnalytics", "v2", credentials=c, cache_discovery=False))


def _err(e) -> str:
    try:
        d = json.loads(e.content.decode())["error"]
        return f"{d.get('code')} {d.get('status', '')}: {d.get('message', '')[:200]}"
    except Exception:
        return str(e)[:200]


def video_report(yt, ya, rec: dict, today: str) -> dict:
    from googleapiclient.errors import HttpError
    vid_yt = rec["youtube_video_id"]
    start = rec["uploaded_at"][:10]
    out = {"id": rec["id"], "youtube_video_id": vid_yt, "period": [start, today]}
    v = yt.videos().list(part="status,statistics,snippet", id=vid_yt).execute().get("items", [])
    out["data_api"] = ({"privacyStatus": v[0]["status"].get("privacyStatus"), "title": v[0]["snippet"]["title"],
                        "statistics": v[0].get("statistics", {})} if v else None)
    try:
        r = ya.reports().query(ids="channel==MINE", startDate=start, endDate=today, metrics=METRICS,
                               filters=f"video=={vid_yt}").execute()
        cols = [h["name"] for h in r.get("columnHeaders", [])]
        out["metrics"] = dict(zip(cols, r["rows"][0])) if r.get("rows") else {c: 0 for c in METRICS.split(",")}
        rc = ya.reports().query(ids="channel==MINE", startDate=start, endDate=today, metrics="views",
                                dimensions="country", filters=f"video=={vid_yt}", sort="-views",
                                maxResults=10).execute()
        out["countries"] = [{"country": a, "views": b} for a, b in rc.get("rows", [])]
    except HttpError as e:
        out["analytics_error"] = _err(e)
    return out


def run() -> dict:
    today = date.today().isoformat()
    yt, ya = _clients()
    ch = yt.channels().list(part="snippet,statistics", mine=True).execute().get("items", [])
    channel = ({"title": ch[0]["snippet"]["title"], "id": ch[0]["id"], "statistics": ch[0]["statistics"]}
               if ch else None)
    recs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(QUEUE.glob("*.uploaded.json"))]
    RAW.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    videos = []
    for rec in recs:
        rep = video_report(yt, ya, rec, today)
        (RAW / f"{today}_{rec['id']}.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
        videos.append(rep)
    summary = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "channel": channel,
               "videos": videos}
    (RAW / f"{today}_channel.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    (REPORTS / f"{today}.md").write_text(to_markdown(summary), encoding="utf-8")
    return summary


def to_markdown(s: dict) -> str:
    ch = s["channel"] or {}
    st = ch.get("statistics", {})
    lines = [f"# Laporan Analytics Mapwise ({s['generated_at'][:10]})", "",
             f"Channel: {ch.get('title')} · subscriber {st.get('subscriberCount')} · video {st.get('videoCount')} · "
             f"total views {st.get('viewCount')}", "",
             "| Video | Status | Views | Menit ditonton | Rata-rata durasi (dtk) | % ditonton | Like | Komentar | Sub+ | Negara teratas |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for v in s["videos"]:
        m = v.get("metrics", {})
        top = ", ".join(f"{c['country']} {c['views']}" for c in v.get("countries", [])[:3]) or "-"
        status = (v.get("data_api") or {}).get("privacyStatus")
        if "analytics_error" in v:
            lines.append(f"| {v['id']} | {status} | analytics gagal: {v['analytics_error']} | | | | | | | |")
        else:
            lines.append(f"| {v['id']} | {status} | {m.get('views')} | {m.get('estimatedMinutesWatched')} | "
                         f"{m.get('averageViewDuration')} | {m.get('averageViewPercentage')} | {m.get('likes')} | "
                         f"{m.get('comments')} | {m.get('subscribersGained')} | {top} |")
    lines += ["", "Catatan: data YouTube Analytics biasanya tertunda 24-72 jam; video privat umumnya tanpa views."]
    return "\n".join(lines) + "\n"
