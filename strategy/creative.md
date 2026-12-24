# Aturan kreatif Mapwise Shorts (berlaku untuk semua naskah baru, 2026-12-20)

Dasar: analisa views 2026-12-19. Video "tempat terkenal + kejutan" rata-rata ~4x views video peta statistik.

## Hook (scene 1, maks 5 detik dan 14 kata, sama dengan mapwise/qc/retention.py)
Diperbarui 2026-12-22 (disetujui pemilik), dari analisa retensi 2026-12-20. Menggantikan aturan "jawaban di kalimat pertama".
- Kalimat pertama menjanjikan jawaban yang mengejutkan TANPA membocorkannya: pertanyaan atau taruhan yang konkret.
  Contoh pola yang berhasil: "Which country has the most neighbors? The answer is a tie."
- Visual scene 1 langsung menunjukkan tempatnya (highlight warna aksen); headline juga tidak membocorkan jawaban.
- Jawaban/reveal datang di detik 4-9 lewat visual, bukan penjelasan. Penjelasan setelah reveal.
- Angka selalu lewat {fakta}, jangan angka dalam bentuk kata ("six") karena QC fakta gagal.

## Tempo
- Ganti visual minimal tiap 2-3 detik (scene baru, reveal, label, atau callout).
- Satu ide per scene, kalimat pendek.
- Motion otomatis (mapwise/motion.py): zoom pelan + punch di awal scene, progress bar, whoosh di pergantian scene.

## Cerita
- Pola: janji/taruhan -> reveal (detik 4-9) -> "kenapa?" -> 2-3 bukti -> twist/payoff -> penutup loop.
- Payoff terakhir sebaiknya menyambung ke kalimat pembuka (penonton cenderung menonton ulang).

## Penutup
- Kalimat terakhir menyambung ke kalimat pertama (loop). Tanpa ajakan komentar atau subscribe di narasi.
  Teks "SUBSCRIBE for more maps" ditambahkan otomatis oleh build (tanpa suara); matikan per video dengan `cta: false` di spec.

## Batasan tetap
- Netral, tanpa opini politik; patuhi registry/sensitive_terms.yaml dan pilar di strategy/ideas.yaml.

## Format utama mulai 2026-12-21: "Kamu ada di sana" (POV sejarah/tempat)
Permintaan pemilik: berhenti membuat video yang hanya ditonton; penonton harus merasa mengalami sendiri.
- Narasi orang kedua, kala kini: "It's 1867. You're standing in a cold office in Washington..." bukan "In 1867, the US bought...".
- Scene 1 (0-2 dtk): tempatkan penonton di lokasi + taruhan/pertanyaan ("You have one hour to decide..."). Jangan beri jawaban.
- Visual utama = foto/video asli penuh layar (type: footage; stok utama media.source: pixabay, foto landmark/arsip: commons): lokasi, bangunan, orang, arsip/lukisan sejarah public domain.
  Peta hanya sebagai kartu kecil (inset) atau satu scene reveal. Minimal 60% scene berupa footage.
- Detail indera dan pilihan: suara, cuaca, apa yang kamu lihat, keputusan apa yang kamu ambil.
- Reveal di detik 4-9 lewat visual (peta/angka) yang menjawab taruhan; penutup loop ke kalimat pertama.
- Fakta tetap dari sumber terdaftar dengan kutipan; adegan rekaan tidak boleh mengarang fakta (tanggal, angka, kutipan orang).
- Adegan sejarah: foto/lukisan arsip asli (Wikimedia Commons, public domain) dengan media.style: archival. Keputusan pemilik 2026-12-21: TIDAK pakai klip AI berbayar. (Bila suatu saat dipakai: media.ai_generated: true wajib.)

## Pelajaran dari video referensi pemilik (2026-12-21, "Scandinavia vs Nordic vs Viking", 86 dtk)
Diambil gayanya, bukan isinya:
- Hook "kebingungan umum": "Millions of people don't know the difference between X, Y and Z" + analogi yang mengena.
- Struktur bernomor 1-2-3 (lencana `step: n` di layar) + "First/Second/Third"; penonton tahu progresnya.
  Ditutup rekap satu kalimat per poin yang menyambung ke awal (loop).
- Label negara besar menyala (`glow: {text, color}`) dalam warna wilayahnya; panah/diagram untuk hubungan.
- Potongan gambar cepat di 12 detik pertama (tiap 1-3 dtk), setelah itu boleh lebih panjang.
- Tokoh manusia muncul di momen "orang" (pakai footage Pixabay orang sungguhan, bukan figur AI).
Pembeda Mapwise: sudut Indonesia/Asia Tenggara, narasi "kamu ada di sana", footage asli, subtitle karaoke oranye dengan terjemahan Indonesia di bawahnya.

## Gambar awal / thumbnail (Alfath, 23 Des 2026) — wajib untuk SEMUA video, panjang dan Short
- Satu subjek besar di depan (tokoh dari foto arsip berlisensi, atau objek 3D buatan sendiri), peta/globe 3D dengan daerah penting menyala merah,
  petunjuk misteri (garis titik / cincin sasaran kuning), dan 2 sampai 4 kata besar kuning/putih bergaris tepi gelap.
- Kata harus sesuai isi video; klaim ditulis sebagai pertanyaan. Tiap gambar berbeda (jangan template yang sama persis).
- Tokoh nyata tidak boleh diubah atau ditempatkan pada kejadian yang tidak terjadi; hasil 3D diberi label "3D RECONSTRUCTION" bila bisa disangka foto.
- Cek terbaca pada lebar 160 px. Ambil gayanya saja, jangan menyalin desain kanal lain.
- Panjang: 1280x720. Short: 1080x1920, diunggah sebagai thumbnail YouTube dan dipasang di 3 frame pertama (sampul TikTok).
- Contoh: prototype/highjump_1947/film/thumb.py.

## Hook di detik pertama (Alfath, 23 Des 2026) — wajib untuk SEMUA video, panjang dan Short
- Buka dengan klimaks atau poin utama cerita, lalu mundur ke awal. Jawabannya jangan dibuka semua.
- Kalimat pertama dan gambar pertama sudah di tengah bahaya, keanehan, atau taruhan. Tanpa tanggal, salam, atau latar belakang di depan.
- Video panjang: 0-5 dtk kejadian; 5-15 dtk hal yang tidak masuk akal; 15-30 dtk pertanyaan utama dan janji bukti. Short: ada kejadian baru pada detik 4-9.
- Hook harus sesuai fakta di video. Naskah yang dibuka dengan tanggal atau latar ditolak saat cek naskah dan QC.
