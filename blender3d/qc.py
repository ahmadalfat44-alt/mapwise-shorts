# SPDX-License-Identifier: GPL-3.0-or-later
"""Periksa frame hasil render, gabungkan jadi MP4, tulis laporan dan lembar contoh. Tanpa bpy.

    python blender3d/qc.py blender3d/scenes/B001_globe.json frames/ hasil/

Keluar dengan kode 1 bila ada cek yang gagal; klip gagal tidak ditulis, jadi tidak bisa ikut ke pipeline.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import scene_spec as sp

LIMITS = {
    "gelap": 3.0,          # rata-rata kecerahan 0-255 terendah
    "terang": 235.0,       # tertinggi
    "beku": 0.02,          # beda minimum antar-frame saat kamera bergerak
    "lonjakan": 3.0,       # beda antar-frame dibanding median tetangga: kedip atau lompatan kamera
    "noise": 2.5,          # sisa frame tengah terhadap rata-rata dua tetangganya, dikurangi gerakan
    "geo_globe": 0.05,     # derajat
    "geo_terrain": 0.005,
    "detik_per_frame": 90.0,
}


def small(p):
    return np.asarray(Image.open(p).convert("L").resize((480, 270), Image.BOX)).astype(np.float32)


def motion_checks(imgs):
    """(beda antar-frame, lonjakan terbesar, sisa kedip) dari daftar gambar kecil."""
    d = np.array([np.abs(b - a).mean() for a, b in zip(imgs, imgs[1:])])
    spike = 0.0
    for i in range(len(d)):
        near = np.delete(d[max(0, i - 3):i + 4], min(i, 3))
        if len(near):
            spike = max(spike, d[i] / max(np.median(near), .15))
    res = [np.abs(b - (a + c) / 2).mean() for a, b, c in zip(imgs, imgs[1:], imgs[2:])]
    return d, spike, float(np.median(res)) if res else 0.0


def check(spec, frames_dir):
    s = sp.load(spec)
    d = Path(frames_dir)
    n = sp.n_frames(s)
    out = []

    def add(name, ok, value, limit):
        out.append({"check": name, "ok": bool(ok), "value": value, "limit": limit})

    files = [d / f"{i:05d}.jpg" for i in range(n)]
    missing = [i for i, f in enumerate(files) if not f.exists()]
    add("semua frame ada", not missing, f"{n - len(missing)}/{n}", n)
    if missing:
        return s, out, files
    sizes = {Image.open(f).size for f in files}
    add("resolusi", sizes == {tuple(s["size"])}, sorted(sizes), s["size"])
    imgs = [small(f) for f in files]
    lum = [float(i.mean()) for i in imgs]
    add("tidak gelap total", min(lum) > LIMITS["gelap"], round(min(lum), 2), f"> {LIMITS['gelap']}")
    add("tidak putih total", max(lum) < LIMITS["terang"], round(max(lum), 2), f"< {LIMITS['terang']}")
    diff, spike, res = motion_checks(imgs)
    # kamera melambat halus di awal dan akhir, jadi gambar beku dinilai di 80% bagian tengah
    mid = diff[len(diff) // 10: len(diff) - len(diff) // 10]
    add("tidak beku", mid.min() > LIMITS["beku"], round(float(mid.min()), 3), f"> {LIMITS['beku']}")
    add("tanpa lompatan atau kedip", spike < LIMITS["lonjakan"], round(float(spike), 2), f"< {LIMITS['lonjakan']}x")
    add("noise antar-frame rendah", res < LIMITS["noise"], round(res, 2), f"< {LIMITS['noise']}")
    geo, secs = {}, []
    for f in sorted(d.glob("geo_*.json")):
        j = json.loads(f.read_text())
        geo.update(j["geo"])
        secs += j["seconds"]
    if s["markers"]:
        lim = LIMITS["geo_" + s["template"]]
        err = [max(abs(m["got"][0] - m["want"][0]), abs(m["got"][1] - m["want"][1]))
               for g in geo.values() for m in g if m.get("got") and m.get("visible")]
        add("titik lokasi cocok dengan koordinat", err and max(err) <= lim, round(max(err), 4) if err else "tidak terlihat",
            f"<= {lim} derajat")
        last = geo.get(str(n - 1), [])
        add("semua titik terlihat di frame akhir", last and all(m.get("visible") for m in last),
            sum(bool(m.get("visible")) for m in last), len(s["markers"]))
    if secs:
        med = float(np.median(secs))
        add("waktu render per frame", med <= LIMITS["detik_per_frame"], round(med, 1), f"<= {LIMITS['detik_per_frame']} dtk")
    return s, out, files


def main():
    spec, frames, out = sys.argv[1:4]
    o = Path(out)
    o.mkdir(parents=True, exist_ok=True)
    s, res, files = check(spec, frames)
    ok = all(r["ok"] for r in res)
    (o / f"{s['id']}_qc.json").write_text(json.dumps({"id": s["id"], "passed": ok, "checks": res,
                                                      "note": s.get("note"), "sources": s["sources"]}, indent=2))
    for r in res:
        print("OK   " if r["ok"] else "GAGAL", r["check"], "|", r["value"], "| batas", r["limit"])
    have = [f for f in files if f.exists()]
    if have:
        w, h = s["size"]
        tw, th = (640, 360) if w > h else (270, 480)
        sheet = Image.new("RGB", (tw * 3, th * 2))
        for i in range(6):
            im = Image.open(have[round(i * (len(have) - 1) / 5)]).resize((tw, th), Image.LANCZOS)
            sheet.paste(im, (i % 3 * tw, i // 3 * th))
        sheet.save(o / f"{s['id']}_contoh.jpg", quality=90)
    if not ok:
        sys.exit(1)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(s["fps"]), "-i", str(Path(frames) / "%05d.jpg"),
                    "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "slow", "-crf", "16",
                    "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-movflags", "+faststart", str(o / f"{s['id']}.mp4")], check=True)
    print("klip:", o / f"{s['id']}.mp4")


if __name__ == "__main__":
    main()
