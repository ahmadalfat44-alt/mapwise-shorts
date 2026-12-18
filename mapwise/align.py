"""Whisper (faster-whisper base.en, CPU int8): timestamp kata untuk subtitle presisi + cek ucapan (WER)."""
import difflib
import re
import subprocess
from functools import lru_cache

import numpy as np

from .paths import FFMPEG, WHISPER_MODEL

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen " \
       "seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


@lru_cache(maxsize=1)
def model():
    from faster_whisper import WhisperModel
    return WhisperModel(str(WHISPER_MODEL), device="cpu", compute_type="int8", cpu_threads=4)


def load_16k(wav) -> np.ndarray:
    """Decode ke 16 kHz mono float32 dengan FFmpeg (decode_audio bawaan faster-whisper tidak cocok dengan PyAV 19)."""
    p = subprocess.run([FFMPEG, "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype=np.float32).copy()


LEAD = 0.5   # dtk hening di depan klip


def proper_nouns(text: str) -> list[str]:
    """Kata berhuruf kapital yang bukan awal kalimat (nama tempat dsb.), untuk petunjuk ejaan Whisper."""
    out, start = [], True
    for w in text.split():
        core = re.sub(r"[^\w'-]", "", w)
        if core[:1].isupper() and not start:
            out.append(core.replace("'s", ""))
        start = bool(re.search(r"[.!?]$", w))
    return list(dict.fromkeys(out))


def transcribe(wav, hotwords: list[str] | None = None) -> list[dict]:
    """Transkrip kata + timestamp.

    Tanpa VAD (VAD memotong kata nyata di akhir/awal klip pendek). Penjaga halusinasi: hening 0,5 dtk di depan
    dan 1 dtk di belakang, hallucination_silence_threshold, dan kata di luar rentang audio dibuang.
    hotwords: nama dari naskah, hanya membantu EJAAN nama yang memang terdengar (mis. Lesotho).
    """
    audio = load_16k(wav)
    dur = len(audio) / 16000
    lead = np.zeros(int(LEAD * 16000), dtype=np.float32)
    audio = np.concatenate([lead, audio, np.zeros(16000, dtype=np.float32)])
    segs, _ = model().transcribe(audio, language="en", word_timestamps=True, beam_size=5,
                                 condition_on_previous_text=False, vad_filter=False,
                                 hallucination_silence_threshold=0.5, no_speech_threshold=0.6,
                                 hotwords=" ".join(hotwords) if hotwords else None)
    out = []
    for s in segs:
        for w in s.words:
            st, en = w.start - LEAD, w.end - LEAD
            if en > 0.05 and st <= dur + 0.1:
                out.append({"word": w.word.strip(), "start": round(max(0.0, st), 3),
                            "end": round(max(0.0, en), 3), "prob": round(w.probability, 3)})
    return out


def _int_words(n: int) -> list[str]:
    if n < 20:
        return [ONES[n]]
    if n < 100:
        return [TENS[n // 10]] + ([ONES[n % 10]] if n % 10 else [])
    for div, name in ((1_000_000_000, "billion"), (1_000_000, "million"), (1000, "thousand"), (100, "hundred")):
        if n >= div:
            rest = n % div
            return _int_words(n // div) + [name] + (_int_words(rest) if rest else [])
    return [str(n)]


def norm_tokens(text_or_word: str) -> list[str]:
    """Kecilkan huruf, buang tanda baca, ubah angka jadi kata ('2.2' -> two point two; '1990s' tetap aman)."""
    out = []
    t = text_or_word.lower().replace("-", " ").replace("–", " ").replace("’", "'")
    for tok in t.split():
        tok = tok.replace("'", "")
        dm = re.fullmatch(r"\.(\d+)[^\w]*", tok)   # Whisper kadang memecah '2.2' jadi '2' + '.2'
        if dm:
            out += ["point"] + [ONES[int(c)] for c in dm.group(1)]
            continue
        m = re.fullmatch(r"[^\w]*([\d,]*\d(?:\.\d+)?)(%?)[^\w]*", tok)
        if m:
            num, pct = m.group(1).replace(",", ""), m.group(2)
            if "." in num:
                a, b = num.split(".")
                out += _int_words(int(a)) + ["point"] + [ONES[int(c)] for c in b]
            else:
                out += _int_words(int(num))
            if pct:
                out.append("percent")
            continue
        if tok.strip(".,;:!?") == "%":   # Whisper kadang menulis "13 %"
            out.append("percent")
            continue
        tok = re.sub(r"[^\w]", "", tok)
        if tok:
            out.append(tok)
    return out


def _expand(words: list[str]):
    toks, owner = [], []
    for i, w in enumerate(words):
        for t in norm_tokens(w):
            toks.append(t); owner.append(i)
    return toks, owner


def align(script: str, wwords: list[dict], scene_dur: float) -> list[tuple[float, float]]:
    """Waktu (mulai, selesai) untuk tiap kata naskah, dari kata Whisper yang cocok; sisanya diinterpolasi."""
    sw = script.split()
    st, so = _expand(sw)
    hw = [w["word"] for w in wwords]
    ht, ho = _expand(hw)
    times = [None] * len(st)
    sm = difflib.SequenceMatcher(a=st, b=ht, autojunk=False)
    for tag, a0, a1, b0, b1 in sm.get_opcodes():
        if tag in ("equal", "replace") and b1 > b0:
            for k in range(a0, a1):
                j = b0 + int((k - a0) * (b1 - b0) / max(1, a1 - a0))
                w = wwords[ho[j]]
                times[k] = (w["start"], w["end"])
    # interpolasi token tanpa pasangan
    known = [i for i, t in enumerate(times) if t]
    for i in range(len(times)):
        if times[i] is None:
            prev = max((k for k in known if k < i), default=None)
            nxt = min((k for k in known if k > i), default=None)
            t0 = times[prev][1] if prev is not None else 0.0
            t1 = times[nxt][0] if nxt is not None else scene_dur
            times[i] = (t0, t1)
    per_word = []
    for i in range(len(sw)):
        ks = [k for k, o in enumerate(so) if o == i]
        per_word.append((times[ks[0]][0], times[ks[-1]][1]) if ks else (None, None))
    for i, (a, b) in enumerate(per_word):  # kata tanpa token (mis. simbol)
        if a is None:
            per_word[i] = per_word[i - 1] if i else (0.0, 0.0)
    return per_word


@lru_cache(maxsize=1)
def _equivalents() -> dict:
    """{ejaan_whisper: ejaan_naskah} dari registry/asr_equivalents.yaml (homofon nama)."""
    import yaml
    from .paths import APP
    p = APP / "registry" / "asr_equivalents.yaml"
    if not p.exists():
        return {}
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return {v: k for k, vs in data.items() for v in vs}


def wer(ref: str, hyp_words: list[str]) -> dict:
    """Word error rate (token ternormalisasi) + daftar kesalahan dengan kata aslinya."""
    rw = ref.split()
    rt, ro = _expand(rw)
    ht, _ = _expand(hyp_words)
    eq = _equivalents()
    ht = [eq.get(t, t) for t in ht]
    sm = difflib.SequenceMatcher(a=rt, b=ht, autojunk=False)
    # leksikon nama: kata kapital di tengah kalimat (kata kapital di awal kalimat bukan otomatis nama)
    lex = {n.lower() for n in proper_nouns(ref)}
    errs, n_err = [], 0
    for tag, a0, a1, b0, b1 in sm.get_opcodes():
        if tag == "equal":
            continue
        n_err += max(a1 - a0, b1 - b0)
        src_words = sorted({rw[ro[k]] for k in range(a0, a1)}) if a1 > a0 else []
        errs.append({"type": tag, "script": " ".join(rt[a0:a1]), "heard": " ".join(ht[b0:b1]),
                     "script_words": src_words,
                     "proper_noun": any(re.sub(r"[^\w'-]", "", w).replace("'s", "").lower() in lex
                                        for w in src_words)})
    return {"wer": round(n_err / max(1, len(rt)), 4), "ref_tokens": len(rt), "errors": errs}
