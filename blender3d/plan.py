# SPDX-License-Identifier: GPL-3.0-or-later
"""Bagi adegan ke server render untuk workflow blender-render. Masukan: env SCENES/SHARDS/FILM atau ops/blender_render.json."""
import json
import os
import re
from pathlib import Path

import scene_spec as sp

ROOT = Path(__file__).resolve().parents[1]
MAX_SCENES = 6
MAX_SHARDS = 8        # sisakan server untuk produksi harian (batas akun gratis: 20 bersamaan)


def make(cfg: dict) -> dict:
    scenes, film = cfg["scenes"], cfg.get("film") or ""
    if not scenes or len(scenes) > MAX_SCENES or not all(re.fullmatch(r"[\w-]+", x) for x in scenes):
        raise ValueError(f"scenes: 1-{MAX_SCENES} id adegan")
    if film and not re.fullmatch(r"T[\w-]+", film):
        raise ValueError("film: hanya spec uji berawalan T")
    n = {x: sp.n_frames(sp.load(ROOT / "blender3d/scenes" / f"{x}.json")) for x in scenes}
    total, k = sum(n.values()), max(len(scenes), min(MAX_SHARDS, int(cfg.get("shards", MAX_SHARDS))))
    # satu server per adegan, sisanya ke adegan dengan beban per server terbesar
    share = dict.fromkeys(scenes, 1)
    for _ in range(min(k, total) - len(scenes)):
        share[max(scenes, key=lambda x: n[x] / share[x])] += 1
    m = [{"scene": x, "from": a, "to": b} for x in scenes for a, b in sp.shards(n[x], share[x])]
    return {"scenes": json.dumps(scenes), "matrix": json.dumps(m), "film": film}


if __name__ == "__main__":
    e = os.environ
    c = ({"scenes": e["SCENES"].split(), "shards": e["SHARDS"], "film": e.get("FILM")} if e.get("SCENES")
         else json.loads((ROOT / "ops/blender_render.json").read_text()))
    for k, v in make(c).items():
        print(f"{k}={v}")
