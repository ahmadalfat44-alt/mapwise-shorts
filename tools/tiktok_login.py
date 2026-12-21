"""Sekali saja di laptop: dapatkan refresh token TikTok untuk secret TIKTOK_REFRESH_TOKEN (berlaku 365 hari).

    python tools/tiktok_login.py --client-key XXX --client-secret YYY \
        --redirect https://ahmadalfat44-alt.github.io/mapwise-shorts/tiktok-callback.html

1. Skrip mencetak link login TikTok. Buka, login dengan akun TikTok channel, setujui.
2. Browser diarahkan ke redirect URI. Salin SELURUH alamat dari address bar (berisi ?code=...), tempel di sini.
3. Skrip menukar code jadi token dan mencetak refresh token. Simpan sebagai secret repo, jangan dibagikan.
Redirect URI harus sama persis dengan yang didaftarkan di app TikTok (Login Kit > Web).
"""
import argparse
import secrets
import urllib.parse

import requests

ap = argparse.ArgumentParser()
ap.add_argument("--client-key", required=True)
ap.add_argument("--client-secret", required=True)
ap.add_argument("--redirect", required=True)
ap.add_argument("--scope", default="user.info.basic,video.upload")
a = ap.parse_args()

state = secrets.token_urlsafe(16)
url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode({
    "client_key": a.client_key, "scope": a.scope, "response_type": "code",
    "redirect_uri": a.redirect, "state": state})
print("Buka link ini dan setujui:\n\n" + url + "\n")
back = input("Tempel alamat lengkap setelah redirect: ").strip()
q = urllib.parse.parse_qs(urllib.parse.urlparse(back).query)
if q.get("state", [""])[0] != state:
    raise SystemExit("state tidak cocok: ulangi dari awal")
if "code" not in q:
    raise SystemExit(f"tidak ada code di alamat itu: {q.get('error_description') or q}")
r = requests.post("https://open.tiktokapis.com/v2/oauth/token/", timeout=30, data={
    "client_key": a.client_key, "client_secret": a.client_secret, "code": q["code"][0],
    "grant_type": "authorization_code", "redirect_uri": a.redirect}).json()
if "refresh_token" not in r:
    raise SystemExit(f"gagal: {r}")
print(f"\nOK. Scope: {r.get('scope')}. Refresh token berlaku {int(r.get('refresh_expires_in', 0)) // 86400} hari.")
print("Simpan sebagai secret TIKTOK_REFRESH_TOKEN:\n\n" + r["refresh_token"])
