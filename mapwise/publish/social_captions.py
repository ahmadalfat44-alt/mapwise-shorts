"""Caption TikTok & Instagram Reels dari metadata YouTube yang sama (publish/metadata/<id>.json).

Prinsip: isi sama dengan YouTube (tidak ada klaim baru), hanya bentuknya disesuaikan per platform.
- Judul tanpa hashtag di baris pertama sebagai hook, lalu ringkasan fakta dari deskripsi.
- Pertanyaan penutup dari narasi (ajakan komentar).
- Sumber tetap dicantumkan (Wikipedia CC BY-SA dan World Bank CC BY mewajibkan atribusi), suara AI diungkapkan.
- TikTok: feed hanya menampilkan 1-2 baris, jadi hook + pertanyaan di atas, sumber dipadatkan jadi satu baris.
- Instagram: hook + fakta, ajakan save/share (sinyal kuat di Reels), sumber per baris.
- #Shorts dibuang (khusus YouTube). Instagram maks. 5 hashtag (aturan Instagram sejak Des 2025);
  TikTok juga dibatasi 5 agar tidak terlihat spam.
"""
import re

MAX_CAPTION = 2200          # batas TikTok & Instagram
MAX_TAGS = 5
EXTRA_TAGS = {
    "tiktok": ["#geography", "#learnontiktok"],
    "instagram": ["#geography", "#mapfacts"],
}
CTA = {
    "tiktok": "Follow for a new map story every day.",
    "instagram": "Save this for later and send it to someone who loves maps. New map story every day.",
}


def _split_description(desc: str) -> tuple[str, list[str]]:
    body, _, rest = desc.partition("\n\nSources:")
    body = body.strip()
    sources = []
    for line in rest.splitlines():
        line = line.strip()
        if not line:
            if sources:
                break
            continue
        if line.startswith("#"):
            break
        sources.append(line.lstrip("- ").strip())
    return body, sources


def _short_source(line: str) -> str:
    """Rapikan spasi; label 'History:' / 'Map data:' dibuang. URL & lisensi tetap (wajib untuk CC BY-SA)."""
    line = re.sub(r"\s+", " ", line).strip()
    return re.sub(r"^(History|Map data|Data|Population|Source)\s*:\s*", "", line, flags=re.I)


def hashtags(meta: dict, platform: str) -> list[str]:
    tags, seen = [], set()
    for t in list(meta.get("hashtags") or []) + EXTRA_TAGS[platform]:
        t = "#" + t.lstrip("#").strip()
        if t.lower() in ("#shorts", "#short", "#youtubeshorts") or t.lower() in seen or len(t) < 2:
            continue
        seen.add(t.lower())
        tags.append(t)
    return tags[:MAX_TAGS]


def caption(meta: dict, platform: str) -> str:
    if platform not in EXTRA_TAGS:
        raise ValueError(f"platform tidak dikenal: {platform}")
    title = re.sub(r"\s*#\w+", "", meta.get("title", "")).strip()
    body, sources = _split_description(meta.get("description", ""))
    scenes = meta.get("narration_scenes") or []
    question = scenes[-1].strip() if scenes and "?" in scenes[-1] else ""
    ai_voice = any(s.lower().startswith("narration:") for s in sources)
    sources = [_short_source(s) for s in sources if not s.lower().startswith("narration:")]

    if platform == "tiktok":
        parts = [title + (f" {question}" if question else ""), body, CTA[platform]]
        tail = ("Sources: " + "; ".join(x.rstrip(".") for x in sources)) if sources else ""
        if ai_voice:
            tail = (tail + " | " if tail else "") + "AI-generated voice."
        parts.append(tail)
    else:
        parts = [title, body]
        if question:
            parts.append(question)
        parts.append(CTA[platform])
        if sources:
            parts.append("Sources:\n" + "\n".join(f"- {s}" for s in sources))
        if ai_voice:
            parts.append("Narration: AI-generated voice.")
    tags = " ".join(hashtags(meta, platform))
    text = "\n\n".join(p for p in parts if p)
    room = MAX_CAPTION - len(tags) - 2
    if len(text) > room:          # potong sumber terakhir dulu, bukan hook
        text = text[: room - 1].rstrip() + "…"
    return f"{text}\n\n{tags}".strip()
