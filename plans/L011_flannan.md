# Rencana produksi L011_flannan
Status: SIAP PRODUKSI   <!-- disetujui Alfath 2027-01-01 20:39 WIB lewat kartu keputusan -->
Izin tayang: BELUM   <!-- diganti tanggal YYYY-MM-DD hanya setelah pemilik menonton video jadi dan setuju -->
Siklus: 2027-01-01
Riwayat: IDEA 2027-01-01, RESEARCH 2027-01-01, SCRIPT READY 2027-01-01, REVIEW 2027-01-01, SIAP PRODUKSI 2027-01-01 20:39 WIB

Video panjang 10-12 menit (8 bab, 15 adegan Blender, 1553 kata, perkiraan 10.4 menit). Pilar: mystery.

**Judul (dipilih):** 3 Keepers Vanished. Was Their Last Diary Real?
**Inti:** Desember 1900, 3 penjaga mercusuar Flannan hilang. Catatan harian dramatis yang terkenal tidak terbukti ada; bukti nyata menunjuk ke laut, tetapi tanpa saksi.
**Tokoh:** James Ducat, Thomas Marshall, Donald McArthur, Joseph Moore, Robert Muirhead. **Klaim yang diuji:** catatan harian badai/doa; ular laut, mata-mata, pembunuhan.

## STEP 1 — Riset & verifikasi fakta
Dicek 1 Jan 2027 (WIB) lewat alat baca web. Akses langsung (curl) ke Wikipedia dan NRS diblokir jaringan, jadi isi berasal dari ringkasan alat baca (sebagian salinan tersimpan). **Semua kutipan wajib dicek ulang kata demi kata sebelum spec dibuat.** Semua angka jadi {placeholder} fakta; sumber baru didaftarkan di registry/sources.yaml saat spec.

- [B] National Records of Scotland, blog Open Book: https://blog.nrscotland.gov.uk/2023/12/12/flannan-isles-lighthouse-keepers-the-disappearance/
- [N] National Records of Scotland: https://nrscotland.gov.uk/learning-and-events/for-the-safety-of-all-scotlands-lighthouses/the-flannan-islands-lighthouse-a-disappearance/
- [S] Laporan Muirhead sebagaimana dimuat: https://userhome.brooklyn.cuny.edu/anthro/jbeatty/Scotia/issue38/issue38a.html
- [W] https://en.wikipedia.org/wiki/Flannan_Isles_Lighthouse
- [H] https://www.history.co.uk/articles/the-flannan-isle-mystery-the-three-lighthouse-keepers-who-vanished
- [K] https://skeptoid.com/episodes/610
- [G] Gibson, Fires Book I (1912): https://www.gutenberg.org/ebooks/42677.html.images

| Fakta | Nilai / kutipan | Sumber | Status |
|---|---|---|---|
| Penjaga | James Ducat (Principal), Thomas Marshall (Assistant), Donald McArthur (Occasional, menggantikan William Ross yang cuti sakit) | B | terbukti |
| Keluarga | Ducat: istri + 4 anak; Marshall belum menikah; McArthur istri + 2 anak, belum dikenali pasti | B | terbukti |
| Lokasi, menara | Eilean Mòr, sekitar 32 km barat Lewis; menara 23 m; dibangun 1895-1899; "The lighthouse was first lit on 7 December 1899."; ada kapel St Flannan | W | terbukti |
| Kapal lewat | sekitar tengah malam 15 Des 1900 lampu mati; tidak diteruskan ke pengelola; kapal bernama Archtor | B, W | terbukti |
| Relief | dijadwalkan 20 Des, tertunda cuaca; Hesperus tiba 26 Des | W, B | terbukti |
| Moore | "He found the entrance gate to the compound and the main door both closed, the beds unmade and the clock unwound." | W | terbukti |
| Kondisi | lampu siap, lensa bersih, dapur rapi; 2 set pakaian luar hilang | B | terbukti |
| Perlengkapan | Ducat sea boots + waterproof; Marshall sea boots + oilskins; menurut Moore hanya dipakai ke dermaga; mantel McArthur di gantungan | N, W | terbukti |
| Log | "the last entries in the keeper's log were for the 13 December"; 14 Des, jam lampu dimatikan 15 Des dan angka pukul 9 di papan batu; "the lamp was cleaned. The fountain full. Blinds on the windows etc." | N | terbukti |
| Muirhead | laporan 8 Jan 1901; mengenal ketiganya; kesimpulan tersapu ombak besar; duga Ducat dan Marshall mengamankan peralatan, McArthur menyusul mencari | B, N, H | terbukti (kesimpulan penyelidik, bukan saksi mata) |
| Kerusakan | pagar "displaced and twisted"; "A large block of stone, weighing upwards of 20 cwt, had been dislodged" (20 cwt sekitar 1 ton); pelampung tercabik di 110 kaki (sekitar 33 m); kotak tali di ketinggian serupa hanyut | N, S | terbukti |
| Register kematian | "probably drowning" | B | terbukti |
| Denda | Marshall pernah didenda 5 shilling saat peralatan hanyut | W | dilaporkan (sumber sekunder) |
| Catatan populer | cetak terkonfirmasi pertama 1965 (Vincent Gaddis); dikaitkan ke Marshall padahal buku log bertulisan Ducat | K | terbukti (sekunder) |
| Catatan populer | Mike Dash: "no evidence they ever existed" | H, W | terbukti (sekunder) |
| Klaim liar | ular laut, mata-mata asing, perahu hantu | W | klaim, tanpa bukti |
| Puisi | 1912, "an untouched meal", "overtoppled chair"; tidak didukung catatan stasiun | G, W | terbukti |
| Otomatis | 28 Sep 1971 | W | terbukti |

