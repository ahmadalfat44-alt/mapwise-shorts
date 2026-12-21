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
