"""Metadata, fakta, dan subtitle film L005: python3 prototype/ada_1921/film/meta.py [<folder render>]
Tanpa argumen menulis publish/metadata dan research/facts; dengan folder juga menulis SRT di sana."""
import json
import sys
from pathlib import Path

R, F = Path(__file__).resolve().parents[3], Path(__file__).parent
ID = "L005_ada_blackjack"
RES, WIKI = "ada_research", "wikipedia"
FACTS = {
    "lahir": ("born near Nome in 1898 or 1899; died 29 May 1983, age 85", WIKI),
    "keluarga": ("married at 16; three children", WIKI),
    "upah": ("50 dollars a month; supplies for 6 months", RES),
    "tiba": ("landed 15 September 1921; no ship in 1922", RES),
    "keberangkatan": ("three men left 28 January 1923", RES),
    "catatan": ("diary entries 2 April, 23 June, 28 June 1923", RES),
    "tuduhan": ("Noice accusation, 11 February 1924; 10 torn pages; 2 sources for the retraction", RES),
    "pulau": ("about 140 km from Siberia; Karluk survivors 1914; Soviet removal 1924", WIKI),
    "harian": ("14 days; 25 people missing from the Joyita in 1955", RES),
}


def texts(o):
    for k, v in o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else ():
        if k in ("s", "sub", "label") and isinstance(v, str):
            yield v
        else:
            yield from texts(v)


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def main():
    tl, film = json.loads((F / "build/timeline.json").read_text()), json.loads((F / "build/film.json").read_text())
    title, *rest = (F / "deskripsi.txt").read_text().strip().split("\n")
    body = "\n".join(rest).strip()
    chapters = "\n".join(f"{int(s['a']) // 60}:{int(s['a']) % 60:02} {s['chapter']}" for s in tl["shots"] if s["chapter"])
    desc = f"{body}\n\nCHAPTERS\n{chapters}\n\n#history #arctic #mystery #documentary"   # bab sesudah Sources: cek fakta membaca bagian sebelumnya
    meta = dict(id=ID, title=title, description=desc, hashtags=["#history", "#arctic", "#mystery", "#documentary"],
                tags=["Ada Blackjack", "Wrangel Island", "Arctic survival", "true story", "history mystery", "Stefansson", "documentary"],
                pillar="mystery", format="long",
                sources_used=[RES, WIKI, "natural_earth", "inter_font", "kokoro_tts", "copernicus_dem_glo30"],
                narration_scenes=[x["en"] for x in tl["lines"]], screen_texts=list(dict.fromkeys(texts(film))),
                voice="am_michael", caption_bottom_max=1062, whisper_hotwords=False,
                ai_disclosure={"altered_or_synthetic_realistic": True, "flag_for_review": False,
                               "reason": "Sosok, hewan, kapal, dan pulau adalah rekonstruksi 3D (berlabel di layar); suara narasi AI."},
                status="draft - belum diupload")
    (R / f"publish/metadata/{ID}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    facts = {k: dict(kind="text", display=d, source=s, method="dibaca dari halaman sumber; rincian di plans/L005_ada_blackjack.md",
                     accessed="2026-12-23") for k, (d, s) in FACTS.items()}
    (R / f"research/facts/{ID}.json").write_text(json.dumps({"id": ID, "facts": facts}, indent=2, ensure_ascii=False) + "\n")
    if len(sys.argv) > 1:
        for lang in ("en", "id"):
            (Path(sys.argv[1]) / f"{ID}.{lang}.srt").write_text("".join(
                f"{i}\n{stamp(x['t'])} --> {stamp(x['t'] + x['d'])}\n{x[lang]}\n\n" for i, x in enumerate(tl["lines"], 1)))


if __name__ == "__main__":
    main()
