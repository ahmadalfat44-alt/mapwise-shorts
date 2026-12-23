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
    # sisa antar-frame setelah gerakan dikompensasi. Dikalibrasi pada klip terrain dan globe: bersih 1,6-1,8;
    # dengan noda atau bintik buatan (sigma 3 dari 255) 3,1-3,4
    "noise": 2.4,
    "geo_globe": 0.05,     # derajat
    "geo_terrain": 0.005,
    "geo_climber": 0.01,
    "detik_per_frame": 90.0,
}


def small(p):
    return np.asarray(Image.open(p).convert("L").resize((480, 270), Image.BOX)).astype(np.float32)


def motion_checks(imgs, skip=()):
    """(beda antar-frame, lonjakan terbesar) dari daftar gambar kecil; `skip` = pasangan frame yang memang berkilat."""
    d = np.array([np.abs(b - a).mean() for a, b in zip(imgs, imgs[1:])])
    spike = 0.0
    for i in range(len(d)):
        if i in skip:
            continue
        near = np.delete(d[max(0, i - 3):i + 4], min(i, 3))
        if len(near):
            spike = max(spike, d[i] / max(np.median(near), .15))
    return d, spike


def _shift(a, dy, dx):
    """Geser gambar (boleh pecahan piksel, bilinear); tepi disalin."""
    iy, ix = int(np.floor(dy)), int(np.floor(dx))
    fy, fx = dy - iy, dx - ix
    h, w = a.shape

    def g(oy, ox):
        return a[np.clip(np.arange(h) - iy - oy, 0, h - 1)][:, np.clip(np.arange(w) - ix - ox, 0, w - 1)]

    if not fy and not fx:
        return g(0, 0)
    return (1 - fy) * ((1 - fx) * g(0, 0) + fx * g(0, 1)) + fy * ((1 - fx) * g(1, 0) + fx * g(1, 1))


def noise_level(a, b, block=30, reach=10):
    """Beda a ke b setelah gerakan tiap blok dikompensasi (pencarian blok, lalu pecahan piksel).
    Gerakan kamera di atas tekstur halus tidak dihitung sebagai noise. Hasil: median semua blok bertekstur."""
    h, w = a.shape
    nh, nw = h // block, w // block

    def err(x):
        return np.abs(x - b)[:nh * block, :nw * block].reshape(nh, block, nw, block).mean((1, 3))

    def search(src, steps):
        best = np.full((nh, nw), np.inf)
        warp = src.copy()
        for dy in steps:
            for dx in steps:
                x = _shift(src, dy, dx)
                e = err(x)
                m = np.kron(e < best, np.ones((block, block), bool))
                sub = warp[:nh * block, :nw * block]
                sub[m] = x[:nh * block, :nw * block][m]
                best = np.minimum(best, e)
        return warp, best

    warp, _ = search(a, range(-reach, reach + 1))
    _, best = search(warp, (-.75, -.5, -.25, 0, .25, .5, .75))
    tex = b[:nh * block, :nw * block].reshape(nh, block, nw, block).std((1, 3)) > 1     # abaikan langit polos
    return float(np.median(best[tex])) if tex.any() else 0.0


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
    # kilatan ledakan disengaja: 0,6 detik sejak tiap ledakan, ditambah 3 frame tetangga pembandingnya
    flash = {i for b in s.get("burst", []) for i in range(round(b["at"] * s["fps"]) - 4, round((b["at"] + .6) * s["fps"]) + 4)}
    diff, spike = motion_checks(imgs, flash)
    pick = np.unique(np.linspace(0, n - 2, min(12, n - 1)).astype(int))
    res = float(np.median([noise_level(imgs[i], imgs[i + 1]) for i in pick]))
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