**Belum terjelaskan:** tidak ada saksi atau jenazah; jam dan kondisi laut saat kejadian; kenapa McArthur keluar tanpa mantel; waktu kerusakan badai (ada sumber yang menyebut kerusakan terjadi sebelum hilangnya, mis. Royal Museums Greenwich mengacu pada log yang sama; karena itu kerusakan hanya dipakai sebagai bukti kekuatan laut).
**Penjelasan bersaing:** (1) tersapu ombak di dermaga (Muirhead); (2) perkelahian/pembunuhan (tanpa bukti); (3) ular laut, mata-mata, perahu hantu (tanpa bukti).
**Kesimpulan wajar:** paling mungkin tersapu laut; cara persisnya tidak diketahui; catatan harian dramatis tidak bisa dipakai sebagai bukti.

## STEP 2 — Naskah dokumenter
Narasi per scene (EN + ID) ada di STEP 3. 1553 kata, 89 scene. Angka ditulis sebagai digit (jadi placeholder di spec).

## STEP 3 — Storyboard per scene
15 adegan Blender, masing-masing 12 dtk, total 180 dtk (batas 180). Narasi tiap adegan Blender maks 21 kata (sekitar 9 dtk), lebih pendek dari klip. Scene lain: animasi/peta 6-9 dtk, ada gerak atau elemen baru minimal tiap 8 dtk, transisi whoosh antarbab. Teks layar: label VERIFIED / CLAIM / UNPROVEN / REPORTED.

