# QC 0015_gdp_per_person: LOLOS

Judul: Where is GDP per person highest? #economy #maps  
File: `D:\ShortsFactory\renders\draft\0015_gdp_per_person.mp4`  
Durasi 32.5 dtk · -14.1 LUFS · true peak -2.4 dB · WER 6.5% · kemiripan teks 0.28 · jarak pHash min 10

| Grup | Cek | Hasil | Nilai | Syarat |
|---|---|---|---|---|
| teknis | resolusi 1080x1920 | OK | 1080x1920 | 1080x1920 |
| teknis | 30 fps | OK | 30/1 | 30/1 |
| teknis | codec h264 | OK | h264 | h264 |
| teknis | audio AAC 48 kHz | OK | aac 48000 | aac 48000 |
| teknis | durasi 15-60 dtk | OK | 32.5 | 15-60 |
| teknis | tanpa frame hitam | OK | 0 | 0 segmen |
| teknis | tanpa gambar beku >= 3 dtk | OK | 0 | < 3 dtk |
| teknis | tanpa jeda hening > 1.5 dtk | OK | 0 | <= 1.5 |
| teknis | tanpa clipping | OK | -2.5 | < -0.1 dBFS |
| teknis | loudness -14 ±0,5 LUFS | OK | -14.1 | -14.5..-13.5 |
| teknis | true peak <= -1,5 dBTP | OK | -2.4 | <= -1.5 |
| teknis | teks di area aman (di atas 15% bawah) | OK | 1536 | < 1632px |
| ucapan | WER transkrip vs naskah <= 10% | OK | 0.0645 | <= 0.1 |
| ucapan | nama tempat terucap benar | OK | - | tidak ada |
| fakta | tiap fakta punya nilai mentah, cara hitung, sumber terdaftar, tanggal akses | OK | 45 | semua lengkap |
| fakta | semua angka di naskah/layar/judul terhubung ke facts.json | OK | semua cocok | 0 angka tanpa sumber |
| fakta | tidak ada angka dalam bentuk kata (tak terlacak) | OK | tidak ada | 0 |
| keunikan | kemiripan teks (TF-IDF cosine) < 0.5 | OK | 0.28 (vs 0010_gdp_share) | < 0.5 |
| keunikan | frame kunci tidak hampir identik dengan video lain (pHash) | OK | jarak min 10 bit (vs 0010_gdp_share) | >= 6 |
| keunikan | pilar berbeda dari video sebelumnya | OK | econ_geo (sebelumnya 0014_forest_cover: tech_economy) | berbeda |
| lisensi | semua sumber/aset terdaftar di registri dengan lisensi | OK | world_bank_wdi; natural_earth; inter_font; kokoro_tts | semua terdaftar |
| lisensi | aset wajib tercatat (peta, font, suara) | OK | lengkap | lengkap |
| lisensi | atribusi wajib ada di deskripsi | OK | lengkap | lengkap |
| metadata | judul <= 100 karakter | OK | 47 | <= 100 |
| metadata | deskripsi memuat sumber | OK | True | ada |
| metadata | 3-5 hashtag | OK | 4 | 3-5 |
| metadata | status label konten AI tercatat | OK | False | tercatat |
| metadata | status draft (belum diupload) | OK | draft - belum diupload | draft |
| kebijakan | rotasi econ_geo (maks 1 per 5 video) | OK | 4 video sebelumnya tanpa econ_geo | 0 econ_geo di 4 video sebelumnya |
| kebijakan | fakta deret waktu punya data_year | OK | 45 fakta | semua |
| kebijakan | data tidak lebih tua dari 3 tahun (atau ada justifikasi) | OK | tahun data [2025] | >= 2023 |
| kebijakan | tahun data tampil di layar atau deskripsi | OK | 2025 | semua tahun data tampil |
| kebijakan | topik sensitif (atau persetujuan .sensitive_ok) | OK | tidak ada | 0 istilah dari sensitive_terms.yaml |
| kebijakan | area sengketa di peta diberi arsiran + label | OK | Abkhazia; Abyei; Aksai Chin; Artsakh; Arunachal Pradesh; Bara Hotii Valleys; Br. Indian Ocean Ter.; Courantyne Headwaters; Crimea; Demchok; Donetsk People's Republic; Falkland Is.; Gilgit-Baltistan; Golan Heights; Ilemi Triangle; Jammu and Kashmir; Junagadh and Manavadar; Kosovo; Kuril Is.; Lawa Headwaters; Luhansk People's Republic; N. Cyprus; North Borneo; Palestine; Samdu Valleys; Shaksam Valley; Siachen Glacier; Somaliland; South Ossetia; Tirpani Valleys; Transnistria; W. Sahara | semua scene dengan area sengketa diberi gaya |
| kebijakan | bahasa netral (kata opini/berpihak) | OK | tidak ada | 0 (peringatan saja) |

Selisih transkrip Whisper vs naskah:
- replace: naskah 'thousand dollars' / terdengar 'zero'
- replace: naskah 'thousand dollars' / terdengar 'zero'
- delete: naskah 'dollars' / terdengar ''
- delete: naskah 'thousand' / terdengar ''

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
