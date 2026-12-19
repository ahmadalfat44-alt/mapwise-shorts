"""Cek ucapan, fakta, keunikan, lisensi aset, dan metadata."""
import json
import math
import re
import subprocess
from collections import Counter

import numpy as np
import yaml
from PIL import Image

from .. import align
from ..facts import fmt
from ..paths import FFMPEG, PUBLISH_META, QC_REPORTS, REGISTRY

WER_MAX = 0.10
TEXT_SIM_MAX = 0.50
PHASH_MIN_DIST = 6          # <= 5 bit beda dari 64 = hampir identik
NUM_RE = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")
NUM_WORDS = set("two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
                "seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred "
                "half double triple twice dozen".split())
STOP = set("the a an of and or to in on at is are was it its this that for by with as be from what which who "
           "do does you your i me we our they their there here so but not most more than about".split())


def registry() -> dict:
    return yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))


# ---------------- ucapan ----------------
def speech(build: dict, add):
    ref = " ".join(s["narration"] for s in build["scenes"])
    hyp = [w["word"] for s in build["scenes"] for w in s["whisper_words"]]
    r = align.wer(ref, hyp)
    add("ucapan", f"WER transkrip vs naskah <= {WER_MAX:.0%}", r["wer"] <= WER_MAX, r["wer"], f"<= {WER_MAX}")
    names = [e for e in r["errors"] if e["proper_noun"] and e["type"] != "insert"]
    add("ucapan", "nama tempat terucap benar", not names, [f"{e['script']} -> {e['heard'] or '∅'}" for e in names],
        "tidak ada")
    return r


# ---------------- fakta ----------------
def _texts_for_factcheck(meta: dict) -> list[tuple[str, str]]:
    desc_summary = meta["description"].split("Sources:")[0]
    out = [("judul", meta["title"]), ("deskripsi", desc_summary)]
    out += [(f"narasi {i}", t) for i, t in enumerate(meta["narration_scenes"], 1)]
    out += [("teks layar", t) for t in meta.get("screen_texts", [])]
    return out


def factcheck(meta: dict, facts_doc: dict, add):
    reg = registry()
    entries = facts_doc["facts"]
    bad_entries = []
    for k, e in entries.items():
        if e.get("source") not in reg or not e.get("method") or not e.get("accessed"):
            bad_entries.append(f"{k}: sumber/cara/tanggal tidak lengkap")
        if e["kind"] == "number" and fmt(e["raw"], e["scale"], e["decimals"]) != e["display"]:
            bad_entries.append(f"{k}: pembulatan tidak cocok")
    add("fakta", "tiap fakta punya nilai mentah, cara hitung, sumber terdaftar, tanggal akses",
        not bad_entries, bad_entries or len(entries), "semua lengkap")
    allowed = {e["display"].replace(",", "") for e in entries.values() if e["kind"] == "number"}
    for e in entries.values():
        if e["kind"] == "text":
            allowed |= {m.replace(",", "") for m in NUM_RE.findall(e["display"])}
    unsourced, words = [], []
    for where, txt in _texts_for_factcheck(meta):
        for m in NUM_RE.findall(txt):
            if m.replace(",", "") not in allowed:
                unsourced.append(f"{where}: '{m}'")
        for w in re.findall(r"[a-z]+", txt.lower()):
            if w in NUM_WORDS:
                words.append(f"{where}: '{w}'")
    add("fakta", "semua angka di naskah/layar/judul terhubung ke facts.json", not unsourced,
        unsourced or "semua cocok", "0 angka tanpa sumber")
    add("fakta", "tidak ada angka dalam bentuk kata (tak terlacak)", not words, words or "tidak ada", "0")
    return {"n_facts": len(entries), "unsourced": unsourced}


# ---------------- keunikan ----------------
def _tokens(t):
    return [w for w in re.findall(r"[a-z]+", t.lower()) if w not in STOP and len(w) > 2]


def tfidf_max_sim(doc: str, others: dict[str, str]):
    if not others:
        return 0.0, None
    docs = {"__self__": doc, **others}
    toks = {k: Counter(_tokens(v)) for k, v in docs.items()}
    n = len(docs)
    df = Counter(w for c in toks.values() for w in c)
    idf = {w: math.log((1 + n) / (1 + d)) + 1 for w, d in df.items()}
    vec = {k: {w: c * idf[w] for w, c in cnt.items()} for k, cnt in toks.items()}

    def cos(a, b):
        num = sum(a[w] * b.get(w, 0) for w in a)
        den = math.sqrt(sum(x * x for x in a.values())) * math.sqrt(sum(x * x for x in b.values()))
        return num / den if den else 0.0

    sims = {k: cos(vec["__self__"], vec[k]) for k in others}
    k = max(sims, key=sims.get)
    return round(sims[k], 3), k


def phash(img: Image.Image) -> int:
    a = np.asarray(img.convert("L").resize((32, 32), Image.LANCZOS), dtype=np.float64)
    n = 32
    c = np.array([[math.cos(math.pi * (2 * x + 1) * u / (2 * n)) for x in range(n)] for u in range(n)])
    d = c @ a @ c.T
    low = d[:8, :8].flatten()[1:]
    bits = low > np.median(low)
    return int("".join("1" if b else "0" for b in bits), 2)


