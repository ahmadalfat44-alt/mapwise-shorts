"""QC gambar diam. Semua angka dibandingkan dengan foto asli; komposisi dan kecocokan naskah dinilai dari lembar banding."""
import numpy as np
from PIL import Image

LIMITS = {
    "resolusi": 1.6,       # piksel layar per piksel foto saat kamera paling dekat; di atas ini gambar terlihat lunak
    "ketajaman": 1.10,     # hasil AI dibanding perbesaran biasa pada ukuran layar yang sama
    "beda_rata": 4.0,      # beda rata-rata (0-255) dari foto asli setelah hasilnya dikecilkan kembali
    "beda_lokal": 14.0,    # beda terbesar per blok 1/40 lebar: tanda AI mengarang atau menghapus sesuatu
    "terpotong": 1.0,      # tambahan persen piksel hitam atau putih total
    "nada": 55.0,          # jarak kecerahan median dari target film
    "saturasi": 40.0,      # jarak saturasi rata-rata dari median semua foto
}


def gray(im):
    return np.asarray(im.convert("L"), np.float32)


def sharpness(im, width):
    """Simpangan baku Laplacian pada lebar `width`, supaya gambar berbeda ukuran bisa dibandingkan."""
    a = gray(im.resize((width, max(3, round(im.height * width / im.width))), Image.LANCZOS))
    return float((4 * a[1:-1, 1:-1] - a[:-2, 1:-1] - a[2:, 1:-1] - a[1:-1, :-2] - a[1:-1, 2:]).std())


def difference(src, out):
    """(beda rata-rata, beda blok terbesar, titik tengah blok itu sebagai pecahan foto)."""
    a = np.asarray(src.convert("RGB"), np.int16)
    b = np.asarray(out.convert("RGB").resize(src.size, Image.BOX), np.int16)
    d = np.abs(a - b).mean(2).astype(np.float32)
    n = max(4, src.width // 40)
    h, w = d.shape[0] // n, d.shape[1] // n
    blocks = d[:h * n, :w * n].reshape(h, n, w, n).mean((1, 3))
    y, x = np.unravel_index(blocks.argmax(), blocks.shape)
    return float(d.mean()), float(blocks.max()), (round(float(x + .5) / w, 3), round(float(y + .5) / h, 3))


def clipped(im):
    a = gray(im)
    return float((a <= 2).mean() * 100), float((a >= 253).mean() * 100)


def saturation(im):
    a = np.asarray(im.convert("RGB").resize((320, 240), Image.BOX), np.int16)
    return float((a.max(2) - a.min(2)).mean())


def check(src, plain, out, final, route, mag, target, sat_mid):
    """src foto asli; plain perbesaran biasa; out sebelum penyamaan nada; final yang dipakai film."""
    c = []

    def add(name, ok, value, limit, block=True):
        c.append({"check": name, "ok": bool(ok), "value": value, "limit": limit, "blocking": block})

    left = mag * src.width / final.width
    add("resolusi di layar", left <= LIMITS["resolusi"], round(left, 2), f"<= {LIMITS['resolusi']}x", route == "ai")
    if route == "ai":
        r = sharpness(out, out.width) / max(sharpness(plain, out.width), 1e-3)
        add("lebih tajam dari perbesaran biasa", r >= LIMITS["ketajaman"], round(r, 2), f">= {LIMITS['ketajaman']}x")
    if route != "manual":
        mean, worst, at = difference(src, out)
        add("isi sama dengan foto asli", mean <= LIMITS["beda_rata"], round(mean, 2), f"<= {LIMITS['beda_rata']}")
        add("tanpa bagian yang berubah", worst <= LIMITS["beda_lokal"], f"{worst:.1f} di {at}", f"<= {LIMITS['beda_lokal']}")
    up = max(b - a for a, b in zip(clipped(src), clipped(final)))
    add("hitam dan putih tidak terpotong", up <= LIMITS["terpotong"], round(up, 2), f"<= +{LIMITS['terpotong']}%")
    tone = abs(float(np.median(gray(final))) - target)
    add("kecerahan dekat dengan foto lain", tone <= LIMITS["nada"], round(tone, 1), f"<= {LIMITS['nada']}", False)
    sat = abs(saturation(final) - sat_mid)
    add("warna dekat dengan foto lain", sat <= LIMITS["saturasi"], round(sat, 1), f"<= {LIMITS['saturasi']}", False)
    return c
