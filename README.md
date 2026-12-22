# Mapwise Shorts: pipeline cloud

Pipeline yang sama dengan `D:\ShortsFactory\app`, dijalankan oleh GitHub Actions supaya tetap produksi saat laptop mati.

## Alur
1. Spec video baru (YAML) masuk ke `scripts/approved/`.
2. Workflow `produce` jalan 5x sehari (20:00, 23:00, 02:00, 05:00, 08:00 WIB), ambil 1 spec yang belum diupload,
   build (Kokoro TTS, peta Natural Earth, FFmpeg libx264), lalu QC lengkap.
3. Upload hanya bila **semua** syarat terpenuhi: secret YouTube ada, `upload_enabled: true` di `automation.yaml`,
   QC 0 gagal, dan persetujuan pemilik (`qc/approvals/<id>.approved`, atau persetujuan tetap lewat
   `auto_approve_private: true` yang hanya berlaku untuk video dengan 0 peringatan).
4. Video diunggah **private** dengan jadwal tayang; YouTube membuatnya **publik** pada slot itu
   (`auto_public_schedule: true`: Short 07:00 & 20:00 WIB, video panjang 22:00 WIB). Syaratnya QC 0 gagal dan 0 peringatan,
   rencana `Status: SIAP PRODUKSI`, dan baris `Izin tayang:` dari pemilik (strategy/editorial.md). Video dengan peringatan/gagal ditahan di `qc/hold/` untuk dicek pemilik.
5. Catatan (metadata, laporan QC, status upload) di-commit balik ke repo; MP4 disimpan 14 hari sebagai artifact run.

## Secret (Settings > Secrets and variables > Actions)
Saklar upload ada di `automation.yaml`.
| Nama | Jenis | Isi |
|---|---|---|
| `YOUTUBE_CLIENT_SECRET_JSON` | secret | isi `D:\ShortsFactory\config\client_secret.json` |
| `YOUTUBE_TOKEN_JSON` | secret | isi `D:\ShortsFactory\config\token.json` |

Tanpa secret itu, workflow hanya build + QC (aman untuk uji).

## Lokal
`SHORTS_ROOT=$PWD python -m mapwise.build scripts/approved/<id>.yaml --encoder x264`

## Repost ke TikTok & Instagram Reels
Workflow `crosspost` (08:30 & 21:30 WIB) mengambil Short yang **sudah publik** di YouTube dan belum direpost,
lalu mengirimnya dengan caption yang disesuaikan per platform (`mapwise/publish/social_captions.py`).
Catatan per video ada di `publish/crosspost/<id>.json`. Saklar di `automation.yaml` bagian `crosspost`.

- **TikTok (mode `inbox`)**: video masuk sebagai draf ke inbox app TikTok. Buka notifikasi, pilih sound bila mau,
  tekan Post. Tidak perlu audit TikTok. Maks. 5 draf tertunda per 24 jam, jadi posting draf tiap hari.
- **Instagram Reels**: langsung tayang. MP4 diunggah sementara ke release `crosspost-media` (Instagram API
  butuh URL publik), lalu dihapus setelah Reel tayang.

| Secret | Isi |
|---|---|
| `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET` | dari app di developers.tiktok.com (Sandbox, produk Login Kit + Content Posting API, scope `video.upload`) |
| `TIKTOK_REFRESH_TOKEN` | hasil `python tools/tiktok_login.py ...` (365 hari) |
| `INSTAGRAM_ACCESS_TOKEN` | token panjang (60 hari) dari Meta app > Instagram > API setup with Instagram login > Generate token |
| `SECRETS_PAT` (opsional) | fine-grained PAT repo ini, izin *Secrets: read and write*, agar token yang diperbarui tersimpan otomatis |

Uji: Actions > crosspost > Run workflow, mode `check` (cek token), lalu `dry-run` (lihat caption), lalu `post`
dengan satu `id`. Setelah lolos, ubah `crosspost.enabled: true`.
