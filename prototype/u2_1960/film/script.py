"""Naskah video panjang U-2: tiap shot berisi narasi (EN), terjemahan (ID), dan jeda. Durasi shot mengikuti suara."""

# (id shot, jeda awal, [(EN, ID, jeda sesudahnya)], jeda akhir)
SHOTS = [
    # --- INTRO
    ("cruise", 1.2, [
        ("In May 1960, an American plane vanished.", "Mei 1960, sebuah pesawat Amerika menghilang.", .5),
        ("Four days later, Washington explained what had happened.", "Empat hari kemudian, Washington menjelaskan apa yang terjadi.", .3)], .4),
    ("release_open", .3, [
        ("It was a weather flight, the statement said.", "Itu penerbangan cuaca, kata pernyataan resminya.", .25),
        ("The pilot had run into oxygen trouble, over a lake in Turkey.", "Pilotnya mengalami masalah oksigen, di atas sebuah danau di Turki.", .6)], .2),
    ("wreck_tease", .2, [
        ("The story was detailed. It was official. And it was false.", "Ceritanya rinci. Resmi. Dan tidak benar.", .5),
        ("Because the wreck was in the Soviet Union. And so was the pilot. Alive.", "Karena bangkainya ada di Uni Soviet. Begitu juga pilotnya. Masih hidup.", .5)], .7),
    ("title", 3.2, [], 0),
    # --- THE LAST FLIGHT
    ("article", .4, [
        ("The aircraft was the U-2. Built in secret, with wings like a glider, to fly above the reach of Soviet defenses.",
         "Pesawatnya adalah U-2. Dibuat diam-diam, bersayap seperti glider, untuk terbang di atas jangkauan pertahanan Soviet.", .4)], .2),
    ("pilot", .2, [
        ("Its pilots worked for the C.I.A. One of them was Francis Gary Powers. He is the man on the right.",
         "Para pilotnya bekerja untuk CIA. Salah satunya Francis Gary Powers. Dia pria di sebelah kanan.", .3)], .3),
    ("memo", .5, [
        ("On April 25th, a White House aide signed this memo. The president would allow one more operation.",
         "Pada 25 April, seorang ajudan Gedung Putih menandatangani memo ini. Presiden mengizinkan satu operasi lagi.", .3),
        ("It had to happen before May first. And nothing was to fly after May first.",
         "Harus dilakukan sebelum 1 Mei. Dan tidak boleh ada penerbangan setelah 1 Mei.", .4),
        ("But bad weather over the targets kept pushing it back. Until the calendar ran out.",
         "Tapi cuaca buruk di atas sasaran terus menundanya. Sampai waktunya habis.", .5)], .3),
    ("map_route", 0, "MAP", 0),
    # --- THE HIT
    ("hit", .3, [
        ("This is what Powers later told investigators. A push from behind. A dull noise. And an orange glare.",
         "Inilah yang kemudian diceritakan Powers kepada penyelidik. Dorongan dari belakang. Suara redam. Dan cahaya jingga.", .3)], .2),
    ("spin", .1, [
        ("The nose dropped. He believed the wings came off. What was left fell in an upside-down spin.",
         "Hidungnya menukik. Ia yakin sayapnya lepas. Sisanya jatuh berputar dalam posisi terbalik.", .3),
        ("Using the ejection seat could have badly injured him. So he opened the canopy, and released his belt.",
         "Memakai kursi lontar bisa melukainya parah. Jadi ia membuka kanopi, lalu melepas sabuknya.", .3)], .2),
    ("chute", .4, [
        ("He was thrown out. His parachute opened almost immediately.", "Ia terlempar keluar. Parasutnya terbuka hampir seketika.", .5),
        ("Washington knew none of this.", "Washington tidak tahu semua ini.", .5)], .6),
    # --- THE COVER STORY
    ("cover", .5, [
        ("The next day, a cover plan was ready. One page. Top secret.", "Keesokan harinya, rencana penyamaran sudah siap. Satu halaman. Sangat rahasia.", .4),
        ("Quote. U-2 aircraft was on weather mission, originating Adana, Turkey.", "Kutipan: \"Pesawat U-2 sedang dalam misi cuaca, berangkat dari Adana, Turki.\"", .3),
        ("Even the last radio call was written for him. Oxygen difficulties.", "Bahkan panggilan radio terakhirnya sudah dituliskan. Masalah oksigen.", .5)], .3),
    ("ike_assume", .2, [
        ("Officials believed no pilot could survive a crash from above seventy thousand feet.",
         "Para pejabat yakin tak ada pilot yang bisa selamat dari jatuh di atas tujuh puluh ribu kaki.", .2),
        ("So who was left to contradict them?", "Jadi siapa yang tersisa untuk membantah?", .6)], .3),
    ("release", .3, [
        ("On May 5th, NASA released the story, with details added. A takeoff time. A flight plan. A list of weather instruments.",
         "Pada 5 Mei, NASA merilis cerita itu, dengan rincian tambahan. Jam lepas landas. Rencana terbang. Daftar alat cuaca.", .3)], .2),
    ("nasa", .2, [
        ("A U-2 was even painted with false NASA markings, for the cameras.", "Sebuah U-2 bahkan dicat dengan tanda NASA palsu, untuk difoto.", .4)], .3),
    ("map_lie", .5, [
        ("Now put the two stories on one map. This is where the plane was said to be lost.",
         "Sekarang taruh kedua cerita di satu peta. Di sinilah pesawat itu katanya hilang.", .5),
        ("And this is where it fell. More than two thousand kilometers away.",
         "Dan di sinilah ia jatuh. Lebih dari dua ribu kilometer jauhnya.", .6)], .5),
    # --- THE TRAP
    ("khru", .4, [
        ("The Soviet leader, Nikita Khrushchev, already knew. On May 5th, he announced that a spy plane had been shot down.",
         "Pemimpin Soviet, Nikita Khrushchev, sudah tahu. Pada 5 Mei, ia mengumumkan sebuah pesawat mata-mata ditembak jatuh.", .3),
        ("But he left out one detail. And he waited.", "Tapi ada satu detail yang ia simpan. Dan ia menunggu.", .8)], .2),
    ("wreck", .3, [
        ("Two days later, he told the Soviet parliament a secret. I deliberately did not say that the pilot was alive and well.",
         "Dua hari kemudian, ia membuka rahasia di depan parlemen Soviet. \"Saya sengaja tidak mengatakan bahwa pilotnya hidup dan sehat.\"", .6),
        ("The wreckage went on public display, in Moscow.", "Bangkainya dipamerkan untuk umum, di Moskow.", .3)], .4),
    ("statement", .4, [
        ("On May 11th, President Eisenhower stopped hiding it. No one wants another Pearl Harbor, he said.",
         "Pada 11 Mei, Presiden Eisenhower berhenti menutupinya. \"Tak seorang pun menginginkan Pearl Harbor lagi,\" katanya.", .3),
        ("He took responsibility for the flights. But he refused to apologize. And a summit in Paris, meant to calm the Cold War, collapsed.",
         "Ia bertanggung jawab atas penerbangan itu. Tapi menolak meminta maaf. Dan KTT di Paris, yang seharusnya meredakan Perang Dingin, gagal.", .5)], .4),
    # --- WHAT IS STILL DISPUTED
    ("claims", .6, [
        ("So, what is proven, and what is not? The false cover story is documented. The missile is, too.",
         "Jadi, apa yang terbukti, dan apa yang tidak? Cerita palsu itu terdokumentasi. Rudalnya juga.", .3),
        ("The C.I.A.'s own history says a near miss brought the plane down. And that the same salvo hit a Soviet fighter.",
         "Sejarah resmi CIA menyebut ledakan di dekat pesawat yang menjatuhkannya. Dan salvo yang sama mengenai jet tempur Soviet.", .5),
        ("But how high was Powers? An N.S.A. report suggested he had come down lower before he was hit.",
         "Tapi seberapa tinggi Powers terbang? Sebuah laporan NSA menduga ia sudah turun lebih rendah sebelum terkena.", .3),
        ("A board of inquiry looked again. It was not convinced, and kept its findings. One later reading is that the radar was following the Soviet fighter.",
         "Dewan penyelidik memeriksanya lagi. Mereka tidak yakin, dan tetap pada temuan semula. Ada tafsiran bahwa radar itu justru mengikuti jet tempur Soviet.", .5),
        ("Decades later, a Soviet pilot said the wake of his jet did it, not a missile. No public evidence has confirmed that.",
         "Puluhan tahun kemudian, seorang pilot Soviet berkata turbulensi jetnya yang menjatuhkan U-2, bukan rudal. Belum ada bukti publik yang memastikannya.", .5)], .4),
    # --- THE BRIDGE
    ("trial", .4, [
        ("Powers was tried in Moscow, and sentenced to ten years.", "Powers diadili di Moskow, dan dihukum sepuluh tahun.", .4)], .3),
    ("abel", .3, [
        ("He served less than two. In February 1962, on a bridge at the edge of Berlin, he was traded for this man. The Soviet spy, Rudolf Abel.",
         "Ia menjalani kurang dari dua tahun. Februari 1962, di sebuah jembatan di tepi Berlin, ia ditukar dengan pria ini. Mata-mata Soviet, Rudolf Abel.", .4)], .4),
    ("senate", .3, [
        ("At home, some asked why he had come back alive. The inquiry found that he had met his obligations.",
         "Di negaranya, ada yang bertanya kenapa ia pulang hidup-hidup. Penyelidikan menyimpulkan ia telah memenuhi kewajibannya.", .3),
        ("Fifty years later, he was awarded the Silver Star. He did not live to see it.",
         "Lima puluh tahun kemudian, ia dianugerahi Silver Star. Ia tak sempat melihatnya.", .6)], .4),
    ("end_doc", .4, [
        ("His last minutes in the air may always be argued over. The lie is not. It is still on file.",
         "Menit-menit terakhirnya di udara mungkin akan selalu diperdebatkan. Kebohongannya tidak. Berkasnya masih tersimpan.", .5),
        ("A detailed story, built on one assumption. That the pilot was dead.",
         "Cerita yang rinci, dibangun di atas satu asumsi. Bahwa pilotnya sudah mati.", .8)], .2),
    ("end_sky", .3, [
        ("Which of these accounts do you trust? The documents are linked below.",
         "Versi mana yang kamu percaya? Dokumennya ada di tautan di bawah.", .6)], 3.5),
]
# adegan peta tahap 2 yang sudah disetujui: 20 detik, waktu narasi tetap
MAP_LINES = [(0.5, "May first, 1960.", "1 Mei 1960."),
             (3.1, "A lone American aircraft climbs out of Peshawar, Pakistan.", "Sebuah pesawat Amerika lepas landas sendirian dari Peshawar, Pakistan."),
             (7.3, "Its route cuts straight across the Soviet Union, all the way to Norway.", "Rutenya memotong lurus Uni Soviet, sampai ke Norwegia."),
             (13.3, "But near Sverdlovsk, a missile detonates close by.", "Tapi di dekat Sverdlovsk, sebuah rudal meledak di dekatnya."),
             (17.0, "The plane never reaches the other side.", "Pesawat itu tak pernah sampai ke seberang.")]
CHAPTERS = {"cruise": "Intro", "article": "The last flight", "hit": "The hit", "cover": "The cover story", "khru": "The trap",
            "claims": "What is still disputed", "trial": "The bridge"}
