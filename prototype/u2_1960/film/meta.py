"""Metadata + fakta untuk upload film U-2: python3 prototype/u2_1960/film/meta.py -> publish/metadata, research/facts"""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[3]
U = R / "renders/u2"
EIS, CIA, US, WIKI, NE = "eisenhower_library", "cia_u2_history", "us_gov_photos", "wikipedia", "natural_earth"
SRC = [EIS, CIA, US, "anefo", "terrain_tiles_aws", WIKI, NE, "inter_font", "kokoro_tts"]
FACTS = {
    "pesawat": ("U-2 lost on May 1, 1960", CIA), "memo": ("memo of April 25, 1960; one operation prior to May 1", EIS),
    "rilis": ("NASA release and Khrushchev's first announcement, May 5, 1960", EIS),
    "pilot_hidup": ("Khrushchev reveals the living pilot, May 7, 1960", CIA), "ike": ("Eisenhower statement, May 11, 1960", EIS),
    "tukar": ("sentenced to 10 years; exchanged February 10, 1962", CIA), "silver": ("Silver Star, 2012", US),
    "dokumen": ("cover plan dated 2 May 1960", EIS),
}
TAGS = ["U-2 incident", "Francis Gary Powers", "Cold War", "declassified documents", "CIA", "spy plane", "Eisenhower", "Khrushchev", "1960",
        "history documentary"]
AI = {"altered_or_synthetic_realistic": True, "flag_for_review": False,
      "reason": "Adegan penerbangan adalah rekonstruksi 3D dari peristiwa nyata (berlabel di layar); suara narasi AI."}


def texts(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("s", "sub") and isinstance(v, str):
                yield v
            else:
                yield from texts(v)
    elif isinstance(o, list):
        for v in o:
            yield from texts(v)


def write(vid, base, fmt, title, desc, hashtags, bottom, loc=None):
    tl = json.loads((base / "timeline.json").read_text())
    film = json.loads((base / "film.json").read_text())
    m = dict(id=vid, title=title, description=desc, hashtags=hashtags, tags=TAGS, pillar="mystery", format=fmt, sources_used=SRC,
             narration_scenes=[x["en"] for x in tl["lines"]], screen_texts=list(dict.fromkeys(texts(film))), voice="am_michael",
             caption_bottom_max=bottom, ai_disclosure=AI, status="draft - belum diupload")
    if loc:
        m["localizations"] = {"id": loc}
    (R / f"publish/metadata/{vid}.json").write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n")
    f = {k: dict(kind="text", display=d, source=s, method="dibaca dari dokumen/halaman sumber; rincian di plans/L003_u2_1960.md",
                 accessed="2026-12-22") for k, (d, s) in FACTS.items()}
    (R / f"research/facts/{vid}.json").write_text(json.dumps({"id": vid, "facts": f}, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    desc = (R / "prototype/u2_1960/film/deskripsi.txt").read_text().strip()
    write("L003_u2_1960", U, "long", "The Spy Plane Lie: What Washington Wrote Before It Knew the Pilot Was Alive", desc,
          ["#coldwar", "#history", "#declassified", "#documentary"], 1062)