**BUTUH TEMPLATE BARU:** adegan laut `flannan` (pulau bertebing, mercusuar, dermaga tangga + rel derek + pagar, ruang dalam stasiun, 3 sosok dari belakang). Yang bisa pakai template ada: L011_globe (`globe`), L011_island (`terrain` citra Sentinel-2). Alternatif per adegan di STEP 4.
### Bab 1. Kail: lampu yang mati
**1.** Blender `L011_arrival` (template sea/flannan (BUTUH TEMPLATE BARU: flannan), 12 dtk): Kapal suplai mendekati tebing gelap saat fajar kelabu; menara di puncak tanpa cahaya. Label: 3D RECONSTRUCTION
> EN: Joseph Moore climbed toward a dark lighthouse. James Ducat and 2 other keepers were meant to be there to meet him.
>
> ID: Joseph Moore mendaki menuju mercusuar yang gelap. James Ducat dan 2 penjaga lain mestinya ada untuk menyambutnya.
**2.** Blender `L011_door` (template sea/flannan (BUTUH TEMPLATE BARU: flannan), 12 dtk): Moore dari belakang membuka pintu; ruang dalam kosong, jam diam. Label: 3D RECONSTRUCTION
> EN: The gate was closed. The main door was closed. The beds were unmade, and the clock had run down. Nobody answered.
>
> ID: Gerbang tertutup. Pintu utama tertutup. Ranjang belum dirapikan, dan jamnya sudah mati. Tak ada yang menyahut.
**3.** anim: kartu 3 nama di atas peta pulau
> EN: 3 men had vanished from a small island in the Atlantic. No body was ever found.
>
> ID: 3 pria lenyap dari sebuah pulau kecil di Atlantik. Tak satu pun jenazah pernah ditemukan.
**4.** anim: buku catatan, cap CLAIM
> EN: Then a story spread about their last diary entries. It told of a terrible storm, fear and prayer.
>
> ID: Lalu menyebar cerita tentang catatan harian terakhir mereka. Isinya badai dahsyat, ketakutan, dan doa.
**5.** anim: pertanyaan besar, garis waktu 1900
> EN: So what really happened? And was that diary real? We will check the records, one by one.
>
> ID: Jadi apa yang sebenarnya terjadi? Dan apakah catatan itu asli? Kita periksa dokumennya satu per satu.
**6.** anim: peta dengan 4 ikon: pintu, mantel, buku, ombak
> EN: We have an open question at a door, a coat left on its peg, a famous diary, and storm damage high above the sea.
>
> ID: Kita punya pertanyaan di sebuah pintu, mantel yang tertinggal di gantungan, catatan harian terkenal, dan kerusakan badai tinggi di atas laut.
**7.** anim: lensa pembesar di atas arsip
> EN: Some of these clues are real. At least 1 famous part of this story may not be what you think.
>
> ID: Sebagian petunjuk ini nyata. Setidaknya 1 bagian terkenal dari kisah ini mungkin tidak seperti yang Anda kira.
**8.** anim: 3 label VERIFIED / CLAIM / UNPROVEN
> EN: Watch the labels. VERIFIED means we have a record. CLAIM means someone says it. UNPROVEN means the proof is missing.
>
> ID: Perhatikan labelnya. TERBUKTI berarti ada catatan. KLAIM berarti ada yang menyatakannya. BELUM TERBUKTI berarti buktinya belum ada.
### Bab 2. Pulau di ujung Skotlandia
**9.** Blender `L011_globe` (template globe, 12 dtk): Globe dari Eropa turun ke Kepulauan Flannan di barat Lewis. Label: 3D RECONSTRUCTION
> EN: The Flannan Isles lie about 32 kilometres west of Lewis, off the north west coast of Scotland.
>
> ID: Kepulauan Flannan terletak sekitar 32 kilometer di barat Lewis, di lepas pantai barat laut Skotlandia.
**10.** Blender `L011_island` (template terrain, 12 dtk): Orbit siang hari: tebing Eilean Mòr, menara, kapel batu, burung laut. Label: 3D RECONSTRUCTION
> EN: The largest is Eilean Mor. It has steep cliffs, an old chapel to Saint Flannan, and the lighthouse near the top.
>
> ID: Yang terbesar adalah Eilean Mor. Ada tebing curam, kapel tua Santo Flannan, dan mercusuar di dekat puncaknya.
**11.** anim: potongan menara 23 m di samping rumah
> EN: The tower stands 23 metres tall. It was built between 1895 and 1899 for the Northern Lighthouse Board.
>
> ID: Menaranya setinggi 23 meter. Dibangun antara 1895 dan 1899 untuk Badan Mercusuar Utara.
**12.** anim: kalender, lampu pertama menyala 7 Desember 1899
> EN: Its lamp was first lit on 7 December 1899. So when our story happens, the station was only about a year old.
>
> ID: Lampunya pertama menyala 7 Desember 1899. Jadi saat kisah ini terjadi, stasiunnya baru berumur sekitar setahun.
**13.** anim: peta jalur kapal melewati pulau
> EN: Ships depended on that light. A keeper's job was simple to say and hard to do: keep it burning.
>
> ID: Kapal bergantung pada lampu itu. Tugas penjaga mudah diucapkan dan berat dijalankan: jaga agar tetap menyala.
**14.** anim: Dermaga barat: tangga batu, rel derek, ombak memukul di bawah
> EN: Supplies came by boat to landings cut below the cliffs. From there, a track and cranes carried them up.
>
> ID: Perbekalan datang dengan perahu ke dermaga di bawah tebing. Dari sana, rel dan derek mengangkutnya ke atas.
**15.** anim: lingkaran jarak dari Lewis, perahu kecil
> EN: On a map, the island is a tiny mark. For the men living there, it was a hard place to reach and to leave.
>
> ID: Di peta, pulau itu hanya titik kecil. Bagi penghuninya, tempat itu sulit dicapai dan sulit ditinggalkan.
**16.** anim: lampu bersinar di malam hari, kapal jauh
> EN: At night, the lamp told passing crews that a rocky island was out there in the dark.
>
> ID: Pada malam hari, lampu itu memberi tahu pelaut yang lewat bahwa ada pulau berbatu di kegelapan.
**17.** anim: ikon perahu dan derek
> EN: Nothing grew into a town here. The keepers depended on supplies that had to cross open water and climb the cliffs.
>
> ID: Tak ada kota di sini. Para penjaga bergantung pada perbekalan yang harus menyeberangi laut lepas dan naik tebing.
**18.** anim: diagram tinggi dermaga terhadap laut
> EN: Remember those landings. The official answer to this mystery begins down there.
>
> ID: Ingat dermaga itu. Jawaban resmi atas misteri ini berawal di bawah sana.
### Bab 3. Siapa 3 pria itu
**19.** Blender `L011_lamp` (template sea/flannan (BUTUH TEMPLATE BARU: flannan), 12 dtk): Ruang lampu malam; seorang penjaga dari belakang merawat lensa. Label: 3D RECONSTRUCTION
> EN: James Ducat was the Principal Keeper, the man in charge. Ducat had a wife and 4 children.
>
> ID: James Ducat adalah Penjaga Kepala, pemimpin di sana. Ducat punya istri dan 4 anak.
**20.** anim: kartu Marshall
> EN: Thomas Marshall was the Assistant Keeper. The records say Marshall was not married.
>
> ID: Thomas Marshall adalah Asisten Penjaga. Catatan menyebut Marshall belum menikah.
**21.** anim: kartu McArthur, tanda pengganti
> EN: Donald McArthur was an Occasional Keeper, a stand in. McArthur was covering for William Ross, who was on sick leave.
>
> ID: Donald McArthur adalah Penjaga Cadangan. McArthur menggantikan William Ross yang sedang cuti sakit.
**22.** anim: kartu keluarga, tanpa foto rekaan
> EN: McArthur also left a wife and 2 children, although the records have not firmly identified them.
>
> ID: McArthur juga meninggalkan istri dan 2 anak, meski catatan belum mengenali mereka secara pasti.
**23.** anim: Pagi: 3 siluet bekerja di menara, langit berawan, asap cerobong
> EN: Their days followed a routine: trim the lamp, fill the oil, clean the glass, write down the weather.
>
> ID: Hari mereka punya rutinitas: rapikan sumbu, isi minyak, bersihkan kaca, catat cuaca.
**24.** anim: daftar tugas harian
> EN: That work filled the day. A lamp that failed at night could put ships in danger, so the checks mattered.
>
> ID: Pekerjaan itu mengisi hari mereka. Lampu yang gagal di malam hari bisa membahayakan kapal, jadi pemeriksaan itu penting.
**25.** anim: 3 siluet dan tanda tanya
> EN: These men were not strangers to the official who later investigated. He knew all 3 of them well.
>
> ID: Mereka bukan orang asing bagi petugas yang kemudian menyelidiki. Ia mengenal ketiganya dengan baik.
**26.** anim: 3 ikon peran: kepala, asisten, cadangan
> EN: So there were 3 different roles: a man in charge, a regular assistant and a temporary stand in.
>
> ID: Jadi ada 3 peran berbeda: seorang pemimpin, seorang asisten tetap, dan seorang pengganti sementara.
**27.** anim: kalender kosong menuju 15 Desember
> EN: Nothing in those roles warns us of trouble. The mystery comes from what was left behind, and what was missing.
>
> ID: Tak ada dari peran itu yang memberi tanda bahaya. Misterinya datang dari apa yang tertinggal dan apa yang hilang.
**28.** anim: garis waktu Desember 1900
> EN: Keep that routine in mind. Their last notes tell us how far they got on their final morning.
>
> ID: Ingat rutinitas itu. Catatan terakhir mereka menunjukkan sampai di mana mereka pada pagi terakhir.
### Bab 4. Lampu padam
**29.** Blender `L011_steamer` (template sea/flannan (BUTUH TEMPLATE BARU: flannan), 12 dtk): Malam; kapal uap generik lewat, mercusuar gelap di kejauhan. Label: 3D RECONSTRUCTION
> EN: Around midnight on 15 December 1900, a passing steamer saw no light from the tower.
>
> ID: Sekitar tengah malam 15 Desember 1900, sebuah kapal uap lewat dan tidak melihat cahaya dari menara.
**30.** anim: pesan berhenti di pelabuhan, tanda silang
> EN: But that report did not reach the lighthouse officials. So for days, nothing happened.
>
> ID: Namun laporan itu tidak sampai ke pengelola mercusuar. Jadi selama berhari-hari, tak ada yang terjadi.
**31.** anim: kalender 20 Desember dicoret oleh badai
> EN: The relief boat was due on 20 December. Bad weather kept it in harbour.
>
> ID: Kapal pengganti dijadwalkan 20 Desember. Cuaca buruk menahannya di pelabuhan.
**32.** Blender `L011_hesperus` (template sea/flannan (BUTUH TEMPLATE BARU: flannan), 12 dtk): Kapal tender Hesperus di laut kasar mendekat; bendera tidak ada di tiang pulau. Label: 3D RECONSTRUCTION
> EN: The tender Hesperus finally arrived on 26 December. Nobody greeted it, and no keeper waited at the landing.
>
> ID: Kapal tender Hesperus akhirnya tiba 26 Desember. Tak ada sambutan, dan tak ada penjaga menunggu di dermaga.
**33.** anim: Moore naik, peta jalur di pulau
> EN: The relief keeper was sent ashore to find out why.
>
> ID: Penjaga pengganti dikirim ke darat untuk mencari tahu.
**34.** Blender `L011_inside` (template sea/flannan (BUTUH TEMPLATE BARU: flannan), 12 dtk): Interior: lampu terisi, lensa bersih, dapur rapi, gantungan mantel. Label: 3D RECONSTRUCTION
> EN: Inside, Moore found something odd. The lamps were trimmed and ready, the lens was clean, and the kitchen was tidy.
>
> ID: Di dalam, Moore menemukan hal janggal. Lampu sudah siap, lensa bersih, dan dapur rapi.
**35.** anim: 2 set pakaian luar hilang, 1 mantel tergantung
> EN: But 2 sets of outdoor clothing were gone. McArthur's coat was still on its peg.
>
> ID: Tetapi 2 set pakaian luar hilang. Mantel McArthur masih tergantung di gantungannya.
**36.** anim: sepatu bot dan jas hujan
> EN: The head keeper had taken sea boots and a waterproof. Marshall had taken sea boots and oilskins.
>
> ID: Penjaga kepala membawa sepatu bot laut dan jas hujan. Marshall membawa sepatu bot dan pakaian tahan air.
**37.** anim: timeline 15 sampai 26 Desember, hari menyala satu per satu
> EN: Count the gap. The light was seen dark on 15 December. Help did not land until 26 December.
>
> ID: Hitung jaraknya. Lampu terlihat padam 15 Desember. Bantuan baru mendarat 26 Desember.
**38.** anim: papan pertanyaan, tapak kaki memudar
> EN: By then, 11 days had passed since the dark lamp was seen. The trail was already cold.
>
> ID: Saat itu, sudah 11 hari sejak lampu padam terlihat. Jejaknya sudah dingin.
**39.** anim: denah stasiun dengan jejak pencarian
> EN: The relief keeper reported that the station was deserted. A search of a small island does not offer many hiding places.
>
> ID: Penjaga pengganti melaporkan stasiun itu kosong. Pulau sekecil itu tidak menyediakan banyak tempat bersembunyi.
**40.** anim: pertanyaan di pintu
> EN: Moore said men wore that gear only to go down to the landings. So why would McArthur leave without a coat?
>
> ID: Menurut Moore, perlengkapan itu hanya dipakai untuk turun ke dermaga. Lalu mengapa McArthur keluar tanpa mantel?
### Bab 5. Cerita liar
**41.** anim: koran lama generik, cap CLAIM
> EN: With no bodies and no witness, people filled the gap. CLAIM: a sea serpent carried the men away.
>
> ID: Tanpa jenazah dan saksi, orang mengisi kekosongan itu. KLAIM: ular laut membawa mereka.
**42.** Blender `L011_spy` (template sea/flannan (BUTUH TEMPLATE BARU: flannan), 12 dtk): Kapal gelap tanpa tanda di kabut; siluet di tebing memudar. Label: 3D RECONSTRUCTION
> EN: Another claim said foreign spies took them. Another spoke of a boat full of ghosts.
>
> ID: Klaim lain menyebut mata-mata asing menculik mereka. Ada juga yang menyebut perahu berisi hantu.
**43.** anim: timbangan bukti kosong
> EN: None of these comes with a record, a witness or an object. We mark them UNPROVEN.
>
> ID: Tak satu pun punya catatan, saksi, atau benda. Kita tandai BELUM TERBUKTI.
**44.** anim: 2 siluet berhadapan, label CLAIM
> EN: A darker idea stayed longer: a fight at the cliff edge, or one keeper killing the others.
>
> ID: Gagasan yang lebih kelam bertahan lebih lama: perkelahian di tepi tebing, atau seorang penjaga membunuh yang lain.
**45.** anim: timbangan, sisi bukti kosong
> EN: McArthur has been described as quick tempered. But a temper is not evidence, and no evidence of a killing has been found.
>
> ID: McArthur pernah digambarkan cepat marah. Tetapi watak bukan bukti, dan bukti pembunuhan tidak ditemukan.
**46.** anim: halaman puisi 1912
> EN: In 1912 a poet named Wilfrid Gibson wrote about an untouched meal and a toppled chair.
>
> ID: Tahun 1912, penyair Wilfrid Gibson menulis tentang makanan tak tersentuh dan kursi terguling.
**47.** anim: Meja makan dengan kursi terguling yang memudar menjadi dapur rapi
> EN: It is a powerful picture. But the station records do not support it. The kitchen had been tidied.
>
> ID: Gambarannya kuat. Tetapi catatan stasiun tidak mendukungnya. Dapurnya sudah dirapikan.
**48.** anim: 3 ikon klaim dengan cap
> EN: Stories grow fastest where facts run out. An empty station gave people plenty of room to invent.
>
> ID: Cerita tumbuh paling cepat saat fakta habis. Stasiun yang kosong memberi banyak ruang untuk mengarang.
**49.** anim: kertas koran menumpuk
> EN: That does not make every idea false. It means each one needs proof before we accept it.
>
> ID: Itu bukan berarti semua gagasan salah. Artinya tiap gagasan harus menunjukkan bukti sebelum kita terima.
**50.** anim: tiga pintu tertutup
> EN: Let us test the ideas one at a time, starting with what each would need in order to be true.
>
> ID: Mari uji gagasannya satu per satu, mulai dari apa yang harus ada supaya tiap gagasan benar.
**51.** anim: kapal asing butuh saksi, cap UNPROVEN
> EN: A foreign ship would need a sighting, a landing or a motive on record. We have found none.
>
> ID: Kapal asing butuh catatan penampakan, pendaratan, atau motif. Kami tidak menemukannya.
**52.** anim: buku catatan muncul lagi
> EN: And that brings us back to the diary, the most famous clue of all.
>
> ID: Dan itu membawa kita kembali ke catatan harian, petunjuk yang paling terkenal.
### Bab 6. Catatan harian yang terkenal
**53.** anim: buku, kalimat diringkas, cap CLAIM
> EN: The popular version runs from 12 to 15 December. It describes an awful storm, low spirits and praying.
>
> ID: Versi populernya berjalan dari 12 sampai 15 Desember. Isinya badai mengerikan, semangat merosot, dan doa.
**54.** anim: kuis 'Quick guess', 3 detik
> EN: Quick guess. Did these entries come from the keepers, or from someone writing later? Decide now.
>
> ID: Tebak cepat. Apakah catatan ini dari para penjaga, atau dari orang yang menulis belakangan? Putuskan sekarang.
**55.** anim: garis waktu 1900 ke 1965
> EN: Research by the Skeptoid podcast found their first confirmed print appearance in 1965, by author Vincent Gaddis.
>
> ID: Riset podcast Skeptoid menemukan kemunculan cetak pertama yang terkonfirmasi pada 1965, lewat penulis Vincent Gaddis.
**56.** anim: nama Mike Dash, arsip
> EN: Writer Mike Dash investigated the story and found no evidence those entries ever existed.
>
> ID: Penulis Mike Dash menelusuri kisah ini dan tidak menemukan bukti catatan itu pernah ada.
**57.** Blender `L011_logbook` (template sea/flannan (BUTUH TEMPLATE BARU: flannan), 12 dtk): Close-up buku log di meja, cahaya lampu minyak, halaman tanpa tulisan yang terbaca. Label: 3D RECONSTRUCTION
> EN: The records say the real log ends earlier. Its last full entries were for 13 December.
>
> ID: Menurut arsip, catatan asli berakhir lebih awal. Isian lengkap terakhirnya untuk 13 Desember.
**58.** anim: papan tulis batu 14-15 Desember
> EN: Notes for 14 and 15 December were on a slate, waiting to be copied into the book.
>
> ID: Catatan 14 dan 15 Desember ada di papan tulis batu, menunggu disalin ke buku.
**59.** Blender `L011_slate` (template sea/flannan (BUTUH TEMPLATE BARU: flannan), 12 dtk): Papan batu dengan kapur; tangan menulis, jam pagi, menara di jendela. Label: 3D RECONSTRUCTION
> EN: On the slate: the lamp was cleaned. The fountain full. Blinds on the windows. Calm, ordinary work.
>
> ID: Di papan itu: lampu sudah dibersihkan. Wadah minyak penuh. Tirai di jendela. Pekerjaan biasa yang tenang.
**60.** anim: jam 9 pagi berdetak
> EN: The slate even held the readings for 9 in the morning on 15 December. Then the notes stop.
>
> ID: Papan itu bahkan memuat angka pengamatan pukul 9 pagi, 15 Desember. Lalu catatannya berhenti.
**61.** anim: 2 halaman dibandingkan, satu kosong satu penuh
> EN: There is also a handwriting problem. The popular entries are credited to Marshall, the Assistant Keeper.
>
> ID: Ada juga masalah tulisan tangan. Isian populer itu disebut berasal dari Marshall, Asisten Penjaga.
**62.** anim: tanda tangan Ducat, label VERIFIED
> EN: Yet Moore's report shows the real logbook was written in Ducat's hand. That does not fit the popular tale.
>
> ID: Padahal laporan Moore menunjukkan buku log asli ditulis tangan Ducat. Itu tidak cocok dengan kisah populernya.
**63.** anim: salinan berulang di banyak situs
> EN: Even so, the dramatic entries are still repeated widely, which is why you may have heard them.
>
> ID: Meski begitu, isian dramatis itu masih sering diulang, mungkin karena itu Anda pernah mendengarnya.
**64.** anim: rantai sumber dari 1965 mundur ke 1900
> EN: A source is strong when it was written close to the event. A story printed 65 years later needs extra care.
>
> ID: Sumber itu kuat bila ditulis dekat dengan kejadiannya. Cerita yang dicetak 65 tahun kemudian perlu ekstra hati-hati.
**65.** anim: cap VERIFIED / CLAIM
> EN: So the dramatic diary is a CLAIM that fails the test. The quiet slate is VERIFIED.
>
> ID: Jadi catatan dramatis itu KLAIM yang tidak lolos uji. Papan batu yang tenang itu TERBUKTI.
### Bab 7. Apa yang ditemukan di bawah tebing
**66.** anim: potret simbolis laporan 8 Januari 1901
> EN: Robert Muirhead, a Superintendent at the Board, came to investigate. Muirhead's report is dated 8 January 1901.
>
> ID: Robert Muirhead, pengawas dari Badan Mercusuar, datang menyelidiki. Laporan Muirhead bertanggal 8 Januari 1901.
**67.** Blender `L011_damage` (template sea/flannan (BUTUH TEMPLATE BARU: flannan), 12 dtk): Dermaga barat: pagar besi melengkung, tali berserakan. Label: 3D RECONSTRUCTION
> EN: Near the west landing, iron railings were pushed out of place and twisted.
>
> ID: Di dekat dermaga barat, pagar besi terdorong dari tempatnya dan melintir.
**68.** anim: batu 1 ton dibanding mobil
> EN: A block of stone weighing more than 1 tonne had been moved from higher up.
>
> ID: Sebongkah batu seberat lebih dari 1 ton telah tergeser dari posisi di atas.
**69.** anim: Kamera naik 33 m dari permukaan laut ke pelampung yang hilang
> EN: About 33 metres above the sea, a life buoy had been torn from its ropes.
>
> ID: Sekitar 33 meter di atas laut, sebuah pelampung tercabik dari talinya.
**70.** anim: kotak tali, rak batu
> EN: A box of landing ropes, stored at about the same height, had been washed away.
>
> ID: Sekotak tali dermaga, disimpan di ketinggian yang hampir sama, hanyut.
**71.** anim: gedung 10 lantai di samping tebing
> EN: Imagine water reaching as high as a building of about 10 floors.
>
> ID: Bayangkan air mencapai setinggi gedung sekitar 10 lantai.
**72.** Blender `L011_wave` (template sea/flannan (BUTUH TEMPLATE BARU: flannan), 12 dtk): Ombak raksasa naik ke tebing menuju 2 sosok jauh dari belakang; potong sebelum benturan. Label: 3D RECONSTRUCTION
> EN: The investigator concluded that the men went down and were swept into the sea by a large, unexpected wave.
>
> ID: Penyelidik menyimpulkan para pria itu turun, lalu tersapu ke laut oleh ombak besar yang tak terduga.
**73.** anim: Marshall, denda 5 shilling, label REPORTED
> EN: One more detail is reported: Marshall had earlier been fined 5 shillings when equipment was washed away.
>
> ID: Ada satu detail lagi: Marshall dikabarkan pernah didenda 5 shilling saat peralatan hanyut.
**74.** anim: kuis kedua, 3 detik
> EN: Quick quiz. If a rope box is gone from that height, what could have reached it? Think before we answer.
>
> ID: Kuis cepat. Jika kotak tali di ketinggian itu hilang, apa yang bisa menjangkaunya? Pikirkan dulu.
**75.** anim: penampang laut dan tebing
> EN: A large wave that hits a steep shore can run up the rock, far above the normal water line.
>
> ID: Ombak besar yang menghantam pantai curam bisa memanjat batu, jauh di atas garis air biasa.
**76.** anim: diagram 2 pria di dermaga
> EN: The investigator also thought Ducat and Marshall had gone to secure equipment, and that McArthur may have gone looking.
>
> ID: Penyelidik juga menduga Ducat dan Marshall pergi mengamankan peralatan, dan McArthur mungkin pergi mencari.
**77.** anim: label CLAIM pada skema
> EN: Notice the difference. Damage is a fact we can point to. The exact steps of 3 men are a reconstruction.
>
> ID: Perhatikan bedanya. Kerusakan adalah fakta yang bisa ditunjuk. Langkah persis 3 pria itu adalah rekonstruksi.
**78.** anim: tanda tanya di kotak tali, label UNPROVEN
> EN: That could explain a rush to save the gear. It is a reasonable idea, but UNPROVEN.
>
> ID: Itu bisa menjelaskan mengapa mereka bergegas menyelamatkan peralatan. Masuk akal, tetapi BELUM TERBUKTI.
### Bab 8. Yang belum terjawab
**79.** anim: peta dermaga, 3 jalur
> EN: The wave explains a lot, but not everything. Nobody saw it, and the exact hour is unknown.
>
> ID: Teori ombak menjelaskan banyak hal, tetapi tidak semua. Tak ada yang melihatnya, dan jam pastinya tidak diketahui.
**80.** anim: kalender dengan tanda badai ganda
> EN: Accounts also differ on when the storm damage happened. It shows what this sea can do, not the exact minute.
>
> ID: Sumber juga berbeda soal kapan kerusakan badai terjadi. Itu menunjukkan kekuatan laut, bukan menit kejadiannya.
**81.** Blender `L011_coat` (template sea/flannan (BUTUH TEMPLATE BARU: flannan), 12 dtk): Mantel di gantungan, pintu terbuka, langkah menuju tangga, dari belakang. Label: 3D RECONSTRUCTION
> EN: One idea: McArthur saw danger, ran out without a coat to warn the others, and was taken too. UNPROVEN.
>
> ID: Satu gagasan: McArthur melihat bahaya, lari tanpa mantel untuk memperingatkan, lalu ikut terseret. BELUM TERBUKTI.
**82.** anim: register kematian, 'probably drowning'
> EN: The death register gives a careful phrase: probably drowning.
>
> ID: Register kematian memakai ungkapan hati-hati: kemungkinan tenggelam.
**83.** anim: 1971 otomatis, lampu tanpa penjaga
> EN: The light still shines. Since 1971 it has run by itself, with no keepers living there.
>
> ID: Lampunya masih menyala. Sejak 1971 ia bekerja otomatis, tanpa penjaga yang tinggal di sana.
**84.** Blender `L011_outro` (template sea/flannan (BUTUH TEMPLATE BARU: flannan), 12 dtk): Senja; menara menyala, kamera naik menjauh sampai pulau jadi titik. Label: 3D RECONSTRUCTION
> EN: Our verdict: no serpent, no spies, no proven crime. Most likely the sea took them, though no one saw it.
>
> ID: Kesimpulan kita: tanpa ular laut, mata-mata, atau kejahatan terbukti. Kemungkinan besar laut merenggut mereka, meski tak ada saksi.
**85.** anim: rekap 3 label
> EN: VERIFIED: 3 men, a dark lamp, damaged landings. CLAIM: a dramatic diary. UNPROVEN: exactly how they died.
>
> ID: TERBUKTI: 3 pria, lampu padam, dermaga rusak. KLAIM: catatan dramatis. BELUM TERBUKTI: cara persis mereka meninggal.
**86.** anim: 2 kartu: bukti mendukung, bukti kurang
> EN: For the wave: damaged landings, missing outdoor gear, and an investigator who knew the station.
>
> ID: Yang mendukung ombak: dermaga rusak, pakaian luar hilang, dan penyelidik yang mengenal stasiun itu.
**87.** anim: kartu celah
> EN: Against certainty: no witness, no bodies, and a coat that still needs explaining.
>
> ID: Yang menghalangi kepastian: tak ada saksi, tak ada jenazah, dan mantel yang masih perlu dijelaskan.
**88.** anim: penonton diajak menimbang
> EN: Now you have the same clues. Which explanation do you find strongest, and what would change your mind?
>
> ID: Sekarang Anda punya petunjuk yang sama. Penjelasan mana yang paling kuat, dan apa yang bisa mengubah pendapat Anda?
**89.** anim: kartu ajakan + tautan Joyita
> EN: Next, watch the Joyita, a ship found with nobody on board. Subscribe for more cases where the records surprise us.
>
> ID: Berikutnya, tonton Joyita, kapal yang ditemukan tanpa seorang pun. Berlangganan untuk kasus lain yang arsipnya mengejutkan.
### Tambahan saat produksi (agar durasi 10-12 menit; uji pertama 546,8 dtk)
> EN: Each of them points in a different direction. To be fair, we will test them all against what was written down.
>
> ID: Masing-masing menunjuk ke arah berbeda. Agar adil, semuanya kita uji dengan apa yang tertulis.

