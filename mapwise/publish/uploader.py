"""Upload SATU video Mapwise ke YouTube (default PRIVAT).

    python -m mapwise.publish.uploader <id> --dry-run     # cetak payload + status gerbang, tanpa API
    python -m mapwise.publish.uploader <id>               # upload privat (butuh client_secret.json & persetujuan)

Pengaman (tidak bisa dimatikan lewat argumen):
- privacyStatus SELALU "private" (default API bila kosong adalah public, maka selalu diisi eksplisit);
  satu-satunya pengecualian: "public" bila pemilik membuat qc/approvals/<id>.public_ok SELAIN <id>.approved
  (persetujuan publik per video, tidak berlaku untuk video lain);
- publishAt hanya bila automation.yaml auto_public_schedule: true (keputusan pemilik 2026-12-20) DAN ada
  qc/approvals/<id>.schedule (ditulis tools/ci_run.py hanya untuk video QC 0 gagal/0 peringatan); status tetap
  private sampai YouTube menayangkannya pada waktu itu;
- satu video per perintah;
- menolak jalan bila QC belum lolos penuh (n_failed == 0 dan >= 28 cek) atau belum ada
  qc/approvals/<id>.approved yang dibuat pemilik;
- client secret & token hanya dibaca/ditulis di D:\\ShortsFactory\\config, tidak pernah dicetak ke log.
"""
import argparse
import hashlib
import json
import logging
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ..paths import LOGS, PUBLISH_META, QC_REPORTS, RENDERS_DRAFT, ROOT

from ..google_auth import CLIENT_SECRET, SCOPES, TOKEN  # noqa: F401
APPROVALS = ROOT / "qc" / "approvals"
QUEUE = ROOT / "publish" / "queue"
MIN_CHECKS = 28
CATEGORY_EDUCATION = "27"
FORCED_PRIVACY = "private"
PUBLIC = "public"


def allowed_privacy(vid: str) -> str:
    """'public' hanya bila ada <id>.approved DAN <id>.public_ok dari pemilik; selain itu 'private'."""
    ok = (APPROVALS / f"{vid}.approved").exists() and (APPROVALS / f"{vid}.public_ok").exists()
    return PUBLIC if ok else FORCED_PRIVACY

log = logging.getLogger("mapwise.publish")


def scheduled_at(vid: str) -> str | None:
    """Waktu tayang (ISO UTC) bila jadwal otomatis aktif dan ada <id>.schedule yang masih di masa depan."""
    import yaml
    cfg_p = ROOT / "automation.yaml"
    cfg = (yaml.safe_load(cfg_p.read_text(encoding="utf-8")) or {}) if cfg_p.exists() else {}
    f = APPROVALS / f"{vid}.schedule"
    if not cfg.get("auto_public_schedule") or not f.exists() or not (APPROVALS / f"{vid}.approved").exists():
        return None
    when = datetime.fromisoformat(f.read_text(encoding="utf-8").strip().replace("Z", "+00:00"))
    if (when - datetime.now(timezone.utc)).total_seconds() < 15 * 60:
        return None
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def gates(vid: str) -> list[dict]:
    """Semua syarat sebelum upload. Upload hanya jalan bila semua ok."""
    out = []

    def g(name, ok, detail):
        out.append({"gate": name, "ok": bool(ok), "detail": detail})

    mp4 = RENDERS_DRAFT / f"{vid}.mp4"
    g("file video ada", mp4.exists(), str(mp4))
    meta_p = PUBLISH_META / f"{vid}.json"
    g("metadata ada", meta_p.exists(), str(meta_p))
    qc_p = QC_REPORTS / f"{vid}.json"
    if qc_p.exists():
        qc = json.loads(qc_p.read_text(encoding="utf-8"))
        ok = qc.get("passed_automatic") and qc.get("n_failed") == 0 and qc.get("n_checks", 0) >= MIN_CHECKS
        g(f"QC lolos penuh (>= {MIN_CHECKS} cek)", ok, f"{qc.get('n_checks', 0) - qc.get('n_failed', 0)}/"
          f"{qc.get('n_checks', 0)} lolos, diperiksa {qc.get('checked_at')}")
        if mp4.exists() and qc.get("file"):
            g("QC untuk file yang sama", Path(qc["file"]).resolve() == mp4.resolve(), qc["file"])
    else:
        g(f"QC lolos penuh (>= {MIN_CHECKS} cek)", False, "laporan QC tidak ada")
    done = QUEUE / f"{vid}.uploaded.json"
    g("belum pernah diupload", not done.exists(),
      "belum" if not done.exists() else f"sudah: {json.loads(done.read_text(encoding='utf-8')).get('youtube_video_id')}")
    g("tidak ada upload yang hasilnya belum pasti", done.exists() or not intent_path(vid).exists(),
      f"cek YouTube Studio, lalu hapus {intent_path(vid).name} bila videonya memang tidak ada")
    appr = APPROVALS / f"{vid}.approved"
    g("persetujuan pemilik", appr.exists(), str(appr) if appr.exists() else f"belum ada: {appr}")
    g("client_secret.json tersedia", CLIENT_SECRET.exists(), "ada" if CLIENT_SECRET.exists() else "belum ada")
    g("status privasi yang akan dipakai", True, allowed_privacy(vid) + (" (ada .public_ok dari pemilik)"
      if allowed_privacy(vid) == PUBLIC else "") + (f", tayang publik terjadwal {scheduled_at(vid)}"
      if allowed_privacy(vid) != PUBLIC and scheduled_at(vid) else ""))
    return out


