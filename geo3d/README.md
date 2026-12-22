# geo3d: adegan globe dan terrain 3D

Prototype (tahap 2 upgrade hybrid). Belum dipanggil oleh pipeline produksi atau workflow mana pun.

    npm install --prefix geo3d --legacy-peer-deps     # butuh Playwright + Chromium di mesin
    python geo3d/prepare_tiles.py                     # sekali: unduh Natural Earth, buat ubin gelap (butuh numpy, pillow, shapely)
    node geo3d/record.mjs prototype/u2_1960/map_scene.json geo3d/out/map.mp4 --workers 3
    node geo3d/record.mjs prototype/u2_1960/map_scene.json /tmp/cek --stills 0,5,12.5     # cek frame dulu

Adegan ditulis sebagai JSON: `camera` (kunci waktu; `u` = posisi di jalur, atau `lng`/`lat`), `route`, `labels`, `captions`,
`hit`, `reveal`. Zoom ditulis untuk khatulistiwa, koreksi lintang otomatis. Render yang terputus melanjutkan frame yang sudah
ada; hapus folder `<hasil>.frames` setelah mengubah adegan.

- maplibre-gl dikunci di 6.23.1: `engine.js` mengubah satu fungsi internal agar terrain tidak dirender berulang.
- Batas negara modern tidak digambar. Bila nanti dipakai, arsiran wilayah sengketa wajib ikut (lihat `mapwise/anim.py`).
- Data: Natural Earth (domain publik); Terrain Tiles di AWS (atribusi: lihat `prototype/u2_1960/RENCANA.md`).
