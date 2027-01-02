# visual: siapkan foto arsip sebelum masuk film

Memilih proses tiap foto, memperbesar yang kurang tajam, menyamakan nada, lalu QC. Gratis, di CPU, tanpa layar. Mesin film
(`geo3d/film.js`, `mapwise/`) dan Blender (`blender3d/`) tidak diubah.

    pip install -r visual/requirements.txt
    python visual/enhance.py visual/jobs/L004_highjump.json <folder foto asli> --plan      # lihat proses tiap foto
    python visual/enhance.py visual/jobs/L004_highjump.json <folder foto asli>             # kerjakan

Hasil di `visual/work/<job>/` (tidak masuk repo): `input` salinan asli, `processing` cache, `output` foto siap pakai,
`archive` hasil lama yang tergantikan, `log.txt`, `laporan.json`, `banding.jpg`. Kode keluar 1 bila ada foto yang gagal.

**Wajib dilihat:** `banding.jpg`. QC otomatis tidak menilai komposisi, kecocokan dengan naskah, atau bentuk kecil yang dikarang AI.

## Pakai di film
Nama file di `output` sama dengan aslinya, jadi cukup ganti folder arsip:
`python prototype/<film>/film/assets.py visual/work/<job>/output <cache>`. Hapus `up=` di `photo()` untuk foto yang sudah diperbesar.

## Format job
| Isian | Arti |
|---|---|
| `films` | daftar `film.json`; zoom kamera terbesar tiap foto dibaca dari sini |
| `screen` | ukuran layar, bawaan `[1920, 1080]`; Short `[1080, 1920]` |
| `look` | `median` (kecerahan target; bawaan median semua foto) dan `strength` (bawaan 0.35) |
| `photos.<nama>.crop` | potongan yang dipakai film, sama dengan `photo()` |
| `photos.<nama>.zoom` | zoom bila belum ada `film.json` |
| `photos.<nama>.protect` | elips `[x, y, rx, ry]` (pecahan foto utuh) untuk wajah dan tulisan; `[]` bila sudah dicek dan tidak ada |
| `photos.<nama>.kind` | `photo` atau `document` (dokumen tidak pernah diproses AI) |
| `photos.<nama>.manual` | `gimp`, `krita`, atau `upscayl`: memakai hasil edit di `<folder foto asli>/manual/<nama>.png` |
| `photos.<nama>.focus` | titik tengah potongan di lembar banding |

## Cara memilih proses
1. `manual` diisi: pakai file hasil edit. Belum ada: foto asli dipakai dan ditandai gagal.
2. Perbesaran di layar sampai 1,6x: foto asli, tidak diperbesar.
3. Dokumen, atau `protect` belum diisi: foto asli.
4. Selain itu: AI, hanya sampai ukuran yang dibutuhkan. Ditolak QC: diulang satu kali dengan campuran 40% foto biasa. Masih
   ditolak: foto asli dipakai dan ditandai gagal.

Adegan 3D tetap dibuat lewat `blender3d/`. Menghapus atau mengganti objek hanya boleh pada ilustrasi berlabel, bukan foto bukti.
Penyamaan nada hanya satu kurva gamma ringan (0,88 sampai 1,12) untuk seluruh foto. Klip Blender tidak ikut diproses.

## QC
Batas di `photo_qc.py`: resolusi di layar, ketajaman, beda dari foto asli (rata-rata dan per bagian), hitam/putih terpotong. Kecerahan
dan saturasi yang jauh dari foto lain hanya peringatan, karena bisa memang begitu aslinya.

Model: [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) general x4v3 varian wdn, BSD-3-Clause, 5 MB, diunduh sekali ke
`models/realesrgan/` dan dicek sha256.
