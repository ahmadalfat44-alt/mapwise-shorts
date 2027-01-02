# QC L011_flannan: GAGAL (2 cek)

Judul: 3 Keepers Vanished. Was Their Last Diary Real?  
File: `/home/runner/work/mapwise-shorts/mapwise-shorts/renders/draft/L011_flannan.mp4`  
Durasi 614.333 dtk · -14.2 LUFS · true peak 1.3 dB · WER 2.1% · kemiripan teks 0.27 · jarak pHash min 14

| Grup | Cek | Hasil | Nilai | Syarat |
|---|---|---|---|---|
| teknis | resolusi 1920x1080 | OK | 1920x1080 | 1920x1080 |
| teknis | 30 fps | OK | 30/1 | 30/1 |
| teknis | codec h264 | OK | h264 | h264 |
| teknis | audio AAC 48 kHz | OK | aac 48000 | aac 48000 |
| teknis | durasi 600-720 dtk | OK | 614.33 | 600-720 |
| teknis | tanpa frame hitam | OK | 0 | 0 segmen |
| teknis | tanpa gambar beku >= 8 dtk | OK | 0 | < 8 dtk |
| teknis | tanpa jeda hening > 1.5 dtk | OK | 0 | <= 1.5 |
| teknis | tanpa clipping | **GAGAL** | 0.0 | < -0.1 dBFS |
| teknis | loudness -14 ±0,5 LUFS | OK | -14.2 | -14.5..-13.5 |
| teknis | true peak <= -1,5 dBTP | **GAGAL** | 1.3 | <= -1.5 |
| teknis | subtitle di dalam frame | OK | 1011 | <= 1072px |
| ucapan | WER transkrip vs naskah <= 10% | OK | 0.0209 | <= 0.1 |
| ucapan | nama tempat terucap benar | OK | - | tidak ada |
| fakta | tiap fakta punya nilai mentah, cara hitung, sumber terdaftar, tanggal akses | OK | 25 | semua lengkap |
| fakta | semua angka di naskah/layar/judul terhubung ke facts.json | OK | semua cocok | 0 angka tanpa sumber |
| fakta | tidak ada angka dalam bentuk kata (tak terlacak) | OK | tidak ada | 0 |
| keunikan | kemiripan teks (TF-IDF cosine) < 0.5 | OK | 0.27 (vs L006_joyita) | < 0.5 |
| keunikan | frame kunci tidak hampir identik dengan video lain (pHash) | OK | jarak min 14 bit (vs L006_joyita) | >= 6 |
| keunikan | pilar berbeda dari video sebelumnya | OK | mystery (sebelumnya L010_rockall: history_maps) | berbeda |
| lisensi | semua sumber/aset terdaftar di registri dengan lisensi | OK | natural_earth; own_media; wikipedia; cited_reference; inter_font; kokoro_tts | semua terdaftar |
| lisensi | aset wajib tercatat (peta, font, suara) | OK | lengkap | lengkap |
| lisensi | atribusi wajib ada di deskripsi | OK | lengkap | lengkap |
| metadata | judul <= 100 karakter | OK | 46 | <= 100 |
| metadata | deskripsi memuat sumber | OK | True | ada |
| metadata | 3-5 hashtag | OK | 3 | 3-5 |
| metadata | status label konten AI tercatat | OK | True | tercatat |
| metadata | status draft (belum diupload) | OK | draft - belum diupload | draft |
| kebijakan | rotasi econ_geo (maks 1 per 5 video) | OK | bukan econ_geo | n/a |
| kebijakan | kesegaran data econ_geo | OK | bukan econ_geo | n/a |
| kebijakan | topik sensitif (atau persetujuan .sensitive_ok) | OK | tidak ada | 0 istilah dari sensitive_terms.yaml |
| kebijakan | area sengketa di peta diberi arsiran + label | OK | Abkhazia; Abyei; Aksai Chin; Artsakh; Arunachal Pradesh; Bara Hotii Valleys; Courantyne Headwaters; Crimea; Demchok; Donetsk People's Republic; Gilgit-Baltistan; Golan Heights; Ilemi Triangle; Jammu and Kashmir; Junagadh and Manavadar; Kosovo; Kuril Is.; Lawa Headwaters; Luhansk People's Republic; N. Cyprus; North Borneo; Palestine; Samdu Valleys; Shaksam Valley; Siachen Glacier; Somaliland; South Ossetia; Tirpani Valleys; Transnistria; W. Sahara | semua scene dengan area sengketa diberi gaya |
| kebijakan | bahasa netral (kata opini/berpihak) | OK | tidak ada | 0 (peringatan saja) |
| video panjang | chapter valid (00:00, >= 3, tiap >= 10 dtk, ada di deskripsi) | OK | 8 chapter | valid |
| video panjang | visual tidak diam > 8 dtk (subtitle tidak dihitung) | OK | 7.0 dtk (scene 12) | <= 8 |
| video panjang | thumbnail 1280x720 < 2 MB | OK | 1280x720, 197 KB | 1280x720 |
| video panjang | isi baru vs Short asal | OK | tidak diturunkan dari Short | n/a |

Selisih transkrip Whisper vs naskah:
- delete: naskah 'it told of a terrible' / terdengar ''
- replace: naskah 'to be fair we' / terdengar 'you'
- replace: naskah 'kilometres' / terdengar 'kilometers'
- replace: naskah 'north west' / terdengar 'northwest'
- replace: naskah 'metres' / terdengar 'meters'
- delete: naskah 'thousand' / terdengar ''
- delete: naskah 'thousand' / terdengar ''
- delete: naskah 'thousand' / terdengar ''
- replace: naskah 'records' / terdengar 'record'
- replace: naskah 'harbour' / terdengar 'harbor'
- replace: naskah 'oilskins' / terdengar 'oil skins'
- delete: naskah 'none of these comes with a record' / terdengar ''
- replace: naskah 'writing' / terdengar 'riding'
- replace: naskah 'writer' / terdengar 'ryder'
- insert: naskah '' / terdengar 'paper'
- replace: naskah 'tale' / terdengar 'tail'
- replace: naskah 'tonne' / terdengar 'ton'
- replace: naskah 'metres' / terdengar 'meters'
- replace: naskah 'life buoy' / terdengar 'lifebuy'
- replace: naskah 'too' / terdengar 'to'
- insert: naskah '' / terdengar 'mhm'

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
