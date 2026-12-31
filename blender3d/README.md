# blender3d: adegan 3D dari storyboard JSON

Mesin visual tambahan untuk adegan utama yang pendek (maksimal 15 detik). Peta datar, label, dan grafis tetap memakai
mesin lama. Dipakai workflow `long` untuk klip video panjang (`tools/blender_clips.py`).

    pip install -r blender3d/requirements.txt          # Python 3.13, Blender 5.2 LTS sebagai modul
    python blender3d/render.py blender3d/scenes/B001_globe.json /tmp/cek --stills 0,75,149 --scale 50
    python blender3d/render.py blender3d/scenes/B001_globe.json /tmp/frames
    python blender3d/qc.py blender3d/scenes/B001_globe.json /tmp/frames /tmp/hasil

Di GitHub Actions: workflow `blender-render`, frame dibagi per 60 dan dikerjakan maksimal 14 server bersamaan, hasilnya artifact. Atur lewat
`ops/blender_render.json`; isi `film` dengan id spec uji `T...` untuk langsung menggabungkannya dengan suara, subtitle, dan
peta Mapwise. Klip masuk sebagai scene `footage` dengan `media: {source: local, path: blender3d/out/<id>.mp4}`, dan durasinya
harus lebih panjang dari narasinya.

## Format adegan

Wajib: `id` (sama dengan nama file), `template`, `duration`, `camera`, `sun`, `sources`. `note` = teks label di layar.
Kamera berupa kunci waktu `t` (detik), digerakkan halus di antaranya. Koordinat selalu `[lon, lat]`.

| Template | `camera` | `sun` | Tambahan |
|---|---|---|---|
| `globe` | `lon`, `lat`, `dist` (jari-jari bumi dari pusat), `look_lon`, `look_lat`, `look` (0 pusat bumi, 1 permukaan) | `lon`, `lat` | `route {points, draw}`, `markers` |
| `terrain` | `bearing` (arah kamera dari titik pusat), `dist_km`, `height_km` | `azimuth`, `elevation` | `center`, `zoom`, `tiles`, `snowline`, `exaggeration`, `markers`, `imagery`, `look_below_km`, `haze_start`, `sky_top` |
| `climber` | `bearing` (0 = tepat di belakang pendaki), `dist`, `height`, `shift`, `tilt` (meter) | `azimuth`, `elevation` | `center` (titik pandang), `above_m`, `look_at`, `lens`, `fstop`, `start`, plus pilihan `terrain` |
| `sea` (L007) | sama | | `deep.py`: `glomar` (`tug`), `moonpool`, `claw` (`lift`, `break_at`, `floor`), `wreck`, `subs` (`gap`, `above`); `lamps`. `submarine` menerima `gun: false` |
| `engine` | sama dengan `sea` | wajib diisi, tidak dipakai | `scene`: `leak` (ruang mesin; `water [awal, akhir]`, `tilt`, `mattress`, `jet`), `bridge` (anjungan: kemudi, jam 10.25, radio; `list`) |
| `arctic` | sama dengan `sea`, dalam meter dari titik asal adegan | `azimuth`, `elevation` | `scene`: `camp`; `items`, `shore` (y garis pantai), `lamp`, `calm`, `fstop`, `lens` |
| `sea` | `x`, `y`, `z` letak kamera dan `tx`, `ty`, `tz` titik pandang, meter dari kapal utama (haluan +Y) | `azimuth`, `elevation` | `scene`: `icebreaker`, `submarine`, `under_ice`, `schooner`, `drifter`, `joyita` (`damaged`, `list` radian, `sink`, `lights`, `bag`, `rafts`, `dinghy`, `merchant`, `reef`, `boat`, `wake`); `clear`, `ice`, `list`, `speed`, `depth`, `waves`, `haze`, `exposure` |
| `polar` | sama dengan `sea`, dari pesawat | `azimuth`, `elevation` | `scene`: `flight` (`alt`, `speed`, `whiteout [mulai, selesai]`), `wreck`; `clear [dekat, jauh]` jarak kabut |

`arctic` (`arctic.py`) = adegan darat Arktik. `items` berisi benda dengan `kind`: `tent`, `person`, `child`, `bear`, `cub`,
`sled`, `trap`, `cabin`, `wood_pile`, `papers` (pakai `at [x, y]`, `heading`), atau `tracks` (`from`, `to`). `person` punya
`action`: `stand`, `walk`, `carry`, `aim`, `wave`. Orang, hewan, dan tempatnya ilustrasi, bukan potret tokoh nyata.
`globe` juga menerima `dot` (ukuran penanda), `clouds: false`, dan `route.width`.
`terrain` menerima `sea_color` (elevasi 0 diwarnai laut) dan `snowline_end` (musim berganti selama klip).

`sea` dengan `scene: rockall` (`rockall.py`) = batu karang Rockall di laut lepas, batu di titik nol; `items`: `box`, `pod`, `barrels`, `plaque`,
`flag`, `person`, `spy`, `helicopter`, `dinghy`, `vessel`, `reef`; `hits [[detik, tinggi, arah]]` = empasan ombak; `rock: false` = tanpa batu.

`sea` dan `polar` seluruhnya buatan kode (`ships.py`, `plane.py`): bentuk umum tahun 1940-an tanpa lambang, bukan unit tertentu.
`note` wajib menyebut reconstruction dan `markers` tidak dipakai.

`globe` juga menerima `burst`: daftar `{lon, lat, km, at}` untuk kilatan di atas atmosfer yang cahayanya mengikuti garis medan
magnet dipol. Garisnya ilustrasi, jadi `note` wajib menyebut reconstruction.

`climber` = satu pendaki 3D berjalan di punggungan salju buatan, menghadap medan asli. Orangnya bukan tokoh nyata, jadi `note`
wajib menyebut reconstruction. Bentuk tubuh dari MakeHuman (paket Ubuntu 1.1.1, diunduh saat render dan dicek sha256, tidak
disimpan di repo; pengembangnya menyatakan aset inti [CC0](https://static.makehumancommunity.org/makehuman/faq/are_makehuman_files_free.html)).
Pakaian, ransel, dan gerak langkah dibuat dengan kode di `person.py`.

`imagery` = daftar nama citra Sentinel-2 L2A satu tanggal yang menutup seluruh area (pilih awan mendekati 0%). Arah `sun`
disamakan dengan matahari saat pemotretan supaya bayangan di citra dan bayangan 3D searah. Kreditnya wajib tampil.

Kejujuran visual: awan selalu dibuat dengan kode, warna terrain juga bila tanpa `imagery`. `exaggeration` selain 1 ditolak
bila `note` tidak menyebutnya.

Lisensi folder ini GPL-3.0-or-later (syarat API Python Blender). Hasil rendernya bebas dipakai.
