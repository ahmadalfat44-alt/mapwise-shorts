"""Repost Shorts yang SUDAH PUBLIK di YouTube ke TikTok dan Instagram Reels, dengan caption per platform.

    python tools/crosspost.py --check              # cek token TikTok/Instagram/YouTube, tanpa posting
    python tools/crosspost.py --dry-run            # tampilkan video yang akan diposting + caption-nya
    python tools/crosspost.py [--id 0024_singapore] [--only tiktok|instagram]

Gerbang (semua harus terpenuhi):
- automation.yaml crosspost.enabled: true, dan platform tsb. tidak "off";
- video Short (bukan L...), punya publish/queue/<id>.uploaded.json, dan status YouTube-nya SEKARANG "public"
  (dicek lewat YouTube Data API). Video privat/terjadwal/ditahan tidak pernah direpost;
- belum pernah diposting ke platform itu (publish/crosspost/<id>.json).

File video: renders/draft/<id>.mp4 bila ada; kalau tidak, diambil dari artifact run produce yang mengupload video
itu (renders-<run_id>, disimpan 14 hari); kalau sudah kedaluwarsa, dirender ulang dari spec yang sama.

TikTok, mode "inbox" (default): video dikirim sebagai DRAF ke inbox TikTok; pemilik membuka notifikasi di app
TikTok lalu menekan Post (bisa sekalian pilih sound). Tidak butuh audit TikTok. Batas TikTok: 5 draf belum
diposting per 24 jam. Mode "direct": langsung tayang, hanya publik bila app TikTok sudah lolos audit
(tanpa audit TikTok memaksa privat/SELF_ONLY).
Instagram: Reel via Instagram API (Instagram Login). API ini butuh URL publik, jadi MP4 diunggah sementara ke
release "crosspost-media" repo ini lalu dihapus setelah Reel tayang.

Secret: TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_REFRESH_TOKEN, INSTAGRAM_ACCESS_TOKEN,
opsional SECRETS_PAT (untuk menyimpan token yang diperbarui), plus secret YouTube yang sudah ada.
"""
import argparse
import hashlib
import io
import json
import os
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import yaml

ROOT = Path(os.environ.get("SHORTS_ROOT", Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT))
QUEUE = ROOT / "publish" / "queue"
META = ROOT / "publish" / "metadata"
RECORDS = ROOT / "publish" / "crosspost"
RENDERS = ROOT / "renders" / "draft"
SPECS = ROOT / "scripts" / "approved"
REPO = os.environ.get("GITHUB_REPOSITORY", "ahmadalfat44-alt/mapwise-shorts")
GH_API = "https://api.github.com"
TT_API = "https://open.tiktokapis.com"
IG_API = "https://graph.instagram.com/" + os.environ.get("IG_API_VERSION", "v23.0")
RELEASE_TAG = "crosspost-media"
PLATFORMS = ("tiktok", "instagram")
MB = 1024 * 1024
summary: list[str] = []


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def say(msg: str):
    print(msg, flush=True)
    summary.append(msg)


def _mode(v, default: str) -> str:
    # YAML 1.1 membaca off/no/false sebagai False dan on/yes/true sebagai True.
    if v is None:
        return default
    if v is False or str(v).lower() in ("off", "false", "no"):
        return "off"
    return "on" if v is True else str(v).lower()


def load_cfg() -> dict:
    c = (yaml.safe_load((ROOT / "automation.yaml").read_text(encoding="utf-8")) or {}).get("crosspost") or {}
    return {
        "enabled": bool(c.get("enabled")),
        "tiktok": _mode(c.get("tiktok"), "inbox"),
        "tiktok_privacy": c.get("tiktok_privacy", "PUBLIC_TO_EVERYONE"),
        "tiktok_ai_label": bool(c.get("tiktok_ai_label", True)),
        "instagram": _mode(c.get("instagram"), "on"),
        "max_per_run": int(c.get("max_per_run", 2)),
        "since": str(c.get("since") or ""),
        "require_footage": bool(c.get("require_footage", False)),
        "daily_fill": bool(c.get("daily_fill", False)),
    }


def record(vid: str) -> dict:
    p = RECORDS / f"{vid}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"id": vid}


