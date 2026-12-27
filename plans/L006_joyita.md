# Rencana produksi L006_joyita
Status: SIAP PRODUKSI   <!-- disetujui Alfath 2026-12-24 11:57 WIB lewat kartu keputusan -->
Izin tayang: 2026-12-25   <!-- Alfath menonton video uji dan memilih "Setuju, tayangkan 1 Jan" 25 Des 06:45 WIB -->
Jadwal tayang: 2027-01-01T00:00:00Z   <!-- 1 Jan 07:00 WIB, disetujui Alfath -->
Pengganti: 27 Des Alfath memilih versi bermusik ("no 3 ya, versi yang ada musiknya aja"); unggahan lama (Z9K5VqwpiGI) dicatat sebagai L006_joyita_lama
Siklus: 2026-12-24
Riwayat: IDEA 2026-12-23, RESEARCH, SCRIPT READY, REVIEW 2026-12-24 (WIB), SIAP PRODUKSI 2026-12-24 (WIB), uji render lolos QC 2026-12-24

Video ke-2 dari 3 video panjang yang diminta Alfath 23 Des (semua kalangan, pesaing kecil). Durasi target 10-12 menit (sekitar 1.600 kata Inggris, 9 bab).
Jadwal (tim/README.md, baris L006): rencana disetujui paling lambat 27 Des, video 1 Jan 07:00 WIB (izin tayang paling lambat 31 Des 21:00), 2 Short 2 dan 3 Jan.

**Judul (dipilih):** Their Boat Stayed Afloat. All 25 People Were Gone.
**Inti:** kapal MV Joyita ditemukan miring dan kosong di Pasifik tahun 1955. Kita uji rumor (Jepang, kapal selam Soviet, bajak laut, asuransi) melawan bukti di kapal.
**Data pesaing (rencana/pesaing-3-video-panjang_data.md):** 27 video bertema Joyita, 2 tembus 100 ribu views. Kita pakai sudut "bukti vs rumor", bukan meniru judul mereka.

## STEP 1 — Riset & verifikasi fakta
Dicek 24 Des 2026. Halaman dibaca lewat alat baca web (bukan unduhan langsung), jadi frasa Wikipedia wajib dicek ulang oleh QC saat spec dibuat.

| Fakta | Nilai | Sumber |
|---|---|---|
| Dibuat, pemilik awal | 1931, Los Angeles, yacht untuk Roland West, dinamai untuk Jewel Carmen | en.wikipedia.org/wiki/MV_Joyita |
| Dinas perang | kapal patroli YP-108 AL Amerika | sama |
| Ukuran, lapisan | 69 kaki (21 m), kayu, "640 cubic feet (18 m3) of cork lining her holds" | sama |
| Pemilik/penyewa | Dr Katharine Luomala, disewa Kapten Thomas "Dusty" Miller, 41 | sama; explorersweb.com/exploration-mysteries-mv-joyita |
| Berangkat | "About 5:00 AM on 3 October 1955", satu mesin, kopling kiri rusak | Wikipedia |
| Orang di atas | "sixteen crew members and nine passengers" (25) | Wikipedia |
| Jarak | "about 270 miles (430 km)" ke Tokelau, perkiraan 2 hari | Wikipedia; matauala.org.nz/joyita-unsolved-mystery |
| Pencarian | RNZAF 6-12 Okt, hampir 100.000 mil persegi (±260.000 km²) | Wikipedia |
| Ketua pencarian tak bisa menjelaskan | Press 21 Okt 1955 (Wing Commander R. K. Walker) | paperspast.natlib.govt.nz/newspapers/CHP19551021.2.50 (primer) |
| Ditemukan | 10 Nov, kapal Tuvalu (Gerald Douglas), utara Vanua Levu, "more than 600 miles (970 km)" dari jalur | Wikipedia |
| Kondisi | flying bridge hancur, anjungan rusak, tenda kanvas, matras di mesin, pompa bantu tak tersambung, teritip tinggi di sisi kiri | Wikipedia; matauala |
| Barang | hilang: logbook, sekstan, kronometer, senjata, sekoci, 3 rakit Carley, ±4 ton muatan; ada: tas dokter berisi stetoskop, pisau bedah, perban berdarah | Wikipedia |
| Radio | disetel 2182 kHz; "a break was found in the cable between the set and the aerial", dicat, jangkauan ±2 mil | Wikipedia |
| Jam | jam listrik berhenti 10.25 malam | Wikipedia |
| Penyebab banjir | pipa pendingin mesin kiri keropos (galvanik); pompa tanpa saringan tersumbat | Wikipedia |
| Inquiry | Apia, Februari 1956 (diumumkan di Press 25 Jan 1956: CHP19560125.2.103, primer); kapal kurang terawat; Miller disalahkan (satu mesin, radio, sekoci); nasib "inexplicable on the evidence submitted at the inquiry" | Wikipedia; paperspast |
| Rumor Jepang | Fiji Times & Herald mengutip "impeccable source"; pisau "Made in Japan" diuji negatif | Wikipedia; futilitycloset.com/2005/09/05/mv-joyita |
| Rumor lain | kapal selam Soviet, bajak laut, asuransi (tak ada katup dasar terbuka) | Wikipedia |
| Teori | Robin Maugham, The Joyita Mystery (1962): pemberontakan lalu meninggalkan kapal; Kapten S.B. Brown: Miller takkan meninggalkan kapal hidup-hidup | Wikipedia; matauala |
| Sesudahnya | dijual lelang Juli 1956; kandas Jan 1957 (Press 17 Jan 1957: CHP19570117.2.33, primer); kemudian terdampar; perangko Samoa 1975; peringatan 2012 | Wikipedia; paperspast; matauala |