def build_body(vid: str) -> dict:
    meta = json.loads((PUBLISH_META / f"{vid}.json").read_text(encoding="utf-8"))
    tags = [t.lstrip("#") for t in meta.get("hashtags", []) if t.lstrip("#").lower() != "shorts"]
    tags += ["maps", "geography", "data"]
    tags = list(dict.fromkeys(tags))  # unik, urutan tetap
    synthetic = bool(meta.get("ai_disclosure", {}).get("altered_or_synthetic_realistic", False))
    loc = meta.get("localizations")
    body = {
        "snippet": {
            "title": meta["title"][:100],
            "description": meta["description"][:5000],
            "tags": tags,
            "categoryId": CATEGORY_EDUCATION,
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": {
            "privacyStatus": allowed_privacy(vid),   # private kecuali .public_ok; tidak ada publishAt
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": synthetic,  # status.containsSyntheticMedia (videos.insert)
            "embeddable": True,
            "license": "youtube",
        },
    }
    if loc:
        body["localizations"] = loc
    when = scheduled_at(vid)
    if when and body["status"]["privacyStatus"] == FORCED_PRIVACY:
        body["status"]["publishAt"] = when   # API: publishAt hanya berlaku untuk video private
    return body


def _assert_safe(body: dict, vid: str):
    st = body["status"]
    if st.get("privacyStatus") != allowed_privacy(vid) or ("publishAt" in st and st["publishAt"] != scheduled_at(vid)):
        raise RuntimeError("Pengaman: status privasi tidak sesuai persetujuan, atau ada jadwal")


def upload_captions(yt, video_id: str, vid: str) -> dict:
    """Unggah subtitle tambahan (mis. <id>.id.srt = Indonesia) bila token punya scope youtube.force-ssl."""
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    from ..google_auth import CAPTION_SCOPE
    out = {}
    srts = sorted(RENDERS_DRAFT.glob(f"{vid}.*.srt"))
    if not srts or not video_id:
        return out
    creds = getattr(yt._http, "credentials", None)
    has = CAPTION_SCOPE in (getattr(creds, "scopes", None) or [])
    for p in srts:
        lang = p.suffixes[-2].lstrip(".")
        if not has:
            out[lang] = "dilewati: token belum punya izin subtitle (youtube.force-ssl)"
            continue
        try:
            yt.captions().insert(part="snippet", body={"snippet": {"videoId": video_id, "language": lang,
                                                                   "name": {"id": "Indonesia"}.get(lang, lang)}},
                                 media_body=MediaFileUpload(str(p), mimetype="application/octet-stream")).execute()
            out[lang] = "ok"
        except HttpError as e:
            out[lang] = f"gagal: HTTP {e.resp.status} {e.reason}"
            log.error("subtitle %s %s: %s", vid, lang, out[lang])
    return out


BREAKER = QUEUE / "_breaker.json"
UPLOAD_LIMIT_HOURS = 24


def breaker_open() -> str | None:
    """Waktu (ISO UTC) sampai kapan upload dihentikan sementara karena batas upload channel; None bila boleh."""
    if not BREAKER.exists():
        return None
    until = json.loads(BREAKER.read_text(encoding="utf-8")).get("youtube_upload", {}).get("open_until")
    return until if until and datetime.fromisoformat(until) > datetime.now(timezone.utc) else None


def _open_breaker(reason: str):
    until = datetime.now(timezone.utc) + timedelta(hours=UPLOAD_LIMIT_HOURS)
    QUEUE.mkdir(parents=True, exist_ok=True)
    BREAKER.write_text(json.dumps({"youtube_upload": {"reason": reason, "open_until": until.isoformat(timespec="seconds")}},
                                  indent=2), encoding="utf-8")


def intent_path(vid: str) -> Path:
    """Niat upload: ada tanpa <id>.uploaded.json = hasil upload tidak pasti, jangan diupload ulang sebelum dicek."""
    return QUEUE / f"{vid}.intent.json"


def _credentials():
    from ..google_auth import credentials
    return credentials()


