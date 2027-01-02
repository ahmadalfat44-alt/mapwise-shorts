"""Siapkan foto arsip sebelum masuk film: pilih proses, perbesar bila perlu, samakan nada, QC. Foto asli tidak ditimpa.

    pip install -r visual/requirements.txt
    python visual/enhance.py visual/jobs/L004_highjump.json <folder foto asli> [--work visual/work] [--plan]

Hasil: visual/work/<job>/output/<nama>.jpg, laporan.json, dan banding.jpg. Rincian: visual/README.md
"""
import argparse
import hashlib
import json
import logging
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import photo_qc as qc  # noqa: E402
import photo_sr as sr  # noqa: E402

VERSION = 1                 # naikkan bila algoritma berubah, supaya cache lama tidak dipakai
BLENDS = (1.0, .6)          # percobaan pertama AI penuh; ulangan satu kali dicampur 40% foto biasa
KINDS = ("photo", "document")
log = logging.getLogger("visual")


def load_job(path):
    job = json.loads(Path(path).read_text(encoding="utf-8"))
    for name, p in job["photos"].items():
        if p.get("kind", "photo") not in KINDS:
            raise ValueError(f"{name}: kind harus salah satu dari {KINDS}")
        if p.get("manual") and p["manual"] not in ("gimp", "krita", "upscayl"):
            raise ValueError(f"{name}: manual harus gimp, krita, atau upscayl")
        for e in p.get("protect", []):
            if len(e) != 4 or not all(0 <= v <= 1 for v in e):
                raise ValueError(f"{name}: protect berisi [x, y, rx, ry], pecahan 0-1 dari foto utuh")
    return job


def zooms(job):
    """Zoom kamera terbesar tiap foto dari film.json; `zoom` di job menang bila lebih besar."""
    z = {n: p.get("zoom", 1.0) for n, p in job["photos"].items()}
    for f in job.get("films", []):
        for s in json.loads((ROOT / f).read_text(encoding="utf-8"))["shots"]:
            if s["type"] == "photo" and s["tex"] in z:
                z[s["tex"]] = max([z[s["tex"]], *(k.get("zoom", 1.08) for k in s["cam"])])
    return z


def magnification(size, crop, zoom, screen):
    """Piksel layar per piksel foto saat kamera paling dekat (foto selalu memenuhi layar, sama dengan geo3d/film.js)."""
    w, h = size[0] * (crop[2] - crop[0]), size[1] * (crop[3] - crop[1])
    return max(screen[0] / w, screen[1] / h) * zoom


def route(p, mag):
    """(proses, alasan). AI hanya untuk foto biasa yang kurang tajam dan sudah diperiksa wajah serta tulisannya."""
    if p.get("manual"):
        return "manual", f"dikerjakan di {p['manual']}"
    if mag <= qc.LIMITS["resolusi"]:
        return "asli", "resolusi sudah cukup"
    if p.get("kind", "photo") == "document":
        return "asli", "dokumen: tulisan tidak boleh diproses AI"
    if "protect" not in p:
        return "asli", "isi `protect` dulu (wajah dan tulisan; [] bila tidak ada)"
    return "ai", f"perlu diperbesar {mag:.1f}x"


def protect_mask(size, areas):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    for x, y, rx, ry in areas:
        d.ellipse([(x - rx) * size[0], (y - ry) * size[1], (x + rx) * size[0], (y + ry) * size[1]], fill=255)
    return m.filter(ImageFilter.GaussianBlur(size[0] / 350)) if areas else m


def tone(im, target, strength):
    """Geser kecerahan median sebagian ke target dengan satu kurva gamma untuk seluruh foto. Hitam dan putih tetap."""
    med = float(np.clip(np.median(qc.gray(im)), 8, 247)) / 255
    want = med + (target / 255 - med) * strength
    g = float(np.clip(np.log(want) / np.log(med), .88, 1.12))
    return im.point([round(255 * (i / 255) ** g) for i in range(256)] * 3), round(g, 3)


def key(data: bytes, *params):
    return hashlib.sha256(data + json.dumps([VERSION, sr.SHA256, *params], sort_keys=True).encode()).hexdigest()[:20]


def mix(raw, plain, areas, blend):
    """Hasil AI pada ukuran yang dibutuhkan; bagian yang dilindungi memakai perbesaran biasa."""
    big = raw.resize(plain.size, Image.LANCZOS)
    if blend < 1:
        big = Image.blend(plain, big, blend)
    return Image.composite(plain, big, protect_mask(plain.size, areas))


def find(folder, name):
    for ext in (".jpg", ".jpeg", ".png", ".tif", ".tiff"):
        if (Path(folder) / f"{name}{ext}").exists():
            return Path(folder) / f"{name}{ext}"
    return None


def sheet(rows, dst):
    """Lembar banding: kiri foto asli, kanan hasil, dipotong 1:1 sesuai ukuran di layar."""
    w, h = 940, 520
    s = Image.new("RGB", (2 * w + 30, len(rows) * (h + 50)), (18, 18, 20))
    d, f = ImageDraw.Draw(s), ImageFont.truetype(str(ROOT / "assets/fonts/Inter-Bold.ttf"), 26)
    for i, (name, src, final, mag, focus, label) in enumerate(rows):
        y = i * (h + 50)
        d.text((12, y + 9), f"{name}: asli", font=f, fill="white")
        d.text((w + 32, y + 9), f"hasil ({label})", font=f, fill="white")
        for k, im in enumerate((src, final)):
            m = mag * src.width / im.width
            cw, ch = min(w / m, im.width), min(h / m, im.height)
            x0 = min(max(focus[0] * im.width - cw / 2, 0), im.width - cw)
            y0 = min(max(focus[1] * im.height - ch / 2, 0), im.height - ch)
            s.paste(im.resize((w, h), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)), (k * (w + 30), y + 48))
    s.save(dst, quality=92)


