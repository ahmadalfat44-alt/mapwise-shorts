"""Footage/foto asli berlisensi bebas untuk scene `type: footage`.

Sumber yang diizinkan (terdaftar di registry/sources.yaml):
- pexels: video/foto stok, Lisensi Pexels (gratis, komersial, tanpa atribusi wajib; tetap dikreditkan).
  Butuh env PEXELS_API_KEY (secret GitHub).
- pixabay: video/foto stok, Pixabay Content License (gratis, komersial, tanpa atribusi wajib; tetap dikreditkan).
  Butuh env PIXABAY_API_KEY (secret GitHub). Sumber stok utama (Pexels menutup pendaftaran key baru, 2026-12-21).
- wikimedia_commons: foto (landmark, kota) dengan lisensi Public domain / CC0 / CC BY / CC BY-SA saja;
  kredit penulis + lisensi wajib dan otomatis masuk deskripsi.

Spec:
    visual:
      type: footage
      media: {source: pexels, query: "Almaty city aerial", kind: video}
      media: {source: commons, file: "File:Bayterek tower.jpg"}      # atau
      media: {source: commons, query: "Astana skyline"}
      media: {source: commons, wiki: "Atacama Desert"}   # foto utama artikel Wikipedia (paling akurat untuk tempat)
      media: {source: local, path: assets/media/x.mp4, credit: "...", license: "..."}   # aset milik sendiri
      media: {source: commons, query: "Alaska purchase check 1868", style: archival}   # arsip: nada film lama
      media: {source: pixabay, query: "...", kind: video, fallback: {source: commons, query: "..."}}  # cadangan bila gagal

Hasil unduhan di-cache (cache/media/<hash>.*) beserta metadata lisensinya.
"""
import hashlib
import html
import json
import logging
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

from .paths import ROOT

log = logging.getLogger("mapwise")
CACHE = ROOT / "cache" / "media"
UA = "MapwiseShortsBot/1.0 (educational map videos)"
COMMONS_OK = re.compile(r"^(public domain|pd|cc0|cc[- ]by(-sa)?[- ]?\d(\.\d)?)", re.I)
VIDEO_EXT = {".mp4", ".mov", ".webm"}


def _get(url: str, headers=None, timeout=60) -> bytes:
    import time
    import urllib.error
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    for attempt in range(6):   # Wikimedia membatasi laju (HTTP 429): tunggu lalu coba lagi
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            if "wikimedia.org" in url or "wikipedia.org" in url:
                time.sleep(1.0)
            return data
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or attempt == 5:
                raise
            wait = float(e.headers.get("Retry-After") or 0) or 5 * (attempt + 1)
            log.warning("HTTP %s dari %s: tunggu %.0f dtk", e.code, urllib.parse.urlparse(url).netloc, wait)
            time.sleep(min(wait, 60))


def _key(m: dict) -> str:
    return hashlib.sha1(json.dumps(m, sort_keys=True).encode()).hexdigest()[:16]


def _pexels(m: dict) -> dict:
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        raise RuntimeError("PEXELS_API_KEY belum ada (secret GitHub)")
    kind = m.get("kind", "video")
    skip = int(m.get("pick", 0))
    q = urllib.parse.urlencode({"query": m["query"], "orientation": "portrait", "per_page": 15,
                                **({"size": "medium"} if kind == "video" else {})})
    if kind == "video":
        res = json.loads(_get(f"https://api.pexels.com/videos/search?{q}", {"Authorization": key}))
        vids = [v for v in res.get("videos", []) if 4 <= v.get("duration", 0) <= 60]
        if len(vids) <= skip:
            raise RuntimeError(f"Pexels: tidak ada video untuk '{m['query']}'")
        v = vids[skip]
        files = sorted([f for f in v["video_files"] if f.get("file_type") == "video/mp4" and f.get("height")],
                       key=lambda f: (f["height"] < 1280, abs(f["height"] - 1920)))
        f = files[0]
        return {"url": f["link"], "ext": ".mp4", "kind": "video", "page": v["url"],
                "credit": f"Video by {v['user']['name']} on Pexels", "license": "Pexels License", "source": "pexels"}
    res = json.loads(_get(f"https://api.pexels.com/v1/search?{q}", {"Authorization": key}))
    ph = res.get("photos", [])
    if len(ph) <= skip:
        raise RuntimeError(f"Pexels: tidak ada foto untuk '{m['query']}'")
    p = ph[skip]
    return {"url": p["src"]["large2x"], "ext": ".jpg", "kind": "image", "page": p["url"],
            "credit": f"Photo by {p['photographer']} on Pexels", "license": "Pexels License", "source": "pexels"}


