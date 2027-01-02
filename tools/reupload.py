"""Unggah ulang file yang sama (sudah QC) untuk video yang hilang dari YouTube.
    python tools/reupload.py <id> <youtube_id_lama> <folder artifact> <sha256>
Berhenti bila video lama masih ada, atau ada unggahan lain berjudul sama yang belum tercatat."""
import json
import shutil
import sys
from pathlib import Path

import hashlib
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mapwise import build as B  # noqa: E402
from mapwise.paths import PUBLISH_META, RENDERS_DRAFT  # noqa: E402
from mapwise.publish import uploader  # noqa: E402

vid, old, src, sha = sys.argv[1:]
RENDERS_DRAFT.mkdir(parents=True, exist_ok=True)
for n in (f"{vid}.mp4", f"{vid}_thumb.jpg"):
    shutil.copy(Path(src) / "renders/draft" / n, RENDERS_DRAFT / n)
if hashlib.sha256((RENDERS_DRAFT / f"{vid}.mp4").read_bytes()).hexdigest() != sha:
    raise SystemExit("file bukan yang dulu diunggah")
log = json.loads((Path(src) / f"logs/build_{vid}.json").read_text(encoding="utf-8"))
spec = yaml.safe_load((ROOT / f"scripts/approved/{vid}.yaml").read_text(encoding="utf-8"))
starts, t = [], 0
for d in log["scene_durations"]:
    starts.append(t)
    t += int(round(d * B.FPS))
B.write_srt_id(spec, log["scenes"], log["facts"], starts, [s["speech_sec"] for s in log["scenes"]], RENDERS_DRAFT / f"{vid}.id.srt")

from googleapiclient.discovery import build  # noqa: E402
yt = build("youtube", "v3", credentials=uploader._credentials(), cache_discovery=False)
if yt.videos().list(part="id", id=old).execute().get("items"):
    raise SystemExit(f"{old} MASIH ADA di YouTube: tidak diunggah")
title = json.loads((PUBLISH_META / f"{vid}.json").read_text(encoding="utf-8"))["title"][:100]
known = {json.loads(p.read_text(encoding="utf-8")).get("youtube_video_id") for p in (ROOT / "publish/queue").glob("*.uploaded.json")}
pl = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
recent = yt.playlistItems().list(part="snippet", playlistId=pl, maxResults=50).execute()["items"]
dup = [i["snippet"]["resourceId"]["videoId"] for i in recent if i["snippet"]["title"] == title]
print("judul sama di channel:", dup, "| tercatat:", sorted(set(dup) & known))
if set(dup) - known:
    raise SystemExit("ada unggahan berjudul sama yang belum tercatat: cek dulu, tidak diunggah")
if not uploader.scheduled_at(vid):
    raise SystemExit("jadwal tidak ada atau sudah lewat")
bad = [g for g in uploader.gates(vid) if not g["ok"]]
if bad:
    raise SystemExit("DITOLAK: " + json.dumps(bad, ensure_ascii=False))
rec = uploader.upload(vid, uploader.build_body(vid))
print(json.dumps(rec, indent=2))
sys.exit(0 if rec["publish_at"] == rec["requested_publish_at"] else 4)