def save_record(vid: str, rec: dict):
    RECORDS.mkdir(parents=True, exist_ok=True)
    (RECORDS / f"{vid}.json").write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


MAX_ATTEMPTS = 3


def done(rec: dict, platform: str) -> bool:
    """Sudah terkirim, atau sudah gagal MAX_ATTEMPTS kali (berhenti mencoba; hapus catatannya untuk mengulang)."""
    r = rec.get(platform) or {}
    return r.get("status") in ("inbox", "published", "unavailable") or r.get("attempts", 0) >= MAX_ATTEMPTS


# ---------------------------------------------------------------- YouTube: hanya yang sudah publik
def youtube_public(ids: dict[str, str]) -> dict[str, str]:
    """{vid: youtube_id} -> {vid: privacyStatus}."""
    from googleapiclient.discovery import build
    from mapwise.google_auth import credentials
    yt = build("youtube", "v3", credentials=credentials(interactive=False), cache_discovery=False)
    inv = {y: v for v, y in ids.items()}
    out, ys = {}, list(inv)
    for i in range(0, len(ys), 50):
        r = yt.videos().list(part="status", id=",".join(ys[i:i + 50])).execute()
        for it in r.get("items", []):
            out[inv[it["id"]]] = it["status"]["privacyStatus"]
    return out


def uses_footage(vid: str) -> bool:
    """Format baru (2026-12-21): video realistis dengan footage orang/tempat sungguhan, atau Short yang dipotong
    dari film/video panjang (workflow film-short, mulai 2026-12-22)."""
    spec = SPECS / f"{vid}.yaml"
    if not spec.exists():
        return source_run(vid)[0] == "film-short"
    scenes = (yaml.safe_load(spec.read_text(encoding="utf-8")) or {}).get("scenes") or []
    return any(isinstance(sc, dict) and (sc.get("visual") or {}).get("type") == "footage" for sc in scenes)


def candidates(cfg: dict, only_id: str, platforms: list[str], check_youtube: bool = True) -> list[str]:
    ups = {}
    for p in sorted(QUEUE.glob("*.uploaded.json")):
        u = json.loads(p.read_text(encoding="utf-8"))
        vid = u["id"]
        if only_id and vid != only_id:
            continue
        if vid.startswith("L") or not u.get("youtube_video_id"):
            continue
        if cfg["since"] and not only_id and (u.get("publish_at") or u.get("uploaded_at", "")) < cfg["since"]:
            continue
        if all(done(record(vid), pl) for pl in platforms):
            continue
        if cfg["require_footage"] and not only_id and not uses_footage(vid):
            continue
        ups[vid] = u["youtube_video_id"]
    if not ups:
        return []
    if not check_youtube:
        print("(uji tanpa token YouTube: status publik TIDAK dicek)")
        return list(ups)
    status = youtube_public(ups)
    for vid in ups:
        if status.get(vid) != "public":
            print(f"lewati {vid}: status YouTube {status.get(vid, 'tidak ditemukan')}")
    return [v for v in ups if status.get(v) == "public"]


def sent_today() -> bool:
    """Sudah ada draf/tayang TikTok hari ini (hari WIB)?"""
    wib = timezone(timedelta(hours=7))
    today = datetime.now(wib).date()
    for p in RECORDS.glob("*.json"):
        t = json.loads(p.read_text(encoding="utf-8")).get("tiktok") or {}
        if t.get("status") in ("inbox", "published") and datetime.fromisoformat(t["at"]).astimezone(wib).date() == today:
            return True
    return False


def old_candidates(cfg: dict, platforms: list[str], check_youtube: bool = True) -> list[str]:
    """Pengisi hari tanpa Short baru: Short lama yang masih publik, views tertinggi dulu (repost_priority.json)."""
    old = candidates({**cfg, "require_footage": False, "since": ""}, "", platforms, check_youtube)
    f = ROOT / "publish" / "repost_priority.json"
    order = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    rank = {v: i for i, v in enumerate(order)}
    return sorted((v for v in old if not uses_footage(v)), key=lambda v: rank.get(v, len(rank)))


# ---------------------------------------------------------------- file video
def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(MB), b""):
            h.update(b)
    return h.hexdigest()


def gh_headers(token: str | None = None) -> dict:
    t = token or os.environ.get("GITHUB_TOKEN", "")
    return {"Authorization": f"Bearer {t}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"}