Belum dibuka: laporan resmi komisi penyelidik. Dibaca hanya ringkasannya lewat sumber sekunder. Di spec: klaim "tidak ada bandara" dibuang; jarak Jakarta-Denpasar dicek 963 km (geodesik WGS84). Narasi di spec (scripts/approved/L006_joyita.yaml) sedikit disesuaikan dari naskah ini agar lolos QC angka.

## STEP 2 — Naskah dokumenter
Narasi EN + ID per adegan. Label di layar: VERIFIED, CLAIM, UNPROVEN. Saat spec dibuat, semua angka jadi {placeholder} fakta (QC menolak angka berbentuk kata).


### Bab 1. Kail: kapal tanpa orang

**1.** Blender `L006_drift`: kapal miring di laut, tak ada orang. Label 3D reconstruction

> EN: Captain Dusty Miller's boat is still floating. But Miller and the other 24 people on board are gone.
>
> ID: Kapal Kapten Dusty Miller masih terapung. Tapi Miller dan 24 orang lain di atasnya sudah hilang.

**2.** Blender `L006_night`: malam, lampu kapal menyala, dek kosong. Label 3D reconstruction

> EN: The lights are switched on. The radio is set to the channel for ships in trouble.
>
> ID: Lampu-lampunya dalam posisi menyala. Radionya disetel ke saluran untuk kapal dalam bahaya.

**3.** Kartu dokumen: daftar barang hilang. Label VERIFIED

> EN: The logbook is missing. So are the life rafts, the small boat and the captain's guns.
>
> ID: Buku catatan kapal hilang. Rakit penyelamat, sekoci, dan senjata kapten juga hilang.

**4.** Anim peta Pasifik dengan tanda tanya

> EN: People blamed pirates, a submarine, even Japanese fishermen. So what really happened on the Joyita?
>
> ID: Orang menuduh bajak laut, kapal selam, bahkan nelayan Jepang. Jadi apa yang sebenarnya terjadi di Joyita?

**5.** Judul di atas laut

> EN: We will check the clues one by one, and end with what the evidence can and cannot prove.
>
> ID: Kita periksa petunjuknya satu per satu, lalu lihat apa yang bisa dan tidak bisa dibuktikan.

**6.** Kartu: tiga pertanyaan

> EN: Keep 3 questions in mind. Why was she empty? Why did she not sink? And why did nobody call for help?
>
> ID: Ingat 3 pertanyaan. Kenapa ia kosong? Kenapa ia tidak tenggelam? Dan kenapa tak ada yang minta tolong?


### Bab 2. Kapten dan kapalnya

**7.** Foto/arsip atau kartu: 1931 Los Angeles. Label VERIFIED

> EN: The Joyita began life in comfort. She was built in Los Angeles in 1931 as a luxury yacht.
>
> ID: Joyita memulai hidupnya dalam kemewahan. Ia dibuat di Los Angeles tahun 1931 sebagai yacht.

**8.** Anim peta Amerika ke Pasifik. Label VERIFIED

> EN: A film director, Roland West, named her after his wife, the actress Jewel Carmen. Joyita means little jewel.
>
> ID: Sutradara Roland West menamainya untuk istrinya, aktris Jewel Carmen. Joyita berarti permata kecil.

**9.** Kartu garis waktu. Label VERIFIED

> EN: In the Second World War, the US Navy used her as a patrol boat.
>
> ID: Saat Perang Dunia II, Angkatan Laut Amerika memakainya sebagai kapal patroli.

**10.** Kartu ukuran: 21 meter. Label VERIFIED

> EN: She was about 21 meters long, made of wood. Her holds were lined with cork.
>
> ID: Panjangnya sekitar 21 meter, dari kayu. Ruang muatnya dilapisi gabus.

**11.** Anim diagram: lapisan gabus. Label VERIFIED

> EN: Cork floats. That lining made the boat extremely hard to sink, even when water got in.
>
> ID: Gabus mengapung. Lapisan itu membuat kapal sangat sulit tenggelam, bahkan saat air masuk.

**12.** Anim kuis: apa yang terjadi kalau kapal bocor?

> EN: Quick guess: if a boat like this fills with water, does it go straight down? Hold that answer.
>
> ID: Tebak cepat: kalau kapal seperti ini kemasukan air, apakah langsung tenggelam? Simpan jawabanmu.

**13.** Anim peta Samoa. Label VERIFIED

> EN: By 1955, she worked in Samoa. A scholar named Katharine Luomala owned her, and Miller chartered her.
>
> ID: Tahun 1955 ia bekerja di Samoa. Pemiliknya peneliti Katharine Luomala, dan Miller menyewanya.

**14.** Kartu: utang. Label VERIFIED

> EN: Miller was 41, British, and short of money. A string of failed fishing trips had left him deep in debt.
>
> ID: Miller berusia 41 tahun, orang Inggris, dan kekurangan uang. Perjalanan ikan yang gagal membuatnya berutang besar.