def save_output(im, dst, archive):
    """Tulis hasil; versi lama yang berbeda dipindah ke archive, bukan dihapus."""
    tmp = dst.with_suffix(".tmp")
    im.save(tmp, "JPEG", quality=94)
    if dst.exists():
        if dst.read_bytes() == tmp.read_bytes():
            tmp.unlink()
            return
        old = hashlib.sha256(dst.read_bytes()).hexdigest()[:8]
        dst.replace(archive / f"{dst.stem}_{old}.jpg")
    tmp.replace(dst)


def run(job_path, source, work, plan=False, model=None, models=ROOT / "models/realesrgan"):
    job, base = load_job(job_path), Path(work) / Path(job_path).stem
    dirs = {k: base / k for k in ("input", "processing", "output", "archive")}
    screen, look, zoom = job.get("screen", [1920, 1080]), job.get("look", {}), zooms(job)
    items, missing = {}, []
    for name, p in job["photos"].items():
        f = find(source, name)
        if f is None:
            missing.append(name)
            continue
        with Image.open(f) as im:
            src = im.convert("RGB")
        mag = magnification(src.size, p.get("crop", [0, 0, 1, 1]), zoom[name], screen)
        items[name] = (p, f, src, mag, *route(p, mag))
        log.info("%-10s %4dx%-4d %.2fx  %-6s %s", name, *src.size, mag, items[name][4], items[name][5])
    if missing:
        raise FileNotFoundError(f"foto tidak ada di {source}: {', '.join(missing)}")
    if plan:
        return {"photos": {n: {"route": i[4], "why": i[5], "magnification": round(i[3], 2)} for n, i in items.items()}}
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(base / "log.txt", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(handler)
    try:
        target = look.get("median") or float(np.median([np.median(qc.gray(i[2])) for i in items.values()]))
        sat_mid = float(np.median([qc.saturation(i[2]) for i in items.values()]))
        report, rows = {}, []
        for name, (p, f, src, mag, how, why) in items.items():
            t0, tries, cached, error = time.time(), 0, False, None
            shutil.copyfile(f, dirs["input"] / f.name)
            out = plain = src
            final, gamma = tone(src, target, look.get("strength", .35))
            checks = None
            if how == "manual":
                m = find(Path(source) / "manual", name)
                if m is None:
                    how, why, error = "asli", f"menunggu hasil {p['manual']}: taruh di {Path(source) / 'manual'}", "manual belum ada"
                else:
                    with Image.open(m) as im:
                        out = im.convert("RGB")
                    final, gamma = tone(out, target, look.get("strength", .35))
            elif how == "ai":
                k = min(sr.SCALE, mag * 1.05)
                plain = src.resize((round(src.width * k), round(src.height * k)), Image.LANCZOS)
                raw = None
                for blend in BLENDS:
                    tries += 1
                    c = dirs["processing"] / f"{name}_{key(f.read_bytes(), k, p['protect'], blend)}.png"
                    try:
                        cached = c.exists()
                        if cached:
                            with Image.open(c) as im:
                                out = im.convert("RGB")
                        else:
                            model = model or sr.Upscaler(models)
                            raw = raw or model(src)
                            out = mix(raw, plain, p["protect"], blend)
                            out.save(c.with_suffix(".part"), "PNG")
                            c.with_suffix(".part").replace(c)
                        final, gamma = tone(out, target, look.get("strength", .35))
                        checks = qc.check(src, plain, out, final, "ai", mag, target, sat_mid)
                        bad = [x["check"] for x in checks if not x["ok"] and x["blocking"]]
                        error = f"QC: {', '.join(bad)}" if bad else None
                    except (OSError, RuntimeError, ValueError) as e:
                        error = f"{type(e).__name__}: {e}"
                    if not error:
                        break
                    log.warning("%s percobaan %d gagal: %s", name, tries, error)
                if error:                       # tetap aman: film memakai foto asli
                    how, why, out = "asli", "hasil AI ditolak, memakai foto asli", src
                    final, gamma = tone(src, target, look.get("strength", .35))
                    checks = None
            checks = checks or qc.check(src, src, out, final, how, mag, target, sat_mid)
            save_output(final, dirs["output"] / f"{name}.jpg", dirs["archive"])
            ok = not error and all(x["ok"] for x in checks if x["blocking"])
            warn = [x["check"] for x in checks if not x["ok"] and not x["blocking"]]
            report[name] = {"route": how, "why": why, "ok": ok, "error": error, "warnings": warn, "tries": tries, "cached": cached,
                            "seconds": round(time.time() - t0, 1), "size": list(final.size), "gamma": gamma, "checks": checks}
            log.info("%s %s (%s) %.1f dtk%s", "LOLOS" if ok else "GAGAL", name, how, time.time() - t0,
                     f", peringatan: {', '.join(warn)}" if warn else "")
            rows.append((name, src, final, mag, p.get("focus", [.5, .5]), how))
        sheet(rows, base / "banding.jpg")
        result = {"job": Path(job_path).stem, "tone_target": round(target, 1), "photos": report}
        (base / "laporan.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        return result
    finally:
        log.removeHandler(handler)
        handler.close()


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("job")
    a.add_argument("source", help="folder foto asli; hasil GIMP/Krita/Upscayl di subfolder manual/")
    a.add_argument("--work", default=str(ROOT / "visual/work"))
    a.add_argument("--plan", action="store_true", help="tampilkan proses tiap foto tanpa mengerjakannya")
    o = a.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    r = run(o.job, o.source, o.work, o.plan)
    if not o.plan and not all(p["ok"] for p in r["photos"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