RUN_PREFIXES = {"produce: catatan run ": "produce", "film-short: catatan run ": "film-short"}


def source_run(vid: str) -> tuple[str, str] | tuple[None, None]:
    """Run yang mengupload video, dari pesan commit '<workflow>: catatan run <id>': (workflow, run_id)."""
    r = subprocess.run(["git", "log", "--diff-filter=A", "--format=%s", "--",
                        f"publish/queue/{vid}.uploaded.json"], cwd=ROOT, capture_output=True, text=True)
    for line in r.stdout.splitlines():
        for prefix, kind in RUN_PREFIXES.items():
            if line.startswith(prefix):
                return kind, line.rsplit(" ", 1)[-1]
    return None, None


def produce_run_id(vid: str) -> str | None:
    return source_run(vid)[1]


def from_artifact(vid: str) -> Path | None:
    run = produce_run_id(vid)
    if not run or not os.environ.get("GITHUB_TOKEN"):
        return None
    r = requests.get(f"{GH_API}/repos/{REPO}/actions/runs/{run}/artifacts", headers=gh_headers(), timeout=30)
    if r.status_code != 200:
        return None
    for a in r.json().get("artifacts", []):
        # produce: renders-<run>; film-short (matrix): renders-<run>-<id>
        if a["name"] not in (f"renders-{run}", f"renders-{run}-{vid}") or a.get("expired"):
            continue
        z = requests.get(a["archive_download_url"], headers=gh_headers(), timeout=300)
        if z.status_code != 200:
            return None
        with zipfile.ZipFile(io.BytesIO(z.content)) as zf:
            names = [n for n in zf.namelist() if n.endswith(f"{vid}.mp4")]
            if not names:
                return None
            RENDERS.mkdir(parents=True, exist_ok=True)
            out = RENDERS / f"{vid}.mp4"
            out.write_bytes(zf.read(names[0]))
            return out
    return None


class Unavailable(RuntimeError):
    """MP4 tidak bisa didapat sama sekali: dicatat sekali, tidak dicoba lagi, run tidak dianggap gagal."""


def get_video(vid: str) -> tuple[Path, str]:
    want = json.loads((QUEUE / f"{vid}.uploaded.json").read_text(encoding="utf-8")).get("sha256")
    p = RENDERS / f"{vid}.mp4"
    if p.exists():
        return p, "file lokal" + ("" if sha256(p) == want else " (beda sha dengan upload YouTube)")
    p = from_artifact(vid)
    if p:
        return p, "artifact run produce" + ("" if sha256(p) == want else " (beda sha)")
    if not (SPECS / f"{vid}.yaml").exists():
        raise Unavailable("MP4 tidak tersimpan sebagai artifact (Short dari film-short sebelum 2026-12-22, "
                           "atau artifact sudah lewat 14 hari) dan tidak ada spec untuk render ulang")
    print(f"{vid}: artifact tidak ada/kedaluwarsa, render ulang dari spec")
    b = subprocess.run([sys.executable, "-m", "mapwise.build", str(SPECS / f"{vid}.yaml"), "--encoder", "x264"], cwd=ROOT)
    p = RENDERS / f"{vid}.mp4"
    if b.returncode not in (0, 2) or not p.exists():
        raise RuntimeError(f"render ulang gagal (exit {b.returncode})")
    qc = json.loads((ROOT / "qc" / "reports" / f"{vid}.json").read_text(encoding="utf-8"))
    # Cek keunikan (kemiripan dengan video LAIN) tidak relevan di sini: video ini sudah lolos QC dan tayang di
    # YouTube; video yang dibuat sesudahnya (mis. versi panjang L001) wajar mirip. Cek "info" (mis. format
    # retensi yang ditambahkan sesudah video ini dibuat) juga tidak menahan, sama seperti di upload YouTube.
    failed = [c for c in qc.get("checks", []) if not c.get("ok") and c.get("group") != "keunikan"
              and c.get("severity") != "info"]
    if failed:
        raise RuntimeError("render ulang tidak lolos QC: " + "; ".join(c["check"] for c in failed)[:200])
    return p, "render ulang (QC lolos" + (", keunikan diabaikan" if qc.get("n_failed") else "") + ")"