**15.** Anim peta rute charter. Label VERIFIED

> EN: A government charter to carry goods and people to the Tokelau Islands could help save his business.
>
> ID: Kontrak pemerintah untuk membawa barang dan orang ke Tokelau bisa menyelamatkan usahanya.

**16.** Blender `L006_globe_route`: globe, Apia ke Fakaofo. Label VERIFIED

> EN: Tokelau is a few tiny coral islands, about 430 kilometers north of Apia. There is no airport.
>
> ID: Tokelau hanya beberapa pulau karang kecil, sekitar 430 kilometer di utara Apia. Tidak ada bandara.

**17.** Anim: dua hari pelayaran. Label VERIFIED

> EN: For the people there, a boat was the only road. The trip should take about 2 days.
>
> ID: Bagi warga di sana, kapal adalah satu-satunya jalan. Perjalanannya seharusnya sekitar 2 hari.

**18.** Anim: Tokelau, warga menunggu. Label VERIFIED

> EN: So when a boat was late, a whole community waited for food, medicine and family.
>
> ID: Jadi kalau kapal terlambat, satu kampung menunggu makanan, obat, dan keluarga.


### Bab 3. Berangkat dengan satu mesin

**19.** Blender `L006_apia`: pelabuhan Apia, subuh. Label 3D reconstruction

> EN: The Joyita was supposed to leave earlier. Then the clutch on her left engine failed.
>
> ID: Joyita seharusnya berangkat lebih awal. Lalu kopling di mesin kirinya rusak.

**20.** Anim diagram mesin. Label VERIFIED

> EN: A clutch connects an engine to the propeller. Without it, one of her 2 engines could not push.
>
> ID: Kopling menghubungkan mesin ke baling-baling. Tanpanya, satu dari 2 mesinnya tak bisa mendorong.

**21.** Kartu kargo. Label VERIFIED

> EN: Miller loaded medical supplies, timber, food and 80 empty oil drums.
>
> ID: Miller memuat obat-obatan, kayu, makanan, dan 80 drum minyak kosong.

**22.** Kartu penumpang. Label VERIFIED

> EN: There were 16 crew and 9 passengers, including 2 children.
>
> ID: Ada 16 awak dan 9 penumpang, termasuk 2 anak.

**23.** Kartu dokter. Label VERIFIED

> EN: One passenger was a doctor, Alfred Parsons. A patient in Tokelau needed urgent surgery.
>
> ID: Salah satu penumpang adalah dokter Alfred Parsons. Ada pasien di Tokelau yang butuh operasi segera.

**24.** Kartu: tiket/waktu. Label VERIFIED

> EN: Others included a government officer, a pharmacist, families, and a man going to buy coconut meat.
>
> ID: Ada juga pejabat pemerintah, apoteker, keluarga-keluarga, dan seorang pembeli daging kelapa.

**25.** Blender `L006_departure`: kapal keluar pelabuhan dengan satu mesin. Label 3D reconstruction

> EN: At about 5 in the morning on October 3rd, 1955, she left Samoa on one engine.
>
> ID: Sekitar jam 5 pagi, 3 Oktober 1955, ia meninggalkan Samoa dengan satu mesin.

**26.** Anim: risiko satu mesin

> EN: One engine still moves a boat, but it leaves no backup if something else goes wrong.
>
> ID: Satu mesin masih bisa menggerakkan kapal, tapi tak ada cadangan kalau ada yang rusak lagi.

**27.** Anim jam berjalan. Label VERIFIED

> EN: She was due at Fakaofo on October 5th. The sea was calm that day. No ship reported a distress call.
>
> ID: Ia dijadwalkan tiba di Fakaofo 5 Oktober. Laut tenang hari itu. Tidak ada kapal yang melaporkan panggilan darurat.

**28.** Kartu: 6 Oktober. Label VERIFIED

> EN: On October 6th, a message went out from Fakaofo. The Joyita was overdue.
>
> ID: Pada 6 Oktober, pesan dikirim dari Fakaofo. Joyita belum datang.

**29.** Kartu: pertanyaan bab

> EN: Where could a 21 meter boat go on a calm sea? The air force went to find out.
>
> ID: Ke mana kapal 21 meter bisa pergi di laut tenang? Angkatan udara pergi mencari tahu.


### Bab 4. Lautan menelan sebuah kapal

**30.** Anim area pencarian membesar. Label VERIFIED

> EN: Flying boats of the New Zealand air force searched from October 6th to the 12th.
>
> ID: Pesawat amfibi Angkatan Udara Selandia Baru mencari dari 6 sampai 12 Oktober.

**31.** Blender `L006_search`: globe, area pencarian. Label 3D reconstruction

> EN: They covered nearly 260,000 square kilometers of ocean. That is about the size of New Zealand.
>
> ID: Mereka menyisir hampir 260.000 kilometer persegi laut. Itu kira-kira seluas Selandia Baru.

**32.** Kliping: Press, 21 Okt 1955 (tajuk asli). Label VERIFIED

> EN: The officer who led the search told a newspaper he could not explain it. The sea had been covered thoroughly.
>
> ID: Perwira pemimpin pencarian bilang pada koran ia tak bisa menjelaskannya. Laut sudah disisir dengan teliti.

