"""Metadata + fakta film L004 -> publish/metadata, research/facts
python3 prototype/highjump_1947/film/meta.py [<youtube id video panjang>]   # id dipakai untuk tautan di kedua Short"""
import json
import sys
from pathlib import Path

R, F = Path(__file__).resolve().parents[3], Path(__file__).parent
WIKI, RES, NE = "wikipedia", "highjump_research", "natural_earth"
BASE = [RES, WIKI, NE, "inter_font", "kokoro_tts"]
FACTS = {
    "jatuh": ("December 30, 1946: PBM Mariner crash, Thurston Island, 9 aboard, 3 dead", RES), "selamat": ("Six survivors rescued after 13 days", RES),
    "ekspedisi": ("13 ships, 33 aircraft, 4,700 men", WIKI), "foto": ("about 70,000 aerial photographs", RES),
    "schwabenland": ("German expedition off Queen Maud Land, January 19 to February 15, 1939", RES),
    "u530": ("U-530 reached Mar del Plata on July 10, 1945", WIKI), "u977": ("U-977 reached Mar del Plata on August 17, 1945", WIKI),
    "argus": ("three nuclear tests, August 27 to September 6, 1958; public in March 1959", RES), "jarak": ("closest Argus test about 2,280 km from the claimed base", RES),
    "berangkat": ("expedition of 1938-39 (39 = 1939), left Hamburg December 17, 1938", RES), "makam": ("burial on day 7", RES), "jalan": ("10 miles, about 16 km, to open water", RES),
    "es": ("about 1,000 km under ice, there and back", RES), "sisi": ("about 3,200 km from Thurston Island to the claimed base, calculated", RES), "bunger": ("Bunger Hills lakes, 1947", RES),
}
TAGS = ["Antarctica", "Operation Highjump", "Richard Byrd", "1946 plane crash", "U-530", "Operation Argus", "history documentary", "conspiracy theory"]
AI = {"altered_or_synthetic_realistic": True, "flag_for_review": False,
      "reason": "Pesawat, bangkai, ledakan, dan kapal selam adalah rekonstruksi 3D (berlabel di layar); suara narasi AI."}


def texts(o):
    for k, v in o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) else ():
        if k in ("s", "sub", "label") and isinstance(v, str):
            yield v
        else:
            yield from texts(v)


def write(vid, base, fmt, title, desc, hashtags, bottom, sources, loc=None, parent=None):
    tl, film = json.loads((base / "timeline.json").read_text()), json.loads((base / "film.json").read_text())
    m = dict(id=vid, title=title, description=desc, hashtags=hashtags, tags=TAGS, pillar="mystery", format=fmt, sources_used=sources,
             narration_scenes=[x["en"] for x in tl["lines"]], screen_texts=list(dict.fromkeys(texts(film))), voice="am_michael", caption_bottom_max=bottom,
             ai_disclosure=AI, status="draft - belum diupload")
    if parent:
        m["derived_from"] = parent
    if loc:
        m["localizations"] = {"id": loc}
    (R / f"publish/metadata/{vid}.json").write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n")
    f = {k: dict(kind="text", display=d, source=s, method="dibaca dari halaman sumber; rincian di plans/L004_highjump_1947.md", accessed="2026-12-23") for k, (d, s) in FACTS.items()}
    (R / f"research/facts/{vid}.json").write_text(json.dumps({"id": vid, "facts": f}, indent=2, ensure_ascii=False) + "\n")


SHORT_SRC = """Sources:
- Summerhayes & Beeching, Polar Record, 2007; Smithsonian Air & Space; south-pole.com; U.S. report DNA 6039F.
- Wikipedia (CC BY-SA 4.0): 1946 Antarctica PBM Mariner crash; Operation Highjump.
- Map data: Natural Earth. Scenes marked "3D RECONSTRUCTION" are computer made.
- Narration: AI-generated voice (Kokoro TTS)."""
SHORTS = [
    ("0036_highjump_13_days", "s1", "Three names were painted on this wing in Antarctica #history #antarctica",
     "On December 30, 1946, an American flying boat with nine men crashed on Thurston Island, Antarctica. Six were still alive, and nobody knew where they were.",
     "Tiga nama dicat di sayap ini, di Antarktika #sejarah",
     "Pada 30 Desember 1946, pesawat amfibi Amerika berisi sembilan orang jatuh di Pulau Thurston, Antarktika. Enam orang masih hidup, dan tidak ada yang tahu di mana mereka."),
    ("0037_highjump_bombs", "s2", "The secret bombs were real. But were they aimed at a base? #history #antarctica",
     "In 1958, the United States secretly tested three nuclear weapons high above the South Atlantic. A later story says they destroyed a hidden base in Antarctica. Researchers found no evidence for that base.",
     "Bom rahasianya nyata. Tapi apakah sasarannya pangkalan? #sejarah",
     "Tahun 1958, Amerika Serikat diam-diam menguji tiga senjata nuklir tinggi di atas Atlantik Selatan. Cerita yang muncul belakangan menyebut bom itu menghancurkan pangkalan tersembunyi di Antarktika. Peneliti tidak menemukan bukti adanya pangkalan itu."),
]

if __name__ == "__main__":
    write("L004_highjump_1947", F / "build", "long", "They Crashed in Antarctica. Then the Rumors Began.", (F / "deskripsi.txt").read_text().strip(),
          ["#history", "#antarctica", "#mystery", "#documentary"], 1062, [*BASE, "highjump_navy_photos", "copernicus_sentinel2", "copernicus_dem_glo30"])
    link = f"\n\nFull story: https://youtu.be/{sys.argv[1]}" if len(sys.argv) > 1 else ""
    for vid, k, title, d, tid, did in SHORTS:
        tail = f"\n\n{SHORT_SRC}\n\n#Shorts #history #antarctica #mystery"
        write(vid, F / f"build_{k}", "short", title, d + link + tail, ["#Shorts", "#history", "#antarctica", "#mystery"], 1620, BASE,
              dict(title=tid, description=did + link.replace("Full story", "Cerita lengkap") + tail), "L004_highjump_1947")
