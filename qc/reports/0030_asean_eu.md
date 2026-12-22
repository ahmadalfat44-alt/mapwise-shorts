# QC 0030_asean_eu: LOLOS

Judul: ASEAN vs the EU: which has more land? #maps #geography  
File: `/home/runner/work/mapwise-shorts/mapwise-shorts/renders/draft/0030_asean_eu.mp4`  
Durasi 25.267 dtk · -14.2 LUFS · true peak -2.3 dB · WER 0.0% · kemiripan teks 0.226 · jarak pHash min 14

| Grup | Cek | Hasil | Nilai | Syarat |
|---|---|---|---|---|
| teknis | resolusi 1080x1920 | OK | 1080x1920 | 1080x1920 |
| teknis | 30 fps | OK | 30/1 | 30/1 |
| teknis | codec h264 | OK | h264 | h264 |
| teknis | audio AAC 48 kHz | OK | aac 48000 | aac 48000 |
| teknis | durasi 15-60 dtk | OK | 25.27 | 15-60 |
| teknis | tanpa frame hitam | OK | 0 | 0 segmen |
| teknis | tanpa gambar beku >= 3 dtk | OK | 0 | < 3 dtk |
| teknis | tanpa jeda hening > 1.5 dtk | OK | 0 | <= 1.5 |
| teknis | tanpa clipping | OK | -2.4 | < -0.1 dBFS |
| teknis | loudness -14 ±0,5 LUFS | OK | -14.2 | -14.5..-13.5 |
| teknis | true peak <= -1,5 dBTP | OK | -2.3 | <= -1.5 |
| teknis | teks di area aman (di atas 15% bawah) | OK | 1536 | < 1632px |
| ucapan | WER transkrip vs naskah <= 10% | OK | 0.0 | <= 0.1 |
| ucapan | nama tempat terucap benar | OK | - | tidak ada |
| fakta | tiap fakta punya nilai mentah, cara hitung, sumber terdaftar, tanggal akses | OK | 9 | semua lengkap |
| fakta | semua angka di naskah/layar/judul terhubung ke facts.json | OK | semua cocok | 0 angka tanpa sumber |
| fakta | tidak ada angka dalam bentuk kata (tak terlacak) | OK | tidak ada | 0 |
| keunikan | kemiripan teks (TF-IDF cosine) < 0.5 | OK | 0.226 (vs 0028_kazakhstan_europe) | < 0.5 |
| keunikan | frame kunci tidak hampir identik dengan video lain (pHash) | OK | jarak min 14 bit (vs 0028_kazakhstan_europe) | >= 6 |
| keunikan | pilar berbeda dari video sebelumnya | OK | size (sebelumnya 0029_equator: quirks) | berbeda |
| lisensi | semua sumber/aset terdaftar di registri dengan lisensi | OK | natural_earth; inter_font; kokoro_tts; pixabay | semua terdaftar |
| lisensi | aset wajib tercatat (peta, font, suara) | OK | lengkap | lengkap |
| lisensi | atribusi wajib ada di deskripsi | OK | lengkap | lengkap |
| metadata | judul <= 100 karakter | OK | 54 | <= 100 |
| metadata | deskripsi memuat sumber | OK | True | ada |
| metadata | 3-5 hashtag | OK | 4 | 3-5 |
| metadata | status label konten AI tercatat | OK | False | tercatat |
| metadata | status draft (belum diupload) | OK | draft - belum diupload | draft |
| kebijakan | rotasi econ_geo (maks 1 per 5 video) | OK | bukan econ_geo | n/a |
| kebijakan | kesegaran data econ_geo | OK | bukan econ_geo | n/a |
| kebijakan | topik sensitif (atau persetujuan .sensitive_ok) | OK | tidak ada | 0 istilah dari sensitive_terms.yaml |
| kebijakan | area sengketa di peta diberi arsiran + label | OK | Abkhazia; Abyei; Aksai Chin; Artsakh; Arunachal Pradesh; Bara Hotii Valleys; Br. Indian Ocean Ter.; Crimea; Demchok; Donetsk People's Republic; Gilgit-Baltistan; Golan Heights; Ilemi Triangle; Jammu and Kashmir; Junagadh and Manavadar; Kosovo; Kuril Is.; Luhansk People's Republic; N. Cyprus; North Borneo; Palestine; Samdu Valleys; Shaksam Valley; Siachen Glacier; Somaliland; South Ossetia; Tirpani Valleys; Transnistria; W. Sahara | semua scene dengan area sengketa diberi gaya |
| kebijakan | bahasa netral (kata opini/berpihak) | OK | tidak ada | 0 (peringatan saja) |
| retensi | durasi 20-27 dtk | OK | 25.27 | 20-27 |
| retensi | reveal mulai <= detik 5 | CATATAN | 5.3 | <= 5.0 |
| retensi | hook <= 14 kata | OK | 13 | <= 14 |
| retensi | penutup loop (tanpa ajakan komentar/subscribe) | OK | - | tanpa CTA |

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
