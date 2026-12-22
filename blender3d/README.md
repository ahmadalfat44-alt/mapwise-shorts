# blender3d: adegan 3D dari storyboard JSON

Mesin visual tambahan untuk adegan utama yang pendek (maksimal 15 detik). Peta datar, label, dan grafis tetap memakai
mesin lama. Folder ini **belum dipanggil pipeline produksi**.

    pip install -r blender3d/requirements.txt          # Python 3.13, Blender 5.2 LTS sebagai modul
    python blender3d/render.py blender3d/scenes/B001_globe.json /tmp/cek --stills 0,75,149 --scale 50
    python blender3d/render.py blender3d/scenes/B001_globe.json /tmp/frames
    python blender3d/qc.py blender3d/scenes/B001_globe.json /tmp/frames /tmp/hasil

Di GitHub Actions: workflow `blender-render`, frame dibagi ke maksimal 8 server, hasilnya artifact. Atur lewat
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

`imagery` = daftar nama citra Sentinel-2 L2A satu tanggal yang menutup seluruh area (pilih awan mendekati 0%). Arah `sun`
disamakan dengan matahari saat pemotretan supaya bayangan di citra dan bayangan 3D searah. Kreditnya wajib tampil.

Kejujuran visual: awan selalu dibuat dengan kode, warna terrain juga bila tanpa `imagery`. `exaggeration` selain 1 ditolak
bila `note` tidak menyebutnya.

Lisensi folder ini GPL-3.0-or-later (syarat API Python Blender). Hasil rendernya bebas dipakai.