def keyframe_hashes(mp4: str, duration: float) -> list[str]:
    out = []
    for frac in (0.15, 0.5, 0.85):
        p = subprocess.run([FFMPEG, "-v", "error", "-ss", f"{duration * frac:.2f}", "-i", mp4, "-frames:v", "1",
                            "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
        from io import BytesIO
        out.append(f"{phash(Image.open(BytesIO(p.stdout))):016x}")
    return out


def canonical_pillar(p):
    """Pilar kanonik dari alias di strategy/ideas.yaml; nama tak dikenal dikembalikan apa adanya."""
    import yaml
    from ..paths import ROOT
    f = ROOT / "strategy" / "ideas.yaml"
    al = (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("pillar_aliases", {}) if f.exists() else {}
    for k, names in al.items():
        if p == k or p in names:
            return k
    return p


def uniqueness(vid: str, meta: dict, mp4: str, duration: float, add):
    others_meta = {}
    for p in sorted(PUBLISH_META.glob("*.json")):
        if p.stem != vid:
            m = json.loads(p.read_text(encoding="utf-8"))
            others_meta[p.stem] = m
    doc = meta["title"] + " " + " ".join(meta["narration_scenes"])
    # video panjang turunan sebuah Short: Short asal dinilai dengan cek porsi isi baru per kalimat (qc.longform),
    # karena satu dokumen panjang tentang topik yang sama selalu mirip secara kata kunci. Video lain tetap dibandingkan.
    src = meta.get("derived_from")
    sim, who = tfidf_max_sim(doc, {k: m["title"] + " " + " ".join(m.get("narration_scenes", []))
                                   for k, m in others_meta.items() if k != src})
    add("keunikan", f"kemiripan teks (TF-IDF cosine) < {TEXT_SIM_MAX}" + (f", di luar Short asal {src}" if src else ""),
        sim < TEXT_SIM_MAX, f"{sim} (vs {who})" if who else 0, f"< {TEXT_SIM_MAX}")
    hashes = keyframe_hashes(mp4, duration)
    closest = (64, None)
    for k in others_meta:
        rp = QC_REPORTS / f"{k}.json"
        if not rp.exists():
            continue
        for h2 in json.loads(rp.read_text(encoding="utf-8")).get("keyframe_phash", []):
            for h in hashes:
                dist = bin(int(h, 16) ^ int(h2, 16)).count("1")
                if dist < closest[0]:
                    closest = (dist, k)
    add("keunikan", "frame kunci tidak hampir identik dengan video lain (pHash)", closest[0] >= PHASH_MIN_DIST,
        f"jarak min {closest[0]} bit" + (f" (vs {closest[1]})" if closest[1] else ""), f">= {PHASH_MIN_DIST}")
    long_form = meta.get("format") == "long"   # video panjang dibandingkan dengan video panjang sebelumnya saja
    prev = [k for k, m in others_meta.items() if k < vid and (m.get("format") == "long") == long_form]
    prev_id = prev[-1] if prev else None
    prev_pillar = others_meta[prev_id].get("pillar") if prev_id else None
    # nama lama (mis. map_distortion) dipetakan ke pilar kanonik di strategy/ideas.yaml (pillar_aliases)
    same = prev_id is not None and canonical_pillar(prev_pillar) == canonical_pillar(meta.get("pillar"))
    add("keunikan", "pilar berbeda dari video sebelumnya", not same,
        f"{meta.get('pillar')} (sebelumnya {prev_id}: {prev_pillar})", "berbeda")
    return hashes, {"text_sim": sim, "text_sim_vs": who, "phash_min_dist": closest[0]}


# ---------------- lisensi ----------------
IMPLIED = ["natural_earth", "inter_font", "kokoro_tts"]


def licensing(meta: dict, add):
    reg = registry()
    used = meta.get("sources_used", [])
    unknown = [s for s in used if s not in reg]
    add("lisensi", "semua sumber/aset terdaftar di registri dengan lisensi", not unknown and
        all(reg[s].get("license") for s in used if s in reg), unknown or used, "semua terdaftar")
    missing = [s for s in IMPLIED if s not in used]
    add("lisensi", "aset wajib tercatat (peta, font, suara)", not missing, missing or "lengkap", "lengkap")
    lacking = []
    for s in used:
        r = reg.get(s, {})
        if r.get("attribution_required"):
            lacking += [f"{s}: '{t}'" for t in r.get("must_contain", []) if t not in meta["description"]]
    add("lisensi", "atribusi wajib ada di deskripsi", not lacking, lacking or "lengkap", "lengkap")


# ---------------- metadata ----------------
def metadata(meta: dict, add):
    add("metadata", "judul <= 100 karakter", len(meta["title"]) <= 100, len(meta["title"]), "<= 100")
    add("metadata", "deskripsi memuat sumber", "Sources:" in meta["description"], "Sources:" in meta["description"],
        "ada")
    tags = meta.get("hashtags", [])
    add("metadata", "3-5 hashtag", 3 <= len(tags) <= 5 and all(t.startswith("#") for t in tags), len(tags), "3-5")
    ai = meta.get("ai_disclosure", {})
    add("metadata", "status label konten AI tercatat", "altered_or_synthetic_realistic" in ai,
        ai.get("altered_or_synthetic_realistic"), "tercatat")
    add("metadata", "status draft (belum diupload)", str(meta.get("status", "")).startswith("draft"),
        meta.get("status"), "draft")
