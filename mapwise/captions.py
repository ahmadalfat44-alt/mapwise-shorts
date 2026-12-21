"""Subtitle per frasa. Waktu diambil dari timestamp kata Whisper (align.align); fallback proporsional."""
import re

PUNCT_END = re.compile(r"[.,!?;:]$")
MAX_HOLD = 2.4   # dtk maksimum satu frasa tampil
SETTINGS = {"max_words": 4, "max_chars": 22}   # Shorts; video panjang memakai frasa lebih panjang (configure)


def configure(max_words: int, max_chars: int, max_hold: float):
    global MAX_HOLD
    SETTINGS.update(max_words=max_words, max_chars=max_chars)
    MAX_HOLD = max_hold


def chunk_indices(words: list[str], max_words: int | None = None, max_chars: int | None = None) -> list[list[int]]:
    max_words, max_chars = max_words or SETTINGS["max_words"], max_chars or SETTINGS["max_chars"]
    chunks, cur = [], []
    for i, w in enumerate(words):
        if cur and (len(cur) >= max_words or len(" ".join(words[j] for j in cur + [i])) > max_chars):
            chunks.append(cur); cur = []
        cur.append(i)
        if PUNCT_END.search(w) and len(cur) >= 2:
            chunks.append(cur); cur = []
    if cur:
        if len(cur) == 1 and chunks and len(" ".join(words[j] for j in chunks[-1])) + len(words[cur[0]]) < max_chars + 2:
            chunks[-1] += cur
        else:
            chunks.append(cur)
    return chunks


def chunk(text: str) -> list[str]:
    w = text.split()
    return [" ".join(w[i] for i in c) for c in chunk_indices(w)]


def timed_aligned(text: str, word_times: list[tuple[float, float]], scene_dur: float):
    """[(t0, t1, frasa)]: frasa muncul saat kata pertamanya diucapkan, bertahan sampai frasa berikutnya."""
    w = text.split()
    cs = chunk_indices(w)
    # pecah frasa yang tampil terlalu lama (> MAX_HOLD) di batas kata, agar layar tidak 'beku'
    changed = True
    while changed:
        changed = False
        for k, c in enumerate(cs):
            t0 = word_times[c[0]][0]
            t1 = word_times[cs[k + 1][0]][0] if k + 1 < len(cs) else scene_dur
            if t1 - t0 > MAX_HOLD and len(c) >= 2:
                mid = max(1, len(c) // 2)
                cs[k:k + 1] = [c[:mid], c[mid:]]
                changed = True
                break
    starts = [max(0.0, word_times[c[0]][0] - 0.05) for c in cs]
    starts[0] = 0.0
    out = []
    for k, c in enumerate(cs):
        t1 = starts[k + 1] if k + 1 < len(cs) else scene_dur
        out.append((starts[k], max(starts[k] + 0.2, t1), " ".join(w[i] for i in c)))
    return out


def timed_words(text: str, word_times: list[tuple[float, float]], scene_dur: float):
    """Seperti timed_aligned, tapi tiap frasa dipecah per kata: [(t0, t1, (frasa, indeks kata yang sedang diucapkan))].
    Dipakai Shorts untuk subtitle 'karaoke' (kata aktif berwarna aksen)."""
    w = text.split()
    out = []
    phrases = timed_aligned(text, word_times, scene_dur)
    k = 0
    for p0, p1, phrase in phrases:
        n = len(phrase.split())
        idx = list(range(k, k + n))
        k += n
        starts = [p0] + [max(p0, min(p1, word_times[i][0] - 0.03)) for i in idx[1:]]
        for j in range(n):
            a, b = starts[j], (starts[j + 1] if j + 1 < n else p1)
            if b - a > 1e-3:
                out.append((a, b, (phrase, j)))
    return out


def timed(text: str, speech_dur: float):
    """Fallback lama: waktu proporsional panjang frasa."""
    parts = chunk(text)
    weights = [len(p) + (4 if PUNCT_END.search(p) else 0) for p in parts]
    total, t, out = sum(weights), 0.0, []
    for p, wgt in zip(parts, weights):
        d = speech_dur * wgt / total
        out.append((t, t + d, p)); t += d
    return out
