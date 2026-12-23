"""Riset video panjang (4-20 menit) sejarah/misteri/geografi dari channel kecil (YouTube Data API, hanya baca).

    python tools/research_long.py [--days 365] [--max-subs 100000]

search.list mengurutkan berdasarkan views, jadi hasilnya condong ke video besar: dipakai untuk melihat pola
judul/topik/durasi yang menang, bukan untuk menghitung peluang sukses. Hasil: research/long/<tanggal>.json + .md.
Kuota: 100 unit per pencarian, 2 pencarian (dua paruh rentang waktu) per kata kunci.
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median

ROOT = Path(os.environ.get("SHORTS_ROOT", Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT))

QUERIES = [
    "history mystery documentary", "unsolved historical mystery explained", "declassified documents documentary",
    "cold war secret operation documentary", "lost city documentary", "volcano eruption that changed history",
    "geography explained why", "strangest border explained", "abandoned island history", "forbidden place on earth",
    "map mystery explained", "disaster that changed the world documentary",
]


def seconds(iso):
    h, m, s = (int(x or 0) for x in re.fullmatch(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso).groups())
    return h * 3600 + m * 60 + s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=365)
    ap.add_argument("--max-subs", type=int, default=100_000)
    ap.add_argument("--min-views", type=int, default=50_000)
    a = ap.parse_args()
    from googleapiclient.discovery import build
    from mapwise.google_auth import credentials
    yt = build("youtube", "v3", credentials=credentials(interactive=False), cache_discovery=False)
    now = datetime.now(timezone.utc)
    edges = [now - timedelta(days=a.days), now - timedelta(days=a.days / 2), now]
    found = {}
    for q in QUERIES:
        for lo, hi in zip(edges, edges[1:]):
            r = yt.search().list(part="snippet", q=q, type="video", videoDuration="medium", order="viewCount",
                                 publishedAfter=lo.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                 publishedBefore=hi.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                 maxResults=50, relevanceLanguage="en").execute()
            for it in r.get("items", []):
                found.setdefault(it["id"]["videoId"], set()).add(q)
    ids, vids = list(found), []
    for i in range(0, len(ids), 50):
        for v in yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])).execute()["items"]:
            s, sn = v["statistics"], v["snippet"]
            vids.append({"id": v["id"], "title": sn["title"], "channel": sn["channelTitle"], "channel_id": sn["channelId"],
                         "published": sn["publishedAt"], "language": sn.get("defaultAudioLanguage"),
                         "seconds": seconds(v["contentDetails"]["duration"]), "views": int(s.get("viewCount", 0)),
                         "likes": int(s.get("likeCount", 0)), "comments": int(s.get("commentCount", 0)),
                         "description": sn["description"][:300], "queries": sorted(found[v["id"]])})
    chans, info = list({v["channel_id"] for v in vids}), {}
    for i in range(0, len(chans), 50):
        for c in yt.channels().list(part="statistics,snippet", id=",".join(chans[i:i + 50])).execute()["items"]:
            info[c["id"]] = c
    for v in vids:
        c = info.get(v["channel_id"], {})
        st = c.get("statistics", {})
        v["subs"] = None if st.get("hiddenSubscriberCount") else int(st.get("subscriberCount", 0))
        v["channel_videos"], v["channel_views"] = int(st.get("videoCount", 0)), int(st.get("viewCount", 0))
        v["channel_created"] = c.get("snippet", {}).get("publishedAt")
    vids.sort(key=lambda x: -x["views"])
    small = [v for v in vids if v["subs"] is not None and v["subs"] <= a.max_subs and v["views"] >= a.min_views]
    day = now.strftime("%Y-%m-%d")
    out = ROOT / "research" / "long"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{day}.json").write_text(json.dumps(vids, indent=2, ensure_ascii=False), encoding="utf-8")
    md = [f"# Riset video panjang ({day})", "",
          f"{len(vids)} video 4-20 menit dari {len(QUERIES)} kata kunci, {a.days} hari terakhir. {len(small)} video >= "
          f"{a.min_views:,} views dari channel <= {a.max_subs:,} subscriber"
          + (f", median durasi {median(v['seconds'] for v in small) / 60:.1f} menit." if small else "."), "",
          "| views | subs | menit | channel dibuat | judul | channel |", "|---|---|---|---|---|---|"]
    for v in small[:150]:
        md.append(f"| {v['views']:,} | {v['subs']:,} | {v['seconds'] / 60:.1f} | {(v['channel_created'] or '')[:7]} | "
                  f"{v['title'].replace('|', '/')} | {v['channel'].replace('|', '/')} |")
    (out / f"{day}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[:60]))


if __name__ == "__main__":
    main()
