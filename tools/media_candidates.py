"""Lembar kandidat footage (STEP 5: kurasi visual sebelum memilih `pick`).

    python tools/media_candidates.py OUT_DIR "pixabay|video|green pine forest aerial" "commons|image|Tunguska Kulik" ...

Per kueri: 8 kandidat teratas (urutan sama dengan `pick` 0-7 di media.fetch), satu frame/thumbnail per kandidat,
ditata 4x2 dengan nomor pick, plus daftar teks (kredit + halaman). Hanya untuk uji di branch, bukan produksi.
"""
import io
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mapwise import media  # noqa: E402
from mapwise.paths import FFMPEG  # noqa: E402

N, TW, TH = 8, 270, 480


def frame(info: dict) -> Image.Image:
    if info["kind"] == "video":
        p = subprocess.run([FFMPEG, "-v", "error", "-ss", "2", "-i", info["url"], "-frames:v", "1",
                            "-vf", f"scale={TW}:{TH}:force_original_aspect_ratio=increase,crop={TW}:{TH}",
                            "-f", "image2pipe", "-vcodec", "mjpeg", "-"], capture_output=True, timeout=120)
        return Image.open(io.BytesIO(p.stdout)).convert("RGB")
    req = urllib.request.Request(info["url"], headers={"User-Agent": media.UA})
    im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=60).read())).convert("RGB")
    s = max(TW / im.width, TH / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1))
    l, t = (im.width - TW) // 2, (im.height - TH) // 2
    return im.crop((l, t, l + TW, t + TH))


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    font = ImageFont.load_default(size=40)
    for spec in sys.argv[2:]:
        src, kind, query = spec.split("|", 2)
        sheet = Image.new("RGB", (TW * 4, TH * 2), "#000")
        d = ImageDraw.Draw(sheet)
        lines = [f"# {src} {kind}: {query}"]
        for i in range(N):
            m = {"source": src, "kind": kind, "query": query, "pick": i}
            try:
                info = media._pixabay(m) if src == "pixabay" else media._commons(m)
                sheet.paste(frame(info), ((i % 4) * TW, (i // 4) * TH))
                lines.append(f"pick {i}: {info['credit']} | {info.get('page')}")
            except Exception as e:  # noqa: BLE001
                lines.append(f"pick {i}: - ({str(e)[:80]})")
            d.rectangle(((i % 4) * TW, (i // 4) * TH, (i % 4) * TW + 60, (i // 4) * TH + 50), fill="#f5a524")
            d.text(((i % 4) * TW + 14, (i // 4) * TH + 4), str(i), fill="#000", font=font)
        slug = re.sub(r"[^a-z0-9]+", "-", f"{src}-{query}".lower()).strip("-")[:60]
        sheet.save(out / f"{slug}.jpg", quality=80)
        (out / f"{slug}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("\n".join(lines))


if __name__ == "__main__":
    main()