**33.** Anim kalender 5 minggu. Label VERIFIED

> EN: Weeks passed. Then, on November 10th, the merchant ship Tuvalu spotted something north of Fiji.
>
> ID: Minggu demi minggu berlalu. Lalu 10 November, kapal dagang Tuvalu melihat sesuatu di utara Fiji.

**34.** Anim: keluarga menunggu

> EN: For those waiting at home, each day without news made the worst answer seem more likely.
>
> ID: Bagi yang menunggu di rumah, tiap hari tanpa kabar membuat kemungkinan terburuk terasa makin dekat.

**35.** Blender `L006_found`: kapal dagang mendekati Joyita. Label 3D reconstruction

> EN: It was the Joyita, heavily tilted to one side, with water over the edge of her deck.
>
> ID: Itu Joyita, miring berat ke satu sisi, dan air sudah menutup tepi deknya.

**36.** Anim: 970 kilometer di luar jalur. Label VERIFIED

> EN: She was more than 970 kilometers from the route she should have taken. No one was aboard.
>
> ID: Ia lebih dari 970 kilometer dari jalur yang seharusnya. Tidak ada satu orang pun di atasnya.

**37.** Anim perbandingan jarak Jakarta ke Bali. Label VERIFIED

> EN: That is about as far as Jakarta to Bali. So how did she get there with nobody steering?
>
> ID: Itu kira-kira sejauh Jakarta ke Bali. Jadi bagaimana ia bisa sampai ke sana tanpa yang mengemudi?

**38.** Blender `L006_deck`: dek rusak dan terpal. Label 3D reconstruction

> EN: Her flying bridge, the small lookout on top, had been smashed away.
>
> ID: Anjungan atasnya, tempat kemudi kecil di bagian atas, sudah hancur.

**39.** Kartu: ditarik ke Suva. Label VERIFIED

> EN: She was taken to Suva, in Fiji, where investigators began to read the clues.
>
> ID: Kapal itu dibawa ke Suva, di Fiji, dan penyelidik mulai membaca petunjuknya.


### Bab 5. Petunjuk di dalam kapal

**40.** Kartu: barang hilang di meja. Label VERIFIED

> EN: Start with what was gone. The logbook, the sextant, the chronometer and other navigation tools were missing.
>
> ID: Mulai dari yang hilang. Buku catatan, sekstan, jam kapal, dan alat navigasi lain tidak ada.

**41.** Kartu: senjata. Label VERIFIED

> EN: Miller's guns were also gone. So were about 4 tons of cargo.
>
> ID: Senjata Miller juga hilang. Begitu pula sekitar 4 ton muatan.

**42.** Blender `L006_rafts`: sekoci dan 3 rakit kosong di laut. Label 3D reconstruction

> EN: The dinghy, a small boat, and all 3 life rafts were missing.
>
> ID: Sekoci kecil dan ketiga rakit penyelamat juga hilang.

**43.** Kartu: tas dokter. Label VERIFIED

> EN: But a doctor's bag lay on the deck. Inside were a stethoscope, a scalpel and used bandages with blood on them.
>
> ID: Tapi tas dokter tergeletak di dek. Isinya stetoskop, pisau bedah, dan perban bekas berdarah.

**44.** Anim jam berhenti 10.25. Label VERIFIED

> EN: The electric clocks had stopped at 10:25 at night. Nobody knows which night.
>
> ID: Jam listriknya berhenti di pukul 10.25 malam. Tak ada yang tahu malam yang mana.

**45.** Anim radio. Label VERIFIED

> EN: The radio was tuned to the distress channel. But a break had been painted over in the cable to the antenna.
>
> ID: Radionya di saluran darurat. Tapi kabel ke antena putus, dan bagian putusnya tertutup cat.

**46.** Anim lingkaran jangkauan 3 km. Label VERIFIED

> EN: With that damage, a call could travel only about 3 kilometers. Someone may have shouted into silence.
>
> ID: Dengan kerusakan itu, panggilan hanya sampai sekitar 3 kilometer. Mungkin seseorang berteriak ke keheningan.

**47.** Anim kapal dari atas, teritip. Label VERIFIED

> EN: Barnacles had grown high on her left side. That means she had been leaning for a long time.
>
> ID: Teritip tumbuh tinggi di sisi kirinya. Artinya ia sudah lama miring.

**48.** Kartu: jarak bahan bakar. Label VERIFIED

> EN: Her fuel showed she had travelled about 390 kilometers. That put her near Tokelau, almost at her goal.
>
> ID: Bahan bakarnya menunjukkan ia sudah menempuh sekitar 390 kilometer. Artinya ia sudah dekat Tokelau, hampir sampai.

**49.** Anim: titik kira-kira ditinggalkan. Label VERIFIED

> EN: Investigators think she was abandoned there, then drifted for weeks, empty and leaning, toward Fiji.
>
> ID: Penyelidik menduga ia ditinggalkan di sana, lalu hanyut berminggu-minggu, kosong dan miring, ke arah Fiji.

**50.** Kartu: matras di mesin. Label VERIFIED

> EN: Inside, mattresses were stuffed over one engine, and a pump had been set up but never connected.
>
> ID: Di dalam, matras ditumpuk menutupi satu mesin, dan sebuah pompa dipasang tapi tak pernah disambung.

