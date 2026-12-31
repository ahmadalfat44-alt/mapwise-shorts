# QC L010_rockall: GAGAL (1 cek)

Judul: He Lived 40 Days on a Tiny Rock. Why Did Britain Want It?  
File: `/home/runner/work/mapwise-shorts/mapwise-shorts/renders/draft/L010_rockall.mp4`  
Durasi 610.067 dtk · -14.2 LUFS · true peak -2.4 dB · WER 1.2% · kemiripan teks 0.25 · jarak pHash min 10

| Grup | Cek | Hasil | Nilai | Syarat |
|---|---|---|---|---|
| teknis | resolusi 1920x1080 | OK | 1920x1080 | 1920x1080 |
| teknis | 30 fps | OK | 30/1 | 30/1 |
| teknis | codec h264 | OK | h264 | h264 |
| teknis | audio AAC 48 kHz | OK | aac 48000 | aac 48000 |
| teknis | durasi 600-720 dtk | OK | 610.07 | 600-720 |
| teknis | tanpa frame hitam | OK | 0 | 0 segmen |
| teknis | tanpa gambar beku >= 8 dtk | OK | 0 | < 8 dtk |
| teknis | tanpa jeda hening > 1.5 dtk | OK | 0 | <= 1.5 |
| teknis | tanpa clipping | OK | -2.4 | < -0.1 dBFS |
| teknis | loudness -14 ±0,5 LUFS | OK | -14.2 | -14.5..-13.5 |
| teknis | true peak <= -1,5 dBTP | OK | -2.4 | <= -1.5 |
| teknis | subtitle di dalam frame | OK | 1011 | <= 1072px |
| ucapan | WER transkrip vs naskah <= 10% | OK | 0.0116 | <= 0.1 |
| ucapan | nama tempat terucap benar | **GAGAL** | waveland -> wavelength (… oil they called the rock waveland and announced a joke new …) | tidak ada |
| fakta | tiap fakta punya nilai mentah, cara hitung, sumber terdaftar, tanggal akses | OK | 31 | semua lengkap |
| fakta | semua angka di naskah/layar/judul terhubung ke facts.json | OK | semua cocok | 0 angka tanpa sumber |
| fakta | tidak ada angka dalam bentuk kata (tak terlacak) | OK | tidak ada | 0 |
| keunikan | kemiripan teks (TF-IDF cosine) < 0.5 | OK | 0.25 (vs L007_glomar) | < 0.5 |
| keunikan | frame kunci tidak hampir identik dengan video lain (pHash) | OK | jarak min 10 bit (vs L006_joyita) | >= 6 |
| keunikan | pilar berbeda dari video sebelumnya | OK | history_maps (sebelumnya L007_glomar: mystery) | berbeda |
| lisensi | semua sumber/aset terdaftar di registri dengan lisensi | OK | natural_earth; own_media; wikipedia; cited_reference; inter_font; kokoro_tts | semua terdaftar |
| lisensi | aset wajib tercatat (peta, font, suara) | OK | lengkap | lengkap |
| lisensi | atribusi wajib ada di deskripsi | OK | lengkap | lengkap |
| metadata | judul <= 100 karakter | OK | 57 | <= 100 |
| metadata | deskripsi memuat sumber | OK | True | ada |
| metadata | 3-5 hashtag | OK | 3 | 3-5 |
| metadata | status label konten AI tercatat | OK | True | tercatat |
| metadata | status draft (belum diupload) | OK | draft - belum diupload | draft |
| kebijakan | rotasi econ_geo (maks 1 per 5 video) | OK | bukan econ_geo | n/a |
| kebijakan | kesegaran data econ_geo | OK | bukan econ_geo | n/a |
| kebijakan | topik sensitif (atau persetujuan .sensitive_ok) | OK | tidak ada | 0 istilah dari sensitive_terms.yaml |
| kebijakan | area sengketa di peta diberi arsiran + label | OK | Abkhazia; Abyei; Aksai Chin; Artsakh; Arunachal Pradesh; Bara Hotii Valleys; Br. Indian Ocean Ter.; Courantyne Headwaters; Crimea; Demchok; Donetsk People's Republic; Gilgit-Baltistan; Golan Heights; Ilemi Triangle; Jammu and Kashmir; Junagadh and Manavadar; Kosovo; Kuril Is.; Lawa Headwaters; Luhansk People's Republic; N. Cyprus; North Borneo; Palestine; Samdu Valleys; Shaksam Valley; Siachen Glacier; Somaliland; South Ossetia; Tirpani Valleys; Transnistria; W. Sahara | semua scene dengan area sengketa diberi gaya |
| kebijakan | bahasa netral (kata opini/berpihak) | OK | tidak ada | 0 (peringatan saja) |
| video panjang | chapter valid (00:00, >= 3, tiap >= 10 dtk, ada di deskripsi) | OK | 8 chapter | valid |
| video panjang | visual tidak diam > 8 dtk (subtitle tidak dihitung) | OK | 7.37 dtk (scene 35) | <= 8 |
| video panjang | thumbnail 1280x720 < 2 MB | OK | 1280x720, 137 KB | 1280x720 |
| video panjang | isi baru vs Short asal | OK | tidak diturunkan dari Short | n/a |

Selisih transkrip Whisper vs naskah:
- replace: naskah 'ocean' / terdengar 'oceans'
- replace: naskah 'kilometres' / terdengar 'kilometers'
- replace: naskah 'seventeen metres' / terdengar 'seventy meters'
- replace: naskah 'kilometres' / terdengar 'km'
- replace: naskah 'metres' / terdengar 'meters'
- replace: naskah 'metres' / terdengar 'meters'
- delete: naskah 'thousand' / terdengar ''
- replace: naskah 'haze' / terdengar 'hayes'
- replace: naskah 'minke' / terdengar 'mink'
- replace: naskah 'watched' / terdengar 'watch'
- delete: naskah 'be careful' / terdengar ''
- replace: naskah 'effect' / terdengar 'affect'
- replace: naskah 'fraser' / terdengar 'freiser'
- insert: naskah '' / terdengar 'roman'
- replace: naskah 'ask' / terdengar 'asked'
- replace: naskah 'sole' / terdengar 'soul'
- replace: naskah 'waveland' / terdengar 'wavelength'
- replace: naskah 'bare' / terdengar 'bear'
- replace: naskah 'sea' / terdengar 'c'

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
