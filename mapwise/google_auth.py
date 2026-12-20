"""Kredensial Google (OAuth Desktop) bersama untuk upload, verifikasi, dan analytics.

Scope minimal: upload video + baca data YouTube + baca YouTube Analytics. Tidak ada scope tulis lain
(tidak bisa menghapus/mengubah video yang sudah ada). Client secret & token di D:\\ShortsFactory\\config, tidak pernah dicetak.
"""
from .paths import ROOT

CONFIG = ROOT / "config"
CLIENT_SECRET = CONFIG / "client_secret.json"
TOKEN = CONFIG / "token.json"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]
# Opsional (2026-12-20, terjemahan Indonesia): youtube.force-ssl untuk mengunggah subtitle (captions.insert).
# Tidak wajib: token tanpa scope ini tetap dipakai untuk upload; subtitle saja yang dilewati.
OPTIONAL_SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]
CAPTION_SCOPE = OPTIONAL_SCOPES[0]


def credentials(interactive: bool | None = None):
    import os
    if interactive is None:   # di GitHub Actions tidak ada browser: jangan pernah menunggu login
        interactive = not os.environ.get("CI")
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    creds = None
    if TOKEN.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN))   # pakai scope yang tersimpan di token
        if not set(SCOPES) <= set(creds.scopes or []):
            creds = None  # token lama tanpa scope lengkap -> login ulang
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid:
        if not interactive:
            raise RuntimeError("token tidak valid/kedaluwarsa; login ulang dengan tools/google_login.py "
                               "lalu perbarui secret YOUTUBE_TOKEN_JSON")
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES + OPTIONAL_SCOPES)
        creds = flow.run_local_server(
            port=0, open_browser=True,
            authorization_prompt_message="LOGIN URL: {url}",
            success_message="Login Mapwise selesai. Tab ini boleh ditutup.")
    TOKEN.write_text(creds.to_json(), encoding="utf-8")
    return creds