> EN: That is why the weather mattered so much. A rough sea could delay the boat and leave the station waiting.
>
> ID: Karena itu cuaca sangat penting. Laut yang ganas bisa menunda kapal dan membuat stasiun menunggu.

> EN: From the water, the island looked as it always did. Only the silence at the top told them something was wrong.
>
> ID: Dari laut, pulau itu tampak seperti biasa. Hanya keheningan di puncak yang memberi tanda ada yang salah.

> EN: That single question matters. A good explanation has to account for the coat, not just the storm damage.
>
> ID: Satu pertanyaan itu penting. Penjelasan yang baik harus bisa menjelaskan mantel, bukan hanya kerusakan badai.

> EN: This is how legends grow. A poem adds a detail, people repeat it, and soon it sounds like a record.
>
> ID: Begitulah legenda tumbuh. Puisi menambah satu detail, orang mengulanginya, lalu terdengar seperti catatan.

> EN: That gives us a useful marker. On that morning, the ordinary work of the station was still being done.
>
> ID: Itu memberi penanda yang berguna. Pada pagi itu, pekerjaan rutin stasiun masih dikerjakan.

> EN: That is far above where most people would expect the sea to reach, even on a very rough day.
>
> ID: Itu jauh di atas batas yang biasanya orang kira bisa dicapai laut, bahkan di hari yang sangat ganas.

