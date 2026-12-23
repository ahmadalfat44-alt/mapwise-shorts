"""Subtitle dua bahasa yang menempel di gambar: Inggris di atas, terjemahan Indonesia tepat di bawahnya.
Permintaan pemilik 2026-12-23. Dipakai geo3d/film.js (film.json "subs") dan mapwise.build (spec `lang_id.narration`)."""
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


def sentences(text: str) -> list[str]:
    return re.split(r'(?<=[.?!])\s+(?=[A-Z0-9"])', text.strip())


def scene_parts(en: str, idn: str, limit: int) -> list[tuple[int, str, str]]:
    """Satu scene -> [(indeks kata pertama, Inggris, Indonesia)]; per kalimat bila jumlah kalimatnya sama."""
    a, b = sentences(en), sentences(idn)
    if len(a) != len(b):
        a, b = [en.strip()], [idn.strip()]
    out, k = [], 0
    for e, i in zip(a, b):
        n = max(1, math.ceil(max(len(e), len(i)) / limit))
        n = min(n, len(e.split()), len(i.split()))
        for x, y in zip(cut(e, n), cut(i, n)):
            out.append((k, x, y))
            k += len(x.split())
    return out


def timed(en: str, idn: str, word_times, dur: float, long_form: bool):
    """[(t0, t1, (frasa Inggris, indeks kata aktif atau None, Indonesia))], waktunya dari kata yang diucapkan."""
    from . import captions
    parts = scene_parts(en, idn, 54 if long_form else 64)
    starts = [0.0, *[max(0.0, word_times[k][0] - .05) for k, _, _ in parts[1:]]]
    if long_form:
        return [(t, max(t + .2, starts[i + 1] if i + 1 < len(parts) else dur), (p[1], None, p[2])) for i, (t, p) in enumerate(zip(starts, parts))]
    out, k = [], 0
    for t0, t1, (phrase, j) in captions.timed_words(en, word_times, dur):      # Shorts: kata aktif tetap berwarna
        out.append((t0, t1, (phrase, j, next(p[2] for p in reversed(parts) if p[0] <= k))))
        k += 1
    return out