def upload(vid: str, body: dict) -> dict:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    _assert_safe(body, vid)
    want = body["status"]["privacyStatus"]
    yt = build("youtube", "v3", credentials=_credentials(), cache_discovery=False)
    mp4 = RENDERS_DRAFT / f"{vid}.mp4"
    media = MediaFileUpload(str(mp4), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    parts = "snippet,status" + (",localizations" if body.get("localizations") else "")
    req = yt.videos().insert(part=parts, body=body, media_body=media, notifySubscribers=False)
    sha = hashlib.sha256(mp4.read_bytes()).hexdigest()
    QUEUE.mkdir(parents=True, exist_ok=True)
    intent_path(vid).write_text(json.dumps({"id": vid, "title": body["snippet"]["title"], "sha256": sha,
                                            "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds")},
                                           indent=2), encoding="utf-8")
    from googleapiclient.errors import HttpError
    resp = None
    try:
        while resp is None:
            status, resp = req.next_chunk()
            if status:
                log.info("upload %d%%", int(status.progress() * 100))
    except HttpError as e:
        if 400 <= e.resp.status < 500:   # ditolak YouTube: video pasti tidak dibuat, aman dicoba lagi nanti
            intent_path(vid).unlink(missing_ok=True)
        if "uploadLimitExceeded" in str(e):
            _open_breaker("uploadLimitExceeded")
        raise
    # Catat id YouTube SEBELUM thumbnail/subtitle: error di langkah itu tidak boleh membuat video diupload dua kali.
    rec_p = QUEUE / f"{vid}.uploaded.json"
    rec_p.write_text(json.dumps({"id": vid, "youtube_video_id": resp["id"], "sha256": sha,
                                 "privacy": resp.get("status", {}).get("privacyStatus"),
                                 "publish_at": resp.get("status", {}).get("publishAt"),
                                 "studio": f"https://studio.youtube.com/video/{resp['id']}/edit",
                                 "uploaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                 "partial": True}, indent=2), encoding="utf-8")
    intent_path(vid).unlink(missing_ok=True)
    if body["status"].get("publishAt") and not resp.get("status", {}).get("publishAt"):
        log.error("PERINGATAN: jadwal tayang tidak diterima API; video tetap private")
    if resp.get("status", {}).get("privacyStatus") != want:
        log.error("PERINGATAN: status privasi dari API bukan %s: %s", want, resp.get("status"))
    thumb = RENDERS_DRAFT / f"{vid}_thumb.jpg"
    thumb_res = None
    if thumb.exists():   # thumbnail kustom (video panjang); scope youtube.upload cukup untuk thumbnails.set
        try:
            yt.thumbnails().set(videoId=resp["id"], media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg")).execute()
            thumb_res = "set"
        except HttpError as e:
            thumb_res = f"gagal: HTTP {e.resp.status} {e.reason}"
            log.error("thumbnail %s: %s", vid, thumb_res)
    caps = upload_captions(yt, resp.get("id"), vid)
    st, sn = resp.get("status", {}), resp.get("snippet", {})
    record = {"id": vid, "youtube_video_id": resp.get("id"), "privacy": st.get("privacyStatus"),
              "response_status": {k: st.get(k) for k in ("uploadStatus", "privacyStatus", "selfDeclaredMadeForKids",
                                                         "containsSyntheticMedia", "license", "embeddable",
                                                         "publishAt")},
              "title_ok": sn.get("title") == body["snippet"]["title"],
              "description_ok": sn.get("description") == body["snippet"]["description"],
              "studio": f"https://studio.youtube.com/video/{resp.get('id')}/edit",
              "requested_privacy": want, "thumbnail": thumb_res, "captions": caps,
              "localizations": sorted((resp.get("localizations") or body.get("localizations") or {}).keys()),
              "publish_at": st.get("publishAt"), "requested_publish_at": body["status"].get("publishAt"),
              "uploaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "sha256": sha}
    rec_p.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def main(argv=None):
    ap = argparse.ArgumentParser(description="Upload SATU video Mapwise ke YouTube sebagai PRIVAT")
    ap.add_argument("id", help="id video, mis. 0001_greenland (tepat satu)")
    ap.add_argument("--dry-run", action="store_true", help="cetak payload & gerbang, tanpa memanggil API")
    a = ap.parse_args(argv)
    LOGS.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.FileHandler(LOGS / "publish.log", encoding="utf-8"),
                                  logging.StreamHandler(sys.stdout)])
    gs = gates(a.id)
    body = build_body(a.id) if (PUBLISH_META / f"{a.id}.json").exists() else None
    if body:
        _assert_safe(body, a.id)
    upload_gates = [x for x in gs if not (a.dry_run and x["gate"] == "client_secret.json tersedia")]
    blocked = [x for x in upload_gates if not x["ok"]]
    if a.dry_run:
        print(json.dumps({"mode": "DRY-RUN (tidak ada panggilan API)", "video": str(RENDERS_DRAFT / f"{a.id}.mp4"),
                          "request": {"method": "youtube.videos.insert", "part": "snippet,status",
                                      "notifySubscribers": False, "body": body},
                          "gates": gs,
                          "would_upload": not [x for x in gs if not x["ok"]]}, indent=2, ensure_ascii=False))
        log.info("dry-run %s: %d gerbang belum terpenuhi", a.id, len([x for x in gs if not x["ok"]]))
        return 0
    if blocked:
        for x in blocked:
            log.error("DITOLAK: %s (%s)", x["gate"], x["detail"])
        return 3
    rec = upload(a.id, body)
    log.info("selesai: video %s diupload %s, youtube id %s", a.id, rec["privacy"].upper(), rec["youtube_video_id"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
