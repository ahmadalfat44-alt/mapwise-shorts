"""Subtitle dua bahasa yang menempel di gambar: Inggris di atas, terjemahan Indonesia tepat di bawahnya.
Permintaan pemilik 2026-12-23. Dipakai geo3d/film.js lewat film.json ("subs") dan tersedia untuk mesin lain."""
import math
import re

LIMIT = 66      # huruf per baris di layar lebar; lebih panjang dari ini tidak terbaca di HP

# jangan memotong tepat setelah kata sambung, kata depan, atau di tengah angka
STICKY = set("a an the of to in on at and or but for from with than that was were is are its his her their by as "
             "one two three four five six seven eight nine ten hundred thousand million about more "
             "buenos di ke dari yang dan atau tapi untuk pada dengan sebuah seorang bahwa adalah lebih sekitar satu dua tiga empat lima enam tujuh "
             "delapan sembilan sepuluh belas puluh ratus ribu juta".split())


def cut(text: str, n: int) -> list[str]:
    """Bagi menjadi n potongan yang panjangnya mirip, sebisanya tepat setelah tanda baca."""
    words = text.split()
    out, start = [], 0
    ends = [len(" ".join(words[:i])) for i in range(len(words) + 1)]
    for k in range(1, n):
        goal = ends[-1] * k / n
        options = range(start + 1, len(words) - (n - k) + 1)
        i = min(options, key=lambda j: abs(ends[j] - goal) - len(text) * (.12 * bool(re.search(r"[.,;:?!]$", words[j - 1])) - .15 * (words[j - 1].lower() in STICKY)))
        out.append(" ".join(words[start:i]))
        start = i
    return [*out, " ".join(words[start:])]


def pairs(lines: list[dict], limit: int = LIMIT, hold: float = .5) -> list[dict]:
    """lines: [{t, d, en, id}] per kalimat -> [{t0, t1, en, id}]. Kedua bahasa selalu berganti bersamaan."""
    out = []
    for x in lines:
        if not x.get("id"):
            raise ValueError(f"terjemahan Indonesia belum ada: {x['en']!r}")
        n = max(1, math.ceil(max(len(x["en"]), len(x["id"])) / limit))
        n = min(n, len(x["en"].split()), len(x["id"].split()))
        en, idn = cut(x["en"], n), cut(x["id"], n)
        total, t = sum(map(len, en)), x["t"]
        for a, b in zip(en, idn):
            d = x["d"] * len(a) / total
            out.append({"t0": round(t, 3), "t1": round(t + d, 3), "en": a, "id": b})
            t += d
    for a, b in zip(out, out[1:]):      # tahan sebentar di jeda, tanpa menimpa kartu berikutnya
        a["t1"] = round(max(a["t1"], min(a["t1"] + hold, b["t0"])), 3)
    if out:
        out[-1]["t1"] = round(out[-1]["t1"] + hold, 3)
    return out