# ---------------------------------------------------------------- penyimpanan token baru
def store_secret(name: str, value: str):
    pat = os.environ.get("SECRETS_PAT")
    if not pat:
        say(f"PERINGATAN: token {name} diperbarui tapi SECRETS_PAT tidak ada, jadi secret tidak bisa disimpan. "
            f"Perbarui {name} secara manual sebelum token lama kedaluwarsa.")
        return
    r = subprocess.run(["gh", "secret", "set", name, "--repo", REPO, "--body", value],
                       env={**os.environ, "GH_TOKEN": pat}, capture_output=True, text=True)
    if r.returncode == 0:
        print(f"secret {name} diperbarui")
    else:
        say(f"PERINGATAN: gagal menyimpan secret {name} (cek izin Secrets: Read and write di SECRETS_PAT): "
            f"{r.stderr.strip()[:200]}")


# ---------------------------------------------------------------- TikTok
TT_REDIRECT = "https://ahmadalfat44-alt.github.io/mapwise-shorts/tiktok-callback.html"

class TikTok:
    def __init__(self):
        # .strip(): nilai yang ditempel dari clipboard sering membawa spasi/baris baru di akhir
        self.key = os.environ.get("TIKTOK_CLIENT_KEY", "").strip()
        self.secret = os.environ.get("TIKTOK_CLIENT_SECRET", "").strip()
        self.refresh = os.environ.get("TIKTOK_REFRESH_TOKEN", "").strip()
        self.token = None
        code = os.environ.get("TIKTOK_AUTH_CODE", "").strip()
        if code:
            self.exchange_code(code)

    def exchange_code(self, code: str):
        """Login ulang: tukar kode dari halaman callback (boleh URL lengkapnya) jadi refresh token baru."""
        if "code=" in code:
            from urllib.parse import parse_qs, urlparse
            code = parse_qs(urlparse(code).query).get("code", [""])[0]
        print(f"::add-mask::{code}")
        r = requests.post(f"{TT_API}/v2/oauth/token/", timeout=30, data={
            "client_key": self.key, "client_secret": self.secret, "code": code,
            "grant_type": "authorization_code", "redirect_uri": TT_REDIRECT})
        j = r.json()
        if "refresh_token" not in j:
            raise RuntimeError(f"kode login TikTok ditolak (kode hanya berlaku beberapa menit dan sekali pakai; "
                               f"login ulang lalu jalankan lagi): {j.get('error')} {j.get('error_description')}")
        self.refresh = j["refresh_token"]
        print(f"::add-mask::{self.refresh}")
        store_secret("TIKTOK_REFRESH_TOKEN", self.refresh)
        say("TikTok: login ulang berhasil, refresh token baru dipakai.")

    def ready(self) -> bool:
        return bool(self.key and self.secret and self.refresh)

    def login(self):
        r = requests.post(f"{TT_API}/v2/oauth/token/", timeout=30, data={
            "client_key": self.key, "client_secret": self.secret,
            "grant_type": "refresh_token", "refresh_token": self.refresh})
        j = r.json()
        if "access_token" not in j:
            raise RuntimeError(f"refresh token TikTok ditolak: {j.get('error')} {j.get('error_description')}")
        self.token = j["access_token"]
        if j.get("refresh_token") and j["refresh_token"] != self.refresh:
            store_secret("TIKTOK_REFRESH_TOKEN", j["refresh_token"])
        days = int(j.get("refresh_expires_in", 0)) // 86400
        print(f"TikTok OK: scope {j.get('scope')}, refresh token berlaku {days} hari lagi")
        if days and days < 30:
            say(f"PERINGATAN: refresh token TikTok habis dalam {days} hari; jalankan tools/tiktok_login.py lagi.")

    def _post(self, path: str, body: dict) -> dict:
        r = requests.post(f"{TT_API}{path}", json=body, timeout=60,
                          headers={"Authorization": f"Bearer {self.token}",
                                   "Content-Type": "application/json; charset=UTF-8"})
        j = r.json()
        err = (j.get("error") or {})
        if err.get("code") not in (None, "ok"):
            raise RuntimeError(f"TikTok {path}: {err.get('code')} {err.get('message', '')}".strip())
        return j.get("data") or {}

    def upload(self, mp4: Path, caption: str, cfg: dict) -> dict:
        size = mp4.stat().st_size
        if size <= 64 * MB:
            chunk, count = size, 1
        else:
            chunk = 10 * MB
            count = size // chunk
        source = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": count}
        if cfg["tiktok"] == "direct":
            opts = self._post("/v2/post/publish/creator_info/query/", {}).get("privacy_level_options", [])
            if cfg["tiktok_privacy"] not in opts:
                raise RuntimeError(f"privasi {cfg['tiktok_privacy']} tidak tersedia untuk akun ini ({opts})")
            data = self._post("/v2/post/publish/video/init/", {"source_info": source, "post_info": {
                "title": caption, "privacy_level": cfg["tiktok_privacy"], "disable_comment": False,
                "disable_duet": False, "disable_stitch": False, "video_cover_timestamp_ms": 1000,
                "is_aigc": cfg["tiktok_ai_label"]}})
        else:
            data = self._post("/v2/post/publish/inbox/video/init/", {"source_info": source})
        pid, url = data["publish_id"], data["upload_url"]
        with mp4.open("rb") as f:
            for i in range(count):
                start = i * chunk
                end = size - 1 if i == count - 1 else start + chunk - 1
                f.seek(start)
                body = f.read(end - start + 1)
                for attempt in range(3):
                    r = requests.put(url, data=body, timeout=300, headers={
                        "Content-Type": "video/mp4", "Content-Length": str(len(body)),
                        "Content-Range": f"bytes {start}-{end}/{size}"})
                    if r.status_code in (200, 201, 206):
                        break
                    if r.status_code < 500:
                        raise RuntimeError(f"upload chunk {i + 1}/{count} ditolak: HTTP {r.status_code}")
                    time.sleep(5 * (attempt + 1))
                else:
                    raise RuntimeError(f"upload chunk {i + 1}/{count} gagal setelah 3 percobaan")
        status = ""
        for _ in range(60):
            time.sleep(5)
            st = self._post("/v2/post/publish/status/fetch/", {"publish_id": pid})
            status = st.get("status", "")
            if status in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE"):
                return {"status": "inbox" if status == "SEND_TO_USER_INBOX" else "published",
                        "publish_id": pid, "mode": cfg["tiktok"], "at": now(),
                        "post_ids": st.get("publicaly_available_post_id") or st.get("publicly_available_post_id")}
            if status == "FAILED":
                raise RuntimeError(f"TikTok memproses gagal: {st.get('fail_reason')}")
        raise RuntimeError(f"TikTok belum selesai memproses (status {status}); cek lagi nanti")


