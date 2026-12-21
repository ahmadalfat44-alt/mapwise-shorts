# Aturan kreatif Mapwise Shorts (berlaku untuk semua naskah baru, 2026-12-20)

Dasar: analisa views 2026-12-19. Video "tempat terkenal + kejutan" rata-rata ~4x views video peta statistik.

## Hook (scene 1, maks ~2 detik)
- Kalimat pertama = jawaban/kejutan, bukan pertanyaan pembuka. Contoh: "Kazakhstan is bigger than {n_six} big
  European countries combined." bukan "How big is Kazakhstan, really?"
- Visual scene 1 langsung menunjukkan tempatnya (highlight warna aksen), headline = versi pendek kejutannya.
- Maks ~12 kata. Angka selalu lewat {fakta}, jangan angka dalam bentuk kata ("six") karena QC fakta gagal.
- Boleh open loop: "...Can you name them?" lalu dijawab di scene berikutnya.

## Tempo
- Ganti visual minimal tiap 2-3 detik (scene baru, reveal, label, atau callout).
- Satu ide per scene, kalimat pendek.
- Motion otomatis (mapwise/motion.py): zoom pelan + punch di awal scene, progress bar, whoosh di pergantian scene.

## Cerita
- Pola: kejutan -> "kenapa?" -> 2-3 bukti di peta -> twist/payoff -> penutup.
- Payoff terakhir sebaiknya menyambung ke kalimat pembuka (penonton cenderung menonton ulang).

## Penutup
- Satu pertanyaan pendek untuk komentar. Ajakan subscribe ditambahkan otomatis oleh build (suara + teks
  "SUBSCRIBE for more maps"); matikan per video dengan `cta: false` di spec.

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
Pembeda Mapwise: sudut Indonesia/Asia Tenggara, narasi "kamu ada di sana", footage asli, subtitle karaoke oranye.