**51.** Judul bab: rumor

> EN: To many people, this did not look like an accident. It looked like someone else had come aboard.
>
> ID: Bagi banyak orang, ini tidak mirip kecelakaan. Ini seperti ada orang lain yang naik ke kapal.


### Bab 6. Rumor yang berkembang

**52.** Kartu judul koran (teks, bukan tiruan halaman). Label CLAIM

> EN: In Fiji, a newspaper quoted a source who said the Joyita had passed Japanese fishing boats.
>
> ID: Di Fiji, sebuah koran mengutip sumber: Joyita melewati kapal-kapal nelayan Jepang.

**53.** Kartu kutipan: did not want them to see. Label CLAIM

> EN: The source claimed she had seen something the Japanese did not want her to see.
>
> ID: Sumber itu mengklaim ia melihat sesuatu yang tidak mau dilihat orang Jepang.

**54.** Kartu koran Australia: JAPS MURDERED. Label CLAIM

> EN: An Australian newspaper ran the claim under a headline saying the Japanese had murdered the crew.
>
> ID: Sebuah koran Australia memuat klaim itu dengan judul yang menyebut orang Jepang membunuh para awak.

**55.** Kartu pisau. Label CLAIM

> EN: Knives marked Made in Japan were found on board. In 1955, the war with Japan was only 10 years old.
>
> ID: Ditemukan pisau bertuliskan Made in Japan. Tahun 1955, perang dengan Jepang baru 10 tahun berlalu.

**56.** Anim pisau diuji. Label VERIFIED

> EN: But tests on the knives came up negative, and they turned out to be old and broken.
>
> ID: Tapi hasil uji pisaunya negatif, dan pisaunya ternyata tua dan rusak.

**57.** Anim siluet kapal selam di peta. Label CLAIM

> EN: Another story said a Soviet submarine had kidnapped everyone. This was the Cold War.
>
> ID: Cerita lain: kapal selam Soviet menculik semua orang. Ini masa Perang Dingin.

**58.** Kartu: bukti nol. Label UNPROVEN

> EN: No record, witness or wreckage that we have seen points to a submarine.
>
> ID: Tidak ada catatan, saksi, atau puing yang kami temukan yang mengarah ke kapal selam.

**59.** Kartu kuis

> EN: Quick guess: which clue is strongest, the knives, the missing cargo or a broken pipe?
>
> ID: Tebak cepat: petunjuk mana yang paling kuat, pisau, muatan hilang, atau pipa rusak?

**60.** Kartu pirates. Label CLAIM

> EN: Pirates sounded likely too. Cargo was missing, and early reports spoke of a collision.
>
> ID: Bajak laut juga terdengar masuk akal. Muatan hilang, dan laporan awal menyebut tabrakan.

**61.** Anim: hitungan muatan. Label UNPROVEN

> EN: But nothing on board proves that anyone attacked her. Lost cargo could also have been thrown over to stay afloat.
>
> ID: Tapi tak ada bukti di kapal bahwa ada yang menyerangnya. Muatan juga bisa dibuang agar kapal tetap terapung.

**62.** Kartu: asuransi. Label CLAIM

> EN: A third suspicion looked at Miller himself. Was he faking a loss to claim insurance money?
>
> ID: Kecurigaan ketiga mengarah ke Miller. Apakah ia memalsukan kerugian demi uang asuransi?

**63.** Kartu: polis. Label UNPROVEN

> EN: Miller had debts, so people asked the question. A question is not proof.
>
> ID: Miller punya utang, jadi orang bertanya. Pertanyaan bukan bukti.

**64.** Anim katup dasar tertutup. Label VERIFIED

> EN: Water did not come from open valves in the hull, the usual way to sink a boat on purpose.
>
> ID: Air tidak masuk lewat katup lambung yang dibuka, cara biasa menenggelamkan kapal dengan sengaja.


### Bab 7. Apa yang dikatakan bukti

**65.** Blender `L006_engine`: potongan ruang mesin, pipa bocor. Label 3D reconstruction

> EN: Then the engineers found something much smaller than a submarine: a pipe.
>
> ID: Lalu teknisi menemukan sesuatu yang jauh lebih kecil dari kapal selam: sebuah pipa.

**66.** Anim pipa berkarat. Label VERIFIED

> EN: A cooling pipe for one engine had rotted from corrosion. Seawater poured into the bottom of the boat.
>
> ID: Pipa pendingin mesin keropos karena karat. Air laut mengalir ke dasar kapal.

**67.** Anim air naik di bawah lantai. Label VERIFIED

> EN: The crew would not have known until the water rose above the floor of the engine room.
>
> ID: Awak baru akan tahu saat air naik melewati lantai ruang mesin.

**68.** Anim pompa tersumbat. Label VERIFIED

> EN: The pumps had no filters and clogged with rubbish. They could not clear the water fast enough.
>
> ID: Pompanya tanpa saringan dan tersumbat sampah. Air tak bisa dibuang cukup cepat.

**69.** Anim: malam kedua. Label UNPROVEN

> EN: One reconstruction says the leak began after 9 at night on the second day. It would have been dark below deck.
>
> ID: Satu rekonstruksi bilang bocor mulai setelah jam 9 malam di hari kedua. Di bawah dek pasti gelap.

