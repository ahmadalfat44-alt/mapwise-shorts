# QC L006_joyita: LOLOS

Judul: Their Boat Stayed Afloat. All 25 People Were Gone.  
File: `/home/runner/work/mapwise-shorts/mapwise-shorts/renders/draft/L006_joyita.mp4`  
Durasi 613.333 dtk · -14.2 LUFS · true peak -2.4 dB · WER 1.2% · kemiripan teks 0.216 · jarak pHash min 16

| Grup | Cek | Hasil | Nilai | Syarat |
|---|---|---|---|---|
| teknis | resolusi 1920x1080 | OK | 1920x1080 | 1920x1080 |
| teknis | 30 fps | OK | 30/1 | 30/1 |
| teknis | codec h264 | OK | h264 | h264 |
| teknis | audio AAC 48 kHz | OK | aac 48000 | aac 48000 |
| teknis | durasi 600-720 dtk | OK | 613.33 | 600-720 |
| teknis | tanpa frame hitam | OK | 0 | 0 segmen |
| teknis | tanpa gambar beku >= 8 dtk | OK | 0 | < 8 dtk |
| teknis | tanpa jeda hening > 1.5 dtk | OK | 0 | <= 1.5 |
| teknis | tanpa clipping | OK | -2.4 | < -0.1 dBFS |
| teknis | loudness -14 ±0,5 LUFS | OK | -14.2 | -14.5..-13.5 |
| teknis | true peak <= -1,5 dBTP | OK | -2.4 | <= -1.5 |
| teknis | subtitle di dalam frame | OK | 1011 | <= 1072px |
| ucapan | WER transkrip vs naskah <= 10% | OK | 0.0124 | <= 0.1 |
| ucapan | nama tempat terucap benar | OK | - | tidak ada |
| fakta | tiap fakta punya nilai mentah, cara hitung, sumber terdaftar, tanggal akses | OK | 31 | semua lengkap |
| fakta | semua angka di naskah/layar/judul terhubung ke facts.json | OK | semua cocok | 0 angka tanpa sumber |
| fakta | tidak ada angka dalam bentuk kata (tak terlacak) | OK | tidak ada | 0 |
| keunikan | kemiripan teks (TF-IDF cosine) < 0.5 | OK | 0.216 (vs L004_highjump_1947) | < 0.5 |
| keunikan | frame kunci tidak hampir identik dengan video lain (pHash) | OK | jarak min 16 bit (vs L002_chile_long) | >= 6 |
| keunikan | pilar berbeda dari video sebelumnya | OK | borders_records (sebelumnya L004_highjump_1947: mystery) | berbeda |
| lisensi | semua sumber/aset terdaftar di registri dengan lisensi | OK | natural_earth; own_media; wikipedia; inter_font; kokoro_tts; copernicus_sentinel2; copernicus_dem_glo30 | semua terdaftar |
| lisensi | aset wajib tercatat (peta, font, suara) | OK | lengkap | lengkap |
| lisensi | atribusi wajib ada di deskripsi | OK | lengkap | lengkap |
| metadata | judul <= 100 karakter | OK | 50 | <= 100 |
| metadata | deskripsi memuat sumber | OK | True | ada |
| metadata | 3-5 hashtag | OK | 3 | 3-5 |
| metadata | status label konten AI tercatat | OK | False | tercatat |
| metadata | status draft (belum diupload) | OK | draft - belum diupload | draft |
| kebijakan | rotasi econ_geo (maks 1 per 5 video) | OK | bukan econ_geo | n/a |
| kebijakan | kesegaran data econ_geo | OK | bukan econ_geo | n/a |
| kebijakan | topik sensitif (atau persetujuan .sensitive_ok) | OK | narasi 9: 'war' (war_conflict); narasi 62: 'war' (war_conflict); narasi 64: 'war' (war_conflict); teks layar: 'war' (war_conflict); izin tetap pemilik (automation.yaml long_history_ok): hanya istilah perang sejarah umum | 0 istilah dari sensitive_terms.yaml |
| kebijakan | area sengketa di peta diberi arsiran + label | OK | Aksai Chin; Arunachal Pradesh; Bara Hotii Valleys; Br. Indian Ocean Ter.; Demchok; Gilgit-Baltistan; Jammu and Kashmir; Kuril Is.; North Borneo; Samdu Valleys; Shaksam Valley; Siachen Glacier; Tirpani Valleys | semua scene dengan area sengketa diberi gaya |
| kebijakan | bahasa netral (kata opini/berpihak) | OK | tidak ada | 0 (peringatan saja) |
| video panjang | chapter valid (00:00, >= 3, tiap >= 10 dtk, ada di deskripsi) | OK | 9 chapter | valid |
| video panjang | visual tidak diam > 8 dtk (subtitle tidak dihitung) | OK | 6.83 dtk (scene 17) | <= 8 |
| video panjang | thumbnail 1280x720 < 2 MB | OK | 1280x720, 135 KB | 1280x720 |
| video panjang | isi baru vs Short asal | OK | tidak diturunkan dari Short | n/a |

Selisih transkrip Whisper vs naskah:
- replace: naskah 'calm' / terdengar 'comm'
- replace: naskah 'thousand' / terdengar 'zero'
- replace: naskah 'passed' / terdengar 'past'
- replace: naskah 'kilometers' / terdengar 'km'
- replace: naskah '1025' / terdengar 'ten point two five'
- replace: naskah 'use' / terdengar 'used'
- replace: naskah 'travelled' / terdengar 'traveled'
- replace: naskah 'too' / terdengar 'to'
- replace: naskah 'sea' / terdengar 'see'
- replace: naskah 'harbourmaster' / terdengar 'harbor master'
- delete: naskah 'rafts' / terdengar ''
- delete: naskah 'what would you have' / terdengar ''
- delete: naskah 'in two thousand twelve' / terdengar ''

## Review manual pemilik

- [ ] Tonton video penuh dengan suara: tempo, transisi, tidak ada frame aneh
- [ ] Dengarkan pelafalan semua nama tempat
- [ ] Cocokkan angka di layar dengan facts.json dan sumbernya
- [ ] Pastikan peta/visual tidak menyesatkan (proyeksi, warna, skala)
- [ ] Judul jujur dan sesuai isi (bukan clickbait)
- [ ] Retensi: hook tidak membocorkan jawaban di detik pertama; detik 4-9 berisi reveal visual, bukan penjelasan
- [ ] Deskripsi: sumber + atribusi benar, hashtag relevan
- [ ] Bila ada area sengketa di peta: pastikan arsiran + label netral, tanpa klaim kepemilikan
- [ ] Untuk econ_geo: cek tahun data, sumber, dan bahasa netral (tanpa opini politik)
- [ ] Putuskan label konten AI (umumnya tidak perlu untuk grafis peta; suara AI dicantumkan di deskripsi)
- [ ] Setujui atau tolak untuk upload (upload hanya setelah persetujuan pemilik)