def _pixabay(m: dict) -> dict:
    """Pixabay (Content License: gratis, komersial, tanpa atribusi wajib; tetap dikreditkan). Env PIXABAY_API_KEY."""
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        raise RuntimeError("PIXABAY_API_KEY belum ada (secret GitHub)")
    kind = m.get("kind", "video")
    skip = int(m.get("pick", 0))
    if kind == "video":
        q = urllib.parse.urlencode({"key": key, "q": m["query"], "per_page": 50, "safesearch": "true"})
        hits = [h for h in json.loads(_get(f"https://pixabay.com/api/videos/?{q}")).get("hits", [])
                if 4 <= h.get("duration", 0) <= 60]
        if m.get("require"):   # klip harus bertag tempat yang disebut (mis. "chile"), supaya tidak salah lokasi
            req = [r.lower() for r in m["require"]]
            hits = [h for h in hits if any(r in (h.get("tags") or "").lower() for r in req)]
        if len(hits) <= skip:
            raise RuntimeError(f"Pixabay: tidak ada video untuk '{m['query']}'")
        h = hits[skip]
        vs = [v for v in h["videos"].values() if v.get("url") and v.get("height")]
        v = sorted(vs, key=lambda v: (v["height"] < 1080, abs(v["height"] - 1080)))[0]
        log.info("pixabay video '%s': tag=%s halaman=%s", m["query"], h.get("tags"), h.get("pageURL"))
        return {"url": v["url"], "ext": ".mp4", "kind": "video", "page": h.get("pageURL"), "tags": h.get("tags"),
                "credit": f"Video by {h.get('user', 'unknown')} on Pixabay", "license": "Pixabay Content License",
                "source": "pixabay"}
    q = urllib.parse.urlencode({"key": key, "q": m["query"], "per_page": 20, "image_type": "photo",
                                "safesearch": "true", "min_width": 1080})
    hits = json.loads(_get(f"https://pixabay.com/api/?{q}")).get("hits", [])
    if len(hits) <= skip:
        raise RuntimeError(f"Pixabay: tidak ada foto untuk '{m['query']}'")
    h = hits[skip]
    return {"url": h["largeImageURL"], "ext": ".jpg", "kind": "image", "page": h.get("pageURL"),
            "credit": f"Photo by {h.get('user', 'unknown')} on Pixabay", "license": "Pixabay Content License",
            "source": "pixabay"}


