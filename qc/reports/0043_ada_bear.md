# QC 0043_ada_bear: LOLOS

Judul: A polar bear came to her camp. She was alone. #history #arctic  
File: `/home/runner/work/mapwise-shorts/mapwise-shorts/renders/draft/0043_ada_bear.mp4`  
Durasi 26.733 dtk · -14.2 LUFS · true peak -2.2 dB · WER 2.9% · kemiripan teks 0.407 · jarak pHash min 16

| Grup | Cek | Hasil | Nilai | Syarat |
|---|---|---|---|---|
| teknis | resolusi 1080x1920 | OK | 1080x1920 | 1080x1920 |
| teknis | 30 fps | OK | 30/1 | 30/1 |
| teknis | codec h264 | OK | h264 | h264 |
| teknis | audio AAC 48 kHz | OK | aac 48000 | aac 48000 |
| teknis | durasi 20-27 dtk | OK | 26.73 | 20-27 |
| teknis | tanpa frame hitam | OK | 0 | 0 segmen |
| teknis | tanpa gambar beku >= 3 dtk | OK | 0 | < 3 dtk |
| teknis | tanpa jeda hening > 1.5 dtk | OK | 0 | <= 1.5 |
| teknis | tanpa clipping | OK | -2.2 | < -0.1 dBFS |
| teknis | loudness -14 ±0,5 LUFS | OK | -14.2 | -14.5..-13.5 |
| teknis | true peak <= -1,5 dBTP | OK | -2.2 | <= -1.5 |
| teknis | teks di area aman (di atas 15% bawah) | OK | 1620 | < 1632px |
| ucapan | WER transkrip vs naskah <= 10% | OK | 0.0286 | <= 0.1 |
| ucapan | nama tempat terucap benar | OK | - | tidak ada |
| fakta | tiap fakta punya nilai mentah, cara hitung, sumber terdaftar, tanggal akses | OK | 4 | semua lengkap |
| fakta | semua angka di naskah/layar/judul terhubung ke facts.json | OK | semua cocok | 0 angka tanpa sumber |
| keunikan | kemiripan teks (TF-IDF cosine) < 0.5, di luar Short asal L005_ada_blackjack | OK | 0.407 (vs 0044_ada_accusation) | < 0.5 |
| keunikan | frame kunci tidak hampir identik dengan video lain (pHash) | OK | jarak min 16 bit (vs 0044_ada_accusation) | >= 6 |
| lisensi | semua sumber/aset terdaftar di registri dengan lisensi | OK | ada_research; wikipedia; natural_earth; inter_font; kokoro_tts | semua terdaftar |
| lisensi | aset wajib tercatat (peta, font, suara) | OK | lengkap | lengkap |
| lisensi | atribusi wajib ada di deskripsi | OK | lengkap | lengkap |
| metadata | judul <= 100 karakter | OK | 62 | <= 100 |
| metadata | deskripsi memuat sumber | OK | True | ada |
| metadata | 3-5 hashtag | OK | 4 | 3-5 |
| metadata | status label konten AI tercatat | OK | True | tercatat |
| metadata | status draft (belum diupload) | OK | draft - belum diupload | draft |
| kebijakan | topik sensitif (atau persetujuan .sensitive_ok) | OK | tidak ada | 0 istilah dari sensitive_terms.yaml |
| kebijakan | area sengketa di peta diberi arsiran + label | OK | tidak ada yang terlihat | semua scene dengan area sengketa diberi gaya |
| kebijakan | bahasa netral (kata opini/berpihak) | OK | tidak ada | 0 (peringatan saja) |

Selisih transkrip Whisper vs naskah:
- replace: naskah 'and' / terdengar 'in'
- replace: naskah 'died' / terdengar 'done'

## Review manual pemilik

- [ ] Ditonton dan disetujui pemilik (lihat qc/approvals)
