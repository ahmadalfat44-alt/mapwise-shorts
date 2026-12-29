"""Animasi frame-per-frame untuk video panjang "Mapwise Explained" (16:9, 1920x1080, 30 fps).

Tujuan: video yang hidup dan mudah dipahami semua umur (10 tahun ke atas), bukan slideshow.
Semua gambar digambar sendiri dari Natural Earth (public domain) + font Inter; tidak ada aset pihak ketiga.

Satu scene = {"type": "anim", "proj", "view", "camera": [...], "steps": [...], "headline", "pip"}.

camera: daftar keyframe {at, view | focus(select) | lonlat+zoom, dur}. Kamera bergeser/zoom halus antar keyframe,
        plus drift pelan supaya gambar tidak pernah diam.
steps (semua punya 'at' = detik dari awal scene):
  fill    {select, color, label?, until?}         wilayah diwarnai (fade + kedip singkat)
  outline {select, color}                         garis tepi tebal
  drag    {select, to(select|[lon,lat]), dur, color, label?}  bentuk dipindah dengan UKURAN ASLI (aeqd lokal)
  route   {points:[[lon,lat],...], dur, color, label?}        garis yang tergambar pelan (geodesik)
  pin     {lonlat|select, label, color}           penanda jatuh + label
  label   {lonlat|select, text, color}            label di peta
  count   {value, prefix?, suffix?, sub?, dur, pos(center|right|left)}  angka besar menghitung naik
  year    {value}                                  lencana tahun (sejarah)
  bars    {items:[{label, value, color}], dur, unit?}   perbandingan batang
  card    {title, sub?}                            kartu judul penuh (intro / bab)
  shade   {until?}                                 gelapkan peta (fokus ke teks)

Scene foto/video asli: {"type": "footage", "media": {...}, "locator"?: {proj, view, select}, "steps"}
  media seperti mapwise.media (commons/pixabay/pexels/local; hanya berlisensi bebas, kredit tampil di layar +
  masuk deskripsi). Foto bergerak pelan (Ken Burns), video diputar penuh layar. Step layar (count, year, bars, card,
  shade, label dengan xy) tetap bisa dipakai; locator = peta kecil di kanan atas yang menandai lokasinya.

Maskot "Pip" (bola dunia kecil buatan Mapwise) di kiri bawah: mulut bergerak mengikuti volume narasi, berkedip,
ekspresi per scene (pip: happy | wow | think).

Render paralel per rentang frame (satu proses = satu segmen MP4), lalu digabung + audio.
"""
from __future__ import annotations

import json
import logging
import math
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from pyproj import Geod, Transformer

from . import facts, maps
from .paths import FFMPEG

log = logging.getLogger("mapwise")

W, H, FPS = 1920, 1080, 30
FOCUS_Y = 520                      # pusat area peta di layar (judul di atas, subtitle di bawah)
SS = 2                             # supersampling untuk tepi halus
DRIFT = 0.045                      # zoom pelan per scene
OCEAN_TOP, OCEAN_BOT = (14, 30, 52), (8, 17, 31)
LAND, EDGE = (52, 74, 106), (20, 32, 52)
PALETTE = {
    "accent": "#f5a524", "accent2": "#5b7fa8", "teal": "#2ec4b6", "red": "#ef476f", "green": "#06d6a0",
    "purple": "#9b5de5", "blue": "#3a9bd5", "white": "#ffffff", "yellow": "#ffd166", "muted": "#9fb0c8",
}
GEOD = Geod(ellps="WGS84")
POLAR = {"antarctic_laea"}


def rgb(c, a=255):
    c = PALETTE.get(c, maps.THEME.get(c, c))
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def back_out(x):   # sedikit melewati lalu kembali: kesan 'pop'
    x = min(1.0, max(0.0, x))
    c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# ---------------------------------------------------------------- geometri

def _rings(geom):
    out = []
    for poly in getattr(geom, "geoms", [geom]):
        if poly.is_empty:
            continue
        out.append(np.asarray(poly.exterior.coords, dtype=np.float64))
    return out


class Stage:
    """Semua negara dalam satu proyeksi (meter), siap dikonversi ke piksel lewat kamera."""

    def __init__(self, proj: str):
        self.proj = proj
        self.crs = maps.PROJ[proj]
        if proj in POLAR:   # peta kutub: Antarktika ikut digambar
            g = maps.near_center(facts.world(), proj).to_crs(maps.PROJ[proj])
        else:
            g = maps.land(proj)
        self.polys = []
        for geom in g.geometry:
            for r in _rings(geom):
                if len(r) >= 3 and np.isfinite(r).all():
                    self.polys.append(r)
        self.bounds = [(r[:, 0].min(), r[:, 1].min(), r[:, 0].max(), r[:, 1].max()) for r in self.polys]
        self.tr = Transformer.from_crs("EPSG:4326", self.crs, always_xy=True)
        d = maps.near_center(facts.disputed_areas(), proj).to_crs(self.crs)
        d = d[d.geometry.is_valid & ~d.geometry.is_empty]
        self.disputed = [(n, _rings(geom)) for n, geom in zip(d["name"], d.geometry)]

    def xy(self, lon, lat):
        return self.tr.transform(lon, lat)

    @lru_cache(maxsize=64)
    def select(self, key: str):
        sel = json.loads(key)
        g = facts.select(sel)
        g = maps.near_center(g, self.proj).to_crs(self.crs)
        rings = [r for geom in g.geometry for r in _rings(geom)]
        return [r for r in rings if np.isfinite(r).all()]

    def view_cam(self, view: str):
        """(cx, cy, skala px/m) supaya view muat di area peta."""
        lon0, lat0, lon1, lat1 = maps.VIEWS[view]
        lons, lats = np.meshgrid(np.linspace(lon0, lon1, 40), np.linspace(lat0, lat1, 40))
        xs, ys = self.tr.transform(lons.ravel(), lats.ravel())
        ok = np.isfinite(xs) & np.isfinite(ys)
        x0, x1, y0, y1 = xs[ok].min(), xs[ok].max(), ys[ok].min(), ys[ok].max()
        s = min(W * 0.94 / (x1 - x0), 700 / (y1 - y0))
        return ((x0 + x1) / 2, (y0 + y1) / 2, s)

    def box_cam(self, rings, pad=1.35):
        allp = np.concatenate(rings)
        x0, y0 = allp.min(axis=0)
        x1, y1 = allp.max(axis=0)
        s = min(W * 0.9 / ((x1 - x0) * pad + 1), 640 / ((y1 - y0) * pad + 1))
        return ((x0 + x1) / 2, (y0 + y1) / 2, s)


def key(sel):
    return json.dumps(sel, sort_keys=True)


@lru_cache(maxsize=16)
def _local(selkey: str):
    """Bentuk wilayah dalam aeqd lokal (meter dari centroid), untuk drag ukuran asli."""
    sel = json.loads(selkey)
    lon, lat = maps.centroid_lonlat(sel)
    import geopandas as gpd
    g = gpd.GeoSeries([facts.union(facts.select(sel))], crs="EPSG:4326").to_crs(maps.aeqd(lon, lat))
    return lon, lat, _rings(g.iloc[0])


