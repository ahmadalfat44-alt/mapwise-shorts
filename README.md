# Mapwise Shorts: pipeline cloud

Pipeline yang sama dengan `D:\ShortsFactory\app`, dijalankan oleh GitHub Actions supaya tetap produksi saat laptop mati.

## Alur
1. Spec video baru (YAML) masuk ke `scripts/approved/`.
2. Workflow `produce` jalan 5x sehari (20:00, 23:00, 02:00, 05:00, 08:00 WIB), ambil 1 spec yang belum diupload,
   build (Kokoro TTS, peta Natural Earth, FFmpeg libx264), lalu QC lengkap.
3. Upload hanya bila **semua** syarat terpenuhi: secret YouTube ada, variabel repo `UPLOAD_ENABLED=true`,
   QC 0 gagal, dan persetujuan pemilik (`qc/approvals/<id>.approved`, atau persetujuan tetap lewat
   variabel `AUTO_APPROVE_PRIVATE=true` yang hanya berlaku untuk video dengan 0 peringatan).
4. Status selalu **private**. Video dengan peringatan/gagal ditahan di `qc/hold/` untuk dicek pemilik.
5. Catatan (metadata, laporan QC, status upload) di-commit balik ke repo; MP4 disimpan 14 hari sebagai artifact run.

## Pengaturan (Settings > Secrets and variables > Actions)
| Nama | Jenis | Isi |
|---|---|---|
| `YOUTUBE_CLIENT_SECRET_JSON` | secret | isi `D:\ShortsFactory\config\client_secret.json` |
| `YOUTUBE_TOKEN_JSON` | secret | isi `D:\ShortsFactory\config\token.json` |
| `UPLOAD_ENABLED` | variable | `true` untuk mengizinkan upload privat |
| `AUTO_APPROVE_PRIVATE` | variable | `true` = persetujuan tetap pemilik untuk upload privat tanpa peringatan |

Tanpa secret/variabel itu, workflow hanya build + QC (aman untuk uji).

## Lokal
`SHORTS_ROOT=$PWD python -m mapwise.build scripts/approved/<id>.yaml --encoder x264`
