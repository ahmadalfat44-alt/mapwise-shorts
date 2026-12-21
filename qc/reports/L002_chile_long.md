# QC L002_chile_long: GAGAL (1 cek)

Judul: Why is Chile so long? The mountains, desert and war that shaped it  
File: `/home/runner/work/mapwise-shorts/mapwise-shorts/renders/draft/L002_chile_long.mp4`  
Durasi 512.1 dtk · -14.2 LUFS · true peak -2.4 dB · WER 1.1% · kemiripan teks 0.24 · jarak pHash min 16

| Grup | Cek | Hasil | Nilai | Syarat |
|---|---|---|---|---|
| teknis | resolusi 1920x1080 | OK | 1920x1080 | 1920x1080 |
| teknis | 30 fps | OK | 30/1 | 30/1 |
| teknis | codec h264 | OK | h264 | h264 |
| teknis | audio AAC 48 kHz | OK | aac 48000 | aac 48000 |
| teknis | durasi 480-720 dtk | OK | 512.1 | 480-720 |
| teknis | tanpa frame hitam | OK | 0 | 0 segmen |
| teknis | tanpa gambar beku >= 8 dtk | OK | 0 | < 8 dtk |
| teknis | tanpa jeda hening > 1.5 dtk | OK | 0 | <= 1.5 |
| teknis | tanpa clipping | OK | -2.4 | < -0.1 dBFS |
| teknis | loudness -14 ±0,5 LUFS | OK | -14.2 | -14.5..-13.5 |
| teknis | true peak <= -1,5 dBTP | OK | -2.4 | <= -1.5 |
| teknis | subtitle di dalam frame | OK | 980 | <= 1072px |
| ucapan | WER transkrip vs naskah <= 10% | OK | 0.0114 | <= 0.1 |
| ucapan | nama tempat terucap benar | **GAGAL** | chile -> ∅ (… long but heres the twist chile has only about nine percent …) | tidak ada |
| fakta | tiap fakta punya nilai mentah, cara hitung, sumber terdaftar, tanggal akses | OK | 49 | semua lengkap |
| fakta | semua angka di naskah/layar/judul terhubung ke facts.json | OK | semua cocok | 0 angka tanpa sumber |
| fakta | tidak ada angka dalam bentuk kata (tak terlacak) | OK | tidak ada | 0 |
| keunikan | kemiripan teks (TF-IDF cosine) < 0.5, di luar Short asal 0012_chile_shape | OK | 0.24 (vs 0022_longest_border) | < 0.5 |
| keunikan | frame kunci tidak hampir identik dengan video lain (pHash) | OK | jarak min 16 bit (vs 0023_oldest_population) | >= 6 |
| keunikan | pilar berbeda dari video sebelumnya | OK | borders_records (sebelumnya L001_map_projections: map_distortion) | berbeda |
| lisensi | semua sumber/aset terdaftar di registri dengan lisensi | OK | natural_earth; proj_lib; wikipedia; inter_font; kokoro_tts | semua terdaftar |
| lisensi | aset wajib tercatat (peta, font, suara) | OK | lengkap | lengkap |
| lisensi | atribusi wajib ada di deskripsi | OK | lengkap | lengkap |
| metadata | judul <= 100 karakter | OK | 66 | <= 100 |
| metadata | deskripsi memuat sumber | OK | True | ada |
| metadata | 3-5 hashtag | OK | 4 | 3-5 |
| metadata | status label konten AI tercatat | OK | False | tercatat |
| metadata | status draft (belum diupload) | OK | draft - belum diupload | draft |
| kebijakan | rotasi econ_geo (maks 1 per 5 video) | OK | bukan econ_geo | n/a |
| kebijakan | kesegaran data econ_geo | OK | bukan econ_geo | n/a |
| kebijakan | topik sensitif (atau persetujuan .sensitive_ok) | OK | judul: 'war' (war_conflict); deskripsi: 'war' (war_conflict); narasi 5: 'war' (war_conflict); narasi 29: 'war' (war_conflict); narasi 30: 'war' (war_conflict); narasi 42: 'war' (war_conflict); narasi 49: 'war' (war_conflict); narasi 50: 'war' (war_conflict); narasi 73: 'war' (war_conflict); teks layar: 'war' (war_conflict); teks layar: 'war' (war_conflict); teks layar: 'war' (war_conflict); teks layar: 'war' (war_conflict); teks layar: 'war' (war_conflict); teks layar: 'war' (war_conflict); teks layar: 'war' (war_conflict); disetujui pemilik: L002_chile_long.sensitive_ok | 0 istilah dari sensitive_terms.yaml |
| kebijakan | area sengketa di peta diberi arsiran + label | OK | Abkhazia; Abyei; Aksai Chin; Artsakh; Arunachal Pradesh; Bara Hotii Valleys; Courantyne Headwaters; Crimea; Demchok; Donetsk People's Republic; Falkland Is.; Gilgit-Baltistan; Golan Heights; Ilemi Triangle; Jammu and Kashmir; Junagadh and Manavadar; Kosovo; Kuril Is.; Lawa Headwaters; Luhansk People's Republic; N. Cyprus; North Borneo; Palestine; Samdu Valleys; Shaksam Valley; Siachen Glacier; Somaliland; South Ossetia; Tirpani Valleys; Transnistria; W. Sahara | semua scene dengan area sengketa diberi gaya |
| kebijakan | bahasa netral (kata opini/berpihak) | OK | tidak ada | 0 (peringatan saja) |
| video panjang | chapter valid (00:00, >= 3, tiap >= 10 dtk, ada di deskripsi) | OK | 9 chapter | valid |
| video panjang | visual tidak diam > 8 dtk (subtitle tidak dihitung) | OK | 6.47 dtk (scene 75) | <= 8 |
| video panjang | thumbnail 1280x720 < 2 MB | OK | 1280x720, 57 KB | 1280x720 |
| video panjang | isi baru vs 0012_chile_shape >= 60% kalimat | OK | 98% (142/145 kalimat) | >= 60% |

Selisih transkrip Whisper vs naskah:
- delete: naskah 'thousand' / terdengar ''
- replace: naskah 'kilometers' / terdengar 'km'
- replace: naskah 'kilometers' / terdengar 'km'
- delete: naskah 'thousand' / terdengar ''
- delete: naskah 'chile' / terdengar ''
- replace: naskah 'theyre' / terdengar 'they are'
- delete: naskah 'thousand' / terdengar ''
- delete: naskah 'thousand' / terdengar ''
- delete: naskah 'thousand' / terdengar ''
- replace: naskah 'flow' / terdengar 'flowed'
- replace: naskah 'thousand' / terdengar 'zero'
- replace: naskah 'thousand' / terdengar 'zero'
- replace: naskah 'too' / terdengar 'to'
- replace: naskah 'moai' / terdengar 'moi'
- delete: naskah 'thousand' / terdengar ''
- replace: naskah 'liked' / terdengar 'like'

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
