"""Preflight (dry-run): cek naskah SEBELUM render. Tanpa TTS, tanpa render, tanpa upload, tanpa menulis metadata.

    python -m mapwise.preflight D:\\ShortsFactory\\scripts\\draft\\<id>.yaml

Menjalankan: hitung fakta (data asli), isi naskah, lalu cek fakta-angka, lisensi/atribusi, metadata,
rotasi econ_geo, kesegaran data, topik sensitif, area sengketa yang akan tampil, dan netralitas.
Cek teknis/ucapan/keunikan visual butuh video jadi, jadi tetap dijalankan saat build.
"""
import sys

from . import facts as facts_mod
from . import maps, metadata
from .build import _fill_deep, _screen_texts
from .qc import checks, policy
from .spec import load_spec


def run(spec_path) -> dict:
    spec = load_spec(spec_path)
    vid = spec["id"]
    fs = facts_mod.compute(vid, spec.get("facts"))
    fx = fs.template()
    scenes = [_fill_deep(sc, fx) for sc in spec["scenes"]]
    meta = metadata.compose(spec, fx, spec["voice"], {"encoder": None}, [sc["narration"] for sc in scenes],
                            _screen_texts([sc["visual"] for sc in scenes], []))
    facts_doc = {"facts": fs.entries}
    disp = [{"visible": sorted(set(maps._disputed_in(sc["visual"].get("proj", "mercator"),
                                                      sc["visual"].get("view", "atlantic"))["name"]))
             if sc["visual"]["type"] != "ranking" else [], "styled": True} for sc in scenes]
    for d in disp:
        d["styled"] = True if d["visible"] else False   # renderer selalu mengarsir + memberi label area yang terlihat
    build = {"disputed_style_version": 1, "disputed": disp, "data_justification": spec.get("data_justification")}
    results = []

    def add(group, check, ok, value, expected, severity="error"):
        results.append({"group": group, "check": check, "ok": bool(ok), "value": value, "expected": expected,
                        "severity": severity})

    tr = (spec.get("lang_id") or {}).get("narration") or []
    add("subtitle", "terjemahan Indonesia per scene (lang_id.narration) untuk subtitle dua bahasa", len(tr) == len(scenes), len(tr), len(scenes))
    checks.factcheck(meta, facts_doc, add)
    checks.licensing(meta, add)
    checks.metadata(meta, add)
    policy.rotation(vid, meta, add)
    policy.freshness(meta, facts_doc, build, add)
    policy.sensitive(vid, meta, add)
    policy.disputed(build, add)
    policy.neutrality(meta, add)
    return {"id": vid, "title": meta["title"], "pillar": meta.get("pillar"), "results": results,
            "passed": all(r["ok"] or r["severity"] == "warn" for r in results),
            "narration": meta["narration_scenes"]}


def main(argv=None):
    r = run((argv or sys.argv[1:])[0])
    print(f"PREFLIGHT {r['id']} ({r['pillar']}): {r['title']}")
    for n in r["narration"]:
        print("   ·", n)
    for c in r["results"]:
        tag = "OK   " if c["ok"] else ("WARN " if c["severity"] == "warn" else "GAGAL")
        print(f"{tag} [{c['group']}] {c['check']}: {c['value']}")
    print("HASIL:", "LOLOS" if r["passed"] else "GAGAL", "(dry-run: tidak ada render/upload)")
    return 0 if r["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