# ---------------------------------------------------------------- Instagram
class Instagram:
    def __init__(self):
        self.token = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()
        self.user_id = None

    def ready(self) -> bool:
        return bool(self.token)

    def login(self, refresh: bool):
        r = requests.get(f"{IG_API}/me", params={"fields": "user_id,username,account_type",
                                                 "access_token": self.token}, timeout=30).json()
        if "user_id" not in r:
            raise RuntimeError(f"token Instagram ditolak: {(r.get('error') or {}).get('message', r)}")
        self.user_id = r["user_id"]
        print(f"Instagram OK: @{r.get('username')} ({r.get('account_type')})")
        if refresh:   # token 60 hari: perbarui tiap putaran dan simpan bila SECRETS_PAT ada
            n = requests.get("https://graph.instagram.com/refresh_access_token", timeout=30, params={
                "grant_type": "ig_refresh_token", "access_token": self.token}).json()
            if n.get("access_token"):
                self.token = n["access_token"]
                if os.environ.get("SECRETS_PAT"):
                    store_secret("INSTAGRAM_ACCESS_TOKEN", self.token)
                else:
                    print("token Instagram bisa diperbarui, tapi tanpa SECRETS_PAT tidak disimpan: "
                          "ganti INSTAGRAM_ACCESS_TOKEN manual tiap < 60 hari")

    def _release(self) -> dict:
        r = requests.get(f"{GH_API}/repos/{REPO}/releases/tags/{RELEASE_TAG}", headers=gh_headers(), timeout=30)
        if r.status_code == 200:
            return r.json()
        r = requests.post(f"{GH_API}/repos/{REPO}/releases", headers=gh_headers(), timeout=30, json={
            "tag_name": RELEASE_TAG, "name": "crosspost media (sementara)", "prerelease": True,
            "body": "Tempat sementara MP4 untuk Instagram API (butuh URL publik). Aset dihapus setelah Reel tayang."})
        r.raise_for_status()
        return r.json()

    def _host(self, mp4: Path) -> tuple[str, int]:
        rel = self._release()
        for a in rel.get("assets", []):
            if a["name"] == mp4.name:
                requests.delete(a["url"], headers=gh_headers(), timeout=30)
        up = rel["upload_url"].split("{")[0]
        r = requests.post(up, params={"name": mp4.name}, data=mp4.read_bytes(), timeout=300,
                          headers={**gh_headers(), "Content-Type": "video/mp4"})
        r.raise_for_status()
        a = r.json()
        return a["browser_download_url"], a["id"]

    def _unhost(self, asset_id: int):
        requests.delete(f"{GH_API}/repos/{REPO}/releases/assets/{asset_id}", headers=gh_headers(), timeout=30)

    def _container(self, url: str, caption: str) -> str:
        r = requests.post(f"{IG_API}/{self.user_id}/media", timeout=60, data={
            "media_type": "REELS", "video_url": url, "caption": caption, "share_to_feed": "true",
            "access_token": self.token}).json()
        if "id" not in r:
            raise RuntimeError(f"Instagram menolak container: {(r.get('error') or {}).get('message', r)}")
        cid = r["id"]
        for _ in range(60):
            time.sleep(10)
            s = requests.get(f"{IG_API}/{cid}", timeout=30, params={
                "fields": "status_code,status", "access_token": self.token}).json()
            if s.get("status_code") == "FINISHED":
                return cid
            if s.get("status_code") in ("ERROR", "EXPIRED"):
                raise RuntimeError(f"Instagram gagal memproses video: {s.get('status')}")
        raise RuntimeError("Instagram belum selesai memproses video setelah 10 menit")

    def upload(self, mp4: Path, caption: str) -> dict:
        url, asset = self._host(mp4)
        try:
            try:
                cid = self._container(url, caption)
            except RuntimeError as e:   # fallback: URL akhir setelah redirect GitHub
                loc = requests.head(url, allow_redirects=False, timeout=30).headers.get("Location")
                if not loc:
                    raise
                print(f"coba lagi dengan URL langsung ({e})")
                cid = self._container(loc, caption)
            r = requests.post(f"{IG_API}/{self.user_id}/media_publish", timeout=60, data={
                "creation_id": cid, "access_token": self.token}).json()
            if "id" not in r:
                raise RuntimeError(f"Instagram menolak publish: {(r.get('error') or {}).get('message', r)}")
            link = requests.get(f"{IG_API}/{r['id']}", timeout=30, params={
                "fields": "permalink", "access_token": self.token}).json().get("permalink")
            return {"status": "published", "media_id": r["id"], "permalink": link, "at": now()}
        finally:
            self._unhost(asset)


