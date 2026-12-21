"""Riset Shorts peta/geografi yang tembus jutaan views (YouTube Data API, gratis; hanya baca).

    python tools/research_viral.py [--days 365]

Untuk tiap kata kunci: search.list (Shorts < 4 menit, urut views, 12 bulan terakhir), lalu videos.list dan
channels.list untuk statistik. Hasil: research/viral/<tanggal>.json + .md (tabel video >= 1 juta views,
dikelompokkan per tema). Kuota: ~100 unit per kata kunci.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(os.environ.get("SHORTS_ROOT", Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT))

QUERIES = [
    "geography shorts", "map shorts", "maps facts", "country size comparison", "true size of countries map",
    "weird borders", "border facts", "countries that", "why does this country", "map of", "geopolitics map",
    "history map animation", "flag facts", "population map", "strange country facts", "island country facts",
    "capital city facts", "exclave enclave", "geography quiz", "did you know countries",
]
THEMES = {
    "size/compare": r"size|bigger|smaller|huge|true size|compare|vs\.?|versus",
    "borders/exclave": r"border|exclave|enclave|divided|split|line",
    "why-question": r"^why|why (is|does|do|are)",
    "history": r"history|empire|war|ancient|was|used to|became|1[0-9]{3}",
    "geopolitics": r"russia|china|usa|america|nato|eu\b|ukraine|israel|iran|korea|taiwan|power|control",
    "flags": r"flag",
    "population": r"population|people|live|city|cities",
    "quiz/guess": r"guess|quiz|can you|name",
    "superlative": r"most|largest|smallest|longest|only|every|no one|nobody|never",
    "indonesia": r"indonesia",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=365)
    ap.add_argument("--min-views", type=int, default=1_000_000)
    a = ap.parse_args()
    from googleapiclient.discovery import build
    from mapwise.google_auth import credentials
    yt = build("youtube", "v3", credentials=credentials(interactive=False), cache_discovery=False)
    after = (datetime.now(timezone.utc) - timedelta(days=a.days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    found = {}
    for q in QUERIES:
        r = yt.search().list(part="snippet", q=q, type="video", videoDuration="short", order="viewCount",
                             publishedAfter=after, maxResults=50, relevanceLanguage="en").execute()
        for it in r.get("items", []):
            found.setdefault(it["id"]["videoId"], {"queries": []})["queries"].append(q)
    ids = list(found)
    for i in range(0, len(ids), 50):
        for v in yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])).execute()["items"]:
            s = v["statistics"]
            found[v["id"]].update(title=v["snippet"]["title"], channel=v["snippet"]["channelTitle"],
                                  channel_id=v["snippet"]["channelId"], published=v["snippet"]["publishedAt"],
                                  duration=v["contentDetails"]["duration"], views=int(s.get("viewCount", 0)),
                                  likes=int(s.get("likeCount", 0)), comments=int(s.get("commentCount", 0)))
    chans = list({v["channel_id"] for v in found.values() if "channel_id" in v})
    subs = {}
    for i in range(0, len(chans), 50):
        for c in yt.channels().list(part="statistics", id=",".join(chans[i:i + 50])).execute()["items"]:
            subs[c["id"]] = int(c["statistics"].get("subscriberCount", 0))
    vids = []
    for vid, v in found.items():
        if "views" not in v:
            continue
        v["id"], v["subs"] = vid, subs.get(v["channel_id"], 0)
        v["views_per_sub"] = round(v["views"] / max(1, v["subs"]), 2)
        v["like_rate"] = round(v["likes"] / max(1, v["views"]), 4)
        v["themes"] = [t for t, rx in THEMES.items() if re.search(rx, v["title"], re.I)]
        vids.append(v)
    vids.sort(key=lambda x: -x["views"])
    hits = [v for v in vids if v["views"] >= a.min_views]
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out = ROOT / "research" / "viral"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{day}.json").write_text(json.dumps(vids, indent=2, ensure_ascii=False), encoding="utf-8")
    tc_hit, tc_all = Counter(t for v in hits for t in v["themes"]), Counter(t for v in vids for t in v["themes"])
    by_ch = defaultdict(list)
    for v in hits:
        by_ch[v["channel"]].append(v["views"])
    md = [f"# Riset Shorts viral peta/geografi ({day})", "",
          f"{len(vids)} Shorts unik dari {len(QUERIES)} kata kunci, terbit {a.days} hari terakhir; "
          f"{len(hits)} di atas {a.min_views:,} views.", "", "## Tema (judul) di video >= 1 juta vs semua", "",
          "| tema | >=1jt | semua | rasio |", "|---|---|---|---|"]
    for t in THEMES:
        md.append(f"| {t} | {tc_hit[t]} | {tc_all[t]} | {tc_hit[t] / max(1, tc_all[t]):.2f} |")
    md += ["", "## Channel dengan hit terbanyak", "", "| channel | hit | median views |", "|---|---|---|"]
    for ch, vs in sorted(by_ch.items(), key=lambda x: -len(x[1]))[:15]:
        md.append(f"| {ch} | {len(vs)} | {sorted(vs)[len(vs) // 2]:,} |")
    md += ["", "## Video >= 1 juta views", "", "| views | subs channel | like % | judul | channel |", "|---|---|---|---|---|"]
    for v in hits[:120]:
        md.append(f"| {v['views']:,} | {v['subs']:,} | {v['like_rate'] * 100:.1f} | {v['title'].replace('|', '/')} | "
                  f"{v['channel']} |")
    (out / f"{day}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[:40]))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
