"""Storyboard L005: gambar, kamera, teks, dan label tiap shot. Membaca timeline.json (voice.py), menulis renders/ada/film.json.
Shot yang punya blender3d/scenes/L005_sNN.json memakai klip Blender itu; yang belum punya memakai kartu atau peta."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "blender3d"), str(ROOT), str(Path(__file__).parent)]
import scene_spec  # noqa: E402
from cards import CARDS  # noqa: E402
from mapwise import dual_subs  # noqa: E402

B = ROOT / "renders/ada"
T = json.loads((B / "timeline.json").read_text())
L = {s["id"]: [x["t"] - s["a"] for x in T["lines"] if x["shot"] == s["id"]] for s in T["shots"]}
D = {s["id"]: s["b"] - s["a"] for s in T["shots"]}
GOLD, RED, BLUE, GREEN = "#ffab2e", "#ff5a43", "#8fc7ff", "#7fe0a0"
NOME, WRANGEL, SIBERIA, SEATTLE, OREGON, PALMER = (-165.4, 64.5), (-179.4, 71.2), (-179.5, 68.9), (-122.3, 47.6), (-123.0, 44.9), (-149.1, 61.6)
E = lambda p: (p[0] + 360 if p[0] > 0 else p[0], p[1])      # noqa: E731  bujur menerus melewati 180
W = (180.6, 71.2)      # Wrangel dalam bujur positif, dipakai kamera
WM = (-179.4, 71.2)


def text(s, a, b, **kw):
    return {"s": s, "t": [a, b], **kw}


def planet(sid, cam, pins=(), arcs=(), **kw):
    keys = [dict(zip(("t", "lon", "lat", "d", "tilt", "az"), (r[0] if r[0] >= 0 else D[sid], *r[1:]))) for r in cam]
    return {"type": "planet", "cam": keys, "pins": list(pins), "arcs": list(arcs), "note": "", **kw}


def pin(p, t, label, sub="", **kw):
    return {"lon": p[0], "lat": p[1], "t": t, "label": label, "sub": sub, **kw}


def arc(pts, a, b, color=GOLD):
    return {"pts": pts, "t": [a, b], "color": color, "w": .004}


def card(sid, k):
    """Satu kartu di meja; kamera selalu bergerak pelan, arah berganti tiap kartu."""
    _, rows, mark, src = CARDS[sid]
    d, s = D[sid], 1 if k % 2 else -1
    keys = [(0, .12 * s, -.16, 2.1, 34, 9 * s, 0), (d * .5, 0, .06, 1.8, 27, 2 * s, 0), (d, -.05 * s, .1, 1.72, 24, -5 * s, 0)]   # kartu di atas subtitle
    stamps = [{"tex": f"{mark}.png", "sheet": 0, "u": .76, "v": .82, "w": .38, "t": round(d * .55, 2)}] if mark else []
    return {"type": "desk", "sheets": [{"tex": f"{sid}.jpg", "w": 1.6, "x": 0, "z": 0, "rot": 1.6 * s, "curl": .02}],
            "cam": [dict(zip(("t", "x", "z", "d", "tilt", "az", "roll"), r)) for r in keys], "marks": [], "stamps": stamps,
            "light": {"follow": 1, "power": 90, "angle": .8}, "src": src}


def maps():
    """Shot berbasis globe."""
    return {
        "s03": planet("s03", [(0, 180.6, 62, 2.0, 0, 0), (-1, 180.6, 71.2, .55, 24, 0)], [pin(WM, 1.0, "Wrangel Island", "Alone, 1923", dx=60, dy=-70)]),
        "s05": planet("s05", [(0, -150, 55, 2.6, 0, 0), (-1, -165, 64, .7, 18, 0)], [pin(NOME, 2.5, "Nome, Alaska", "Born 1898 or 1899", dx=60, dy=-70)]),
        "s11": planet("s11", [(0, -105, 62, 2.6, 0, 0), (-1, -170, 70, 1.4, 10, 0)], [pin((-97, 60), 1.0, "Canada"), pin(WM, L["s11"][1], "Wrangel Island", "Stefansson's plan", dx=-60, dy=-70)]),
        "s12": planet("s12", [(0, 178, 66, 1.5, 0, 0), (-1, 180.6, 71, .8, 20, 0)], [pin(WM, .8, "Wrangel Island", "To be claimed", dx=60, dy=-70)], src="SCHEMATIC"),
        "s13": planet("s13", [(0, 180.6, 70, .9, 0, 0), (-1, 180.6, 70, .42, 18, 0)], [pin(WM, .5, "Wrangel", dx=60, dy=-50), pin(SIBERIA, 1.2, "Siberia", "Russia", dx=-60, dy=50), {**pin((-176, 70.1), L["s13"][1] + .8, "ABOUT 140 KM", color="#ffcf87", bare=True, dx=190, dy=0, size=46)}], [arc([WM, SIBERIA], L["s13"][1], L["s13"][1] + 1.5)]),
        "s14": planet("s14", [(0, 184, 72, .5, 10, 0), (-1, 178, 70.6, .28, 36, 8)], [pin(WM, 1.0, "Wrangel Island", "About 7,600 sq km", dx=60, dy=-80)]),
        "s16": planet("s16", [(0, -165, 62, 1.8, 0, 0), (-1, 182, 71, .6, 18, 0)], [pin(NOME, .5, "Nome", dx=60, dy=-40), pin(WM, 5.5, "15 September 1921", "Five people and a cat", dx=-60, dy=-80)], [arc([E(NOME), (190, 68), W], 1.0, 6.0, BLUE)], src="APPROXIMATE ROUTE"),
        "s17": planet("s17", [(0, 180.6, 71.2, .55, 24, 0), (-1, 188, 68, 1.0, 14, 0)], [pin(WM, .3, "Wrangel Island", "British flag raised", dx=-60, dy=-70)], [arc([W, (189, 68.5), E(NOME)], L["s17"][1], D["s17"], BLUE)], src="APPROXIMATE ROUTE"),
        "s19": planet("s19", [(0, 188, 68, 1.0, 10, 0), (-1, 182, 71, .65, 22, 0)], [pin(WM, .5, "Summer 1922", "No ship", color=RED, dx=60, dy=-70)]),
        "s20": planet("s20", [(0, 182, 71, .65, 22, 0), (-1, 176, 72, .9, 8, -8)], [pin(WM, .5, "Winter 1922-23", "Food running low", color=BLUE, dx=60, dy=-70)]),
        "s21": planet("s21", [(0, 180.6, 70.5, .55, 10, 0), (-1, 180.6, 69.8, .4, 26, 0)], [pin(WM, .5, "January 1923", "2 men, 5 dogs", dx=60, dy=-70)], [arc([WM, (-179.9, 70.0)], 1.0, 4.5), arc([(-179.9, 70.0), WM], L["s21"][1] + 1.0, L["s21"][1] + 3.5, RED)], src="SCHEMATIC, TURN-BACK POINT UNKNOWN"),
        "s22": planet("s22", [(0, 180.6, 70.5, .5, 20, 0), (-1, 180.6, 69.4, .55, 30, 0)], [pin(WM, .3, "Late January 1923", "Crawford, Maurer, Galle", dx=60, dy=-70), pin(SIBERIA, 4.0, "Siberia", dx=-60, dy=50)], [arc([WM, (-179.45, 70.0)], .8, 6.0)], src="SCHEMATIC"),
        "s23": planet("s23", [(0, 180.6, 69.6, .55, 30, 0), (-1, 180.6, 69.6, .38, 16, 6)], [pin((-179.45, 70.0), .8, "?", "Never seen again", color=RED, dx=60, dy=-50, size=60)], [arc([WM, (-179.45, 70.0)], 0, .1)], src="SCHEMATIC"),
        "s26": planet("s26", [(0, 180.6, 71.2, .9, 0, 0), (-1, 180.6, 71.2, .45, 24, -6)], [pin(WM, 1.0, "One camp", "Darkest months", dx=60, dy=-70)]),
        "s34": planet("s34", [(0, 180.6, 71.2, .4, 24, 0), (-1, 180.6, 68, 1.5, 0, 0)], [pin(WM, .3, "1 person", dx=60, dy=-60)]),
        "s36": planet("s36", [(0, 176, 71, .5, 30, 0), (-1, 184, 71, .42, 30, 0)], [pin(WM, .5, "Seal hunting", "Along the shore", dx=-60, dy=-70)]),
        "s40": planet("s40", [(0, 195, 66, 1.4, 0, 0), (-1, 182, 71, .6, 20, 0)], [pin(NOME, .3, "Nome", dx=60, dy=-30), pin(WM, L["s40"][1], "Rescue", "August 1923", color=GREEN, dx=-60, dy=-70)], [arc([E(NOME), (190, 68), W], .5, L["s40"][1], GREEN)], src="APPROXIMATE ROUTE"),
        "s41": planet("s41", [(0, 182, 71, .6, 20, 0), (-1, 192, 66, 1.3, 6, 0)], [pin(WM, .3, "Almost 2 years", "2 months alone", dx=-60, dy=-70)], [arc([W, (190, 68), E(NOME)], L["s41"][1], D["s41"], GREEN)], src="APPROXIMATE ROUTE"),
        "s53": planet("s53", [(0, -150, 58, 1.8, 0, 0), (-1, -123, 46, .9, 14, 0)], [pin(SEATTLE, 1.0, "Seattle", dx=-60, dy=-60), pin(OREGON, L["s53"][1], "Oregon", "The Knight family", dx=60, dy=50)]),
        "s57": planet("s57", [(0, 150, 60, 2.2, 0, 0), (-1, 178, 70, .9, 16, 0)], [pin((132, 43), .5, "Vladivostok", dx=-60, dy=40), pin(WM, 1.0, "1924", "Soviet ship removes settlers", color=RED, dx=60, dy=-70)], [arc([(132, 43), (163, 55), (188, 66), W], 2.0, 6.0, RED)], src="APPROXIMATE ROUTE"),
        "s60": planet("s60", [(0, -165, 64, .8, 20, 0), (-1, -150, 61, 1.0, 10, 0)], [pin(PALMER, L["s60"][2], "Palmer, Alaska", "1983", dx=60, dy=-60)]),
        "s62": planet("s62", [(0, -150, 30, 2.6, 0, 0), (-1, -172, -10, 1.4, 12, 0)], [pin((-171.8, -13.8), 2.0, "The Joyita, 1955", "25 people missing", color=RED, dx=60, dy=-60)]),
    }


BADGE = {"s04": "3D GLOBE, CLOUDS ILLUSTRATIVE", "s14": "REAL TERRAIN, 3D", "s20": "REAL TERRAIN, 3D"}
SOURCE = {"s14": "TERRAIN: COPERNICUS DEM · GROUND COLOURS ILLUSTRATIVE", "s20": "TERRAIN: COPERNICUS DEM · SNOW AND ICE ILLUSTRATIVE"}

TEXTS = {
    "s01": lambda d: [text("CLAIM", L["s01"][1], d, size=92, color=RED, bar=RED, sub="That she let her companion die")],
    "s04": lambda d: [text("WHO TOLD THE TRUTH?", .8, d - .2, size=100, x=.5, y=.66, align="center")],
    "s05": lambda d: [text("ADA BLACKJACK", L["s05"][1], d, size=60, bar=GOLD, sub="Inupiaq")],
    "s09": lambda d: [text("$50 A MONTH", L["s09"][1], d, size=84, bar=GOLD)],
    "s16": lambda d: [text("15 SEPTEMBER 1921", 5.6, d, size=60, bar=GOLD)],
    "s24": lambda d: [text("UNPROVEN", 1.0, d, size=70, bar=GOLD, color=GOLD)],
    "s42": lambda d: [text("A HERO, AT FIRST", 1.0, d, size=60, bar=GREEN)],
    "s51": lambda d: [text("THE TWIST", .5, d, size=70, bar=GREEN, color=GREEN)],
    "s62": lambda d: [text("NEXT: THE JOYITA", L["s62"][1], d - .5, size=76, bar=GOLD, sub="Subscribe to follow the evidence")],
}


def main():
    V, shots, part, k = maps(), [], 0, 0
    for s in T["shots"]:
        sid = s["id"]
        scene = ROOT / f"blender3d/scenes/L005_{sid}.json"
        if scene.exists():
            v = {"type": "frames", "dir": f"L005_{sid}", "count": scene_spec.n_frames(scene_spec.load(scene)), "fps": 30, "from": 0, "badge": BADGE.get(sid, "3D RECONSTRUCTION")}
            have = (v["count"] - 1) / 30
            if have < D[sid] * .93:
                raise SystemExit(f"klip L005_{sid} kurang panjang: {have:.1f} < {D[sid]:.1f}")
            if have < D[sid]:
                v["rate"] = round(have / D[sid], 4)         # klip dibulatkan ke 0,5 dtk: diperlambat paling banyak 7%
            if sid in SOURCE:
                v["src"] = SOURCE[sid]
        elif sid in V:
            v = dict(V[sid])
        else:
            k += 1
            v = card(sid, k)
        v.update(id=sid, a=s["a"], b=s["b"])
        if sid in TEXTS:
            v["texts"] = TEXTS[sid](D[sid])
        if s["chapter"] and s["chapter"] != "Intro":
            part += 1
            v["chapter"] = [part, s["chapter"]]
        shots.append(v)
    (B / "film.json").write_text(json.dumps({"fps": T["fps"], "duration": T["duration"], "subs": dual_subs.pairs(T["lines"]), "shots": shots}, ensure_ascii=False, indent=1))
    print(len(shots), "shot,", T["duration"], "dtk,", sum(v["type"] == "frames" for v in shots), "klip 3D")


if __name__ == "__main__":
    main()