> EN: So we keep the damage as a warning about the place, and we leave the exact timing open.
>
> ID: Jadi kerusakan itu kita anggap peringatan tentang tempat tersebut, dan waktu persisnya kita biarkan terbuka.

> EN: The landing, the slate and the coat remain the clues worth remembering, more than any dramatic diary.
>
> ID: Dermaga, papan batu, dan mantel tetap petunjuk yang layak diingat, lebih daripada catatan dramatis mana pun.

## STEP 4 — Prompt visual sinematik
Lensa 24-35 mm, Atlantik musim dingin abu-biru, awan rendah, buih putih, 1 sumber cahaya hangat (lampu). Orang hanya dari belakang atau jauh, tanpa wajah, tanpa jenazah. Label "3D reconstruction". Terasa nyata lewat cuaca, skala tebing, dan benda kecil (mantel, papan batu). Tool: Blender di GitHub Actions dan animasi mapwise (gratis). Foto/arsip asli hanya setelah lisensi tiap berkas dicek. Tanpa vidIQ, tanpa tool berbayar.

| Id | Shot | Alternatif dengan template yang ada |
|---|---|---|
| L011_arrival | tebing dari air, kamera maju pelan, fajar dingin | `terrain` Eilean Mòr dari ketinggian rendah |
| L011_door | dari belakang Moore, pintu membuka ke gelap | anim denah stasiun |
| L011_globe | globe turun ke barat Lewis | - |
| L011_island | orbit siang, menara di sepertiga tengah | `sea` `rockall` dengan `rock` sebagai pengganti (label ilustrasi) |
| L011_lamp | lensa berputar, cahaya hangat, orang dari belakang | anim potongan lensa |
| L011_steamer | siluet kapal, pulau tanpa cahaya, bulan tertutup awan | `sea` `schooner`/`drifter` di malam hari |
| L011_hesperus | haluan memecah ombak menuju tebing | `sea` `drifter` |
| L011_inside | dolly lambat di dapur rapi, 1 mantel | anim kartu benda |
| L011_spy | kapal gelap dalam kabut, memudar | `sea` `schooner` berkabut |
| L011_logbook | close-up buku dan lampu minyak, halaman tak terbaca | `engine` `bridge` (meja) atau anim arsip |
| L011_slate | papan batu dan kapur, cahaya pagi | anim papan batu |
| L011_damage | pagar melengkung, buih menyapu | `sea` `rockall` buih dan puing |
| L011_wave | dinding air naik ke tebing; potong sebelum benturan, tanpa korban terlihat | `sea` `rockall` `hits` |
| L011_coat | mantel di gantungan, pintu terbuka ke angin | anim |
| L011_outro | naik menjauh, lampu menyala | `globe` zoom keluar |

