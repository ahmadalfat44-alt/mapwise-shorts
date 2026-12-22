# Film U-2 (L003)
```
export SHORTS_ROOT=$PWD NODE_PATH=$(npm root -g); PY=/tmp/v/bin/python   # kokoro-onnx soundfile scipy opencv-python-headless pillow
$PY prototype/u2_1960/film/assets.py <folder arsip>      # tekstur + peta kedalaman
$PY prototype/u2_1960/film/voice.py                      # narasi + timeline.json
python3 prototype/u2_1960/film/storyboard.py             # film.json
node geo3d/record.mjs prototype/u2_1960/map_scene.json geo3d/out/map_16x9.mp4        # adegan peta 1
node geo3d/record.mjs prototype/u2_1960/map_lie.json geo3d/out/map_lie.mp4           # adegan peta 2
ln -sfn $PWD/geo3d/out/map_16x9.mp4.frames renders/u2/src/map_route; ln -sfn $PWD/geo3d/out/map_lie.mp4.frames renders/u2/src/map_lie
node geo3d/record.mjs renders/u2/film.json renders/u2/film.mp4 --page film.html --files renders/u2/src
$PY prototype/u2_1960/film/sound.py; python3 prototype/u2_1960/film/subs.py
```
Arsip asli tersimpan di folder proyek `prototype-hybrid/arsip/`.
