# Mapwise Explained: video panjang animasi harian

Keputusan pemilik (Alfath, 21 Des 2026): "video panjang dengan animasi yang semua paham, umur 10 tahun ke atas",
"tidak membosankan: sejarah, geopolitik, dan peta global", "video panjang 1 hari 1x", "langsung tayang".

Frekuensi diubah pemilik 22 Des 2026: 1 naskah video panjang per 48 jam (strategy/editorial.md, "Jadwal penulis & status naskah").
"Langsung tayang" tidak berlaku lagi sejak 22 Des 2026: tiap video butuh izin tayang pemilik (strategy/editorial.md, "Izin tayang per video").

## Format
- 16:9, 10-12 menit (QC: 600-720 dtk; keputusan Alfath 23 Des 2026 lewat kartu, menggantikan 5 dan 8-10 menit; berlaku mulai naskah 24 Des,
  L003 dan L004 tetap 270-390 dtk). Sekitar 1.550-1.750 kata narasi (Kokoro af_heart, ~150 kata/menit).
- Spec di `scripts/approved/L<NNN>_<slug>.yaml` dengan `format: long` dan `anim: true`. Contoh lengkap: `L002_chile_long.yaml`.
- Workflow `long` (tiap hari 15:00 WIB) membangun 1 video dari antrean, QC, upload; tayang publik di slot
  `long_public_slots_utc` (07:00 WIB). Tanpa spec baru di antrean, hari itu tidak ada video panjang.
- 7-9 bab (`chapter:`), tiap bab 70-95 dtk. Bab pertama "Intro": hook pertanyaan + kejutan visual + janji jawaban.
- Penutup: rangkuman per poin, lalu satu ajakan subscribe yang menyebut alasan konkret (cerita berikutnya). Jangan menjanjikan video tiap hari.

## Adegan Blender wajib (keputusan Alfath, 22 Des 2026: "Ya, pasang di produksi")
Diperbanyak 23 Des 2026 (Alfath: "Gunakan blender lebih banyak lagi", "Ubah sekarang").
Video sekitar 5 menit: 6 sampai 10 adegan Blender berbeda, total maksimal 90 dtk. Video 10-12 menit: 10 sampai 20 adegan,
maksimal 180 dtk (dicek dari panjang narasi, batasnya 8 menit). Wajib ada di pembuka (scene 1 atau 2),
lokasi kejadian, dan klimaks (paruh kedua). Tanpa itu video dilewati antrean. Sisanya tetap peta animasi dan arsip asli. L001-L003 tidak terkena aturan ini.
1. Tulis tiap adegan sebagai `blender3d/scenes/<id>.json` (format dan template `globe`, `terrain`, `climber`, `sea`, `polar`: `blender3d/README.md`).
   Maksimal 15 dtk per adegan. Id memakai nomor video, misalnya `L004_opening`.
2. Pakai di spec: `visual: {type: footage, headline, media: {source: local, path: blender3d/out/<id>.mp4, credit: "3D scene: Mapwise. ...", license: own}}`.
   Narasi scene harus lebih pendek dari klipnya, kalau tidak klipnya mengulang.
3. Label jujur di `credit`: "Clouds illustrative" untuk globe, "3D reconstruction" untuk orang, objek, atau kejadian rekaan. Arsip
   asli tetap dipakai sebagai bukti; adegan Blender tidak pernah disebut rekaman asli.
4. Terrain memakai citra Sentinel-2 (`imagery`, awan mendekati 0%), `sources_used: [..., terrain_tiles_aws, copernicus_sentinel2]`,
   dan kredit wajibnya di `sources` (contoh: `scripts/approved/T003_everest_blender.yaml`).
5. Taruh subjek utama di sepertiga tengah layar, supaya potongan Short 9:16 tidak memotongnya.
6. Cek: `python tools/blender_clips.py check scripts/approved/<id>.yaml`. Klip yang belum ada dirender otomatis oleh workflow `long`,
   tetapi 90 dtk klip butuh sekitar 2,5 sampai 4 jam dan 180 dtk sekitar 5 sampai 7 jam (perkiraan). Begitu storyboard disetujui, render lebih dulu lewat workflow `blender-render`.
Short potongannya memakai klip yang sama dengan `path` yang sama; klip tersimpan 60 hari.

## Bahasa (umur 10+)
- Kalimat pendek (maks ~20 kata), kata sehari-hari. Istilah baru langsung dijelaskan ("the 24th parallel, an imaginary line").
- Perbandingan yang bisa dibayangkan: taruh negara di atas Eropa/AS dengan ukuran asli, "if Chile were a pencil".
- Minimal 2 momen interaktif: "Quick guess" / "Quick quiz" sebelum jawaban.
- Netral untuk sejarah dan geopolitik: sebut fakta dan putusan resmi, jangan memihak. Topik perang: tanpa kekerasan grafis.
- Angka tidak boleh ditulis dengan kata (two, three, hundred, half, twice...): QC menolak. Semua angka lewat {placeholder} fakta.

## Fakta
- Hitungan peta dari Natural Earth (luas, panjang, overlay ukuran asli) lewat `facts.parts`.
- Fakta sejarah: `facts.cited` dengan url Wikipedia + frasa persis yang dicek sendiri (buka halamannya).
- Wilayah sejarah yang tidak ada di Natural Earth: potong wilayah modern dengan `clip` sesuai batas yang dikutip,
  dan sebut "roughly" di naskah + catatan di `sources`.

