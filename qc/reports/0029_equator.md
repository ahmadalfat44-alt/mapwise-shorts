# QC 0029_equator: LOLOS

Judul: Which countries does the equator cross? #maps #geography  
File: `D:\ShortsFactory\renders\draft\0029_equator.mp4`  
Durasi 32.2 dtk · -14.2 LUFS · true peak -2.3 dB · WER 2.4% · kemiripan teks 0.157 · jarak pHash min 12

| Grup | Cek | Hasil | Nilai | Syarat |
|---|---|---|---|---|
| teknis | resolusi 1080x1920 | OK | 1080x1920 | 1080x1920 |
| teknis | 30 fps | OK | 30/1 | 30/1 |
| teknis | codec h264 | OK | h264 | h264 |
| teknis | audio AAC 48 kHz | OK | aac 48000 | aac 48000 |
| teknis | durasi 15-60 dtk | OK | 32.2 | 15-60 |
| teknis | tanpa frame hitam | OK | 0 | 0 segmen |
| teknis | tanpa gambar beku >= 3 dtk | OK | 0 | < 3 dtk |
| teknis | tanpa jeda hening > 1.5 dtk | OK | 0 | <= 1.5 |
| teknis | tanpa clipping | OK | -2.3 | < -0.1 dBFS |
| teknis | loudness -14 ±0,5 LUFS | OK | -14.2 | -14.5..-13.5 |
| teknis | true peak <= -1,5 dBTP | OK | -2.3 | <= -1.5 |
| teknis | teks di area aman (di atas 15% bawah) | OK | 1536 | < 1632px |
| ucapan | WER transkrip vs naskah <= 10% | OK | 0.0241 | <= 0.1 |
| ucapan | nama tempat terucap benar | OK | - | tidak ada |
| fakta | tiap fakta punya nilai mentah, cara hitung, sumber terdaftar, tanggal akses | OK | 36 | semua lengkap |
| fakta | semua angka di naskah/layar/judul terhubung ke facts.json | OK | semua cocok | 0 angka tanpa sumber |
| fakta | tidak ada angka dalam bentuk kata (tak terlacak) | OK | tidak ada | 0 |
| keunikan | kemiripan teks (TF-IDF cosine) < 0.5 | OK | 0.157 (vs L001_map_projections) | < 0.5 |
| keunikan | frame kunci tidak hampir identik dengan video lain (pHash) | OK | jarak min 12 bit (vs 0012_chile_shape) | >= 6 |
| keunikan | pilar berbeda dari video sebelumnya | OK | quirks (sebelumnya 0028_kazakhstan_europe: size) | berbeda |
| lisensi | semua sumber/aset terdaftar di registri dengan lisensi | OK | natural_earth; inter_font; kokoro_tts | semua terdaftar |
| lisensi | aset wajib tercatat (peta, font, suara) | OK | lengkap | lengkap |
| lisensi | atribusi wajib ada di deskripsi | OK | lengkap | lengkap |
| metadata | judul <= 100 karakter | OK | 56 | <= 100 |
| metadata | deskripsi memuat sumber | OK | True | ada |
| metadata | 3-5 hashtag | OK | 4 | 3-5 |
| metadata | status label konten AI tercatat | OK | False | tercatat |
| metadata | status draft (belum diupload) | OK | draft - belum diupload | draft |
| kebijakan | rotasi econ_geo (maks 1 per 5 video) | OK | bukan econ_geo | n/a |
| kebijakan | kesegaran data econ_geo | OK | bukan econ_geo | n/a |
| kebijakan | topik sensitif (atau persetujuan .sensitive_ok) | OK | tidak ada | 0 istilah dari sensitive_terms.yaml |
| kebijakan | area sengketa di peta diberi arsiran + label | OK | Abkhazia; Abyei; Aksai Chin; Artsakh; Arunachal Pradesh; Bara Hotii Valleys; Br. Indian Ocean Ter.; Courantyne Headwaters; Crimea; Demchok; Donetsk People's Republic; Falkland Is.; Gilgit-Baltistan; Golan Heights; Ilemi Triangle; Jammu and Kashmir; Junagadh and Manavadar; Kosovo; Kuril Is.; Lawa Headwaters; Luhansk People's Republic; N. Cyprus; North Borneo; Palestine; Samdu Valleys; Shaksam Valley; Siachen Glacier; Somaliland; South Ossetia; Tirpani Valleys; Transnistria; W. Sahara | semua scene dengan area sengketa diberi gaya |
| kebijakan | bahasa netral (kata opini/berpihak) | OK | tidak ada | 0 (peringatan saja) |

Selisih transkrip Whisper vs naskah:
- delete: naskah 'thousand' / terdengar ''
- replace: naskah 'sea' / terdengar 'c'

## Review manual pemilik

- [ ] Tonton video penuh dengan suara: tempo, transisi, tidak ada frame aneh
- [ ] Dengarkan pelafalan semua nama tempat
- [ ] Cocokkan angka di layar dengan facts.json dan sumbernya
- [ ] Pastikan peta/visual tidak menyesatkan (proyeksi, warna, skala)
- [ ] Judul jujur dan sesuai isi (bukan clickbait)
- [ ] Deskripsi: sumber + atribusi benar, hashtag relevan
- [ ] Bila ada area sengketa di peta: pastikan arsiran + label netral, tanpa klaim kepemilikan
- [ ] Untuk econ_geo: cek tahun data, sumber, dan bahasa netral (tanpa opini politik)
- [ ] Putuskan label konten AI (umumnya tidak perlu untuk grafis peta; suara AI dicantumkan di deskripsi)
- [ ] Setujui atau tolak untuk upload (upload hanya setelah persetujuan pemilik)
