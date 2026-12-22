"""Metadata + fakta untuk upload film U-2 -> publish/metadata, research/facts
python3 prototype/u2_1960/film/meta.py            # video panjang
python3 prototype/u2_1960/film/meta.py <youtube id video panjang>   # dua Short, dengan tautan ke video panjang"""
import json
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[3]
EIS, CIA, US, WIKI, NE = "eisenhower_library", "cia_u2_history", "us_gov_photos", "wikipedia", "natural_earth"
SRC = [EIS, CIA, US, "anefo", "terrain_tiles_aws", WIKI, NE, "inter_font", "kokoro_tts"]
SHORT_USED = [EIS, CIA, US, WIKI, NE, "inter_font", "kokoro_tts"]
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


def write(vid, base, fmt, title, desc, hashtags, bottom, loc=None, parent=None):
    tl = json.loads((base / "timeline.json").read_text())
    film = json.loads((base / "film.json").read_text())
    m = dict(id=vid, title=title, description=desc, hashtags=hashtags, tags=TAGS, pillar="mystery", format=fmt, sources_used=SHORT_USED if parent else SRC,
             narration_scenes=[x["en"] for x in tl["lines"]], screen_texts=list(dict.fromkeys(texts(film))), voice="am_michael",
             caption_bottom_max=bottom, ai_disclosure=AI, status="draft - belum diupload")
    if parent:
        m["derived_from"] = parent
    if loc:
        m["localizations"] = {"id": loc}
    (R / f"publish/metadata/{vid}.json").write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n")
    f = {k: dict(kind="text", display=d, source=s, method="dibaca dari dokumen/halaman sumber; rincian di plans/L003_u2_1960.md",
                 accessed="2026-12-22") for k, (d, s) in FACTS.items()}
    (R / f"research/facts/{vid}.json").write_text(json.dumps({"id": vid, "facts": f}, indent=2, ensure_ascii=False) + "\n")


SHORT_SRC = """Sources:
- Documents: Eisenhower Library / U.S. National Archives, U-2 Spy Plane Incident.
- CIA history of the U-2 program, chapter 4; statement concerning Francis Gary Powers, 1962.
- Facts: Wikipedia (CC BY-SA 4.0), 1960 U-2 incident.
- Images: White House; U.S. Air Force; NASA; FBI; Library of Congress (Warren K. Leffler). Scenes marked "3D RECONSTRUCTION" are computer made.
- Narration: AI-generated voice (Kokoro TTS)."""
SHORTS = [
    ("0034_u2_cover_page", "s1", "This page was typed before they knew the pilot was alive #history #coldwar",
     "On May 2, 1960, one day after a U-2 spy plane was lost over the Soviet Union, a top secret page described a weather flight. Officials believed the pilot could not have survived.",
     "Halaman ini diketik sebelum mereka tahu pilotnya hidup #sejarah",
     "Pada 2 Mei 1960, sehari setelah pesawat mata-mata U-2 hilang di atas Uni Soviet, satu halaman sangat rahasia menyebutnya penerbangan cuaca. Para pejabat yakin pilotnya tidak mungkin selamat."),
    ("0035_u2_push_from_behind", "s2", "A push from behind, then an orange glare. How did he survive? #history #coldwar",
     "Francis Gary Powers described what happened to his U-2 over the Soviet Union in May 1960. Washington announced a lost weather flight over Turkey. The photo at the end was taken in the U.S. Senate in 1962.",
     "Dorongan dari belakang, lalu cahaya jingga. Bagaimana ia selamat? #sejarah",
     "Francis Gary Powers menceritakan apa yang terjadi pada U-2 miliknya di atas Uni Soviet, Mei 1960. Washington mengumumkan penerbangan cuaca yang hilang di atas Turki. Foto di akhir diambil di Senat AS tahun 1962."),
]


if __name__ == "__main__":
    F = Path(__file__).parent
    if len(sys.argv) > 1:
        url = f"https://youtu.be/{sys.argv[1]}"
        for vid, k, title, d, tid, did in SHORTS:
            tail = f"\n\n{SHORT_SRC}\n\n#Shorts #history #coldwar #declassified"
            write(vid, F / f"build_{k}", "short", title, f"{d}\n\nFull story: {url}{tail}", ["#Shorts", "#history", "#coldwar", "#declassified"], 1620,
                  dict(title=tid, description=f"{did}\n\nCerita lengkap: {url}{tail}"), "L003_u2_1960")
    else:
        write("L003_u2_1960", F / "build", "long", "The Spy Plane Lie: What Washington Wrote Before It Knew the Pilot Was Alive",
              (F / "deskripsi.txt").read_text().strip(), ["#coldwar", "#history", "#declassified", "#documentary"], 1062)