## STEP 5 — Footage
RENCANA, belum dikerjakan. Template `flannan` dibuat dulu, lalu render lewat `blender-render`. Sisanya peta Natural Earth dan animasi buatan sendiri.

## STEP 6 — Narasi & subtitle
RENCANA, belum dikerjakan. Kokoro af_heart, sekitar 150 kata/menit. Inggris di atas, Indonesia di bawah, plus SRT EN dan ID.

## STEP 7 — Edit & sinkron audio
RENCANA, belum dikerjakan. Angin dan ombak di pembuka, detak jam saat di dalam stasiun, hening sebelum jawaban kuis, whoosh antarbab.

## STEP 8 — Render
RENCANA, belum dikerjakan. Panjang 16:9. Dua Short 9:16 (20-27 dtk), tanpa ajakan subscribe di narasi. Klip dan sampul kedua Short berbeda dan tidak memakai klip Short lain.

### Short 1 (0047): "The Lighthouse Was Dark. Where Were They?"
Sampul: ombak menghantam tebing di bawah menara gelap (sudah bergerak). Klip: L011_wave, L011_arrival, L011_door, L011_inside (versi tegak).
> EN: A lighthouse went dark on a lonely island. 3 men were supposed to be inside. A relief keeper climbed up and found the door closed. The beds were unmade. The clock had run down. 2 sets of storm gear were gone, but 1 coat still hung there. So why would a man go out into that weather without it?
>
> ID: Sebuah mercusuar padam di pulau terpencil. 3 pria seharusnya ada di dalamnya. Seorang penjaga pengganti naik dan mendapati pintu tertutup. Ranjang belum dirapikan. Jamnya sudah mati. 2 set perlengkapan badai hilang, tetapi 1 mantel masih tergantung. Jadi mengapa ada yang keluar ke cuaca itu tanpa mantel?

