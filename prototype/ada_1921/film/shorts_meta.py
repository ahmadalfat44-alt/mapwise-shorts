"""Metadata, fakta, dan subtitle dua Short L005: python3 prototype/ada_1921/film/shorts_meta.py <s1|s2> [<folder render>]
Dengan folder juga menulis SRT di sana."""
import json
import sys
from pathlib import Path

from meta import RES, WIKI, FACTS, stamp, texts

R, F = Path(__file__).resolve().parents[3], Path(__file__).parent
FULL = "https://youtu.be/O09XYjqifFU"
SHORTS = {
    "s1": ("0043_ada_bear", "A polar bear came to her camp. She was alone. #history #arctic",
           "Ada Blackjack went to Wrangel Island to sew and cook. In 1923 she was left alone there, with polar bears close to camp.",
           "Perempuan ini datang untuk menjahit, lalu sendirian menghadapi beruang kutub #sejarah",
           "Ada Blackjack pergi ke Pulau Wrangel untuk menjahit dan memasak. Tahun 1923 ia ditinggal sendirian di sana, dengan beruang kutub di dekat perkemahan."),
    "s2": ("0044_ada_accusation", "She survived the Arctic. Then she was accused of letting a man die. #history #mystery",
           "Harold Noice accused Ada Blackjack of not doing enough to save Lorne Knight. It is not a proven fact, and he later took it back.",
           "Ia selamat dari Arktik, lalu dituduh membiarkan seorang pria meninggal #sejarah",
           "Harold Noice menuduh Ada Blackjack tidak berbuat cukup untuk menyelamatkan Lorne Knight. Tuduhan itu bukan fakta yang terbukti, dan belakangan ia menariknya."),
}
SRC = """Sources:
- Ada Blackjack's diary and papers, Dartmouth College Library: https://collections.dartmouth.edu/archive/text/ada-blackjack/diplomatic/mss8-adablackjack-diary-diplomatic.html
- U.S. National Park Service: https://www.nps.gov/articles/000/ada-blackjack-stranded-on-Wrangel-island.htm
- Wikipedia (CC BY-SA 4.0): https://en.wikipedia.org/wiki/Ada_Blackjack
- Computer-made scenes are reconstructions. Cards are summaries made by Mapwise, not original pages.
- Narration: AI-generated voice (Kokoro TTS)."""


def main():
    k = sys.argv[1]
    vid, title, en, title_id, idn = SHORTS[k]
    tl, film = (json.loads((F / f"build_{k}/{n}.json").read_text()) for n in ("timeline", "film"))
    desc = f"{en}\n\nFull story: {FULL}\n\n{SRC}\n\n#Shorts #history #arctic #mystery"
    meta = dict(id=vid, title=title, description=desc, hashtags=["#Shorts", "#history", "#arctic", "#mystery"],
                tags=["Ada Blackjack", "Wrangel Island", "Arctic survival", "true story", "history mystery"],
                pillar="mystery", format="short", sources_used=[RES, WIKI, "natural_earth", "inter_font", "kokoro_tts"],
                narration_scenes=[x["en"] for x in tl["lines"]], screen_texts=list(dict.fromkeys(texts(film))),
                voice="am_michael", caption_bottom_max=1620,
                ai_disclosure={"altered_or_synthetic_realistic": True, "flag_for_review": False,
                               "reason": "Sosok, hewan, dan pulau adalah rekonstruksi 3D (berlabel di layar); suara narasi AI."},
                status="draft - belum diupload", derived_from="L005_ada_blackjack",
                localizations={"id": {"title": title_id, "description": f"{idn}\n\nCerita lengkap: {FULL}\n\n{SRC}\n\n#Shorts #history #arctic #mystery"}})
    (R / f"publish/metadata/{vid}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    facts = {n: dict(kind="text", display=FACTS[n][0], source=FACTS[n][1], accessed="2026-12-23",
                     method="dibaca dari halaman sumber; rincian di plans/L005_ada_blackjack.md")
             for n in ("tiba", "keberangkatan", "catatan", "tuduhan")}
    (R / f"research/facts/{vid}.json").write_text(json.dumps({"id": vid, "facts": facts}, indent=2, ensure_ascii=False) + "\n")
    if len(sys.argv) > 2:
        for lang in ("en", "id"):
            (Path(sys.argv[2]) / f"{vid}.{lang}.srt").write_text("".join(
                f"{i}\n{stamp(x['t'])} --> {stamp(x['t'] + x['d'])}\n{x[lang]}\n\n" for i, x in enumerate(tl["lines"], 1)))


if __name__ == "__main__":
    main()
