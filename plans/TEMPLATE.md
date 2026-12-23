# Rencana produksi <id>
Status: IDEA   <!-- alur di strategy/editorial.md; SIAP PRODUKSI (= APPROVED) hanya setelah pemilik setuju -->
Izin tayang: BELUM   <!-- diganti tanggal YYYY-MM-DD hanya setelah pemilik menonton video jadi dan setuju -->
Siklus: <YYYY-MM-DD>   <!-- tanggal WIB siklus penulis -->
Riwayat: IDEA <YYYY-MM-DD HH:MM WIB>

## STEP 1 — Riset & verifikasi fakta
Tiap fakta: nilai, sumber terdaftar (registry/sources.yaml), URL, kutipan pendukung, tanggal cek.

## STEP 2 — Naskah dokumenter
Narasi per scene (EN + ID), 20-27 dtk untuk Short. Hook tanpa jawaban, reveal detik 4-9, penutup loop.

## STEP 3 — Storyboard per scene
Untuk tiap scene: durasi, apa yang terlihat, gerak kamera, teks di layar, transisi.

Video panjang: tandai 6 sampai 10 adegan Blender (10 sampai 20 untuk video 10-12 menit) (pembuka, lokasi, klimaks) dan id JSON-nya, aturan di strategy/longform.md.

## STEP 4 — Prompt visual sinematik
Per scene: deskripsi shot (lensa, cahaya, waktu, cuaca, suasana, subjek manusia), kata kunci pencarian footage
(Pixabay/Commons) atau berkas yang dipilih, plus alasan kenapa shot itu terasa nyata. Tool yang tersedia & biaya
(cek langsung sebelum memilih). Tanpa tool berbayar tanpa izin pemilik.

## STEP 5 — Footage
Berkas terpilih per scene + lisensi/kredit. Ditolak bila buram, watermark, tidak cocok cerita.

## STEP 6 — Narasi & subtitle
Suara, kecepatan, subtitle dua bahasa menempel di gambar (Inggris di atas, Indonesia tepat di bawahnya, permintaan pemilik 2026-12-23)
+ file SRT EN dan ID. Tulis terjemahan per scene di `lang_id.narration`, jumlah kalimatnya sama dengan bahasa Inggris.

## STEP 7 — Edit & sinkron audio
Catatan potongan, whoosh, musik (jika ada).

## STEP 8 — Render
Versi Short (9:16). Versi panjang bila ada (dikerjakan jalur video panjang).

## STEP 9 — QC
Hasil QC otomatis (harus 0 gagal, 0 peringatan) + cek visual manual per scene (frame diambil dari render).

## STEP 10 — Paket YouTube
Judul, deskripsi, konsep thumbnail, tag. Thumbnail wajib ikut strategy/creative.md bagian "Gambar awal" (panjang dan Short).
