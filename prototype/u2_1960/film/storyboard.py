"""Storyboard film U-2: gambar, kamera, dan teks tiap shot. Membaca timeline.json (hasil voice.py) lalu menulis film.json untuk geo3d/film.html."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
T = json.loads((ROOT / "renders/u2/timeline.json").read_text())
SHOT = {s["id"]: s for s in T["shots"]}
LINE = {s["id"]: [x["t"] - s["a"] for x in T["lines"] if x["shot"] == s["id"]] for s in T["shots"]}
LEN = {k: v["b"] - v["a"] for k, v in SHOT.items()}
GOLD, RED, BLUE = "#ffab2e", "#ff5a43", "#8fc7ff"
REC = "3D RECONSTRUCTION"
K = lambda *rows, names: [dict(zip(names, r)) for r in rows]      # noqa: E731


def desk(sheets, cam, marks=(), stamps=(), **kw):
    return {"type": "desk", "sheets": sheets, "cam": K(*cam, names=("t", "x", "z", "d", "tilt", "az", "roll")), "marks": list(marks), "stamps": list(stamps), **kw}


def photo(tex, cam, **kw):
    return {"type": "photo", "tex": tex, "cam": K(*cam, names=("t", "x", "y", "zoom", "push", "px", "py")), **kw}


def flight(cam, plane=((0, 0, 0, 0, 0, 0, 0),), **kw):
    return {"type": "flight", "cam": K(*cam, names=("t", "az", "el", "d", "tx", "ty", "tz", "alt", "fov", "roll", "shake")),
            "plane": K(*plane, names=("t", "x", "y", "z", "pitch", "yaw", "roll")), **kw}


def mark(x0, x1, y, t, dur=.9, h=.017, sheet=0, **kw):
    return {"x0": x0, "x1": x1, "y": y, "h": h, "t": t, "dur": dur, "sheet": sheet, **kw}


def text(s, a, b, **kw):
    return {"s": s, "t": [a, b], **kw}


L, D = LINE, LEN
V = {
    "cruise": flight([(0, -152, 6, 15, 0, .4, -3, 16, 34, 0, .1), (3.2, -118, 9, 34, 0, 0, 0, 16, 34, 0, .1), (5.0, -20, 12, 40, 0, 0, -6, 16, 36, 0, .1), (D["cruise"], 0, 9, 46, 0, 0, -20, 16, 38, 0, .05)],
                     [(0, 0, 0, 0, 0, 0, 0), (4.4, 0, 0, 0, 1, 0, 0), (6.2, 0, 1.5, -60, 2, 0, 3), (7.4, 1.5, 4, -260, 2, 0, 3), (8.6, 4, 7, -760, 2, -1, 4), (D["cruise"], 6, 10, -1500, 2, -1, 4)],
                     badge=REC, fadeIn=1.0, xf=0, texts=[text("MAY 1960", .9, 4.2, size=66, sub="High over the Soviet Union", bar=GOLD, ty=.74)]),
    "release_open": desk([{"tex": "release.jpg", "w": 1.5, "rot": -4}, {"tex": "release2.jpg", "w": 1.5, "x": 1.42, "z": .25, "rot": 9}],
                         [(0, .1, -.75, 2.0, 42, 16, 0), (3.2, -.02, -.62, 1.28, 30, 8, 0), (D["release_open"], .02, -.5, .92, 24, 2, 0)],
                         [mark(.13, .57, .1215, .7, .9), mark(.13, .83, .2525, 4.2, 1.6)], src="NASA PRESS RELEASE, 5 MAY 1960 · EISENHOWER LIBRARY"),
    "wreck_tease": photo("wreck", [(0, .62, .6, 1.5, .0, .015, 0), (D["wreck_tease"], .46, .52, 1.12, .12, -.02, .01)], src="U-2 WRECKAGE, MOSCOW · EISENHOWER LIBRARY / NATIONAL ARCHIVES",
                         tint="#f3ead9", fadeOut=.5, texts=[text("FALSE.", 3.1, 4.6, size=120, color=RED, y=.5, x=.5, align="center"), text("ALIVE.", 8.6, D["wreck_tease"], size=150, y=.52, x=.5, align="center")]),
    "title": flight([(0, 4, 6, 70, 0, 6, -10, 16, 34, 0, 0), (3.2, -3, 5, 60, 0, 7, -10, 16, 34, 0, 0)], [(0, -9, -3, -60, 0, 0, -3), (3.2, 9, -2, -70, 0, -3, -5)], xf=.3, fadeIn=.4,
                    texts=[text("THE WEATHER FLIGHT", .3, 3.15, size=128, y=.3, x=.5, align="center", sp=6, tk=.6, sub="A cover story, and the man who survived it", subsize=34)]),
    "article": photo("article", [(0, .3, .5, 1.42, 0, .02, 0), (D["article"], .6, .46, 1.12, .14, -.03, .01)], src="THE FIRST U-2 · U.S. AIR FORCE PHOTO", tint="#f2ead8"),
    "pilot": photo("kelly", [(0, .42, .47, 1.05, 0, .015, 0), (3.6, .52, .44, 1.2, .08, 0, 0), (D["pilot"], .66, .4, 1.62, .1, -.02, 0)], src="WITH U-2 DESIGNER KELLY JOHNSON, 1966 · U.S. AIR FORCE PHOTO", tint="#f2ead8",
                   texts=[text("FRANCIS GARY POWERS", 3.4, D["pilot"] + .3, size=54, sub="C.I.A. pilot", bar=GOLD, x=.56, y=.84, ty=.72)]),
    "memo": desk([{"tex": "memo.jpg", "w": 1.5, "rot": 3}, {"tex": "slam.jpg", "w": 1.35, "x": -1.5, "z": .15, "rot": -11}],
                 [(0, -.25, -.1, 2.7, 38, -18, 0), (5.0, .0, -.38, 1.35, 26, -6, 0), (11.8, .08, -.24, .95, 22, 2, 0), (D["memo"], .1, -.12, 1.25, 28, 10, 0)],
                 [mark(.25, .775, .333, 3.4, 1.1), mark(.25, .775, .37, 4.7, 1.1), mark(.605, .775, .405, L["memo"][1] + 1.2, .6, color="#ff9a5a"), mark(.25, .725, .441, L["memo"][1] + 2.8, 1.2, color="#ff9a5a")],
                 src="WHITE HOUSE MEMO, 25 APRIL 1960 · U.S. NATIONAL ARCHIVES"),
    "map_route": {"type": "frames", "dir": "map_route", "count": 600, "fps": 30, "xf": 0},
    "hit": flight([(0, -38, 4, 46, 0, 0, 0, 16, 34, 0, .1), (4.3, -58, 7, 33, 0, 0, 0, 16, 34, 0, .2), (D["hit"], -72, 4, 30, 0, 0, 2, 16, 34, 2, .5)],
                  [(0, 0, 0, 0, 0, 0, 0), (4.3, 0, 0, 0, 0, 0, 1), (5.6, 0, .3, -1.5, 4, 0, 5), (D["hit"], 0, .4, -2, 1, 2, -7)], hit=6.0, badge=REC, texts=[text("FROM POWERS' OWN ACCOUNT", .5, 4.0, size=34, w=700, color="#ffcf87", sp=3)]),
    "spin": flight([(0, -98, 12, 34, 0, 0, 0, 15.5, 36, 3, .5), (4.0, -70, 34, 38, 0, 0, 0, 12.5, 40, -4, .5), (D["spin"], -20, 52, 40, 0, 0, 0, 8.5, 42, 6, .35)],
                   [(0, 0, 0, 0, -6, 0, -8), (1.2, 0, 0, 0, -48, 10, -40), (2.6, 0, 0, 0, -70, 90, -140), (4.2, 0, 0, 0, 24, 260, -180), (D["spin"], 0, 0, 0, 20, 1180, -180)], breakup=1.5, smoke=.2, wind=[0, 11, 5], badge=REC, xf=.15, speed=.6, at=[30, 10],
                   texts=[text("WINGS GONE", 3.0, 6.2, size=60, bar=RED, sub="as Powers described it"), text("NO SAFE EJECTION", 8.2, 11.6, size=60, bar=RED)]),
    "chute": flight([(0, 30, -8, 22, 0, -3, 0, 7.5, 34, 0, 0), (D["chute"], 62, 10, 44, 0, -3, 0, 6.2, 34, 0, 0)], [(0, 0, 1.5, 0, 0, 0, 0), (D["chute"], 0, -2, 0, 0, 0, 0)], chute=True, badge=REC, xf=.2, speed=.25, at=[80, 40], cover=.45, fadeOut=.6,
                    texts=[text("WASHINGTON KNEW NONE OF THIS", L["chute"][1], D["chute"] + .2, size=56)]),
    "cover": desk([{"tex": "cover.jpg", "w": 1.5, "rot": -2}, {"tex": "memo.jpg", "w": 1.4, "x": -1.45, "z": -.3, "rot": -13}],
                  [(0, .02, -.62, .85, 30, -20, 0), (3.6, .02, -.5, 1.5, 34, -8, 0), (7.4, .0, -.56, .92, 24, 0, 0), (12.0, -.1, -.42, .86, 24, 5, 0), (D["cover"], .05, -.35, 1.5, 32, 12, 0)],
                  [mark(.15, .82, .19, L["cover"][1] + .9, 2.4), mark(.15, .37, .298, L["cover"][2] + 3.4, .9, color="#ff9a5a")], src="COVER PLAN, 2 MAY 1960 · EISENHOWER LIBRARY", xf=0, fadeIn=.5),
    "ike_assume": photo("ike", [(0, .5, .52, 1.02, 0, .01, 0), (D["ike_assume"], .5, .48, 1.22, .12, -.02, 0)], mono=.55, src="PRESIDENT EISENHOWER, 1959 · WHITE HOUSE PHOTO"),
    "release": desk([{"tex": "release2.jpg", "w": 1.5, "x": 1.3, "z": .1, "rot": 6}, {"tex": "release.jpg", "w": 1.5, "x": -.3, "rot": -3}],
                    [(0, -.3, -.55, 1.5, 34, -12, 0), (3.6, -.1, -.28, .95, 26, -4, 0), (6.4, 1.15, .28, 1.05, 26, 6, 0), (D["release"], 1.2, .42, .95, 26, 9, 0)],
                    [mark(.61, .87, .3795, 3.6, .7, sheet=1), mark(.16, .56, .284, 4.9, .7, sheet=1), mark(.13, .84, .641, 6.6, 1.1)], light={"follow": 1}, src="NASA PRESS RELEASE, 5 MAY 1960 · EISENHOWER LIBRARY"),
    "nasa": photo("nasa", [(0, .62, .56, 1.7, 0, .015, 0), (D["nasa"], .52, .52, 1.12, .12, -.02, .01)], src="U-2 WITH FICTITIOUS NASA MARKINGS, 1960 · NASA PHOTO", tint="#f2ead8"),
    "map_lie": {"type": "frames", "dir": "map_lie", "count": 342, "fps": 30, "xf": 0},
    "khru": photo("khru", [(0, .5, .5, 1.02, 0, 0, 0), (D["khru"], .5, .47, 1.5, 0, 0, 0)], tv=[.49, .48, .435, .43], tint="#dfe8f5", src="PHOTO OF A TV BROADCAST: KHRUSHCHEV IN PARIS, MARCH 1960 · ANEFO / NATIONAAL ARCHIEF",
                  texts=[text("5 MAY 1960", 3.2, 7.8, size=60, bar=RED, sub="Moscow announces a spy plane was shot down")]),
    "wreck": photo("wreck", [(0, .37, .62, 1.5, 0, .02, 0), (6.6, .5, .5, 1.2, .1, 0, 0), (D["wreck"], .64, .42, 1.42, .14, -.02, 0)], tint="#f3ead9", src="U-2 WRECKAGE ON DISPLAY, MOSCOW · EISENHOWER LIBRARY / NATIONAL ARCHIVES",
                   texts=[text("7 MAY 1960", .5, 3.4, size=60, bar=RED), text("\"...the pilot was alive and well.\"", 5.0, 8.6, size=62, x=.5, y=.47, align="center", w=700)]),
    "statement": desk([{"tex": "statement.jpg", "w": 1.5, "rot": 2}, {"tex": "ike.jpg", "w": 1.25, "x": 1.45, "z": -.5, "rot": 10, "gloss": 1}],
                      [(0, .5, -.7, 2.1, 38, 14, 0), (4.0, .0, -.55, 1.1, 26, 2, 0), (6.6, -.1, -.1, .82, 22, -3, 0), (D["statement"], .5, -.3, 2.2, 36, -14, 0)],
                      [mark(.17, .505, .4775, 4.6, 1.5)], src="STATEMENT BY THE PRESIDENT, 11 MAY 1960 · EISENHOWER LIBRARY",
                      texts=[text("PARIS SUMMIT", L["statement"][1] + 4.6, D["statement"] + .2, size=60, bar=RED, sub="Collapsed, May 1960")]),
    "claims": desk([{"tex": "c1.jpg", "w": 1.3, "x": -2.25, "z": -.1, "rot": -3, "curl": .02}, {"tex": "c2.jpg", "w": 1.3, "x": -.75, "z": .05, "rot": 2, "curl": .02}, {"tex": "c3.jpg", "w": 1.3, "x": .8, "z": -.08, "rot": -2, "curl": .02},
                    {"tex": "c4.jpg", "w": 1.3, "x": 2.3, "z": .06, "rot": 4, "curl": .02}, {"tex": "sa2.jpg", "w": .85, "x": -.35, "z": -.78, "rot": 8, "gloss": 1, "slide": [8.2, .4, -1.6, 20]}, {"tex": "senate.jpg", "w": .8, "x": 1.2, "z": -.85, "rot": -6, "gloss": 1, "slide": [16.4, .6, -1.6, -24]},
                    {"tex": "cover.jpg", "w": .8, "x": -2.7, "z": -.95, "rot": -9}, {"tex": "article.jpg", "w": .9, "x": 2.6, "z": -.8, "rot": 7, "gloss": 1}],
                   [(0, -1.2, -.2, 3.0, 40, -10, 0), (3.4, -2.2, -.08, 1.5, 28, -4, 0), (6.8, -2.18, -.02, 1.4, 26, 2, 0), (9.2, -.65, -.2, 1.6, 28, -5, 0), (14.8, -.72, .06, 1.45, 26, 3, 0), (17.2, .9, -.2, 1.65, 28, -4, 0), (31.0, .85, -.05, 1.25, 25, 5, 0),
                    (33.6, 2.3, -.05, 1.5, 28, -5, 0), (37.4, 2.25, .06, 1.5, 26, 1, 0), (38.8, 2.24, .06, 1.52, 26, 3, 0), (D["claims"], .05, -.2, 6.9, 34, 0, 0)],
                   stamps=[{"tex": "c1_stamp.png", "sheet": 0, "u": .66, "v": .76, "w": .52, "t": 4.6}, {"tex": "c2_stamp.png", "sheet": 1, "u": .68, "v": .77, "w": .52, "t": 11.6},
                           {"tex": "c3_stamp.png", "sheet": 2, "u": .68, "v": .78, "w": .5, "t": 20.6}, {"tex": "c4_stamp.png", "sheet": 3, "u": .66, "v": .78, "w": .52, "t": 37.6}],
                   light={"follow": 1, "at": [-1.2, 4.6, -1.0], "power": 105, "angle": .82}, tall=1.7),
    "trial": photo("trial", [(0, .5, .52, 1.05, 0, .01, 0), (D["trial"], .5, .44, 1.32, .12, -.01, 0)], tint="#f2ead8", src="POWERS ON TRIAL, MOSCOW, 17 AUGUST 1960 · ANEFO / NATIONAAL ARCHIEF",
                   texts=[text("10 YEARS", 2.2, D["trial"] + .2, size=84, bar=RED)]),
    "abel": desk([{"tex": "abel_full.jpg", "w": 1.5, "rot": 3, "gloss": 1}, {"tex": "trial.jpg", "w": 1.3, "x": -1.5, "z": -.3, "rot": -9, "gloss": 1}],
                 [(0, -1.2, -.2, 2.0, 34, -12, 0), (5.4, -.3, -.05, 1.75, 30, -4, 0), (8.6, -.2, 0, 1.35, 24, 0, 0), (D["abel"], -.1, 0, 1.55, 28, 8, 0)], light={"power": 46}, src="RUDOLF ABEL, 1957 · FBI PHOTO",
                 texts=[text("10 FEBRUARY 1962", 3.6, 8.0, size=56, bar=GOLD, sub="Glienicke Bridge, between Potsdam and West Berlin")]),
    "senate": photo("senate", [(0, .4, .5, 1.24, 0, .006, 0), (5.6, .5, .46, 1.12, .02, 0, 0), (D["senate"], .54, .36, 1.5, .035, -.004, 0)], tint="#f3ead9", src="POWERS AT THE U.S. SENATE, 6 MARCH 1962 · LIBRARY OF CONGRESS",
                    texts=[text("SILVER STAR, 2012", L["senate"][1] + .6, D["senate"] + .1, size=56, bar=GOLD, sub="Awarded after his death")]),
    "end_doc": desk([{"tex": "release.jpg", "w": 1.4, "x": .95, "z": -.25, "rot": 12, "curl": .012}, {"tex": "statement.jpg", "w": 1.35, "x": -1.15, "z": -.2, "rot": -14, "curl": .012}, {"tex": "memo.jpg", "w": 1.35, "x": .5, "z": .45, "rot": 5, "curl": .012}, {"tex": "cover.jpg", "w": 1.5, "x": -.05, "z": 0, "rot": -3, "curl": .012}],
                    [(0, 0, -.1, 3.4, 34, -14, 0), (6.8, 0, -.45, 1.7, 30, -4, 0), (D["end_doc"], -.05, -.62, .85, 26, 4, 0)], [mark(.225, .8, .1555, L["end_doc"][1] + .4, 1.8, sheet=3)], src="DECLASSIFIED DOCUMENTS · EISENHOWER LIBRARY", fadeOut=.4),
    "end_sky": flight([(0, 8, 7, 62, 0, 5, -10, 16, 34, 0, 0), (D["end_sky"], -10, 4, 50, 0, 6, -10, 16, 34, 0, 0)], [(0, -6, -4, -40, 0, 0, -3), (D["end_sky"], 10, -2, -95, 0, -3, -5)], fadeIn=.6, fadeOut=1.4, badge=REC,
                      texts=[text("WHICH ACCOUNT DO YOU TRUST?", .5, D["end_sky"] - .6, size=76, x=.5, y=.28, align="center", sub="Documents linked in the description  ·  Subscribe to Mapswise World", subsize=30, sp=2)]),
}


def main():
    shots, part = [], 0
    for s in T["shots"]:
        v = dict(V[s["id"]], id=s["id"], a=s["a"], b=s["b"])
        if s["chapter"] and s["chapter"] != "Intro":
            part += 1
            v["chapter"] = [part, s["chapter"]]
        shots.append(v)
    (ROOT / "renders/u2/film.json").write_text(json.dumps({"fps": T["fps"], "duration": T["duration"], "shots": shots}, ensure_ascii=False, indent=1))
    print(len(shots), "shot,", T["duration"], "dtk")


if __name__ == "__main__":
    main()
