"""Storyboard L004: gambar, kamera, teks, dan label tiap shot. Membaca timeline.json (voice.py), menulis renders/hj/film.json.
Klip Blender dipakai sebagai urutan frame di renders/hj/src/<id>/00000.jpg (lihat clips.py)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "blender3d"), str(ROOT)]
import scene_spec  # noqa: E402
from mapwise import dual_subs  # noqa: E402

B = ROOT / "renders/hj"
T = json.loads((B / "timeline.json").read_text())
LINE = {s["id"]: [x["t"] - s["a"] for x in T["lines"] if x["shot"] == s["id"]] for s in T["shots"]}
D = {s["id"]: s["b"] - s["a"] for s in T["shots"]}
L = LINE
GOLD, RED, BLUE, GREEN = "#ffab2e", "#ff5a43", "#8fc7ff", "#7fe0a0"
THURSTON, QML = (-99.33, -71.37), (8.3, -71.85)
K = lambda rows, names: [dict(zip(names, r)) for r in rows]      # noqa: E731


def text(s, a, b, **kw):
    return {"s": s, "t": [a, b], **kw}


def photo(tex, cam, **kw):
    return {"type": "photo", "tex": tex, "tint": "#eef2f8", "cam": K(cam, ("t", "x", "y", "zoom", "push", "px", "py")), **kw}


def desk(sheets, cam, marks=(), stamps=(), **kw):
    return {"type": "desk", "sheets": sheets, "cam": K(cam, ("t", "x", "z", "d", "tilt", "az", "roll")), "marks": list(marks), "stamps": list(stamps), "light": {"follow": 1, "power": 90, "angle": .8}, **kw}


def planet(cam, pins=(), arcs=(), **kw):
    return {"type": "planet", "cam": K(cam, ("t", "lon", "lat", "d", "tilt", "az")), "pins": list(pins), "arcs": list(arcs), "note": "", **kw}


def pin(p, t, label, sub="", **kw):
    return {"lon": p[0], "lat": p[1], "t": t, "label": label, "sub": sub, **kw}


def clip(name, start=0.0, badge="3D RECONSTRUCTION", **kw):
    n = scene_spec.n_frames(scene_spec.load(ROOT / f"blender3d/scenes/{name}.json")) if (ROOT / f"blender3d/scenes/{name}.json").exists() else 300
    return {"type": "frames", "dir": name, "count": n, "fps": 30, "from": start, "badge": badge, **kw}


def st(tex, sheet, t, u=.68, v=.78, w=.5):
    return {"tex": f"{tex}.png", "sheet": sheet, "u": u, "v": v, "w": w, "t": t}


def sheet(tex, x=0.0, z=0.0, rot=0.0, w=1.3, slide=None, **kw):
    return {"tex": f"{tex}.jpg", "w": w, "x": x, "z": z, "rot": rot, "curl": .02, **({"slide": [slide, .5, -1.7, 18]} if slide is not None else {}), **kw}


V = {
    "cold": clip("L004_wreck", 4.0, xf=0),
    "whiteout": clip("L004_whiteout", xf=0, texts=[text("30 DECEMBER 1946", .8, 4.2, size=66, sub="Coast of Antarctica", bar=GOLD, ty=.74), text("RALPH LeBLANC", L["whiteout"][1] + .3, 9.2, size=50, sub="Pilot", bar=GOLD)]),
    "wreck": clip("L004_wreck"),
    "peaks": clip("L004_peaks", badge="REAL TERRAIN, 3D", src="QUEEN MAUD LAND · CONTAINS MODIFIED COPERNICUS SENTINEL DATA 2024 · COPERNICUS DEM",
                  texts=[text("CLAIM", L["peaks"][1], D["peaks"], size=92, color=RED, bar=RED, sub="A secret Nazi base in Antarctica")]),
    "title": photo("pbm", [(0, .5, .62, 1.35, .05, .01, 0), (D["title"], .5, .42, 1.08, .16, -.02, .01)], src="PBM MARINER, OPERATION HIGHJUMP · U.S. NAVY PHOTO", mono=.9,
                   texts=[text("13 DAYS ON THE ICE", L["title"][1] + 1.7, D["title"] - .1, size=118, y=.5, x=.5, align="center", sp=5, tk=.6, sub="A plane crash, a secret mission, and a legend", subsize=34)]),
    "ships": photo("ships", [(0, .62, .62, 1.42, .0, .02, 0), (D["ships"], .5, .46, 1.08, .16, -.03, .01)], src="USS YANCEY AND USS MERRICK · U.S. NATIONAL ARCHIVES 196474",
                   texts=[text("13 SHIPS", L["ships"][1], L["ships"][2], size=84, bar=GOLD), text("33 AIRCRAFT", L["ships"][2], L["ships"][3], size=84, bar=GOLD), text("4,700 MEN", L["ships"][3], D["ships"], size=84, bar=GOLD)]),
    "byrd": photo("byrd", [(0, .5, .6, 1.02, 0, .01, 0), (4.6, .52, .42, 1.3, .08, 0, 0), (D["byrd"], .5, .36, 1.42, .12, -.02, 0)], src="RICHARD BYRD AT LITTLE AMERICA, 1947 · U.S. NAVY PHOTO",
                  texts=[text("RICHARD BYRD", 1.4, 4.7, size=60, sub="Officer in charge", bar=GOLD), text("70,000 PHOTOGRAPHS", L["byrd"][1] + 1.2, D["byrd"], size=60, bar=GOLD)]),
    "orders": desk([sheet("orders", w=1.6, rot=-2)], [(0, .1, -.7, 2.3, 38, 14, 0), (L["orders"][1], 0, -.1, 1.75, 28, 5, 0), (L["orders"][2], .0, .05, 1.6, 26, 0, 0), (D["orders"], .0, .2, 1.65, 28, -5, 0)],
                   [dict(x0=.055, x1=.9, y=.346, h=.06, t=L["orders"][1] + .5, dur=1.0), dict(x0=.055, x1=.95, y=.43, h=.06, t=L["orders"][1] + 1.7, dur=1.0), dict(x0=.055, x1=.93, y=.767, h=.06, t=L["orders"][2] + .3, dur=.9, color="#ff9a5a")],
                   [st("verified", 0, L["orders"][2] + 1.3, u=.76, v=.9, w=.42)], src="QUOTED IN SUMMERHAYES & BEECHING, POLAR RECORD, 2007"),
    "little": photo("little", [(0, .66, .72, 1.7, 0, .01, 0), (D["little"], .5, .5, 1.1, .14, -.01, .01)], src="LITTLE AMERICA IV, 1947 · U.S. NAVY PHOTO"),
    "cockpit": clip("L004_wreck", 7.7),
    "names": photo("pbm", [(0, .3, .3, 1.5, .04, .02, 0), (D["names"], .7, .5, 1.62, .12, -.02, 0)], src="ANOTHER PBM MARINER OF THE EXPEDITION · U.S. NAVY PHOTO", mono=1,
                   texts=[text("LOPEZ", L["names"][3], D["names"], size=84, y=.52, color="#ffd83a"), text("HENDERSIN", L["names"][4], D["names"], size=84, y=.62, color="#ffd83a"), text("WILLIAMS", L["names"][5], D["names"], size=84, y=.72, color="#ffd83a")]),
    "descent": clip("L004_descent", badge="3D GLOBE, CLOUDS ILLUSTRATIVE", texts=[text("THURSTON ISLAND", 2.4, D["descent"], size=58, bar=GOLD, sub="Six survivors")]),
    "burial": desk([sheet("n1", -1.25, .02, -4, 1.15), sheet("n2", 0, -.06, 2, 1.15), sheet("n3", 1.25, .04, -2, 1.15)], [(0, -1.2, -.05, 1.7, 30, -8, 0), (L["burial"][1], 1.0, .0, 1.7, 28, 6, 0), (D["burial"], .0, .0, 3.3, 36, 0, 0)],
                   src="SOURCES: SMITHSONIAN AIR & SPACE; SOUTH-POLE.COM", texts=[text("DAY 7", .5, 4.2, size=84, bar=GOLD)]),
    "schwab": planet([(0, 4, 30, 2.5, 8, 0), (4.2, -8, -20, 2.2, 0, 0), (D["schwab"], -2, -58, 1.5, -22, 0)], [pin((10, 53.5), .3, "Hamburg", "17 December 1938", until=4.2), pin((-4, -69.4), 5.2, "Queen Maud Land", "19 January 1939", dx=60, dy=-80)],
                     [{"pts": [(8, 54), (-6, 48), (-20, 15), (-14, -30), (-4, -69.4)], "t": [.8, 6.4], "color": BLUE, "w": .004}], src="APPROXIMATE ROUTE", texts=[text("VERIFIED", L["schwab"][1] + .3, D["schwab"], size=70, bar=GREEN, color=GREEN, sub="The German Antarctic Expedition, 1938-39")]),
    "uboats": planet([(0, -30, 20, 2.6, 10, 0), (5.5, -48, -22, 1.7, 22, 0), (D["uboats"], -55, -34, 1.0, 28, 0)], [pin((-57.5, -38.0), 3.4, "Mar del Plata", "U-530: 10 July 1945", dx=70, dy=-70, until=L["uboats"][1]), pin((-57.5, -38.0), L["uboats"][1] + .3, "Mar del Plata", "U-977: 17 August 1945", dx=70, dy=-70)],
                     [{"pts": [(5, 58), (-16, 50), (-27, 15), (-29, -10), (-38, -27), (-57.5, -38)], "t": [.4, 5.4], "color": RED, "w": .004}], src="APPROXIMATE ROUTE"),
    "papers": desk([sheet("p1", -.8, 0, -3), sheet("p2", .8, .05, 3, slide=L["papers"][1] - .2)], [(0, -.8, -.35, 1.9, 34, -10, 0), (L["papers"][1] - .4, -.75, .0, 1.45, 26, -2, 0), (L["papers"][1] + 1.2, .75, .02, 1.45, 26, 4, 0), (D["papers"], .75, .1, 1.3, 25, 6, 0)],
                   [dict(x0=.055, x1=.93, y=.618, h=.07, t=L["papers"][2] + .1, dur=1.4, sheet=1)], [st("claim", 0, 3.6), st("claim", 1, L["papers"][2] + 1.5, v=.87)], src="SUMMARY CARDS, NOT ORIGINAL PAGES · POLAR RECORD, 2007"),
    "claims": desk([sheet("k1", -1.5, 0, -3), sheet("k2", 0, .05, 2, slide=L["claims"][2] - .3), sheet("k3", 1.5, -.02, -2, slide=L["claims"][3] - .3)], [(0, -1.5, -.2, 1.9, 32, -8, 0), (L["claims"][2], -.9, 0, 1.9, 28, -2, 0), (L["claims"][3], .4, 0, 1.9, 28, 3, 0), (L["claims"][3] + 2.2, 1.4, .02, 1.6, 26, 5, 0), (D["claims"], 0, 0, 3.7, 34, 0, 0)],
                   stamps=[st("claim", 0, L["claims"][1] + 1.2, v=.72), st("claim", 1, L["claims"][2] + 1.8, v=.72), st("claim", 2, L["claims"][3] + 2.6, v=.72)], src="NO EVIDENCE OFFERED FOR THESE CLAIMS · POLAR RECORD, 2007"),
    "pieces": desk([sheet("r1", -1.5, 0, 2), sheet("r2", 0, .05, -2), sheet("r3", 1.5, -.02, 3)], [(0, 0, 0, 3.7, 34, 0, 0), (L["pieces"][1] + .3, -1.4, 0, 1.75, 27, -4, 0), (L["pieces"][2] + .3, 0, .02, 1.75, 27, 0, 0), (L["pieces"][3] + .3, 1.45, 0, 1.7, 27, 4, 0), (D["pieces"], 1.5, .02, 1.5, 25, 6, 0)],
                   stamps=[st("real", 0, L["pieces"][1] + .9, v=.82, w=.4), st("real", 1, L["pieces"][2] + 1.0, v=.82, w=.4), st("real", 2, L["pieces"][3] + .7, v=.82, w=.4)]),
    "argus": clip("L004_argus", texts=[text("OPERATION ARGUS, 1958", 4.6, D["argus"], size=62, bar=GOLD, sub="Secret until March 1959")], src="U.S. DEFENSE NUCLEAR AGENCY REPORT DNA 6039F"),
    "argus_map": planet([(0, -10, -46, 1.2, 0, 0), (D["argus_map"], -4, -58, 1.45, -18, 0)], [pin((-12, -38), .2, "27 August", dx=-60, dy=-30, size=28), pin((-8, -50), .5, "30 August", dx=60, dy=-24, size=28), pin((-10, -50), .8, "6 September", dx=-60, dy=30, size=28), pin((2, -70.5), 1.6, "Supposed base area", "Claim", color=RED, dx=60, dy=-70), {**pin((-1, -60), 4.2, "2,280 KM", color="#ffcf87", bare=True, dx=130, dy=0, size=52)}],
                        [{"pts": [(-8, -50), (2, -70.5)], "t": [2.6, 5.0], "color": GOLD, "w": .004}], src="DISTANCE: POLAR RECORD, 2007"),
    "coast": planet([(0, 2, -62, 1.2, -10, 0), (D["coast"], 4, -70, .62, -30, 0)], [pin((-4, -69.4), .8, "19 January 1939", "Arrives", dx=-50, dy=-70), pin((12, -69.4), 2.2, "15 February 1939", "Leaves", dx=50, dy=-60), {**pin((4, -74), L["coast"][2], "NO BASE PLAN FOUND", color=GREEN, bare=True, dx=0, dy=20, size=46)}],
                    [{"pts": [(-4, -69.4), (4, -69.2), (12, -69.2)], "t": [.9, 3.6], "color": BLUE, "w": .003}], src="SCHEMATIC · POLAR RECORD, 2007"),
    "under_ice": clip("L004_under_ice", texts=[text("ABOUT 1,000 KM UNDER ICE", L["under_ice"][1] + 2.4, L["under_ice"][2], size=58, bar=GOLD, sub="To the coast and back, for U-530"), text("\"physically impossible\"", L["under_ice"][2] + .2, D["under_ice"], size=70, x=.5, y=.5, align="center", w=700)], src="SUMMERHAYES & BEECHING, POLAR RECORD, 2007"),
    "twosides": planet([(0, -99, -72, .8, 30, 0), (L["twosides"][3], -99, -73, .8, 28, 0), (L["twosides"][4] + 1.4, -45, -84, 1.55, 6, 0), (D["twosides"], -45, -85, 1.5, 4, 4)], [pin(THURSTON, L["twosides"][1] + .2, "LeBlanc's plane", "Thurston Island", dx=60, dy=-60), pin(QML, L["twosides"][4] + .1, "Supposed base", "Claim", color=RED, dx=60, dy=-50), {**pin((-45, -84), L["twosides"][5] + .2, "3,200 KM", color="#ffcf87", bare=True, dx=0, dy=70, size=64)}],
                       [{"pts": [THURSTON, QML], "t": [L["twosides"][4], L["twosides"][5] + .8], "color": GOLD, "w": .005, "h": .05}], src="STRAIGHT-LINE DISTANCE, CALCULATED BY MAPWISE"),
    "quote": desk([sheet("b1", -.8, 0, -2), sheet("b2", .8, .05, 3, slide=L["quote"][2] - .3)], [(0, -.8, -.4, 1.9, 34, -10, 0), (L["quote"][1], -.78, .02, 1.45, 26, -2, 0), (L["quote"][2] + .8, .7, .02, 1.5, 26, 4, 0), (D["quote"], .1, .0, 2.7, 32, 0, 0)],
                  [dict(x0=.055, x1=.62, y=.415, h=.07, t=L["quote"][1] + .4, dur=1.0), dict(x0=.055, x1=.36, y=.517, h=.07, t=L["quote"][1] + 1.4, dur=.6), dict(x0=.055, x1=.56, y=.314, h=.07, t=L["quote"][2] + 1.2, dur=.8, sheet=1, color="#ff9a5a")], src="EL MERCURIO INTERVIEW, TRANSLATED IN POLAR RECORD, 2007"),
    "bunger": planet([(0, 95, -52, 1.6, 0, 0), (D["bunger"], 100, -66.5, .5, -32, 0)], [pin((100.75, -66.28), 2.6, "Bunger Hills", "Ice-free lakes, 1947", dx=60, dy=-60)], texts=[text("VERIFIED", 4.6, D["bunger"], size=70, bar=GREEN, color=GREEN, sub="One \"lake\" was an arm of the sea")]),
    "u530": planet([(0, -25, 25, 2.5, 8, 0), (D["u530"], -45, -32, 1.8, 20, 0)], [pin((8, 58), .4, "Norway", "Spring 1945", dx=50, dy=-40, until=6), pin((-57.5, -38), 5.0, "Mar del Plata", "10 July 1945", dx=60, dy=-50)], [{"pts": [(5, 58), (-16, 50), (-27, 15), (-29, -10), (-38, -27), (-57.5, -38)], "t": [.4, 6.5], "color": RED, "w": .004}],
                   src="APPROXIMATE ROUTE", texts=[text("UNEXPLAINED", 2.2, D["u530"], size=70, bar=GOLD, color=GOLD, sub="No logbook, no explanation for the delay")]),
    "empty": clip("L004_empty", badge="REAL TERRAIN, 3D", src="QUEEN MAUD LAND · CONTAINS MODIFIED COPERNICUS SENTINEL DATA 2024 · COPERNICUS DEM", texts=[text("THE BASE: NO EVIDENCE", L["empty"][3] + .2, D["empty"], size=76, bar=RED)]),
    "rescue": photo("camera", [(0, .5, .5, 1.1, 0, .01, 0), (D["rescue"], .32, .5, 1.5, .14, -.02, 0)], src="A NAVY PHOTOGRAPHER ON THE EXPEDITION · U.S. NAVY PHOTO", texts=[text("DAY 13", L["rescue"][1], D["rescue"], size=96, bar=GOLD)]),
    "walk": photo("sled", [(0, .5, .8, 1.5, 0, 0, .01), (D["walk"], .5, .42, 1.12, .2, 0, -.02)], src="EXPEDITION SHIPS AT THE ICE EDGE · U.S. NAVY PHOTO", texts=[text("10 MILES", .8, L["walk"][1], size=84, bar=GOLD, sub="About 16 km to open water"), text("SIX RESCUED", L["walk"][1] + .1, D["walk"], size=84, bar=GREEN)]),
    "farewell": clip("L004_farewell", texts=[text("LOPEZ  ·  HENDERSIN  ·  WILLIAMS", L["farewell"][1], D["farewell"] - .5, size=54, x=.5, y=.3, align="center", sub="Still in Antarctica", subsize=30)]),
}


def main():
    shots, part = [], 0
    for s in T["shots"]:
        v = dict(V[s["id"]], id=s["id"], a=s["a"], b=s["b"])
        if v["type"] == "frames" and v["from"] + D[s["id"]] > v["count"] / 30 + .05:
            print("KLIP KURANG PANJANG:", s["id"], v["dir"], round(v["count"] / 30 - v["from"], 1), "<", round(D[s["id"]], 1))
        if s["chapter"] and s["chapter"] != "Intro":
            part += 1
            v["chapter"] = [part, s["chapter"]]
        shots.append(v)
    (B / "film.json").write_text(json.dumps({"fps": T["fps"], "duration": T["duration"], "subs": dual_subs.pairs(T["lines"]), "shots": shots}, ensure_ascii=False, indent=1))
    print(len(shots), "shot,", T["duration"], "dtk")


if __name__ == "__main__":
    main()