**70.** Anim: matras. Label UNPROVEN

> EN: The mattresses over the engine could have been an attempt to protect it from the rising water or spray.
>
> ID: Matras di atas mesin bisa jadi usaha melindunginya dari air yang naik atau cipratan.

**71.** Kartu inquiry: Apia, Feb 1956. Label VERIFIED

> EN: In February 1956, a commission of inquiry met in Apia. It found the boat in poor repair.
>
> ID: Februari 1956, komisi penyelidik bersidang di Apia. Kapal itu dinyatakan tidak terawat.

**72.** Kartu putusan. Label VERIFIED

> EN: It blamed Miller for going to sea with one engine, without a working radio or proper lifeboat.
>
> ID: Komisi menyalahkan Miller karena berlayar dengan satu mesin, tanpa radio dan sekoci yang layak.

**73.** Kartu kutipan inquiry. Label VERIFIED

> EN: But about the people, it wrote that their fate was inexplicable on the evidence submitted.
>
> ID: Tapi soal orang-orangnya, komisi menulis: nasib mereka tak dapat dijelaskan dari bukti yang diajukan.

**74.** Blender `L006_flooded`: kapal tergenang tapi terapung. Label 3D reconstruction

> EN: Here is the real puzzle. A flooded boat lined with cork does not quickly go down.
>
> ID: Inilah teka-teki sebenarnya. Kapal berlapis gabus yang tergenang tidak cepat tenggelam.

**75.** Kartu kutipan harbourmaster. Label VERIFIED

> EN: Suva's harbourmaster said she should not have sunk unless she broke apart.
>
> ID: Kepala pelabuhan Suva bilang kapal itu tidak seharusnya tenggelam kecuali pecah.

**76.** Anim: mengapa turun?. Label UNPROVEN

> EN: So why would 25 people leave a floating boat for small rafts in the open ocean?
>
> ID: Jadi mengapa 25 orang meninggalkan kapal yang terapung demi rakit kecil di laut lepas?

**77.** Kartu: peta teka-teki

> EN: Remember, the ocean around them was huge, and the nearest land might be far out of sight.
>
> ID: Ingat, lautan di sekitar mereka luas sekali, dan daratan terdekat bisa jauh di luar pandangan.


### Bab 8. Mengapa mereka pergi?

**78.** Blender `L006_deck` (ulang): dek, tas dokter. Label CLAIM

> EN: One idea begins with the doctor's bag. Perhaps Miller was badly hurt.
>
> ID: Satu dugaan berawal dari tas dokter. Mungkin Miller terluka parah.

**79.** Kartu: Captain S.B. Brown. Label CLAIM

> EN: A captain who knew him believed Miller would never have left his ship alive.
>
> ID: Seorang kapten yang mengenalnya yakin Miller tak akan meninggalkan kapal selagi hidup.

**80.** Anim tas dokter dan perban. Label CLAIM

> EN: If Miller was hurt, the doctor on board may have treated him. That could explain the used bandages.
>
> ID: Kalau Miller terluka, dokter di kapal mungkin merawatnya. Itu bisa menjelaskan perban bekas.

**81.** Anim: tanpa kapten. Label CLAIM

> EN: Without their captain, frightened people might think the boat was about to sink, and leave.
>
> ID: Tanpa kapten, orang yang ketakutan bisa mengira kapal hampir tenggelam, lalu pergi.

**82.** Kartu buku 1962. Label CLAIM

> EN: In 1962, the writer Robin Maugham proposed a mutiny. The mate, Chuck Simpson, wanted to turn back.
>
> ID: Tahun 1962, penulis Robin Maugham mengusulkan pemberontakan. Mualim Chuck Simpson ingin berbalik.

**83.** Blender `L006_reef`: rakit menjauh, karang di kejauhan. Label 3D reconstruction

> EN: In his story, Miller was injured, and later the rest saw a reef and tried to reach it.
>
> ID: Dalam ceritanya, Miller terluka, lalu yang lain melihat karang dan mencoba mencapainya.

**84.** Anim rakit hanyut. Label UNPROVEN

> EN: Rafts would have drifted. No raft, no body and no message was ever found.
>
> ID: Rakit akan hanyut. Tidak pernah ditemukan rakit, jenazah, atau pesan.

**85.** Blender `L006_rafts` (ulang)

> EN: A small raft is slow, wet and hard to spot. In this ocean, a few days can carry it very far.
>
> ID: Rakit kecil itu lambat, basah, dan sulit terlihat. Di lautan ini, beberapa hari bisa membawanya sangat jauh.

**86.** Kartu: tidak ada saksi. Label UNPROVEN

> EN: Maugham's version fits some clues. But it is a theory, not a witness account.
>
> ID: Versi Maugham cocok dengan sebagian petunjuk. Tapi itu teori, bukan kesaksian.

**87.** Kartu dua sisi

> EN: What we can say: a broken pipe, weak pumps, one engine and a useless radio are all evidence.
>
> ID: Yang bisa kita katakan: pipa rusak, pompa lemah, satu mesin, dan radio tak berguna, semuanya bukti.

**88.** Kartu dua sisi (lanjutan). Label UNPROVEN

> EN: What we cannot say: why they stepped off. That part nobody has proved.
>
> ID: Yang tidak bisa: mengapa mereka turun dari kapal. Bagian itu belum pernah dibuktikan.


