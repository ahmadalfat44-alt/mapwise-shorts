"""Cek status (ada/terhapus, privasi, jadwal) video di ops/yt_delete.json pakai token read-only. Tidak mengubah apa pun."""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from googleapiclient.discovery import build
from mapwise.google_auth import credentials

ids = json.loads(Path("ops/yt_delete.json").read_text())["videos"]
yt = build("youtube", "v3", credentials=credentials(interactive=False), cache_discovery=False)
found = {i["id"]: i for i in yt.videos().list(part="status,snippet,statistics", id=",".join(ids.values())).execute().get("items", [])}
for name, vid in ids.items():
    v = found.get(vid)
    print("STATUS", name, vid, "TERHAPUS" if not v else
          f"ADA {v['status']['privacyStatus']} publishAt={v['status'].get('publishAt')} views={v['statistics'].get('viewCount')}")
