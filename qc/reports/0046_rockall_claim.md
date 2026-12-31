# QC 0046_rockall_claim: GAGAL (1 cek)

Judul: Why did a navy claim this tiny rock? #history #geography  
File: `/home/runner/work/mapwise-shorts/mapwise-shorts/renders/draft/0046_rockall_claim.mp4`  
Durasi 20.367 dtk · -14.1 LUFS · true peak -2.4 dB · WER 1.7% · kemiripan teks 0.242 · jarak pHash min 18

| Grup | Cek | Hasil | Nilai | Syarat |
|---|---|---|---|---|
| teknis | resolusi 1080x1920 | OK | 1080x1920 | 1080x1920 |
| teknis | 30 fps | OK | 30/1 | 30/1 |
| teknis | codec h264 | OK | h264 | h264 |
| teknis | audio AAC 48 kHz | OK | aac 48000 | aac 48000 |
| teknis | durasi 20-27 dtk | OK | 20.37 | 20-27 |
| teknis | tanpa frame hitam | OK | 0 | 0 segmen |
| teknis | tanpa gambar beku >= 3 dtk | OK | 0 | < 3 dtk |
| teknis | tanpa jeda hening > 1.5 dtk | OK | 0 | <= 1.5 |
| teknis | tanpa clipping | OK | -2.5 | < -0.1 dBFS |
| teknis | loudness -14 ±0,5 LUFS | OK | -14.1 | -14.5..-13.5 |
| teknis | true peak <= -1,5 dBTP | OK | -2.4 | <= -1.5 |
| teknis | teks di area aman (di atas 15% bawah) | OK | 1609 | < 1632px |
| ucapan | WER transkrip vs naskah <= 10% | OK | 0.0169 | <= 0.1 |
| ucapan | nama tempat terucap benar | OK | - | tidak ada |
| fakta | tiap fakta punya nilai mentah, cara hitung, sumber terdaftar, tanggal akses | OK | 1 | semua lengkap |
| fakta | semua angka di naskah/layar/judul terhubung ke facts.json | OK | semua cocok | 0 angka tanpa sumber |
| fakta | tidak ada angka dalam bentuk kata (tak terlacak) | OK | tidak ada | 0 |
| keunikan | kemiripan teks (TF-IDF cosine) < 0.5, di luar Short asal L010_rockall | OK | 0.242 (vs 0045_rockall_storm) | < 0.5 |
| keunikan | frame kunci tidak hampir identik dengan video lain (pHash) | OK | jarak min 18 bit (vs 0040_joyita_mattress) | >= 6 |
| keunikan | pilar berbeda dari video sebelumnya | **GAGAL** | history_maps (sebelumnya 0045_rockall_storm: history_maps) | berbeda |
| lisensi | semua sumber/aset terdaftar di registri dengan lisensi | OK | wikipedia; cited_reference; own_media; inter_font; natural_earth; kokoro_tts | semua terdaftar |
| lisensi | aset wajib tercatat (peta, font, suara) | OK | lengkap | lengkap |
| lisensi | atribusi wajib ada di deskripsi | OK | lengkap | lengkap |
| metadata | judul <= 100 karakter | OK | 56 | <= 100 |
| metadata | deskripsi memuat sumber | OK | True | ada |
| metadata | 3-5 hashtag | OK | 4 | 3-5 |
| metadata | status label konten AI tercatat | OK | True | tercatat |
| metadata | status draft (belum diupload) | OK | draft - belum diupload | draft |
| kebijakan | rotasi econ_geo (maks 1 per 5 video) | OK | bukan econ_geo | n/a |
| kebijakan | kesegaran data econ_geo | OK | bukan econ_geo | n/a |
| kebijakan | topik sensitif (atau persetujuan .sensitive_ok) | OK | tidak ada | 0 istilah dari sensitive_terms.yaml |
| kebijakan | area sengketa di peta diberi arsiran + label | OK | tidak ada yang terlihat | semua scene dengan area sengketa diberi gaya |
| kebijakan | bahasa netral (kata opini/berpihak) | OK | tidak ada | 0 (peringatan saja) |
| retensi | durasi 20-27 dtk | OK | 20.37 | 20-27 |
| retensi | reveal mulai <= detik 5 | CATATAN | 5.37 | <= 5.0 |
| retensi | hook <= 14 kata | OK | 12 | <= 14 |
| retensi | penutup loop (tanpa ajakan komentar/subscribe) | OK | - | tanpa CTA |

Selisih transkrip Whisper vs naskah:
- replace: naskah 'harbour' / terdengar 'harbor'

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