def _strip(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def _commons(m: dict) -> dict:
    api = "https://commons.wikimedia.org/w/api.php?"
    base = {"action": "query", "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1600,
            "format": "json"}
    if m.get("wiki"):   # foto dari artikel Wikipedia tempat itu (foto utama dulu; peta/bendera/logo dilewati)
        w = json.loads(_get("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
            {"action": "query", "prop": "pageimages|images", "piprop": "name", "imlimit": 100, "titles": m["wiki"],
             "redirects": 1, "format": "json"})))
        names = []
        for pg in w.get("query", {}).get("pages", {}).values():
            if pg.get("pageimage"):
                names.append("File:" + pg["pageimage"].replace("_", " "))   # samakan dengan judul Commons
            names += [i["title"] for i in pg.get("images", [])]
        bad = re.compile(r"map|flag|logo|locator|coat of arms|escudo|icon|symbol|diagram|chart|relief|location|seal",
                         re.I)
        seen, cand = set(), []
        for n in names:
            if n in seen or not re.search(r"\.jpe?g$", n, re.I) or bad.search(n):
                continue
            seen.add(n)
            cand.append(n)
        if not cand:
            raise RuntimeError(f"Wikipedia: artikel '{m['wiki']}' tidak punya foto")
        log.info("media wiki '%s': kandidat %s", m["wiki"], cand[:8])
        q = {**base, "titles": "|".join(cand[:40])}
        order = {n: k for k, n in enumerate(cand)}
    elif m.get("file"):   # file dipilih penulis: tidak disaring orientasinya
        m = {**m, "_explicit": True}
        q = {**base, "titles": m["file"]}
        order = {}
    else:
        q = {**base, "generator": "search", "gsrnamespace": 6, "gsrlimit": 20,
             "gsrsearch": f"{m['query']} filetype:bitmap"}
        order = {}
    import time
    pages = {}
    for attempt in range(4):   # API Commons kadang membalas kosong/terbatas: coba lagi dengan jeda
        try:
            res = json.loads(_get(api + urllib.parse.urlencode(q)))
        except Exception as e:  # noqa: BLE001
            res = {"error": str(e)}
        pages = res.get("query", {}).get("pages", {})
        if pages:
            break
        log.warning("Commons: respons kosong (%s), coba lagi", str(res.get("error") or res.get("warnings") or "")[:200])
        time.sleep(3 * (attempt + 1))
    cands = sorted(pages.values(), key=lambda p: order.get(p.get("title"), p.get("index", 0)))
    ok = []
    for p in cands:
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        lic = _strip(md.get("LicenseShortName", {}).get("value"))
        if not COMMONS_OK.search(lic) or ii.get("width", 0) < 1000:
            continue
        if m.get("orient") == "landscape" and not m.get("_explicit") and ii.get("width", 0) < 1.2 * ii.get("height", 0):
            continue   # video panjang 16:9: foto potret terpotong jadi aneh
        artist = _strip(md.get("Artist", {}).get("value")) or "unknown"
        ok.append({"url": ii.get("thumburl") or ii["url"], "ext": ".jpg", "kind": "image",
                   "page": ii.get("descriptionurl"), "source": "wikimedia_commons", "license": lic,
                   "credit": f"Photo: {artist[:80]}, {lic}, via Wikimedia Commons ({p['title']})"})
    skip = int(m.get("pick", 0))
    if len(ok) <= skip:
        raise RuntimeError(f"Commons: tidak ada gambar berlisensi bebas untuk {m.get('file') or m.get('query')}")
    return ok[skip]


def fetch(m: dict) -> dict:
    """Unduh (atau ambil dari cache) media untuk satu scene. Kembalikan info + path lokal."""
    CACHE.mkdir(parents=True, exist_ok=True)
    k = _key(m)
    meta_p = CACHE / f"{k}.json"
    if meta_p.exists():
        info = json.loads(meta_p.read_text(encoding="utf-8"))
        if Path(info["path"]).exists():
            return info
    src = m.get("source")
    if src == "local":
        p = (ROOT / m["path"]).resolve()
        info = {"path": str(p), "kind": "video" if p.suffix.lower() in VIDEO_EXT else "image",
                "credit": m.get("credit", "Own footage"), "license": m.get("license", "own"), "source": "own_media",
                "page": None}
    else:
        try:
            info = {"pexels": _pexels, "pixabay": _pixabay, "commons": _commons}[src](m)
        except Exception as e:  # noqa: BLE001
            if not m.get("fallback"):
                raise
            log.warning("media %s gagal (%s): pakai cadangan %s", src, e, m["fallback"])
            return fetch({**m["fallback"], **({"style": m["style"]} if m.get("style") else {})})
        p = CACHE / f"{k}{info['ext']}"
        p.write_bytes(_get(info.pop("url"), timeout=180))
        info["path"] = str(p)
    if m.get("style"):
        info["style"] = m["style"]
    meta_p.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("media %s: %s (%s)", src, info["credit"], info["license"])
    return info