def shape_at(stage: Stage, selkey: str, lon: float, lat: float, rot_deg: float = 0.0):
    """Bentuk ukuran asli berpusat di (lon, lat); rot_deg memutar bentuk di bidang aeqd lokal (luas & panjang tetap)."""
    _, _, rings = _local(selkey)
    tr = Transformer.from_crs(maps.aeqd(lon, lat), stage.crs, always_xy=True)
    ca, sa = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    out = []
    for r in rings:
        rx, ry = r[:, 0] * ca - r[:, 1] * sa, r[:, 0] * sa + r[:, 1] * ca
        x, y = tr.transform(rx, ry)
        a = np.column_stack([x, y])
        if np.isfinite(a).all():
            out.append(a)
    return out


def geo_line(points, n=120):
    """Garis geodesik dari daftar [lon, lat]; dikembalikan lon/lat padat + panjang kumulatif (km)."""
    lons, lats = [points[0][0]], [points[0][1]]
    for (a, b), (c, d) in zip(points, points[1:]):
        k = max(2, int(n / max(1, len(points) - 1)))
        mids = GEOD.npts(a, b, c, d, k)
        lons += [m[0] for m in mids] + [c]
        lats += [m[1] for m in mids] + [d]
    lons, lats = np.array(lons), np.array(lats)
    seg = np.array([GEOD.inv(lons[i], lats[i], lons[i + 1], lats[i + 1])[2] for i in range(len(lons) - 1)]) / 1000
    return lons, lats, np.concatenate([[0], np.cumsum(seg)])


# ---------------------------------------------------------------- kamera

class Camera:
    def __init__(self, stage: Stage, v: dict, dur: float, prev=None):
        self.dur = dur
        kfs = v.get("camera") or [{"at": 0, "view": v.get("view", "world")}]
        same = bool(prev) and prev[3] == stage.proj
        # skala acuan untuk keyframe lonlat+zoom: keyframe sebelumnya, atau kamera akhir scene sebelumnya
        last_s = prev[2] if same else stage.view_cam(v.get("view", "world"))[2]
        self.keys = []
        for k in kfs:
            if "lonlat" in k:
                x, y = stage.xy(*k["lonlat"])
                base = stage.view_cam(k["view"])[2] if "view" in k else last_s
                cam = (x, y, base * k.get("zoom", 1.0))
            elif "view" in k:
                cam = stage.view_cam(k["view"])
                if "zoom" in k:
                    cam = (cam[0], cam[1], cam[2] * k["zoom"])
            else:
                cam = stage.box_cam(stage.select(key(k["focus"])), k.get("pad", 1.35))
                if "zoom" in k:
                    cam = (cam[0], cam[1], cam[2] * k["zoom"])
            last_s = cam[2] if "lonlat" not in k else last_s
            self.keys.append((float(k.get("at", 0)), float(k.get("dur", 1.4)), cam))
        if same and self.keys[0][0] == 0 and v.get("from_prev", True):
            # scene baru dengan proyeksi sama: mulai dari posisi kamera terakhir scene sebelumnya
            self.keys.insert(0, (0.0, 0.0, prev[:3]))
            a, d, c = self.keys[1]
            self.keys[1] = (0.0, min(d, max(0.6, dur * 0.4)), c)

    def at(self, t: float):
        cx, cy, s = self.keys[0][2]
        moving = False
        for at, d, cam in self.keys[1:]:
            if t <= at:
                break
            p = 1.0 if d <= 0 else (t - at) / d
            moving = moving or p < 1
            e = ease(p)
            cx += (cam[0] - cx) * e
            cy += (cam[1] - cy) * e
            s = math.exp(math.log(s) + (math.log(cam[2]) - math.log(s)) * e)
        z = 1 + DRIFT * ease(t / max(self.dur, 0.01))
        return cx, cy, s * z, moving

    def settled_key(self, t: float):
        """Indeks keyframe terakhir yang sudah selesai (kamera diam kecuali drift) atau None saat bergerak."""
        idx = 0
        for i, (at, d, _) in enumerate(self.keys):
            if t >= at:
                idx = i
                if t < at + d and i > 0:
                    return None
        return idx

    def events(self):
        return [at for at, _, _ in self.keys] + [at + d for at, d, _ in self.keys]


def to_px(pts, cam):
    cx, cy, s = cam[:3]
    return np.column_stack([(pts[:, 0] - cx) * s + W / 2, FOCUS_Y - (pts[:, 1] - cy) * s])


# ---------------------------------------------------------------- gambar

