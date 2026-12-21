"""Hapus video YouTube Mapwise atas permintaan pemilik (ops/yt_delete.json). Hanya stdlib.

Tahap 1 (auth_response kosong): cetak URL izin Google dengan scope youtube.force-ssl.
Tahap 2 (auth_response = URL localhost hasil izin, atau kodenya): tukar kode -> akses sekali pakai,
pastikan akun = channel Mapwise dan tiap video milik channel itu, hapus, lalu cabut token. Token tidak disimpan.
PKCE: code_verifier diturunkan dari client_secret + nonce, jadi kode yang bocor tidak bisa dipakai tanpa secret.
"""
import base64, hashlib, hmac, json, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REDIRECT = "http://localhost:8080"
SCOPE = "https://www.googleapis.com/auth/youtube.force-ssl"


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _req(url, data=None, method=None, token=None):
    hdr = {"Authorization": f"Bearer {token}"} if token else {}
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    r = urllib.request.Request(url, data=body, method=method, headers=hdr)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"raw": raw[:300].decode(errors="replace")}


def main():
    cfg = json.loads((ROOT / "ops" / "yt_delete.json").read_text(encoding="utf-8"))
    cs = json.loads((ROOT / "config" / "client_secret.json").read_text(encoding="utf-8"))
    c = cs.get("installed") or cs.get("web")
    verifier = _b64(hmac.new(c["client_secret"].encode(), cfg["nonce"].encode(), hashlib.sha256).digest()
                    + hashlib.sha256(cfg["nonce"].encode()).digest())
    challenge = _b64(hashlib.sha256(verifier.encode()).digest())
    resp = (cfg.get("auth_response") or "").strip()
    if not resp:
        q = {"client_id": c["client_id"], "redirect_uri": REDIRECT, "response_type": "code", "scope": SCOPE,
             "access_type": "online", "prompt": "consent select_account", "code_challenge": challenge,
             "code_challenge_method": "S256", "state": cfg["nonce"]}
        print("AUTH_URL " + c.get("auth_uri", "https://accounts.google.com/o/oauth2/auth") + "?" + urllib.parse.urlencode(q))
        return 0
    code = urllib.parse.parse_qs(urllib.parse.urlparse(resp).query).get("code", [resp])[0] if "code=" in resp else resp
    st, tok = _req(c.get("token_uri", "https://oauth2.googleapis.com/token"),
                   {"code": code, "client_id": c["client_id"], "client_secret": c["client_secret"],
                    "redirect_uri": REDIRECT, "grant_type": "authorization_code", "code_verifier": verifier})
    if st != 200:
        print("TUKAR_KODE_GAGAL", st, tok.get("error"), tok.get("error_description"))
        return 1
    at = tok["access_token"]
    try:
        st, ch = _req("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true", token=at)
        ids = [i["id"] for i in ch.get("items", [])]
        print("AKUN_CHANNEL", ids, [i["snippet"]["title"] for i in ch.get("items", [])])
        if cfg["channel_id"] not in ids:
            print("BERHENTI: akun yang diizinkan bukan channel Mapwise")
            return 1
        failed = 0
        for name, vid in cfg["videos"].items():
            st, v = _req("https://www.googleapis.com/youtube/v3/videos?part=snippet,status&id=" + vid, token=at)
            items = v.get("items", [])
            if not items:
                print("LEWATI", name, vid, "tidak ditemukan (mungkin sudah terhapus)")
                continue
            if items[0]["snippet"]["channelId"] != cfg["channel_id"]:
                print("LEWATI", name, vid, "bukan milik channel Mapwise")
                failed += 1
                continue
            st, r = _req("https://www.googleapis.com/youtube/v3/videos?id=" + vid, method="DELETE", token=at)
            ok = st == 204
            failed += not ok
            print("HAPUS" if ok else "GAGAL", name, vid, items[0]["snippet"]["title"], items[0]["status"]["privacyStatus"],
                  "" if ok else json.dumps(r)[:300])
        return 1 if failed else 0
    finally:
        _req("https://oauth2.googleapis.com/revoke", {"token": at})
        print("token dicabut")


if __name__ == "__main__":
    sys.exit(main())
