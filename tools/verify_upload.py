"""Verifikasi video yang sudah diupload lewat videos.list (tanpa mencetak token).

    python tools\\verify_upload.py <id>
Catatan: scope 'youtube.upload' mungkin tidak cukup untuk videos.list video privat; jika ditolak (403), dilaporkan.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from google.auth.transport.requests import Request  # noqa: E402
from google.oauth2.credentials import Credentials  # noqa: E402
from googleapiclient.discovery import build  # noqa: E402
from googleapiclient.errors import HttpError  # noqa: E402

from mapwise.paths import PUBLISH_META  # noqa: E402
from mapwise.google_auth import SCOPES, TOKEN  # noqa: E402
from mapwise.publish.uploader import QUEUE  # noqa: E402

vid = sys.argv[1]
rec = json.loads((QUEUE / f"{vid}.uploaded.json").read_text(encoding="utf-8"))
meta = json.loads((PUBLISH_META / f"{vid}.json").read_text(encoding="utf-8"))
tok = json.loads(TOKEN.read_text(encoding="utf-8"))
print("token.json berisi refresh_token:", bool(tok.get("refresh_token")), "| scopes:", tok.get("scopes"))
creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
if creds.expired and creds.refresh_token:
    creds.refresh(Request())
yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
try:
    r = yt.videos().list(part="status,snippet,processingDetails", id=rec["youtube_video_id"]).execute()
except HttpError as e:
    print("videos.list ditolak:", e.status_code, e.reason)
    sys.exit(4)
items = r.get("items", [])
if not items:
    print("videos.list: video tidak ditemukan (mungkin masih diproses / scope tidak cukup)")
    sys.exit(5)
v = items[0]
st, sn = v["status"], v["snippet"]
out = {
    "videoId": v["id"],
    "privacyStatus": st.get("privacyStatus"),
    "uploadStatus": st.get("uploadStatus"),
    "containsSyntheticMedia": st.get("containsSyntheticMedia"),
    "selfDeclaredMadeForKids": st.get("selfDeclaredMadeForKids"),
    "title_ok": sn.get("title") == meta["title"],
    "description_ok": sn.get("description") == meta["description"],
    "categoryId": sn.get("categoryId"),
    "defaultAudioLanguage": sn.get("defaultAudioLanguage"),
    "madeForKids": st.get("madeForKids"),
    "uploadStatus_detail": st.get("uploadStatus"),
    "processingDetails": v.get("processingDetails"),
    "defaultLanguage": sn.get("defaultLanguage"),
    "tags": sn.get("tags"),
    
    "studio": f"https://studio.youtube.com/video/{v['id']}/edit",
}
print(json.dumps(out, indent=2, ensure_ascii=False))