@lru_cache(maxsize=1)
def ocean():
    t = np.linspace(0, 1, H)[:, None]
    top, bot = np.array(OCEAN_TOP), np.array(OCEAN_BOT)
    col = (top * (1 - t) + bot * t)
    img = np.repeat(col[:, None, :], W, axis=1).reshape(H, W, 3)
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - FOCUS_Y) / (H * 0.8)) ** 2)
    img = img * np.clip(1.12 - 0.35 * r ** 2, 0.6, 1.12)[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def _visible(b, cam, margin=0.15):
    cx, cy, s = cam[:3]
    hw, hh = W / 2 / s * (1 + margin), H / 2 / s * (1 + margin)
    return not (b[2] < cx - hw or b[0] > cx + hw or b[3] < cy - hh * 1.2 or b[1] > cy + hh * 1.2)


def draw_land(stage: Stage, cam, scale=1.0) -> Image.Image:
    """Peta dasar (laut + daratan + batas negara) untuk kamera cam, ukuran (W*scale, H*scale)."""
    ww, hh = int(W * scale), int(H * scale)
    img = ocean().resize((ww, hh)) if scale != 1 else ocean().copy()
    big = Image.new("RGBA", (ww * SS, hh * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    cx, cy, s = cam[:3]
    k = SS
    width = max(1, int(round(1.4 * k)))
    for r, b in zip(stage.polys, stage.bounds):
        if not _visible(b, (cx, cy, s / scale)):
            continue
        px = np.column_stack([((r[:, 0] - cx) * s * scale + ww / 2) * k,
                              ((hh / 2 + (FOCUS_Y - H / 2) * scale) - (r[:, 1] - cy) * s * scale) * k])
        if (px[:, 0].max() - px[:, 0].min()) < 1.5 and (px[:, 1].max() - px[:, 1].min()) < 1.5:
            continue
        pts = [tuple(p) for p in px[:: max(1, len(px) // 4000)]]
        d.polygon(pts, fill=LAND + (255,))
        d.line(pts + [pts[0]], fill=EDGE + (255,), width=width)   # garis terpisah: polygon(width>1) sangat lambat
    img.alpha_composite(big.reduce(SS))
    for _, px in disputed_px(stage, cam, ww, hh, scale):
        hatch(img, px)
    return img


def aa_polys(img: Image.Image, rings_px, fill=None, outline=None, width=3, glow=0):
    """Poligon halus (supersampling hanya di kotak pembatasnya)."""
    rings_px = [r for r in rings_px if len(r) >= 3]
    if not rings_px:
        return
    allp = np.concatenate(rings_px)
    pad = width + glow * 2 + 4
    x0 = int(max(0, np.floor(allp[:, 0].min()) - pad))
    y0 = int(max(0, np.floor(allp[:, 1].min()) - pad))
    x1 = int(min(img.width, np.ceil(allp[:, 0].max()) + pad))
    y1 = int(min(img.height, np.ceil(allp[:, 1].max()) + pad))
    if x1 <= x0 + 1 or y1 <= y0 + 1:
        return
    lay = Image.new("RGBA", ((x1 - x0) * SS, (y1 - y0) * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for r in rings_px:
        pts = [((x - x0) * SS, (y - y0) * SS) for x, y in r[:: max(1, len(r) // 3000)]]
        if fill:
            d.polygon(pts, fill=fill)
        if outline:
            d.line(pts + [pts[0]], fill=outline, width=max(1, int(width * SS)))
    lay = lay.reduce(SS)
    if glow:
        g = lay.filter(ImageFilter.GaussianBlur(glow))
        img.alpha_composite(g, (x0, y0))
    img.alpha_composite(lay, (x0, y0))


def aa_line(img: Image.Image, pts_px, color, width=8, outline=(8, 14, 26, 255)):
    if len(pts_px) < 2:
        return
    a = np.asarray(pts_px)
    pad = width * 2 + 4
    x0 = int(max(0, a[:, 0].min() - pad)); y0 = int(max(0, a[:, 1].min() - pad))
    x1 = int(min(img.width, a[:, 0].max() + pad)); y1 = int(min(img.height, a[:, 1].max() + pad))
    if x1 <= x0 + 1 or y1 <= y0 + 1:
        return
    lay = Image.new("RGBA", ((x1 - x0) * SS, (y1 - y0) * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    p = [((x - x0) * SS, (y - y0) * SS) for x, y in a]
    d.line(p, fill=outline, width=int((width + 6) * SS), joint="curve")
    d.line(p, fill=color, width=int(width * SS), joint="curve")
    img.alpha_composite(lay.reduce(SS), (x0, y0))


def pill(img, cx, cy, text, size=34, fg="#ffffff", bg=(11, 18, 32, 235), scale=1.0, border=None):
    if scale <= 0.02:
        return
    f = maps.font("Bold", max(8, int(size * scale)))
    d = ImageDraw.Draw(img)
    w = d.textlength(text, font=f)
    pad = 16 * scale
    cx = min(max(cx, w / 2 + pad + 12), W - w / 2 - pad - 12)
    box = (cx - w / 2 - pad, cy - f.size * 0.78, cx + w / 2 + pad, cy + f.size * 0.78)
    d.rounded_rectangle(box, int(14 * scale), fill=bg, outline=rgb(border) if border else None,
                        width=3 if border else 0)
    d.text((cx - w / 2, cy - f.size * 0.62), text, font=f, fill=rgb(fg) if isinstance(fg, str) else fg)


def text_center(img, y, text, weight, size, fill, stroke=0, max_w=W - 160, alpha=255, x=W / 2):
    d = ImageDraw.Draw(img)
    f = maps.font(weight, size)
    while d.textlength(text, font=f) > max_w and f.size > 20:
        f = maps.font(weight, f.size - 4)
    w = d.textlength(text, font=f)
    col = rgb(fill, alpha) if isinstance(fill, str) else fill
    d.text((x - w / 2, y), text, font=f, fill=col, stroke_width=stroke, stroke_fill=(5, 9, 18, alpha))


@lru_cache(maxsize=4)
def _gradient(top: bool):
    h = 230 if top else 300
    a = np.linspace(200, 0, h) if top else np.linspace(0, 215, h)
    band = np.zeros((h, W, 4), dtype=np.uint8)
    band[..., :3] = (5, 9, 18)
    band[..., 3] = a[:, None].astype(np.uint8)
    return Image.fromarray(band, "RGBA")


def _unused_stripes():
    yy, xx = np.mgrid[0:H, 0:W]
    m = (((xx + yy) // 7) % 3 == 0).astype(np.uint8) * 200
    a = np.zeros((H, W, 4), dtype=np.uint8)
    a[..., :3] = (203, 213, 225)
    a[..., 3] = m
    return Image.fromarray(a, "RGBA")


def hatch(img, rings_px):
    """Arsiran diagonal + garis tepi, hanya di kotak pembatas area (murah)."""
    rings_px = [r for r in rings_px if len(r) >= 3]
    if not rings_px:
        return
    a = np.concatenate(rings_px)
    x0 = int(max(0, a[:, 0].min() - 3)); y0 = int(max(0, a[:, 1].min() - 3))
    x1 = int(min(img.width, a[:, 0].max() + 3)); y1 = int(min(img.height, a[:, 1].max() + 3))
    if x1 <= x0 + 1 or y1 <= y0 + 1:
        return
    mask = Image.new("L", (x1 - x0, y1 - y0), 0)
    d = ImageDraw.Draw(mask)
    for r in rings_px:
        d.polygon([(x - x0, y - y0) for x, y in r], fill=255)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    st = ((((xx + yy) // 7) % 3) == 0).astype(np.uint8) * 200
    lay = np.zeros((y1 - y0, x1 - x0, 4), dtype=np.uint8)
    lay[..., :3] = (203, 213, 225)
    lay[..., 3] = np.minimum(st, np.asarray(mask))
    img.alpha_composite(Image.fromarray(lay, "RGBA"), (x0, y0))
    d2 = ImageDraw.Draw(img)
    for r in rings_px:
        d2.line([tuple(p) for p in r] + [tuple(r[0])], fill=(203, 213, 225, 255), width=2)


def disputed_px(stage, cam, ww=W, hh=H, scale=1.0):
    """[(nama, [ring px])] area sengketa yang terlihat (cukup besar) di kamera."""
    out = []
    cx, cy, s = cam[:3]
    for name, rings in stage.disputed:
        px = [np.column_stack([(r[:, 0] - cx) * s * scale + ww / 2,
                               (hh / 2 + (FOCUS_Y - H / 2) * scale) - (r[:, 1] - cy) * s * scale]) for r in rings]
        px = [p for p in px if p[:, 0].max() > 0 and p[:, 0].min() < ww and p[:, 1].max() > 0 and p[:, 1].min() < hh]
        if px and max(max(p[:, 0].max() - p[:, 0].min(), p[:, 1].max() - p[:, 1].min()) for p in px) > 3:
            out.append((name, px))
    return out


# ---------------------------------------------------------------- maskot "Pip"

PIP_X, PIP_Y, PIP_R = 118, 958, 62


def pip(img, t: float, mouth: float, mood: str = "happy", talk_scale: float = 1.0, x=PIP_X, y=PIP_Y, r=PIP_R):
    """Pip: bola dunia kecil (laut biru, benua oranye) dengan mata dan mulut. Digambar 3x lalu diperkecil."""
    bob = math.sin(t * 2 * math.pi / 2.2) * 5
    y = y + bob
    k = 3
    size = int(r * 2.9)
    lay = Image.new("RGBA", (size * k, size * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = size * k / 2
    R = r * k * talk_scale
    d.ellipse((c - R - 5 * k, c - R - 5 * k, c + R + 5 * k, c + R + 5 * k), fill=(8, 14, 26, 255))
    d.ellipse((c - R, c - R, c + R, c + R), fill=(76, 150, 220, 255))
    blob = (245, 165, 36, 255)   # 'benua' sederhana
    d.ellipse((c - R * 1.0, c + R * 0.05, c - R * 0.55, c + R * 0.6), fill=blob)
    d.ellipse((c + R * 0.6, c - R * 0.2, c + R * 1.0, c + R * 0.35), fill=blob)
    d.ellipse((c + R * 0.25, c + R * 0.62, c + R * 0.7, c + R * 0.95), fill=blob)
    d.ellipse((c - R * 0.55, c - R * 0.92, c + R * 0.05, c - R * 0.62), fill=(255, 255, 255, 70))   # kilau
    blink = (t % 3.7) < 0.12
    eye_r = R * (0.2 if mood == "wow" else 0.17)
    for sx in (-1, 1):
        ex, ey = c + sx * R * 0.33, c - R * 0.12
        if blink:
            d.line((ex - eye_r, ey, ex + eye_r, ey), fill=(8, 14, 26, 255), width=int(4 * k))
        else:
            d.ellipse((ex - eye_r, ey - eye_r * 1.15, ex + eye_r, ey + eye_r * 1.15), fill=(255, 255, 255, 255),
                      outline=(8, 14, 26, 255), width=int(2 * k))
            pr = eye_r * 0.5
            look = math.sin(t * 0.9) * eye_r * 0.25
            d.ellipse((ex - pr + look, ey - pr + eye_r * 0.1, ex + pr + look, ey + pr + eye_r * 0.1), fill=(8, 14, 26, 255))
        if mood == "wow":
            d.arc((ex - eye_r, ey - eye_r * 2.6, ex + eye_r, ey - eye_r * 1.2), 200, 340, fill=(8, 14, 26, 255),
                  width=int(3 * k))
        elif mood == "think":
            d.line((ex - eye_r, ey - eye_r * 1.6 - sx * 4 * k, ex + eye_r, ey - eye_r * 1.6 + sx * 4 * k),
                   fill=(8, 14, 26, 255), width=int(3 * k))
    mx, my = c, c + R * 0.42
    mw = R * 0.34
    o = max(0.0, min(1.0, mouth))
    if o > 0.06:
        mh = R * (0.06 + 0.26 * o)
        d.ellipse((mx - mw * (0.7 + 0.3 * o), my - mh, mx + mw * (0.7 + 0.3 * o), my + mh), fill=(60, 12, 24, 255),
                  outline=(8, 14, 26, 255), width=int(2 * k))
        d.ellipse((mx - mw * 0.45, my + mh * 0.2, mx + mw * 0.45, my + mh * 0.95), fill=(239, 71, 111, 255))
    elif mood == "wow":
        d.ellipse((mx - mw * 0.35, my - mw * 0.4, mx + mw * 0.35, my + mw * 0.4), fill=(60, 12, 24, 255))
    else:
        d.arc((mx - mw, my - mw * 0.9, mx + mw, my + mw * 0.6), 20, 160, fill=(8, 14, 26, 255), width=int(4 * k))
    small = lay.resize((size, size), Image.LANCZOS)
    img.alpha_composite(small, (int(x - size / 2), int(y - size / 2)))


# ---------------------------------------------------------------- satu scene

def _fmt_num(v: float, decimals: int) -> str:
    return f"{v:,.{decimals}f}"


def _parse_num(s) -> tuple[float, int]:
    s = str(s).replace(",", "")
    dec = len(s.split(".")[1]) if "." in s else 0
    return float(s), dec


class SceneAnim:
    def __init__(self, v: dict, dur: float, prev_cam=None, chapter=None, chapter_no=0, chapter_start=False,
                 prev_headline=None):
        self.v, self.dur = v, dur
        self.media = v.get("_media") if v.get("type") == "footage" else None
        self._fsrc, self._loc = None, None
        if self.media:   # kamera tetap dibuat (untuk adegan sesudahnya), peta tidak digambar
            v = {**v, "view": v.get("view") or (v.get("locator") or {}).get("view") or "world"}
        self.stage = _stage(v.get("proj", "equal_earth"))
        self.cam = Camera(self.stage, v, dur, prev_cam)
        import copy
        self.steps = sorted(copy.deepcopy(v.get("steps", [])), key=lambda s: s.get("at", 0))
        self.chapter, self.chapter_no, self.chapter_start = chapter, chapter_no, chapter_start
        self.new_headline = v.get("headline") != prev_headline
        self._base = {}
        self.disputed_seen = set()
        for s in self.steps:   # siapkan data mahal sekali
            if s["do"] in ("fill", "outline") and "select" in s:
                s["_rings"] = self.stage.select(key(s["select"]))
            if s["do"] == "drag":
                lon0, lat0 = maps.centroid_lonlat(s["select"])
                lon1, lat1 = (maps.centroid_lonlat(s["to"]) if isinstance(s["to"], dict) else tuple(s["to"]))
                s["_from"], s["_to"] = (lon0, lat0), (lon1, lat1)
                s["_path"] = [(lon0, lat0)] + GEOD.npts(lon0, lat0, lon1, lat1, 40) + [(lon1, lat1)]
                s["_cache"] = {}
            if s["do"] == "area":   # poligon lon/lat (mis. klaim wilayah berbentuk irisan), sisi dipadatkan
                pts = s["points"] + [s["points"][0]]
                lon = np.concatenate([np.linspace(a[0], b[0], 40) for a, b in zip(pts, pts[1:])])
                lat = np.concatenate([np.linspace(a[1], b[1], 40) for a, b in zip(pts, pts[1:])])
                x, y = self.stage.xy(lon, lat)
                s["_rings"] = [np.column_stack([x, y])]
                s["do"] = "fill"
            if s["do"] == "route":
                lons, lats, cum = geo_line(s["points"])
                x, y = self.stage.xy(lons, lats)
                s["_xy"], s["_cum"] = np.column_stack([x, y]), cum
            if s["do"] in ("pin", "label") and "xy" in s:
                continue
            if s["do"] in ("pin", "label"):
                lon, lat = (tuple(s["lonlat"]) if "lonlat" in s else maps.centroid_lonlat(s["select"]))
                s["_xy"] = np.array([self.stage.xy(lon, lat)])
            if s["do"] == "count":
                s["_v"], s["_dec"] = _parse_num(s["value"])
            if s["do"] == "bars":
                for it in s["items"]:
                    it["_v"], it["_dec"] = _parse_num(it["value"])

    def end_cam(self):
        cx, cy, s, _ = self.cam.at(self.dur)
        return (cx, cy, s, self.stage.proj)

    def event_times(self):
        ev = [0.0, self.dur] + [x for x in self.cam.events() if x < self.dur]
        for s in self.steps:
            ev.append(float(s.get("at", 0)))
            if s.get("dur"):
                ev.append(float(s["at"]) + float(s["dur"]))
            if s.get("until"):
                ev.append(float(s["until"]))
        return sorted(min(self.dur, max(0.0, e)) for e in ev)

    def _land(self, t):
        cx, cy, s, moving = self.cam.at(t)
        k = self.cam.settled_key(t)
        if k is None or moving:
            return draw_land(self.stage, (cx, cy, s))
        if k not in self._base:
            kc = self.cam.at(max(t, self.cam.keys[k][0] + self.cam.keys[k][1]))
            base_s = kc[2] / (1 + DRIFT) if k == 0 else kc[2]
            # render sekali, cukup lebar untuk seluruh drift sampai akhir scene
            self._base[k] = ((kc[0], kc[1], base_s), draw_land(self.stage, (kc[0], kc[1], base_s), 1.0))
        (bx, by, bs), img = self._base[k]
        z = s / bs
        if z < 0.999:
            return draw_land(self.stage, (cx, cy, s))
        bw, bh = W / z, H / z
        ox = (cx - bx) * bs   # geser (biasanya 0)
        oy = -(cy - by) * bs
        x0 = W / 2 + ox - bw / 2
        y0 = FOCUS_Y + oy - (FOCUS_Y / z)
        if x0 < 0 or y0 < 0 or x0 + bw > W + 0.5 or y0 + bh > H + 0.5:
            return draw_land(self.stage, (cx, cy, s))
        return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + bw, y0 + bh))

    def release(self):
        """Matikan dekoder video scene yang sudah lewat. Tanpa ini tiap scene meninggalkan satu FFmpeg hidup dan
        runner kehabisan memori pada video dengan puluhan scene rekaman."""
        if isinstance(self._fsrc, dict):
            self._fsrc["p"].kill()
            self._fsrc["p"].stdout.close()
            self._fsrc["p"].wait()
            self._fsrc = None

    def _footage(self, t):
        """Latar foto/video asli 1920x1080 (cover), bergerak pelan."""
        m = self.media
        p = min(1.0, max(0.0, t / max(self.dur, 0.01)))
        if m["kind"] == "video":
            k = int(round(t * FPS))
            src = self._fsrc
            if src is None or src["next"] != k:   # mulai dekode dari detik t (bagian render paralel mulai di tengah)
                if src:
                    src["p"].kill()
                vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}"
                pr = subprocess.Popen([FFMPEG, "-v", "error", "-stream_loop", "-1", "-ss", f"{t + m.get('start', 0):.3f}", "-i", m["path"],
                                       "-vf", vf, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                      stdout=subprocess.PIPE)
                src = self._fsrc = {"p": pr, "next": k, "last": None}
            buf = src["p"].stdout.read(W * H * 3)
            src["next"] = k + 1
            if len(buf) == W * H * 3:
                src["last"] = Image.frombytes("RGB", (W, H), buf)
            img = src["last"] or Image.new("RGB", (W, H))
            z = 1.0 + 0.05 * ease(p)
            bw, bh = W / z, H / z
            img = img.resize((W, H), Image.BILINEAR, box=((W - bw) / 2, (H - bh) / 2, (W + bw) / 2, (H + bh) / 2))
            return img.convert("RGBA")
        if self._fsrc is None:
            im = Image.open(m["path"]).convert("RGB")
            if m.get("style") == "archival":
                from PIL import ImageOps
                im = Image.blend(im, ImageOps.colorize(ImageOps.grayscale(im), "#20160c", "#f3e2c0"), 0.65)
            sc = max(W / im.width, H / im.height) * 1.16
            self._fsrc = im.resize((int(im.width * sc) + 1, int(im.height * sc) + 1), Image.LANCZOS)
        im = self._fsrc
        iw, ih = im.size
        z = 1.0 + 0.12 * ease(p)
        bw, bh = W * 1.14 / z, H * 1.14 / z
        side = 1 if (hash(m["path"]) % 2) else -1
        cx = iw / 2 + side * (iw - bw) / 2 * 0.6 * ease(p)
        x0 = min(max(cx - bw / 2, 0), iw - bw)
        y0 = min(max(ih / 2 - bh / 2, 0), ih - bh)
        return im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + bw, y0 + bh)).convert("RGBA")

    def _locator(self):
        """Peta kecil (kanan atas) yang menandai lokasi foto. Digambar sekali per scene."""
        if self._loc is None:
            lc = self.v["locator"]
            st = _stage(lc.get("proj", "equal_earth"))
            cam = st.view_cam(lc["view"]) if lc.get("view") else st.box_cam(st.select(key(lc["select"])), pad=3.0)
            big = draw_land(st, cam)
            vis = [n for n, _ in disputed_px(st, cam)]
            box = (W / 2 - 860, FOCUS_Y - 420, W / 2 + 860, FOCUS_Y + 420)
            if lc.get("select"):
                px = [to_px(r, cam) for r in st.select(key(lc["select"]))]
                aa_polys(big, px, fill=rgb(lc.get("color", "accent")), outline=(8, 14, 26, 255), width=2)
                a = np.concatenate(px)
                (x0, y0), (x1, y1) = a.min(axis=0), a.max(axis=0)
                ww = min(W, max((x1 - x0) * 2.4, (y1 - y0) * 1.5 * 2.04, 420))
                hh = ww / 2.04
                cx = min(max((x0 + x1) / 2, ww / 2), W - ww / 2)
                cy = min(max((y0 + y1) / 2, hh / 2), H - hh / 2)
                box = (cx - ww / 2, cy - hh / 2, cx + ww / 2, cy + hh / 2)
            if lc.get("lonlat"):
                x, y = to_px(np.array([st.xy(*lc["lonlat"])]), cam)[0]
                d = ImageDraw.Draw(big)
                d.ellipse((x - 22, y - 22, x + 22, y + 22), fill=rgb(lc.get("color", "accent")), outline=(8, 14, 26, 255),
                          width=5)
            sm = big.crop(tuple(int(b) for b in box)).resize((400, 196), Image.LANCZOS)
            card = Image.new("RGBA", (408, 204), (8, 14, 26, 255))
            card.alpha_composite(sm, (4, 4))
            self._loc = (card, vis)
        return self._loc

    def frame(self, t: float, mouth: float, progress: float, chapters_marks=()):
        if self.media:
            return self._frame_footage(t, progress, chapters_marks)
        cam = self.cam.at(t)
        img = self._land(t)
        if self.v.get("bright"):   # peta gelap diterangkan untuk layar HP, hanya bila spec memintanya
            k = float(self.v["bright"])
            lut = [min(255, int(i * k + 8)) for i in range(256)]
            img = img.point(lut * 3 + list(range(256)))
        # area sengketa yang terlihat: arsiran sudah ada di peta dasar; di sini hanya dicatat (QC + catatan)
        vis = [n for n, _ in disputed_px(self.stage, cam)]
        if vis:
            self.disputed_seen |= set(vis)
        labels = []
        for s in self.steps:
            at = float(s.get("at", 0))
            if t < at or (s.get("until") is not None and t >= float(s["until"])):
                continue
            p = (t - at)
            do = s["do"]
            col = s.get("color", "accent")
            if do == "fill":
                a = ease(p / 0.5)
                flash = 1 + 0.6 * max(0, 1 - p / 0.6)
                c = rgb(col)
                c = tuple(min(255, int(x * flash)) for x in c[:3]) + (int(s.get("alpha", 235) * a),)
                aa_polys(img, [to_px(r, cam) for r in s["_rings"]], fill=c, outline=(8, 14, 26, int(255 * a)), width=1.5,
                         glow=6 if p < 0.8 else 0)
                if s.get("label"):
                    labels.append((s, np.concatenate(s["_rings"]).mean(axis=0) if "lonlat" not in s else None, a))
            elif do == "outline":
                a = ease(p / 0.5)
                aa_polys(img, [to_px(r, cam) for r in s["_rings"]], fill=None, outline=rgb(col, int(255 * a)), width=4)
            elif do == "drag":
                d = float(s.get("dur", 2.5))
                q = ease(p / d)
                i = q * (len(s["_path"]) - 1)
                i0 = int(math.floor(i)); i1 = min(i0 + 1, len(s["_path"]) - 1); fr = i - i0
                lon = s["_path"][i0][0] + (s["_path"][i1][0] - s["_path"][i0][0]) * fr
                lat = s["_path"][i0][1] + (s["_path"][i1][1] - s["_path"][i0][1]) * fr
                rot = float(s.get("rotate", 0)) * ease((p - d * 0.55) / (d * 0.45))   # putar di akhir perjalanan
                ck = (round(lon, 3), round(lat, 3), round(rot, 1))
                if ck not in s["_cache"]:
                    s["_cache"][ck] = shape_at(self.stage, key(s["select"]), lon, lat, rot)
                rings = s["_cache"][ck]
                lift = 1 - abs(2 * q - 1) if p < d else 0   # bayangan saat 'diangkat'
                if lift > 0:
                    sh = [to_px(r, cam) + np.array([10, 14]) * lift for r in rings]
                    aa_polys(img, sh, fill=(0, 0, 0, int(110 * lift)))
                aa_polys(img, [to_px(r, cam) for r in rings], fill=rgb(col, 215), outline=(255, 255, 255, 255), width=2.5)
                if s.get("label") and p >= d * 0.6:
                    s["_lbl"] = np.concatenate(rings).mean(axis=0)
                    labels.append((s, s["_lbl"], ease((p - d * 0.6) / 0.4)))
            elif do == "route":
                d = float(s.get("dur", 2.0))
                q = ease_out(p / d)
                cum = s["_cum"]
                n = max(2, int(np.searchsorted(cum, q * cum[-1])) + 1)
                pts = to_px(s["_xy"][:n], cam)
                aa_line(img, pts, rgb(col), width=s.get("width", 8))
                hx, hy = pts[-1]
                ImageDraw.Draw(img).ellipse((hx - 11, hy - 11, hx + 11, hy + 11), fill=rgb(col), outline=(8, 14, 26, 255), width=3)
                if s.get("label") and q > 0.5:
                    mid = s["_xy"][len(s["_xy"]) // 2:len(s["_xy"]) // 2 + 1]
                    labels.append((s, mid[0], ease((q - 0.5) / 0.3)))
            elif do == "pin":
                x, y = to_px(s["_xy"], cam)[0]
                drop = 1 - ease_out(p / 0.45)
                yy = y - 60 * drop
                d = ImageDraw.Draw(img)
                d.ellipse((x - 16, y - 6, x + 16, y + 6), fill=(0, 0, 0, 90))
                d.polygon([(x, yy), (x - 15, yy - 30), (x + 15, yy - 30)], fill=rgb(col), outline=(8, 14, 26, 255))
                d.ellipse((x - 19, yy - 58, x + 19, yy - 20), fill=rgb(col), outline=(8, 14, 26, 255), width=3)
                d.ellipse((x - 7, yy - 46, x + 7, yy - 32), fill=(8, 14, 26, 255))
                if s.get("label"):
                    labels.append((s, None, back_out(min(1, max(0, (p - 0.3) / 0.35))), (x, yy - 86)))
            elif do == "label":
                x, y = to_px(s["_xy"], cam)[0]
                labels.append((s, None, back_out(min(1, p / 0.35)), (x, y + s.get("dy", 0))))
            elif do == "shade":
                a = ease(p / 0.4)
                img.alpha_composite(Image.new("RGBA", (W, H), (5, 9, 18, int(150 * a))))
        # label di atas semua bentuk
        for item in labels:
            s, xy, a = item[0], item[1], item[2]
            if len(item) > 3:
                x, y = item[3]
            else:
                x, y = to_px(np.array([xy]), cam)[0]
                y += s.get("dy", 0)
            pill(img, x, y, s.get("label") or s.get("text", ""), size=s.get("size", 36), fg=s.get("text_color", "white"),
                 scale=a, border=s.get("color", "accent"))
        # teks layar (count, year, bars, card)
        for s in self.steps:
            at = float(s.get("at", 0))
            if t < at or (s.get("until") is not None and t >= float(s["until"])):
                continue
            p = t - at
            if s["do"] == "count":
                self._count(img, s, p)
            elif s["do"] == "year":
                self._year(img, s, p)
            elif s["do"] == "bars":
                self._bars(img, s, p)
            elif s["do"] == "card":
                self._card(img, s, p)
        self._chrome(img, t, progress, chapters_marks, bool(vis))
        return img

    def _frame_footage(self, t, progress, chapters_marks):
        img = self._footage(t)
        img.alpha_composite(Image.new("RGBA", (W, H), (6, 11, 22, 40)))   # sedikit redup: teks tetap terbaca
        vis = []
        if self.v.get("locator"):
            card, vis = self._locator()
            a = ease((t - 0.3) / 0.5)
            if a > 0:
                c = card.copy()
                c.putalpha(c.getchannel("A").point(lambda x: int(x * a)))
                img.alpha_composite(c, (40, 96))
            self.disputed_seen |= set(vis)
        cards = [s for s in self.steps if s["do"] == "card" and float(s.get("at", 0)) <= t]
        for s in self.steps:
            at = float(s.get("at", 0))
            if t < at or (s.get("until") is not None and t >= float(s["until"])):
                continue
            p = t - at
            do = s["do"]
            if do == "card" and self.v.get("clear_card") and s is not cards[-1]:
                continue   # hanya kartu terbaru, supaya teks tidak bertumpuk
            if do == "label" and "xy" in s:
                pill(img, s["xy"][0], s["xy"][1], s.get("text", ""), size=s.get("size", 40),
                     fg=s.get("text_color", "white"), scale=back_out(min(1, p / 0.35)), border=s.get("color", "accent"))
            elif do == "shade":
                img.alpha_composite(Image.new("RGBA", (W, H), (5, 9, 18, int(150 * ease(p / 0.4)))))
            elif do == "count":
                self._count(img, s, p)
            elif do == "year":
                self._year(img, s, p)
            elif do == "bars":
                self._bars(img, s, p)
            elif do == "card":
                self._card(img, s, p)
        self._chrome(img, t, progress, chapters_marks, bool(vis))
        cr = self.media.get("short_credit") or self.media.get("credit", "")
        if cr:
            d = ImageDraw.Draw(img)
            f = maps.font("Medium", 20)
            cr = cr if d.textlength(cr, font=f) < 900 else cr[:80] + "…"
            w = d.textlength(cr, font=f)
            d.rounded_rectangle((W - 48 - w, H - 52, W - 28, H - 20), 8, fill=(8, 14, 26, 190))
            d.text((W - 38 - w, H - 49), cr, font=f, fill=(220, 228, 240, 255))
        return img

    def _count(self, img, s, p):
        d = float(s.get("dur", 1.4))
        q = ease_out(p / d)
        val = s["_v"] * q
        txt = s.get("prefix", "") + _fmt_num(val, s["_dec"]) + s.get("suffix", "")
        final = s.get("prefix", "") + _fmt_num(s["_v"], s["_dec"]) + s.get("suffix", "")
        pos = s.get("pos", "center")
        x = {"center": W / 2, "right": W * 0.74, "left": W * 0.27}[pos]
        y = s.get("y", 330)
        pop = 1 + 0.08 * max(0, 1 - abs(p - d) / 0.25) if p >= d - 0.25 else 1
        size = int(s.get("size", 190) * pop)
        d_ = ImageDraw.Draw(img)
        f = maps.font("Black", size)
        wmax = d_.textlength(final, font=f)
        box_w = wmax + 90
        sub = s.get("sub")
        hh = size * 1.05 + (70 if sub else 0)
        a = ease(p / 0.3)
        d_.rounded_rectangle((x - box_w / 2, y - 30, x + box_w / 2, y - 30 + hh + 40), 36, fill=(8, 14, 26, int(215 * a)),
                             outline=rgb(s.get("color", "accent"), int(255 * a)), width=4)
        text_center(img, y - 10, txt, "Black", size, s.get("color", "accent"), alpha=int(255 * a), x=x, max_w=W - 120)
        if sub:
            text_center(img, y + size * 1.0, sub, "Bold", 48, "white", alpha=int(255 * a), x=x, max_w=box_w - 40)

    def _year(self, img, s, p):
        sc = back_out(min(1, p / 0.4))
        if sc <= 0.02:
            return
        txt = str(s["value"])
        f = maps.font("Black", int(96 * sc))
        d = ImageDraw.Draw(img)
        w = d.textlength(txt, font=f)
        x1, y0 = W - 60, 200
        d.rounded_rectangle((x1 - w - 56, y0, x1, y0 + 96 * sc + 34), 24, fill=rgb(s.get("color", "accent")),
                            outline=(8, 14, 26, 255), width=4)
        d.text((x1 - w - 28, y0 + 8), txt, font=f, fill=(8, 14, 26, 255))
        if s.get("sub"):
            pill(img, x1 - (w + 56) / 2, y0 + 96 * sc + 70, s["sub"], size=30, scale=sc)

    def _bars(self, img, s, p):
        d_ = ImageDraw.Draw(img)
        items = s["items"]
        vmax = max(it["_v"] for it in items) or 1
        dur = float(s.get("dur", 1.6))
        x0, x1 = 520, W - 330
        y = s.get("y", 360)
        row = 120
        a = ease(p / 0.3)
        d_.rounded_rectangle((x0 - 380, y - 60, x1 + 290, y + row * len(items) - 10), 30, fill=(8, 14, 26, int(220 * a)))
        for i, it in enumerate(items):
            q = ease_out((p - 0.15 * i) / dur)
            yy = y + i * row
            f = maps.font("Bold", 42)
            lw = d_.textlength(it["label"], font=f)
            d_.text((x0 - 30 - lw, yy - 4), it["label"], font=f, fill=(255, 255, 255, int(255 * a)))
            L = (x1 - x0) * it["_v"] / vmax * q
            if L > 2:
                d_.rounded_rectangle((x0, yy - 8, x0 + L, yy + 52), 14, fill=rgb(it.get("color", "accent")))
            num = _fmt_num(it["_v"] * q, it["_dec"]) + s.get("unit", "")
            d_.text((x0 + L + 20, yy - 4), num, font=maps.font("Black", 44), fill=(255, 255, 255, int(255 * a)))

    def _card(self, img, s, p):
        a = ease(p / 0.35)
        clear = self.v.get("clear_card")   # latar footage tetap terlihat: redup tipis, teks diberi garis tepi
        stroke = 5 if clear else 0
        img.alpha_composite(Image.new("RGBA", (W, H), (6, 11, 22, int((105 if clear else 230) * a))))
        sl = (1 - ease_out(p / 0.6)) * 120
        if s.get("kicker"):
            text_center(img, 330 - sl * 0.5, s["kicker"], "Bold", 44, "accent", stroke=stroke, alpha=int(255 * a))
        text_center(img, 400 + sl, s["title"], "Black", s.get("size", 110), "white", stroke=stroke, alpha=int(255 * a))
        if s.get("sub"):
            text_center(img, 560 + sl * 1.4, s["sub"], "SemiBold", 48, "white" if clear else "muted", stroke=stroke, alpha=int(255 * ease((p - 0.3) / 0.4)))

    def _chrome(self, img, t, progress, chapter_marks, disputed):
        img.alpha_composite(_gradient(True), (0, 0))
        img.alpha_composite(_gradient(False), (0, H - 300))
        d = ImageDraw.Draw(img)
        d.text((40, 28), "M A P W I S E", font=maps.font("Bold", 26), fill=rgb("accent"))
        if self.chapter:
            f = maps.font("SemiBold", 26)
            txt = f"{self.chapter_no}. {self.chapter}" if self.chapter_no else self.chapter
            w = d.textlength(txt, font=f)
            d.text((W - 40 - w, 28), txt, font=f, fill=rgb("muted"))
        hl = self.v.get("headline")
        if hl:
            p = ease_out(t / 0.5) if self.new_headline else 1
            text_center(img, 70 - (1 - p) * 30, hl, "ExtraBold", 64, "white", stroke=4, alpha=int(255 * p))
        if self.v.get("subhead"):
            p = ease((t - 0.25) / 0.5) if self.new_headline else 1
            text_center(img, 150, self.v["subhead"], "SemiBold", 36, "muted", stroke=2, alpha=int(255 * p))
        if disputed:
            note = "Hatched: disputed areas"
            f = maps.font("Medium", 24)
            w = d.textlength(note, font=f)
            d.rounded_rectangle((W - 60 - w - 24, 860, W - 60, 900), 10, fill=(11, 18, 32, 230))
            d.text((W - 60 - w - 12, 866), note, font=f, fill=rgb("muted"))
        if self.chapter_start and t < 2.6:   # banner bab: meluncur masuk lalu keluar
            q = ease_out(t / 0.5) * (1 - ease((t - 2.1) / 0.5))
            x = -620 + 660 * q
            d.rounded_rectangle((x, 236, x + 600, 330), 22, fill=rgb("accent"), outline=(8, 14, 26, 255), width=4)
            d.text((x + 28, 244), f"CHAPTER {self.chapter_no}", font=maps.font("Black", 30), fill=(8, 14, 26, 255))
            f2 = maps.font("Bold", 32)
            title = self.chapter or ""
            while d.textlength(title, font=f2) > 550 and f2.size > 18:
                f2 = maps.font("Bold", f2.size - 2)
            d.text((x + 28, 282), title, font=f2, fill=(8, 14, 26, 255))
        # progress bar + tanda bab
        d.rectangle((0, H - 6, W, H), fill=(40, 52, 72, 255))
        d.rectangle((0, H - 6, int(W * progress), H), fill=rgb("accent"))
        for m in chapter_marks:
            x = int(W * m)
            d.rectangle((x - 2, H - 10, x + 2, H), fill=(255, 255, 255, 200))


_STAGES = {}


def _stage(proj):
    if proj not in _STAGES:
        _STAGES[proj] = Stage(proj)
    return _STAGES[proj]


# ---------------------------------------------------------------- render video

def mouth_env(voice: np.ndarray, sr: int, n_frames: int) -> np.ndarray:
    hop = sr / FPS
    out = np.zeros(n_frames, dtype=np.float32)
    for i in range(n_frames):
        a, b = int(i * hop), int((i + 1) * hop)
        seg = voice[a:b]
        out[i] = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
    ref = np.percentile(out[out > 0], 90) if (out > 0).any() else 1.0
    out = np.clip(out / (ref + 1e-9), 0, 1)
    sm = np.convolve(out, np.ones(2) / 2, mode="same")
    return (sm > 0.12) * np.clip(sm * 1.1, 0, 1)


def _scene_objs(job):
    objs, prev, prev_h = [], None, None
    ch_no = 0
    for sc in job["scenes"]:
        if sc.get("chapter"):
            ch_no += 1
        o = SceneAnim(sc["visual"], sc["dur"], prev, sc["visual"].get("_chapter"), ch_no, bool(sc.get("chapter")) and ch_no > 1,
                      prev_h)
        prev, prev_h = o.end_cam(), sc["visual"].get("headline")
        objs.append(o)
    return objs


def _render_range(args):
    job, f_from, f_to, out_path = args
    from .paths import FFMPEG as ff
    maps.set_layout("landscape")
    maps.L.update(cap_w=1360)
    objs = _scene_objs(job)
    starts, total = job["starts"], job["total"]
    mouth = np.asarray(job["mouth"], dtype=np.float32)
    cmd = [ff, "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", job.get("preset", "veryfast"),
           "-b:v", "7M", "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p", "-g", "60", out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    caps = job["caps"]
    cap_cache = {}
    prev_si = None
    for f in range(f_from, f_to):
        si = max(i for i, s0 in enumerate(starts) if s0 <= f)
        if prev_si not in (None, si):
            objs[prev_si].release()
        prev_si = si
        t = (f - starts[si]) / FPS
        o = objs[si]
        img = o.frame(t, float(mouth[f]), (f + 1) / total, job["marks"])
        pip(img, f / FPS, float(mouth[f]), job["scenes"][si]["visual"].get("pip", "happy"))
        cap = next((c[2] for c in caps[si] if c[0] <= t + 1e-6 < c[1]), None)
        if cap:
            ck = json.dumps(cap)
            if ck not in cap_cache:
                band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                lay, _ = maps.caption_layer(band, tuple(cap) if isinstance(cap, list) else cap)
                cap_cache = {ck: lay.crop((0, maps.CAPTION_TOP - 20, W, H))}
            img.alpha_composite(cap_cache[ck], (0, maps.CAPTION_TOP - 20))
        p.stdin.write(img.convert("RGB").tobytes())
    if prev_si is not None:
        objs[prev_si].release()
    p.stdin.close()
    err = p.stderr.read().decode("utf-8", "replace")
    rc = p.wait()
    disputed = sorted(set().union(*[o.disputed_seen for o in objs]))
    per_scene = [sorted(o.disputed_seen) for o in objs]
    return {"rc": rc, "err": err[-2000:], "disputed": disputed, "per_scene": per_scene}


def scene_info(scenes):
    """Tanpa render: jeda terlama antar 'kejadian' visual per scene (untuk QC visual diam)."""
    out = []
    for i, o in enumerate(_scene_objs({"scenes": scenes}), 1):
        ev = o.event_times()
        out.append({"scene": i, "max_hold_sec": round(max(b - a for a, b in zip(ev, ev[1:])) if len(ev) > 1 else 0, 2)})
    return out


def render(scenes, starts, total, caps, voice: np.ndarray, sr: int, work, workers=None, preset="veryfast"):
    """scenes: [{visual, dur, chapter?, _chapter?}] (fakta sudah diisi). Kembalikan path MP4 tanpa audio + info."""
    mouth = mouth_env(voice, sr, total)
    marks = [starts[i] / total for i, sc in enumerate(scenes) if sc.get("chapter") and i > 0]
    job = {"scenes": scenes, "starts": starts, "total": total, "caps": caps, "mouth": mouth.tolist(),
           "marks": marks, "preset": preset}
    workers = workers or max(1, min(4, (os.cpu_count() or 2)))
    n = workers * 2
    edges = [int(round(total * k / n)) for k in range(n + 1)]
    work.mkdir(parents=True, exist_ok=True)
    parts = [(job, a, b, str(work / f"part_{k:02d}.mp4")) for k, (a, b) in enumerate(zip(edges, edges[1:])) if b > a]
    log.info("anim: %d frame, %d bagian, %d proses", total, len(parts), workers)
    if workers == 1:
        res = [_render_range(a) for a in parts]
    else:
        import multiprocessing as mp
        ctx = mp.get_context("fork") if hasattr(os, "fork") else mp.get_context("spawn")
        with ProcessPoolExecutor(workers, mp_context=ctx) as ex:
            res = list(ex.map(_render_range, parts))
    bad = [r for r in res if r["rc"] != 0]
    if bad:
        raise RuntimeError(f"render anim gagal: {bad[0]['err']}")
    lst = work / "parts.txt"
    lst.write_text("".join(f"file '{p[3]}'\n" for p in parts), encoding="utf-8")
    out = work / "video_only.mp4"
    r = subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0",
                        "-i", str(lst), "-c", "copy", str(out)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-2000:])
    per_scene = [sorted(set().union(*[set(x["per_scene"][i]) for x in res])) for i in range(len(scenes))]
    return out, {"disputed_per_scene": per_scene}


def mux(video_only, audio_wav, out_mp4, af):
    r = subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_only), "-i", str(audio_wav),
                        "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                        "-movflags", "+faststart", "-shortest", str(out_mp4)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-2000:])


def pop_sfx(sr: int) -> np.ndarray:
    """Bunyi 'pop' pendek sintetis (sinus menyapu turun) untuk angka/penanda."""
    n = int(0.09 * sr)
    t = np.arange(n) / sr
    f = 900 - 500 * t / t[-1]
    y = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 38)
    return (y / np.abs(y).max()).astype(np.float32)


def mix_events(voice: np.ndarray, sr: int, cut_secs, pop_secs, level_db=-26.0, pop_db=-30.0):
    from . import motion
    out = motion.mix_sfx(voice, sr, cut_secs, level_db)
    pk = float(np.abs(voice).max() or 1.0)
    pp = pop_sfx(sr) * (10 ** (pop_db / 20)) * pk
    for c in pop_secs:
        a = int(c * sr)
        b = min(len(out), a + len(pp))
        if b > a:
            out[a:b] += pp[:b - a]
    return out