## Animasi (mapwise/anim.py)
Tiap scene: `visual: {type: anim, proj, headline, pip, camera: [...], steps: [...]}`.
- `camera`: keyframe `{at, view}` / `{at, focus: <select>}` / `{at, lonlat: [lon, lat], zoom}` (zoom relatif ke kamera sebelumnya), `dur`.
  Scene berikutnya dengan proyeksi sama otomatis mulai dari posisi kamera terakhir (transisi mulus).
- `steps`: `fill`, `outline`, `drag` (ukuran asli, `rotate` opsional), `route`, `pin`, `label`, `count`, `year`, `bars`,
  `card`, `area` (poligon lon/lat), `shade`. Semua punya `at` (detik dari awal scene), banyak punya `until`.
- `pip`: ekspresi maskot (happy | wow | think).
- QC: visual tidak boleh "diam" > 8 dtk tanpa kejadian baru (step/kamera). Scene panjang: tambah step di tengah.
- Proyeksi: `equal_earth` (dunia/Eropa/AS), `sa_laea` dan LAEA regional lain (`maps.PROJ`), `antarctic_laea` (kutub).
  View baru ditambahkan di `maps.VIEWS`.

## Ide topik (urut kira-kira; cek data dan sumber dulu)
Why are there 2 Irelands? · Why does Russia have a piece of land inside Europe (Kaliningrad)? · Why are Africa's borders
so straight? · How the Panama Canal changed world trade routes · Why is Indonesia so spread out? · The Silk Road on a map ·
Why does Alaska belong to the USA? · Why is Turkey in 2 continents? · How the Suez Canal shortcut works ·
Why do countries have enclaves (Baarle, Lesotho, San Marino) · Why the Strait of Malacca matters.

## Alur produksi wajib (Alfath, 22 Des 2026)
Jangan langsung membuat video tanpa perencanaan. Urutan:
1. Riset topik dan verifikasi fakta (sumber yang bisa dicek, tiap angka punya kutipan).
2. Naskah dokumenter.
3. Storyboard per adegan.
4. Prompt video sinematik yang detail per adegan.
5. Buat atau ambil footage dengan tools yang benar-benar tersedia (cek dulu ketersediaan, biaya, batas, kualitas; kredit dipakai hanya setelah Alfath setuju harganya).
   Foto arsip lewat `visual/enhance.py` dulu, lalu lembar bandingnya dilihat sebelum dipakai (`visual/README.md`).
6. Narasi dan subtitle. Dua bahasa selalu menempel di gambar: Inggris di atas, terjemahan Indonesia tepat di bawahnya
   (Alfath, 23 Des 2026; berlaku juga untuk Shorts). Terjemahan ditulis per scene di `lang_id.narration`.
7. Edit, susun, sinkronkan audio.
8. Render versi panjang (10-12 menit) dan versi Shorts.
9. QC.
10. Judul, deskripsi, konsep thumbnail, tag YouTube.

Tujuan tiap keputusan: setiap adegan terasa nyata, hidup, dan sinematik. Kualitas visual di atas jumlah adegan.
Jangan klaim selesai sebelum video benar-benar terender dan lolos QC.

## Fokus konten & aturan editorial (Alfath, 22 Des 2026)
Topik: misteri sejarah; rahasia pemerintah & dokumen yang sudah dibuka (declassified); konspirasi geopolitik;
perkumpulan rahasia & organisasi sejarah; kejadian yang belum terjelaskan; badan intelijen & operasi rahasia;
sejarah tersembunyi & narasi kontroversial; misteri ilmiah.
Aturan:
- Riset tiap topik sebelum menulis naskah. Utamakan sumber primer, arsip, dokumen resmi, riset akademik, jurnalisme kredibel.
- Pisahkan fakta terverifikasi dari tuduhan, spekulasi, dan teori konspirasi (sebut labelnya di narasi).
- Jangan mengarang bukti, sumber, kutipan, atau kejadian.
- Sajikan penjelasan yang bersaing secara adil; jangan otomatis menerima versi resmi maupun klaim konspirasi.
- Ketegangan dari cara bercerita, bukan dari info karangan. Beri penonton cukup bukti untuk menyimpulkan sendiri.
Tiap cerita menjawab: apa yang terjadi, siapa yang terlibat, bukti apa yang ada, apa yang belum terjelaskan,
penjelasan apa saja yang bersaing, dan apa yang bisa disimpulkan secara wajar.

## Video panjang dulu, lalu 2 Short (Alfath, 22 Des 2026)
Urutan tiap siklus: video panjang dibuat dan lolos QC dulu. Dari video itu dibuat 2 Short (9:16, 20-27 dtk, sama dengan strategy/editorial.md dan QC retensi), masing-masing
memotong momen paling menegangkan atau pertanyaan yang belum terjawab, dan diakhiri ajakan menonton video panjangnya
(tautan video panjang di deskripsi + komentar tersemat bila tersedia). Short tidak membocorkan kesimpulan.
Rencana kedua Short ditulis di plans/<id>.md bagian STEP 8.