### Bab 9. Kesimpulan dan nasib kapal

**89.** Anim rangkuman 3 poin. Label VERIFIED

> EN: So, no pirates, no submarine and no Japanese attack have ever been shown by evidence.
>
> ID: Jadi, tidak ada bukti bahwa bajak laut, kapal selam, atau Jepang menyerang.

**90.** Anim air masuk -> rakit. Label UNPROVEN

> EN: The most grounded picture is a flooding boat, a scared group and a bad decision at night.
>
> ID: Gambaran paling masuk akal: kapal kemasukan air, rombongan ketakutan, dan keputusan buruk di malam hari.

**91.** Kartu: tapi. Label UNPROVEN

> EN: But that is our best reading, not proof. The logbook that could tell us is gone.
>
> ID: Tapi itu tafsiran terbaik kami, bukan bukti. Buku catatan yang bisa menjawabnya sudah hilang.

**92.** Blender `L006_aground`: Joyita di karang, hanyut pelan. Label VERIFIED

> EN: And the boat? She was sold in 1956, then ran aground on a Fiji reef in January 1957.
>
> ID: Lalu kapalnya? Dijual tahun 1956, kemudian kandas di karang Fiji pada Januari 1957.

**93.** Kartu: perangko 1975. Label VERIFIED

> EN: Later she was beached and slowly fell apart. In 1975, Western Samoa put her mystery on stamps.
>
> ID: Kemudian ia terdampar dan perlahan hancur. Tahun 1975, Samoa Barat mencetak perangko tentang misterinya.

**94.** Kartu: ghost ship. Label VERIFIED

> EN: A New Zealand newspaper called her a ghost ship. The name has stayed with her.
>
> ID: Sebuah koran Selandia Baru menyebutnya kapal hantu. Julukan itu melekat sampai sekarang.

**95.** Kartu memorial 2012. Label VERIFIED

> EN: The 25 people are still listed as missing. In 2012, families gathered to remember them.
>
> ID: Ke-25 orang masih tercatat hilang. Tahun 2012 keluarga berkumpul mengenang mereka.

**96.** Blender `L006_sunset`: laut lepas saat matahari terbenam. Label 3D reconstruction

> EN: The boat that would not sink kept floating. The people who trusted her were never seen again.
>
> ID: Kapal yang tak mau tenggelam itu tetap terapung. Orang yang mempercayainya tak pernah terlihat lagi.

**97.** Penutup: ajakan subscribe

> EN: Next on Mapwise: a giant ship that said it was mining the sea floor, while secretly trying to lift a Soviet submarine. Subscribe to follow that story.
>
> ID: Berikutnya di Mapwise: kapal raksasa yang mengaku menambang dasar laut, padahal diam-diam mengangkat kapal selam Soviet. Subscribe agar tidak ketinggalan.

## STEP 3 — Storyboard per scene
Urutan, visual, dan label tiap adegan ada di STEP 2 (sudah bernomor). Aturan umum: tiap visual bergerak, tidak diam lebih dari 8 detik, subjek di sepertiga tengah (untuk potongan Short).
Transisi: potongan keras antar bab dengan whoosh pendek; dalam bab, kamera melanjutkan dari posisi terakhir.

**14 adegan Blender** (maks 180 dtk total, tiap klip 9-12 dtk, sekitar 150 dtk): pembuka (drift, night), lokasi (globe_route, apia, departure, search), temuan (found, deck, rafts), klimaks paruh kedua (engine, flooded), teori dan penutup (reef, aground, sunset).

| Id | Isi | Template | Status |
|---|---|---|---|
| L006_globe_route, L006_search | globe: Apia ke Fakaofo, area pencarian | `globe` | sudah ada |
| L006_apia | pelabuhan Apia, medan asli + citra Sentinel-2 | `terrain` | sudah ada |
| L006_drift, L006_night, L006_departure, L006_found, L006_deck, L006_rafts, L006_flooded, L006_reef, L006_aground, L006_sunset | Joyita miring/berlayar/menyala, kapal dagang mendekat, dek rusak, rakit + sekoci, karang | `sea`, perlu scene `joyita` | BUTUH TEMPLATE BARU (diminta ke thread Blender) |
| L006_engine | potongan ruang mesin, pipa bocor, air naik | baru | BUTUH TEMPLATE BARU |

Semua berlabel "3D reconstruction". Kapal dibuat dari bentuk umum berdasarkan foto arsip, bukan replika tepat.

