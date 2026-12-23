# Fokus konten & aturan editorial (keputusan pemilik 2026-12-22, berlaku untuk Short dan video panjang)

## Alur wajib 10 langkah (tanpa ini video tidak dibuat; dicek tools/ci_run.py plan_ready)
Tulis plans/<id>.md dari plans/TEMPLATE.md: 1 riset & verifikasi fakta, 2 naskah dokumenter, 3 storyboard per scene,
4 prompt visual sinematik, 5 footage, 6 narasi & subtitle, 7 edit & sinkron audio, 8 render, 9 QC, 10 paket YouTube
(judul, deskripsi, konsep thumbnail, tag). Kualitas visual di atas jumlah scene. Cek tool yang benar-benar tersedia,
biaya, dan batasnya sebelum memilih workflow; tanpa tool berbayar tanpa izin. Jangan klaim selesai sebelum render berhasil.
Tujuan tiap keputusan: MAKE EVERY SCENE FEEL REAL, ALIVE, AND CINEMATIC.

## Fokus topik
1 misteri sejarah, 2 rahasia pemerintah & dokumen deklasifikasi, 3 konspirasi geopolitik, 4 perkumpulan rahasia &
organisasi bersejarah, 5 peristiwa tak terjelaskan, 6 badan intelijen & operasi rahasia, 7 sejarah tersembunyi &
narasi kontroversial, 8 misteri ilmiah & fenomena tak terjelaskan.

## Aturan editorial
- Investigasi dulu sebelum naskah. Utamakan sumber primer, arsip, dokumen resmi, riset akademik, jurnalisme kredibel.
- Pisahkan fakta terverifikasi dari tuduhan, spekulasi, dan teori konspirasi (di narasi dan di layar).
- Jangan pernah mengarang bukti, sumber, kutipan, atau peristiwa.
- Sajikan penjelasan yang bersaing secara adil; jangan otomatis menerima versi resmi maupun klaim konspirasi.
- Ketegangan dari cara bercerita, bukan informasi rekaan. Beri penonton cukup bukti untuk menyimpulkan sendiri.
- Tiap cerita menjawab: apa yang terjadi, siapa yang terlibat, bukti apa yang ada, apa yang belum terjelaskan,
  penjelasan apa saja yang bersaing, apa yang bisa disimpulkan secara wajar.
- Aturan lama tetap: sumber terdaftar di registry/sources.yaml dengan kutipan, registry/sensitive_terms.yaml,
  tanpa .public_ok, tanpa menghapus video, tanpa mengubah secret.

## Jadwal penulis & status naskah (keputusan pemilik 2026-12-22, menggantikan target 1 video panjang per hari)
- 1 naskah video panjang baru per 48 jam, dipotong jadi 2 Short. Siklus pertama 24 Des 2026 (tugas sekali jalan 08:30 WIB),
  lalu 11:17 WIB tiap 48 jam mulai 26 Des. Jadwal tayang: lihat "Tiap hari ada tayangan".
- Prioritas tema: misteri geografis, fenomena dunia, lokasi tersembunyi, fakta geografis menarik; di dalam fokus topik di atas.
- Ide harus baru: tidak sama dengan plans/, scripts/approved/, publish/, strategy/ideas.yaml (status used), atau PR terbuka.
- Baris "Status:" di plans/<id>.md: IDEA -> RESEARCH -> SCRIPT READY -> REVIEW -> SIAP PRODUKSI (= APPROVED) -> PRODUCTION.
  Penulis berhenti di REVIEW. SIAP PRODUKSI hanya setelah pemilik setuju; mesin membaca tepat tulisan itu. PRODUCTION dicatat
  di baris "Riwayat:" (baris Status tetap SIAP PRODUKSI, karena mesin memeriksanya lagi saat menjadwalkan tayang).
- Naskah lama tidak ditimpa. Siklus gagal: catat di log tim, tidak ada naskah pengganti di siklus yang sama.

## Izin tayang per video (keputusan pemilik 2026-12-22, menggantikan "tayang tanpa izin per video" 2026-12-20)
- Dua persetujuan pemilik: (1) rencana -> "Status: SIAP PRODUKSI", (2) video jadi -> baris "Izin tayang: YYYY-MM-DD".
- Urutan: rencana disetujui -> uji build test_only di branch (bukan main) -> pemilik menonton videonya -> pemilik setuju ->
  isi "Izin tayang:" di plans/<id>.md. Tanpa baris itu mesin tidak membuat, mengunggah, atau menjadwalkan video dari antrean.
- Tiap Short potongan butuh baris "Izin tayang:" sendiri di rencananya; izin video panjang tidak menular ke Short.
- Hanya diisi setelah pemilik menonton dan menyetujui.
- Tidak berlaku mundur: Tunguska (0033) dan U-2 (L003 dan 2 Short-nya) sudah disetujui 2026-12-22.

## Tiap hari ada tayangan (keputusan pemilik 2026-12-23)
- Tiap hari (WIB) minimal satu video tayang, panjang atau Short. Satu paket (1 video panjang + 2 Short) disebar ke 3 hari:
  video panjang, lalu tiap Short di hari berikutnya, semuanya 07:00 WIB (pemilik, 23 Des: "jadwal tayang nya pagi aja").
  Video harus sudah terunggah malam sebelumnya. Bila 7 hari ke depan sudah terisi, baru dua video sehari.
- Ini menggantikan "2 Short per hari di 07:00 & 20:00" dan "slot kosong itu normal". Bentrok jadwal diatur tanpa bertanya ke pemilik.
- "Izin tayang" tetap wajib. Hari yang terancam kosong diselesaikan dengan meminta izin lebih awal, bukan dengan melewatinya.
- Alat: `python tools/jadwal.py` (kalender 7 hari). Workflow produce: input `kalender` (cek ke YouTube), `geser` (pindahkan jadwal).

## Short dari video panjang (keputusan pemilik 2026-12-22: potongan video panjang jadi Short)
- Urutan wajib: video panjang dibuat DULU, lalu 2 Short potongannya yang memancing rasa penasaran ke video panjang.
  Kedua Short tayang di dua hari setelah video panjangnya (lihat "Tiap hari ada tayangan"). Tidak ada lagi Short mandiri; tugas harian Penulis Naskah
  dimatikan 2026-12-22.
- Jalur video panjang membuat Short potongan sebagai spec biasa scripts/approved/<nnnn>_<slug>.yaml (id angka, bukan L)
  dengan `derived_from: <id video panjang>`, 20-27 dtk, lang_id, footage dari rencana induk.
- Rencananya plans/<nnnn>_<slug>.md cukup berisi "Status: SIAP PRODUKSI" dan baris
  "Rencana induk: plans/<id video panjang>.md" (rencana induk harus SIAP PRODUKSI), plus baris "Izin tayang:" sendiri,
  catatan potongan & paket YouTube Short.
- Antrean, jadwal, dan QC sama dengan Short lain.
