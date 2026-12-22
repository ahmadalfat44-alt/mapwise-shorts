"""Bandingkan frame hasil render ulang dengan versi yang disetujui pemilik (1 frame per detik, 64x36 abu-abu).

    python tools/film_ref.py write <folder frame> ref.npz     |     python tools/film_ref.py check <folder frame> ref.npz
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

mode, folder, ref = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
MAX_MEAN, MAX_FRAME = 1.5, 6.0     # selisih rata-rata (0-255) yang masih berarti gambar yang sama
n = len(list(folder.glob("*.jpg")))


def thumb(i):
    im = Image.open(folder / f"{i:05d}.jpg")
    im.draft("L", (480, 270))
    return np.asarray(im.convert("L").resize((64, 36), Image.BOX))


a = np.stack([thumb(i) for i in range(0, n, 30)])
if mode == "write":
    np.savez_compressed(ref, a=a, n=n)
    print("tersimpan", a.shape, n)
else:
    r = np.load(ref)
    if int(r["n"]) != n:
        sys.exit(f"jumlah frame beda: {n} vs {int(r['n'])}")
    d = np.abs(a.astype(int) - r["a"].astype(int)).mean(axis=(1, 2))
    print(f"selisih rata-rata {d.mean():.3f}, terbesar {d.max():.3f} di detik {d.argmax()}")
    print("detik dengan selisih > 3:", [(int(i), round(float(d[i]), 1)) for i in np.where(d > 3)[0]])
    sys.exit(0 if d.mean() <= MAX_MEAN and d.max() <= MAX_FRAME else "gambar tidak sama dengan versi yang disetujui")