# ---------------------------------------------------------------- main
def main() -> int:
    from mapwise.publish.social_captions import caption
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", default="")
    ap.add_argument("--only", choices=PLATFORMS)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--force", action="store_true", help="abaikan crosspost.enabled (untuk uji manual)")
    a = ap.parse_args()
    cfg = load_cfg()

    try:
        tt, ig = TikTok(), Instagram()
    except RuntimeError as e:
        say(f"GAGAL: {e}")
        return 1
    platforms = [p for p in PLATFORMS if (a.only in (None, p))]
    platforms = [p for p in platforms if (cfg["tiktok"] != "off" if p == "tiktok" else cfg["instagram"] != "off")]
    if a.check:
        for name, cli, fn in (("TikTok", tt, lambda: tt.login()), ("Instagram", ig, lambda: ig.login(False))):
            if not cli.ready():
                say(f"{name}: secret belum diisi")
                continue
            try:
                fn()
                say(f"{name}: token OK")
            except Exception as e:  # noqa: BLE001
                say(f"{name}: GAGAL {e}")
        return 0
    if not cfg["enabled"] and not a.force and not a.dry_run:
        say("crosspost.enabled: false di automation.yaml; tidak ada yang diposting.")
        return 0
    if not a.dry_run:
        platforms = [p for p in platforms if (tt if p == "tiktok" else ig).ready()]
        if not platforms:
            say("Secret TikTok/Instagram belum diisi; tidak ada yang diposting.")
            return 0
    yt_ok = (ROOT / "config" / "token.json").exists() or not a.dry_run
    vids = candidates(cfg, a.id, platforms, check_youtube=yt_ok)[: (1 if a.id else cfg["max_per_run"])]
    if not vids and not a.id and cfg["daily_fill"] and "tiktok" in platforms and not sent_today():
        platforms = ["tiktok"]
        vids = old_candidates(cfg, platforms, check_youtube=yt_ok)[:1]
    if not vids:
        say("Tidak ada video publik di YouTube yang belum direpost.")
        return 0
    if a.dry_run:
        for v in vids:
            meta = json.loads((META / f"{v}.json").read_text(encoding="utf-8"))
            for p in platforms:
                print(f"\n===== {v} -> {p} =====\n{caption(meta, p)}")
        return 0

    bad = 0
    for p in list(platforms):   # login dulu: token rusak bukan salah videonya, jadi tidak mengurangi jatah percobaan
        try:
            tt.login() if p == "tiktok" else ig.login(refresh=True)
        except Exception as e:  # noqa: BLE001
            say(f"{p}: login GAGAL, tidak ada video yang dicoba: {e}")
            platforms.remove(p)
            bad += 1
    if not platforms:
        return 1
    lines = ["| id | sumber video | TikTok | Instagram |", "|---|---|---|---|"]
    for v in vids:
        rec = record(v)
        meta = json.loads((META / f"{v}.json").read_text(encoding="utf-8"))
        res = {}
        try:
            mp4, src = get_video(v)
        except Unavailable as e:
            for p in platforms:
                rec[p] = {"status": "unavailable", "error": str(e)[:300], "at": now()}
            save_record(v, rec)
            lines.append(f"| {v} | dilewati: {e} | - | - |")
            continue
        except Exception as e:  # noqa: BLE001
            lines.append(f"| {v} | GAGAL: {e} | - | - |")
            bad += 1
            continue
        for p in platforms:
            if done(rec, p):
                res[p] = "sudah"
                continue
            try:
                out = tt.upload(mp4, caption(meta, p), cfg) if p == "tiktok" else ig.upload(mp4, caption(meta, p))
                rec[p] = out
                res[p] = {"inbox": "draf di inbox TikTok", "published": "tayang"}[out["status"]] + \
                    (f" {out['permalink']}" if out.get("permalink") else "")
                if p == "tiktok" and out["status"] == "inbox":
                    # Mode draf tidak membawa caption: tampilkan supaya tinggal copy ke app TikTok.
                    summary.append(f"\n### Caption TikTok untuk {v}\n\n```\n{caption(meta, 'tiktok')}\n```")
            except Exception as e:  # noqa: BLE001
                if "spam_risk_too_many_pending_share" in str(e):   # 5 draf menunggu: coba lagi setelah pemilik posting
                    say("TikTok: batas 5 draf belum diposting per 24 jam. Posting draf di app TikTok dulu.")
                    res[p] = "ditunda: draf TikTok penuh"
                    continue
                prev = rec.get(p) or {}
                rec[p] = {"status": "error", "error": str(e)[:300], "at": now(),
                          "attempts": prev.get("attempts", 0) + 1}
                res[p] = f"GAGAL: {str(e)[:120]}"
                bad += 1
            save_record(v, rec)
        lines.append(f"| {v} | {src} | {res.get('tiktok', '-')} | {res.get('instagram', '-')} |")
    text = "\n".join(lines)
    print(text)
    summary.insert(0, text)
    if any(r.get("tiktok", {}).get("status") == "inbox" for r in map(record, vids)):
        summary.append("\nDraf TikTok menunggu di inbox app TikTok: buka notifikasi, pilih sound bila mau, tempel caption di bawah, nyalakan label konten AI, lalu Post.")
    return 1 if bad else 0


if __name__ == "__main__":
    code = 1
    try:
        code = main()
    finally:
        if os.environ.get("GITHUB_STEP_SUMMARY") and summary:
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
                f.write("## Repost TikTok / Instagram\n\n" + "\n".join(summary) + "\n")
    raise SystemExit(code)