## STEP 4 — Prompt visual sinematik
- **drift:** lensa 35 mm, pagi mendung, laut Pasifik biru tua, kapal kayu putih miring ±30°, pagar kiri terendam, air menyapu dek; kamera melingkar pelan. Tanpa orang.
- **night:** malam, bulan tipis, lampu navigasi dan kabin kuning di kapal gelap, pantulan bergerak; kamera maju pelan.
- **globe_route / search:** bumi dari angkasa, garis rute tergambar, area pencarian melebar; awan "illustrative".
- **apia:** subuh keemasan, teluk dan bukit hijau dari citra satelit; drone rendah maju ke laut.
- **departure:** subuh, satu jejak baling-baling asimetris, kamera mengikuti dari belakang-samping.
- **found:** siang, cakrawala lebar, kapal dagang besar mendekati kapal kecil miring; skala terasa.
- **deck:** close-up dek, kanvas berkibar, kayu pecah, tas dokter di dek basah; fokus dangkal. Tanpa darah terlihat.
- **rafts:** 3 rakit Carley kosong dan sekoci di air, kapal di kejauhan; label CLAIM saat dipakai untuk teori.
- **engine:** potongan melintang, pipa berkarat memancarkan air, air naik melewati lantai; cahaya lampu kerja redup.
- **flooded:** kamera di permukaan air, lambung tenggelam setengah tapi tetap terapung.
- **reef / aground / sunset:** karang Fiji di air jernih, lalu matahari terbenam dan laut kosong.
- Peta, kartu dokumen, kutipan: mesin anim Mapwise (equal_earth / peta Pasifik baru di `maps.VIEWS`).
Tool: Blender (GitHub Actions, gratis), mesin anim dan Kokoro TTS. Tidak memakai klip AI berbayar (kredit vidIQ belum terisi).

## STEP 5 — Footage
- Utama: adegan Blender + peta animasi. Tidak perlu footage berbayar.
- Tambahan bila lisensi lolos: foto Joyita saat ditemukan di Wikimedia Commons (cek lisensi per berkas di workflow; kalau tidak bebas, tidak dipakai) dan klip laut Pasifik/atol dari Pixabay.

## STEP 6 — Narasi & subtitle
Kokoro af_heart, kecepatan 1.0 (±150 kata/menit, total sekitar 11 menit). Subtitle menempel dua baris: Inggris di atas, Indonesia tepat di bawah. File SRT EN dan ID. Jumlah kalimat ID sama dengan EN.

## STEP 7 — Edit & sinkron audio
Potong di akhir kalimat. Suara ombak rendah di bawah narasi, musik tegang pelan yang berhenti saat kalimat kunci ("inexplicable"). Whoosh antar bab.

## STEP 8 — Render
Video panjang 16:9 1080p lewat workflow long; klip Blender dirender lebih dulu (workflow blender-render, perkiraan 5-7 jam) setelah rencana disetujui. Setelah panjang lolos QC, buat 2 Short 9:16 (spec `derived_from: L006_joyita`), tanpa ajakan di narasi.

**Short 1 (kapal kosong, berhenti sebelum nasib diketahui), ±24 dtk**
> EN: This boat is still floating. But all 25 people are gone. The lights are on, and the radio is set for emergencies. The life rafts are missing. So where did everyone go?
>
> ID: Kapal ini masih terapung. Tapi 25 orangnya hilang. Lampunya menyala, dan radionya siap untuk darurat. Rakit penyelamatnya tidak ada. Lalu ke mana semua orang?

Visual: drift (detik 0), night (detik 5, kejadian baru), rafts, drift. Label "3D reconstruction".

**Short 2 (bukti paling aneh, berhenti sebelum penjelasan), ±24 dtk**
> EN: The clocks on this empty boat stopped at 10:25. Mattresses were stuffed over an engine. A doctor's bag held used bandages. And the radio cable was broken. What happened that night?
>
> ID: Jam di kapal kosong ini berhenti di 10.25. Matras ditumpuk di atas mesin. Tas dokter berisi perban bekas. Dan kabel radionya putus. Apa yang terjadi malam itu?

Visual: deck (detik 0), engine (detik 5), anim radio, night.

## STEP 9 — QC
`python tools/blender_clips.py check scripts/approved/L006_joyita.yaml`, QC otomatis 0 gagal 0 peringatan, durasi 600-720 dtk, cek frame per adegan, label CLAIM/UNPROVEN terlihat. Belum dijalankan (belum ada spec dan render).

## STEP 10 — Paket YouTube
**Judul:** Their Boat Stayed Afloat. All 25 People Were Gone.
Cadangan: "Why Did 25 People Leave a Boat That Still Floated?" · "The Captain Sailed With One Engine. 25 Vanished." 
(5 kandidat yang ditulis: dua di atas, yang dipilih, "Captain Miller's Boat Came Back. His 25 People Didn't.", "The Boat That Would Not Sink, With Nobody Aboard".)
**Thumbnail:** kapal putih miring di laut biru (satu objek), teks "WHY LEAVE IT?".
**Deskripsi:** In 1955 the Joyita was found drifting and tilted in the Pacific, with all 25 people missing. We test the rumors against the evidence. Sumber dicantumkan di bawahnya.
**Tag:** joyita, ghost ship, pacific mystery, tokelau, samoa, maritime mystery, history.

## Cek sebelum REVIEW
- [x] Orang asing paham judulnya dan ingin tahu jawabannya.
- [x] Ada tokoh bernama di 15 detik pertama (Captain Dusty Miller).
- [x] Kalimat pertama membayar judul.
- [x] Tiap bab ditutup dengan celah atau pertanyaan.
- [x] Klaim disajikan adil lalu diuji dengan bukti.
- [ ] Tiap angka dan kutipan punya sumber yang dibuka: angka dari Wikipedia dibuka lewat alat ringkas, frasa persis dicek ulang oleh QC; laporan inquiry asli belum dibuka.
- [ ] 10% kata tidak perlu sudah dibuang: belum, pemangkasan dilakukan saat spec dibuat bila durasi lewat 12 menit.
