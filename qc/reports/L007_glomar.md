# QC L007_glomar: GAGAL (1 cek)

Judul: A Sub Vanished With 98 Men. Then a Strange Ship Came.  
File: `/home/runner/work/mapwise-shorts/mapwise-shorts/renders/draft/L007_glomar.mp4`  
Durasi 603.4 dtk · -14.2 LUFS · true peak -2.4 dB · WER 1.6% · kemiripan teks 0.314 · jarak pHash min 22

| Grup | Cek | Hasil | Nilai | Syarat |
|---|---|---|---|---|
| teknis | resolusi 1920x1080 | OK | 1920x1080 | 1920x1080 |
| teknis | 30 fps | OK | 30/1 | 30/1 |
| teknis | codec h264 | OK | h264 | h264 |
| teknis | audio AAC 48 kHz | OK | aac 48000 | aac 48000 |
| teknis | durasi 600-720 dtk | OK | 603.4 | 600-720 |
| teknis | tanpa frame hitam | OK | 0 | 0 segmen |
| teknis | tanpa gambar beku >= 8 dtk | OK | 0 | < 8 dtk |
| teknis | tanpa jeda hening > 1.5 dtk | OK | 0 | <= 1.5 |
| teknis | tanpa clipping | OK | -2.4 | < -0.1 dBFS |
| teknis | loudness -14 ±0,5 LUFS | OK | -14.2 | -14.5..-13.5 |
| teknis | true peak <= -1,5 dBTP | OK | -2.4 | <= -1.5 |
| teknis | subtitle di dalam frame | OK | 1011 | <= 1072px |
| ucapan | WER transkrip vs naskah <= 10% | OK | 0.0158 | <= 0.1 |
| ucapan | nama tempat terucap benar | **GAGAL** | and the glomar explorer -> ∅ (… just because files stay closed and the glomar explorer years later it became an …) | tidak ada |
| fakta | tiap fakta punya nilai mentah, cara hitung, sumber terdaftar, tanggal akses | OK | 43 | semua lengkap |
| fakta | semua angka di naskah/layar/judul terhubung ke facts.json | OK | semua cocok | 0 angka tanpa sumber |
| fakta | tidak ada angka dalam bentuk kata (tak terlacak) | OK | tidak ada | 0 |
| keunikan | kemiripan teks (TF-IDF cosine) < 0.5 | OK | 0.314 (vs L006_joyita) | < 0.5 |
| keunikan | frame kunci tidak hampir identik dengan video lain (pHash) | OK | jarak min 22 bit (vs 0015_gdp_per_person) | >= 6 |
| keunikan | pilar berbeda dari video sebelumnya | OK | mystery (sebelumnya L006_joyita: borders_records) | berbeda |
| lisensi | semua sumber/aset terdaftar di registri dengan lisensi | OK | natural_earth; own_media; wikipedia; cited_reference; inter_font; kokoro_tts | semua terdaftar |
| lisensi | aset wajib tercatat (peta, font, suara) | OK | lengkap | lengkap |
| lisensi | atribusi wajib ada di deskripsi | OK | lengkap | lengkap |
| metadata | judul <= 100 karakter | OK | 53 | <= 100 |
| metadata | deskripsi memuat sumber | OK | True | ada |
| metadata | 3-5 hashtag | OK | 3 | 3-5 |
| metadata | status label konten AI tercatat | OK | False | tercatat |
| metadata | status draft (belum diupload) | OK | draft - belum diupload | draft |
| kebijakan | rotasi econ_geo (maks 1 per 5 video) | OK | bukan econ_geo | n/a |
| kebijakan | kesegaran data econ_geo | OK | bukan econ_geo | n/a |
| kebijakan | topik sensitif (atau persetujuan .sensitive_ok) | OK | tidak ada | 0 istilah dari sensitive_terms.yaml |
| kebijakan | area sengketa di peta diberi arsiran + label | OK | Abkhazia; Aksai Chin; Artsakh; Arunachal Pradesh; Bara Hotii Valleys; Crimea; Demchok; Donetsk People's Republic; Gilgit-Baltistan; Jammu and Kashmir; Junagadh and Manavadar; Kosovo; Kuril Is.; Luhansk People's Republic; North Borneo; Samdu Valleys; Shaksam Valley; Siachen Glacier; South Ossetia; Tirpani Valleys; Transnistria | semua scene dengan area sengketa diberi gaya |
| kebijakan | bahasa netral (kata opini/berpihak) | OK | tidak ada | 0 (peringatan saja) |
| video panjang | chapter valid (00:00, >= 3, tiap >= 10 dtk, ada di deskripsi) | OK | 9 chapter | valid |
| video panjang | visual tidak diam > 8 dtk (subtitle tidak dihitung) | OK | 7.67 dtk (scene 77) | <= 8 |
| video panjang | thumbnail 1280x720 < 2 MB | OK | 1280x720, 113 KB | 1280x720 |
| video panjang | isi baru vs Short asal | OK | tidak diturunkan dari Short | n/a |

Selisih transkrip Whisper vs naskah:
- replace: naskah 'submarine' / terdengar 'submarines'
- replace: naskah 'wreck' / terdengar 'rack'
- replace: naskah 'noise' / terdengar 'nies'
- replace: naskah 'noise' / terdengar 'nies'
- delete: naskah 'thousand' / terdengar ''
- replace: naskah 'thousand' / terdengar 'zero'
- replace: naskah 'wreck' / terdengar 'rack'
- delete: naskah 'thousand' / terdengar ''
- delete: naskah 'thousand' / terdengar ''
- delete: naskah 'seafloor deep' / terdengar ''
- insert: naskah '' / terdengar 'floor deepsea'
- replace: naskah 'waterline' / terdengar 'water line'
- replace: naskah 'historians say there was a backup' / terdengar 'up'
- replace: naskah 'thousand' / terdengar 'zero'
- replace: naskah 'released' / terdengar 'release'
- delete: naskah 'and the glomar explorer' / terdengar ''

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