### Short 2 (0048): "Did the Keepers Really Write This Diary?"
Sampul: buku log terbuka di bawah lampu, halaman bergetar oleh angin. Klip: L011_logbook, L011_slate, L011_damage, L011_lamp (versi tegak).
> EN: This diary is said to hold the last words of 3 vanished men. It tells of a fierce storm, fear and prayer. But the station records show something very different. A plain slate held their final notes: the lamp was cleaned and the oil was full. So who really wrote the famous diary?
>
> ID: Catatan harian ini disebut memuat kata-kata terakhir 3 pria yang hilang. Isinya badai ganas, ketakutan, dan doa. Tetapi arsip stasiun menunjukkan hal yang sangat berbeda. Papan batu sederhana memuat catatan terakhir mereka: lampu sudah dibersihkan dan minyak penuh. Jadi siapa sebenarnya yang menulis catatan terkenal itu?

## STEP 9 — QC
Uji build 2 Jan 2027 (run 53211207398, test_only): QC otomatis 37/37 lolos, 0 peringatan, durasi 614 dtk, 15 klip Blender lolos QC. Cek visual: 10 frame contoh; audio belum didengar orang. Cek sebelum REVIEW (arahan-penulis.md):
- [x] Judul bisa dipahami orang asing. [x] Tokoh bernama di 15 dtk pertama (James Ducat, Joseph Moore). [x] Kalimat pertama membayar judul (penjaga hilang).
- [x] Tiap bab ditutup dengan celah atau pengantar bab berikutnya. [x] Klaim disajikan adil lalu diuji.
- [ ] Angka dan kutipan dibuka lewat alat baca web; cek kata demi kata masih wajib saat spec.
- [x] Naskah dibaca ulang; jumlah kata di rentang 1.550-1.750.

## STEP 10 — Paket YouTube
Judul: **3 Keepers Vanished. Was Their Last Diary Real?** (46 karakter). Cadangan: "A Lighthouse Went Dark. 3 Men Were Gone.", "Their Lighthouse Was Empty. What Happened?". Dipertimbangkan: "3 Men Vanished From a Tiny Island. Where Did They Go?", "The Famous Last Diary That May Never Have Existed".
Deskripsi: "In December 1900, 3 lighthouse keepers vanished from a tiny Scottish island. We check the records, the famous diary and the damaged landing to see what can really be known." Sumber dicantumkan.
Thumbnail: mercusuar gelap di atas tebing, ombak raksasa, teks "NOBODY HOME" (strategy/creative.md "Gambar awal").
Tag: flannan isles, eilean mor, lighthouse keepers, unsolved mystery, scotland history, 1900, maritime mystery, documentary.
