"""Ukur persaingan calon topik video panjang (YouTube Data API, hanya baca).

    python tools/cek_pesaing.py "Joyita mystery; Camp Century"

Satu search.list (100 unit kuota) per topik, urut relevansi. Hanya video >= 4 menit yang dihitung.
Hasil: research/long/pesaing-<tanggal>.md.
"""
import sys
from datetime import datetime, timedelta, timezone

from research_long import ROOT, seconds  # juga memasang ROOT di sys.path


def main():
    from googleapiclient.discovery import build
    from mapwise.google_auth import credentials
    yt = build("youtube", "v3", credentials=credentials(interactive=False), cache_discovery=False)
    now = datetime.now(timezone.utc)
    year_ago = (now - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
    md = [f"# Persaingan calon topik ({now:%Y-%m-%d})", "",
          "50 hasil teratas per kata kunci, video >= 4 menit. Hitungan kasar: hasil pencarian bisa memuat video yang tidak sama topiknya.",
          ""]
    for q in [t.strip() for t in sys.argv[1].split(";") if t.strip()]:
        r = yt.search().list(part="snippet", q=q, type="video", maxResults=50, relevanceLanguage="en").execute()
        ids = [i["id"]["videoId"] for i in r.get("items", [])]
        vids = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids)).execute()["items"] if ids else []
        words = [w.lower() for w in q.split() if len(w) > 3]
        vids = [v for v in vids if seconds(v["contentDetails"].get("duration", "PT0S")) >= 240
                and words and words[0] in v["snippet"]["title"].lower()]
        views = sorted((int(v["statistics"].get("viewCount", 0)) for v in vids), reverse=True)
        new = sum(v["snippet"]["publishedAt"] >= year_ago for v in vids)
        md += [f"## {q}", f"{len(vids)} video berjudul '{words[0] if words else q}', {new} terbit setahun terakhir, "
               f"{sum(x >= 100_000 for x in views)} tembus 100 ribu views, terbesar {views[0] if views else 0:,}.", ""]
        top = sorted(vids, key=lambda v: -int(v["statistics"].get("viewCount", 0)))[:5]
        md += [f"- {int(v['statistics'].get('viewCount', 0)):,} | {v['snippet']['publishedAt'][:7]} | "
               f"{v['snippet']['channelTitle']} | {v['snippet']['title']}" for v in top] + [""]
    out = ROOT / "research" / "long"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"pesaing-{now:%Y-%m-%d}.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
