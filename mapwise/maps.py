"""Frame 1080x1920 dari Natural Earth (geopandas/matplotlib) + teks (Pillow, font Inter).

Tata letak (px):  brand+judul 60-300 | peta 330-1270 | callout 1270-1410 | subtitle 1440-1610 |
15% bawah (>=1632) KOSONG (UI Shorts).
Tipe visual: map, true_size, neighbors, choropleth, ranking.
"""
from pathlib import Path
import io
import json
import math
from functools import lru_cache

import matplotlib

matplotlib.use("Agg")
import geopandas as gpd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, LogNorm, Normalize  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402
from pyproj import CRS, Transformer  # noqa: E402
from shapely.geometry import LineString, Point  # noqa: E402

from . import facts  # noqa: E402
from .paths import FONTS  # noqa: E402

W, H, FPS = 1080, 1920, 30
DEFER_LEGEND = False
SAFE_BOTTOM = int(H * 0.85)          # 1632: jangan ada teks di bawah ini
MAP_BOX = (0, 330, 1080, 1270)       # l, t, r, b
CAPTION_TOP = 1440
# Tata letak: "portrait" = Shorts 9:16 (default, nilai lama), "landscape" = video panjang 16:9.
LAYOUTS = {
    "portrait": dict(W=1080, H=1920, MAP_BOX=(0, 330, 1080, 1270), CAPTION_TOP=1440, SAFE_BOTTOM=int(1920 * 0.85),
                     brand_y=80, brand_size=32, head_y=150, head_size=74, sub_y=250, sub_size=40, label_size=40,
                     text_max_w=980, cap_size=80, cap_min=48, cap_w=960, big_size=300, big_dy=190, big_sub_dy=150,
                     big_sub_size=52, legend=(190, 890), rank_x0=80, rank_x1=1000, rank_font=46, rank_row=165,
                     callout_size=44, chapter=False),
    "landscape": dict(W=1920, H=1080, MAP_BOX=(0, 200, 1920, 905), CAPTION_TOP=918, SAFE_BOTTOM=1068,
                      brand_y=30, brand_size=24, head_y=66, head_size=60, sub_y=140, sub_size=34, label_size=34,
                      text_max_w=1700, cap_size=52, cap_min=40, cap_w=1640, big_size=230, big_dy=150, big_sub_dy=110,
                      big_sub_size=44, legend=(660, 1260), rank_x0=360, rank_x1=1560, rank_font=40, rank_row=110,
                      callout_size=38, chapter=True),
}
L = LAYOUTS["portrait"]


def set_layout(name: str):
    """Ganti tata letak (dipanggil build sebelum render). Cache yang bergantung pada rasio kotak peta dikosongkan."""
    global W, H, MAP_BOX, CAPTION_TOP, SAFE_BOTTOM, L
    L = LAYOUTS[name]
    W, H, MAP_BOX, CAPTION_TOP, SAFE_BOTTOM = L["W"], L["H"], L["MAP_BOX"], L["CAPTION_TOP"], L["SAFE_BOTTOM"]
    extent.cache_clear()
    _disputed_in.cache_clear()
THEME = {
    "bg": "#0b1220", "land": "#24334a", "edge": "#0b1220", "grid": "#3b4a63",
    "text": "#ffffff", "muted": "#9fb0c8", "nodata": "#2b3442",
    "accent": "#f5a524",     # satu-satunya warna aksen
    "accent2": "#5b7fa8",    # pembanding: biru redup
}
PROJ = {
    "mercator": "EPSG:3857",
    "equal_earth": "EPSG:8857",
    "asia_laea": "+proj=laea +lat_0=45 +lon_0=95 +datum=WGS84 +units=m +no_defs",
    "eurasia_laea": "+proj=laea +lat_0=58 +lon_0=80 +datum=WGS84 +units=m +no_defs",
    "na_laea": "+proj=laea +lat_0=48 +lon_0=-115 +datum=WGS84 +units=m +no_defs",   # equal-area, pusat Amerika Utara
    "africa_laea": "+proj=laea +lat_0=5 +lon_0=20 +datum=WGS84 +units=m +no_defs",
    "europe_laea": "+proj=laea +lat_0=52 +lon_0=15 +datum=WGS84 +units=m +no_defs",
    "sa_laea": "+proj=laea +lat_0=-25 +lon_0=-65 +datum=WGS84 +units=m +no_defs",   # equal-area, Amerika Selatan
    "sea_laea": "+proj=laea +lat_0=-2 +lon_0=118 +datum=WGS84 +units=m +no_defs",   # equal-area, Asia Tenggara
    "oceania_laea": "+proj=laea +lat_0=-10 +lon_0=170 +datum=WGS84 +units=m +no_defs",  # equal-area, Pasifik
    # proyeksi dunia untuk video proyeksi: equal-area (Mollweide) dan kompromi (Robinson, Winkel Tripel)
    "mollweide": "+proj=moll +lon_0=0 +datum=WGS84 +units=m +no_defs",
    "robinson": "+proj=robin +lon_0=0 +datum=WGS84 +units=m +no_defs",
    "winkel_tripel": "+proj=wintri +lon_0=0 +datum=WGS84 +units=m +no_defs",
    "npac_laea": "+proj=laea +lat_0=40 +lon_0=-175 +datum=WGS84 +units=m +no_defs",   # equal-area, Pasifik utara
    "antarctic_laea": "+proj=laea +lat_0=-90 +lon_0=-70 +datum=WGS84 +units=m +no_defs",   # equal-area, kutub selatan
}
LAEA_MAX_DEG = 100   # LAEA meledakkan wilayah dekat titik antipode -> buang fitur yang jauh dari pusat proyeksi
VIEWS = {
    "atlantic": (-75, -38, 62, 84), "world": (-180, -58, 180, 84), "atlantic_wide": (-100, -40, 75, 84),
    "asia": (40, 8, 150, 76), "usa": (-170, 18, -62, 72), "eurasia": (10, 35, 175, 75),
    "africa": (-18, -35, 50, 36), "europe": (-11, 36, 32, 70), "italy": (6.5, 37, 18.5, 47.2),
    "southern_africa": (16, -35, 33, -22), "world_wide": (-180, -56, 180, 82),
    "europe_wide": (-12, 32, 52, 68), "south_america": (-82, -56, -34, 13), "indonesia": (94, -12, 142, 7),
    "europe_asia": (-12, -15, 145, 68), "europe_atlantic": (-32, 30, 50, 68), "europe_tall": (-12, 26, 40, 72), "middle_east": (20, 10, 65, 42),
    "oceania": (120, -48, 220, 22), "world_full": (-180, -90, 180, 84),
    # view lokal kecil: dasar peta memakai Natural Earth 1:10m (DETAIL_VIEWS), 1:50m terlalu kasar di skala ini
    "salish": (-123.32, 48.86, -122.80, 49.13), "salish_wide": (-123.35, 48.70, -122.25, 49.25), "alaska": (-172, 51, -129, 72), "singapore": (102.9, 0.85, 104.65, 2.15),
    "central_europe": (8, 45.3, 26, 52.8), "soviet": (18, 34, 100, 72), "equator_band": (-85, -22, 180, 22),
    "point_roberts_area": (-126, 47.5, -120, 50.5), "malaysia": (98.5, -1.5, 120.5, 8.5),
    "borneo": (107.5, -4.8, 120, 8), "sea_wide": (90, -12, 142, 29), "siberia": (60, 45, 140, 75),
    # video panjang animasi (mapwise.anim)
    "chile": (-80, -56.5, -60, -17), "chile_north": (-76, -27, -64, -16.5), "chile_central": (-77, -38, -66, -28),
    "andes_mid": (-78, -42, -60, -24), "bolivia_region": (-80, -28, -56, -8), "usa_wide": (-130, 18, -62, 55),
    "joyita": (174, -20, 194, -6), "americas": (-130, -57, -30, 55), "pacific_chile": (-112, -42, -62, -14), "antarctic_chile": (-100, -90, -40, -52), "npac": (140, 15, 250, 65),
    "galapagos": (-92.5, -1.9, -88.8, 1.0), "floreana": (-90.75, -1.5, -90.1, -1.07),
}
TINY_KM2 = 5000   # di bawah ini wilayah diberi penanda titik (tak terlihat di peta dunia 1080 px)
SEQ_CMAP = LinearSegmentedColormap.from_list("mapwise_seq", ["#1f2d44", "#5b7fa8", "#f5a524"])


def color(c):
    return THEME.get(c, c)


@lru_cache(maxsize=32)
def font(weight: str, size: int):
    for name in (f"Inter-{weight}.ttf", "Inter-Bold.ttf"):
        p = FONTS / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    for fb in (r"C:\Windows\Fonts\arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if Path(fb).exists():
            return ImageFont.truetype(fb, size)
    raise FileNotFoundError("font Inter tidak ada di assets/fonts")


def near_center(gdf: gpd.GeoDataFrame, proj: str) -> gpd.GeoDataFrame:
    """Untuk proyeksi LAEA: hanya fitur yang titik wakilnya <= LAEA_MAX_DEG dari pusat proyeksi.

    Wilayah di dekat titik antipode diproyeksikan menjadi cincin raksasa yang menutupi seluruh peta (bug visual
    di peta Amerika Selatan/Asia Tenggara). Fitur sejauh itu tidak pernah terlihat di view regional.
    """
    p = PROJ[proj]
    if "+proj=laea" not in p:
        return gdf
    par = dict(kv.split("=") for kv in p.split() if "=" in kv)
    lat0, lon0 = math.radians(float(par["+lat_0"])), math.radians(float(par["+lon_0"]))
    pts = gdf.to_crs("EPSG:4326").geometry.representative_point()
    la, lo = np.radians(pts.y.to_numpy()), np.radians(pts.x.to_numpy())
    c = np.sin(lat0) * np.sin(la) + np.cos(lat0) * np.cos(la) * np.cos(lo - lon0)
    return gdf[np.degrees(np.arccos(np.clip(c, -1, 1))) <= LAEA_MAX_DEG]


DETAIL_VIEWS = {"joyita", "salish", "salish_wide", "singapore"}


@lru_cache(maxsize=8)
def land(proj: str, detail: bool = False) -> gpd.GeoDataFrame:
    if detail:
        from .facts.geo_extra import world10
        w = world10()
    else:
        w = facts.world()
    return near_center(w[w["CONTINENT"] != "Antarctica"], proj).to_crs(PROJ[proj])


@lru_cache(maxsize=4)
def us_states(proj: str) -> gpd.GeoDataFrame:
    a = facts.admin1()
    return a[a["admin"] == "United States of America"].to_crs(PROJ[proj])


@lru_cache(maxsize=16)
def extent(proj: str, view: str):
    lon0, lat0, lon1, lat1 = VIEWS[view]
    tr = Transformer.from_crs("EPSG:4326", PROJ[proj], always_xy=True)
    lons, lats = np.meshgrid(np.linspace(lon0, lon1, 60), np.linspace(lat0, lat1, 60))
    xs, ys = tr.transform(lons.ravel(), lats.ravel())
    ok = np.isfinite(xs) & np.isfinite(ys)
    x0, x1, y0, y1 = float(xs[ok].min()), float(xs[ok].max()), float(ys[ok].min()), float(ys[ok].max())
    # perluas ke rasio kotak peta supaya skala x = y dan batas TIDAK diubah matplotlib (konsisten antar layer)
    box_ratio = (MAP_BOX[3] - MAP_BOX[1]) / (MAP_BOX[2] - MAP_BOX[0])
    dw, dh = x1 - x0, y1 - y0
    if dh / dw > box_ratio:
        cx, dw = (x0 + x1) / 2, dh / box_ratio
        x0, x1 = cx - dw / 2, cx + dw / 2
    else:
        cy, dh = (y0 + y1) / 2, dw * box_ratio
        y0, y1 = cy - dh / 2, cy + dh / 2
    return x0, x1, y0, y1


def graticule(proj: str, view: str, step: int = 15, full: bool = False) -> gpd.GeoSeries:
    lon0, lat0, lon1, lat1 = VIEWS[view]
    if full:   # jaring lengkap dunia: lintang tiap 15 derajat + bujur tiap 30 derajat
        lines = [LineString([(x, lat) for x in np.linspace(-180, 180, 181)]) for lat in range(-75, 90, 15)
                 if lat0 <= lat <= lat1]
        lines += [LineString([(lon, y) for y in np.linspace(max(lat0, -85), min(lat1, 85), 120)])
                  for lon in range(-180, 181, 30)]
        return gpd.GeoSeries(lines, crs="EPSG:4326").to_crs(PROJ[proj])
    lines = [LineString([(x, lat) for x in np.linspace(lon0 - 30, lon1 + 30, 100)])
             for lat in range(-30, 90, step) if lat0 <= lat <= lat1]
    return gpd.GeoSeries(lines, crs="EPSG:4326").to_crs(PROJ[proj])


def aeqd(lon: float, lat: float) -> CRS:
    return CRS.from_proj4(f"+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m +no_defs")


def tissot(proj: str, radius_km: float = 450, lats=(-25, 0, 25, 50, 70), lons=(-50, -10, 30)) -> gpd.GeoSeries:
    """Lingkaran berukuran nyata sama (geodesik). Di Mercator makin besar ke arah kutub."""
    circles = []
    for la in lats:
        for lo in lons:
            c = gpd.GeoSeries([Point(0, 0).buffer(radius_km * 1000, 64)], crs=aeqd(lo, la)).to_crs("EPSG:4326")
            circles.append(c.iloc[0])
    return gpd.GeoSeries(circles, crs="EPSG:4326").to_crs(PROJ[proj])


def _key(sel: dict) -> str:
    return json.dumps(sel, sort_keys=True)


@lru_cache(maxsize=32)
def _centroid(key: str):
    g = facts.select(json.loads(key)).to_crs(facts.EQUAL_AREA)
    c = gpd.GeoSeries([facts.union(g).centroid], crs=facts.EQUAL_AREA).to_crs("EPSG:4326").iloc[0]
    return float(c.x), float(c.y)


def centroid_lonlat(sel: dict):
    return _centroid(_key(sel))


@lru_cache(maxsize=8)
def _local_shape(key: str):
    sel = json.loads(key)
    lon, lat = centroid_lonlat(sel)
    g = gpd.GeoSeries([facts.union(facts.select(sel))], crs="EPSG:4326").to_crs(aeqd(lon, lat))
    return g.iloc[0]


def true_size_at(sel: dict, lon: float, lat: float, crs: str) -> gpd.GeoSeries:
    """Pindahkan bentuk wilayah ke pusat (lon, lat) dengan ukuran sebenarnya (azimuthal equidistant lokal)."""
    return gpd.GeoSeries([_local_shape(_key(sel))], crs=aeqd(lon, lat)).to_crs(crs)


def target_lonlat(to):
    return centroid_lonlat(to) if isinstance(to, dict) else (float(to[0]), float(to[1]))


class MapCanvas:
    def __init__(self, proj: str = "mercator", view: str = "atlantic"):
        self.proj, self.view = proj, view
        self.crs = PROJ[proj]
        self.ext = extent(proj, view)

    def to_xy(self, lon, lat):
        return Transformer.from_crs("EPSG:4326", self.crs, always_xy=True).transform(lon, lat)

    def render(self, layers, transparent=False, points=()):
        """layers: [(GeoSeries/GeoDataFrame dalam self.crs, kwargs plot)]. points: [(x, y)] -> posisi px."""
        fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
        l, t, r, b = MAP_BOX
        ax = fig.add_axes([l / W, 1 - b / H, (r - l) / W, (b - t) / H])
        ax.set_axis_off()
        ax.patch.set_alpha(0)
        for data, kw in layers:
            if len(data):
                data.plot(ax=ax, aspect=None, **kw)
        x0, x1, y0, y1 = self.ext
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
        ax.set_aspect("auto")  # extent sudah sesuai rasio kotak -> skala sama
        fig.canvas.draw()
        px = [(float(d[0]), H - float(d[1])) for d in (ax.transData.transform(p) for p in points)]
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=100, transparent=transparent,
                    facecolor="none" if transparent else THEME["bg"])
        plt.close(fig)
        buf.seek(0)
        return Image.open(buf).convert("RGBA"), px


# ---------- teks ----------

def _fit(d, text, f, max_w):
    while d.textlength(text, font=f) > max_w and f.size > 24:
        f = ImageFont.truetype(f.path, f.size - 4)
    return f


def _center_text(d, y, text, f, fill, stroke=0, stroke_fill="#000000", max_w=None):
    f = _fit(d, text, f, max_w or L["text_max_w"])
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)


def _pill(d, cx, cy, text, f, fg, bg="#0b1220"):
    w = d.textlength(text, font=f)
    pad = 18
    cx = min(max(cx, w / 2 + pad + 10), W - w / 2 - pad - 10)
    d.rounded_rectangle((cx - w / 2 - pad, cy - f.size * 0.75, cx + w / 2 + pad, cy + f.size * 0.75), 16, fill=bg)
    d.text((cx - w / 2, cy - f.size * 0.62), text, font=f, fill=fg)


def _glow_text(img: Image.Image, cx: float, cy: float, text: str, size: int, col: str):
    """Teks besar bercahaya neon (warna subjek), seperti label negara yang menyala."""
    f = font("Black", size)
    tmp = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    while d.textlength(text, font=f) > W - 80 and f.size > 60:
        f = font("Black", f.size - 8)
    w = d.textlength(text, font=f)
    x, y = cx - w / 2, cy - f.size * 0.6
    d.text((x, y), text, font=f, fill=col)
    glow = tmp.filter(ImageFilter.GaussianBlur(18))
    img.alpha_composite(glow)
    img.alpha_composite(glow)
    d2 = ImageDraw.Draw(img)
    d2.text((x, y), text, font=f, fill="#ffffff", stroke_width=3, stroke_fill=col)


def _step_badge(d, n):
    """Lencana nomor bagian (1, 2, 3) di kiri atas: penonton tahu ada berapa poin dan sudah sampai mana."""
    r = 46
    cx, cy = 40 + r, MAP_BOX[1] + 70 + r   # di bawah catatan arsiran
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=THEME["accent"], outline="#ffffff", width=5)
    f = font("Black", 58)
    w = d.textlength(str(n), font=f)
    d.text((cx - w / 2, cy - 38), str(n), font=f, fill="#0b1220")


def text_layer(img: Image.Image, v: dict, t: float, labels_px=(), subhead=None) -> Image.Image:
    img = img.copy()
    if v.get("glow") and t >= v.get("glow_at", 0):   # glow: {text, color, y}
        gl = v["glow"]
        l, tp, r, b = MAP_BOX
        _glow_text(img, W / 2, gl.get("y", (tp + b) / 2), gl["text"], gl.get("size", 150), color(gl.get("color", "accent")))
    d = ImageDraw.Draw(img)
    if v.get("step"):
        _step_badge(d, v["step"])
    _center_text(d, L["brand_y"], "M A P W I S E", font("Bold", L["brand_size"]), THEME["accent"])
    if L["chapter"] and v.get("_chapter"):   # judul bab tampil di layar (video panjang)
        d.text((40, L["brand_y"] - 2), v["_chapter"], font=font("Medium", 26), fill=THEME["muted"])
    stroke = 6 if v.get("_on_footage") else 0   # di atas video: teks bergaris tepi agar selalu terbaca
    if v.get("headline"):
        _center_text(d, L["head_y"], v["headline"], font("ExtraBold", L["head_size"]), THEME["text"], stroke=stroke)
    sh = subhead if subhead is not None else v.get("subhead")
    if sh:
        _center_text(d, L["sub_y"], sh, font("SemiBold" if stroke else "Medium", L["sub_size"]),
                     "#ffffff" if stroke else THEME["muted"], stroke=stroke // 2)
    for (x, y), (text, c, dy) in labels_px:
        _pill(d, x, y + dy, text, font("Bold", L["label_size"]), color(c))
    if v.get("_disputed") and not DEFER_LEGEND:   # mode motion: catatan digambar mapwise.motion (tidak ikut zoom)
        note = "Hatched: disputed areas"
        f = font("Medium", 28)
        w = d.textlength(note, font=f)
        d.rounded_rectangle((24, MAP_BOX[1] + 10, 24 + w + 28, MAP_BOX[1] + 54), 10, fill="#0b1220")
        d.text((38, MAP_BOX[1] + 16), note, font=f, fill=THEME["muted"])
    if t >= v.get("callouts_at", 0):
        for i, co in enumerate(v.get("callouts", [])):
            _pill(d, W / 2, MAP_BOX[3] + 30 + i * 68, co["text"], font("Bold", L["callout_size"]), color(co.get("color", "text")))
    if v.get("big_text") and t >= v.get("big_text_at", 0):
        l, tp, r, b = MAP_BOX
        shade = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(shade).rectangle((l, tp, r, b), fill=(11, 18, 32, 140))
        img.alpha_composite(shade)  # Pillow tidak mem-blend saat menggambar langsung di RGBA
        d = ImageDraw.Draw(img)
        _center_text(d, (tp + b) / 2 - L["big_dy"], v["big_text"], font("Black", L["big_size"]), THEME["accent"])
        if v.get("big_sub"):
            _center_text(d, (tp + b) / 2 + L["big_sub_dy"], v["big_sub"], font("Bold", L["big_sub_size"]), THEME["text"])
    return img


def caption_layer(img: Image.Image, text: str) -> tuple[Image.Image, int]:
    """Bakar subtitle; kembalikan (gambar, y bawah subtitle) untuk QC area aman."""
    img = img.copy()
    hi = None
    if isinstance(text, tuple) and len(text) == 3:
        return _caption_dual(img, *text)
    if isinstance(text, tuple):   # (frasa, indeks kata aktif): subtitle karaoke
        text, hi = text
    if not text:
        return img, 0
    d = ImageDraw.Draw(img)
    size = L["cap_size"]
    while True:
        f = font("ExtraBold", size)
        words, lines, cur = text.split(), [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if d.textlength(trial, font=f) <= L["cap_w"] or not cur:
                cur = trial
            else:
                lines.append(cur); cur = w
        lines.append(cur)
        bottom = CAPTION_TOP + len(lines) * int(size * 1.2)
        if bottom < SAFE_BOTTOM - 20 or size <= L["cap_min"]:
            break
        size -= 6
    y = CAPTION_TOP
    k = 0
    for ln in lines:
        w = d.textlength(ln, font=f)
        if hi is None:
            d.text(((W - w) / 2, y), ln, font=f, fill="#ffffff", stroke_width=8, stroke_fill="#000000")
        else:
            x, space = (W - w) / 2, d.textlength(" ", font=f)
            for word in ln.split():
                col = THEME["accent"] if k == hi else "#ffffff"
                d.text((x, y), word, font=f, fill=col, stroke_width=8, stroke_fill="#000000")
                x += d.textlength(word, font=f) + space
                k += 1
        y += int(size * 1.2)
    return img, y


def _wrap(d, text, f, width):
    lines = [""]
    for w in text.split():
        trial = f"{lines[-1]} {w}".strip()
        if lines[-1] and d.textlength(trial, font=f) > width:
            lines.append(w)
        else:
            lines[-1] = trial
    return lines


def _caption_dual(img, en, hi, idn):
    """Subtitle dua bahasa: Inggris di atas, terjemahan Indonesia tepat di bawahnya (permintaan pemilik 2026-12-23)."""
    d = ImageDraw.Draw(img)
    a, b = (46, 40) if W > H else (66, 42)
    while True:
        fa, fb = font("ExtraBold", a), font("Bold", b)
        la, lb = _wrap(d, en, fa, L["cap_w"]), _wrap(d, idn, fb, min(L["cap_w"], W * .84))
        y = CAPTION_TOP - 10
        if y + len(la) * int(a * 1.2) + len(lb) * int(b * 1.2) < SAFE_BOTTOM - 20 or b <= 30:
            break
        a, b = a - 3, b - 2
    k = 0
    for ln in la:
        x, space = (W - d.textlength(ln, font=fa)) / 2, d.textlength(" ", font=fa)
        for word in ln.split():
            d.text((x, y), word, font=fa, fill=THEME["accent"] if k == hi else "#ffffff", stroke_width=7, stroke_fill="#000000")
            x += d.textlength(word, font=fa) + space
            k += 1
        y += int(a * 1.2)
    for ln in lb:
        d.text(((W - d.textlength(ln, font=fb)) / 2, y), ln, font=fb, fill="#ffe2a8", stroke_width=6, stroke_fill="#000000")
        y += int(b * 1.2)
    return img, y


# ---------- visual per scene ----------

def _ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _cuts(v, t0, dur):
    return sorted({t0, dur, *[x for x in (v.get("callouts_at", 0), v.get("big_text_at", 0)) if t0 < x < dur]})


def _marks(canvas, v, vals=None, fill_default=None):
    """Penanda wilayah: wilayah besar diberi garis tepi putih; wilayah mikro (< TINY_KM2) titik berlabel."""
    layers, labels, dots = [], [], []
    for m in v.get("marks", []):
        if "lonlat" in m:   # titik lokasi (mis. lokasi peristiwa), bukan wilayah negara
            lon, lat = float(m["lonlat"][0]), float(m["lonlat"][1])
            dots.append((len(labels), None, color(m.get("dot", fill_default or "accent"))))
            labels.append((canvas.to_xy(lon, lat), (m["text"], m.get("color", "text"), m.get("dy", -50))))
            continue
        try:
            g = facts.select({"iso3": m["iso3"]})
        except ValueError:
            g = None
        if g is not None and facts.area_km2(g) >= TINY_KM2:
            lon, lat = centroid_lonlat({"iso3": m["iso3"]})
            layers.append((g.to_crs(canvas.crs), dict(facecolor="none", edgecolor="#ffffff", linewidth=1.5)))
        else:
            t = facts.tiny()
            hit = t[(t["ADM0_A3"] == m["iso3"]) | (t["ISO_A3"] == m["iso3"])]
            if not hit.empty:
                lon, lat = float(hit.geometry.iloc[0].x), float(hit.geometry.iloc[0].y)
            elif g is not None:
                lon, lat = centroid_lonlat({"iso3": m["iso3"]})
            else:
                continue
            dots.append((len(labels), (vals or {}).get(m["iso3"]), color(m.get("dot", fill_default or "accent"))))
        labels.append((canvas.to_xy(lon, lat), (m["text"], m.get("color", "text"), m.get("dy", -50))))
    return layers, labels, dots


def _draw_dots(img, px, labels, dots, colorize=None):
    d = ImageDraw.Draw(img)
    for idx, val, fill in dots:
        x, y = px[idx]
        dy = labels[idx][1][2]
        d.line((x, y, x, y + dy + (28 if dy < 0 else -28)), fill=THEME["muted"], width=2)  # garis penunjuk
        if colorize is not None:
            fill = colorize(val)
        d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=fill, outline="#ffffff", width=3)


def _base_layers(canvas: MapCanvas, v: dict, ctx=None):
    detail = canvas.view in DETAIL_VIEWS
    layers = [(land(canvas.proj, detail), dict(facecolor=THEME["land"], edgecolor=THEME["edge"],
                                                linewidth=1.2 if detail else 0.4))]
    if v.get("states"):
        layers.append((us_states(canvas.proj), dict(facecolor="none", edgecolor=THEME["edge"], linewidth=0.5)))
    if v.get("graticule"):
        layers.append((graticule(canvas.proj, canvas.view, full=v.get("graticule") == "full"),
                       dict(color=THEME["grid"], linewidth=1.2, linestyle="--")))
    for he in v.get("highlight_extra", []):   # daftar kode negara hasil hitung fakta (ctx.extra)
        w = facts.world()
        g = w[w["ADM0_A3"].isin(ctx.extra[he["extra"]])].to_crs(canvas.crs)
        layers.append((g, dict(facecolor=color(he.get("color", "accent2")), edgecolor=THEME["edge"], linewidth=0.3)))
    labels = []
    for hl in v.get("highlight", []):
        sel = hl["select"]
        if canvas.view in DETAIL_VIEWS and "res" not in sel and "admin1" not in sel and "admin1_country" not in sel:
            sel = {**sel, "res": 10}
        g = facts.select(sel).to_crs(canvas.crs)
        layers.append((g, dict(facecolor=color(hl.get("color", "accent")), edgecolor=THEME["edge"], linewidth=0.4)))
        if hl.get("label"):
            labels.append((canvas.to_xy(*centroid_lonlat(sel)),
                           (hl["label"], hl.get("label_color", "text"), hl.get("label_dy", 0))))
    if v.get("tissot"):
        alpha = 0.25 if v.get("tissot") == "faded" else 0.55
        if v.get("tissot") == "world":   # lingkaran 500 km di seluruh dunia
            t = tissot(canvas.proj, 500, lats=(-60, -30, 0, 30, 60), lons=(-150, -90, -30, 30, 90, 150))
        else:
            t = tissot(canvas.proj)
        layers.append((t, dict(facecolor=THEME["text"], alpha=alpha, edgecolor="none")))
    for lat in v.get("parallels", []):       # garis lintang tertentu, mis. paralel 49
        from shapely.geometry import LineString
        g = gpd.GeoSeries([LineString([(x / 10, float(lat)) for x in range(-1800, 1801)])], crs="EPSG:4326")
        layers.append((g.to_crs(canvas.crs), dict(color=THEME["accent2"], linewidth=3, linestyle="--")))
    for ln in v.get("lines", []):             # garis hasil hitung fakta, mis. ruas perbatasan lurus
        layers.append((ctx.extra[ln["extra"]].to_crs(canvas.crs),
                       dict(color=color(ln.get("color", "accent")), linewidth=float(ln.get("width", 3)))))
    if v.get("_dlayer"):
        layers.append(v["_dlayer"])
    return layers, labels


def _static_map(canvas, v, layers, labels, dur):
    mlayers, mlabels, dots = _marks(canvas, v)
    labels = labels + mlabels
    off = len(labels) - len(mlabels)
    base, px = canvas.render(layers + mlayers, points=[p for p, _ in labels])
    if dots:
        base = base.copy()
        _draw_dots(base, px, labels, [(i + off, val, f) for i, val, f in dots])
    lbl = list(zip(px, [l for _, l in labels]))
    cuts = _cuts(v, 0.0, dur)
    return [(a, b, text_layer(base, v, a, lbl)) for a, b in zip(cuts, cuts[1:])]


def _true_size(canvas, v, layers, dur):
    mv = v["move"]
    sel = mv["select"]
    src, dst = centroid_lonlat(sel), target_lonlat(mv["to"])
    ghost = facts.select(sel).to_crs(canvas.crs)
    layers.append((ghost, dict(facecolor="none", edgecolor=THEME["accent"], linewidth=2, linestyle="--")))
    base, _ = canvas.render(layers)
    style = dict(facecolor=THEME["accent"], edgecolor="#000000", linewidth=0.6, alpha=0.95)

    def frame_at(frac):
        k = _ease(frac)
        lon, lat = src[0] + (dst[0] - src[0]) * k, src[1] + (dst[1] - src[1]) * k
        mov, _ = canvas.render([(true_size_at(sel, lon, lat, canvas.crs), style)], transparent=True)
        return Image.alpha_composite(base, mov)

    if not v.get("animate", True):
        img = frame_at(1.0)
        cuts = _cuts(v, 0.0, dur)
        return [(a, b, text_layer(img, v, a)) for a, b in zip(cuts, cuts[1:])]
    start = float(mv.get("start", 0.3))
    mdur = min(float(mv.get("duration", 2.4)), max(0.5, dur - start - 0.2))
    segs = [(0.0, start, text_layer(frame_at(0.0), v, 0.0))]
    n = int(round(mdur * FPS))
    for i in range(n):
        t0 = start + i / FPS
        segs.append((t0, t0 + 1 / FPS, text_layer(frame_at((i + 1) / n), v, t0)))
    end_img, t_end = frame_at(1.0), start + n / FPS
    cuts = _cuts(v, t_end, dur)
    return segs + [(a, b, text_layer(end_img, v, a)) for a, b in zip(cuts, cuts[1:])]


def _neighbors(canvas, v, layers, dur, ctx):
    """Negara target menyala, lalu tetangganya muncul satu per satu (searah jarum jam) dengan penghitung."""
    target = v["target"]
    nbs = list(ctx.extra["neighbors"][target])
    w = facts.world()
    tx, ty = centroid_lonlat({"sovereign": target})
    nbs.sort(key=lambda n: -math.atan2(centroid_lonlat({"sovereign": n})[1] - ty,
                                       centroid_lonlat({"sovereign": n})[0] - tx))
    tgt = w[w["SOVEREIGNT"] == target].to_crs(canvas.crs)
    layers = layers + [(tgt, dict(facecolor=THEME["accent"], edgecolor=THEME["edge"], linewidth=0.4))]
    start, rdur = float(v.get("start", 0.4)), min(float(v.get("reveal", dur * 0.7)), dur - 0.6)
    label = v.get("counter", "{n} neighbors")
    segs, prev_t = [], 0.0
    for k in range(len(nbs) + 1):
        shown = w[w["SOVEREIGNT"].isin(nbs[:k])].to_crs(canvas.crs)
        img, _ = canvas.render(layers + [(shown, dict(facecolor=THEME["accent2"], edgecolor=THEME["edge"],
                                                      linewidth=0.4))])
        t_next = start + rdur * (k + 1) / len(nbs) if k < len(nbs) else dur
        segs.append((prev_t, t_next, text_layer(img, v, prev_t, subhead=label.format(n=k))))
        prev_t = t_next
    return segs


def _choropleth(canvas, v, dur, ctx):
    vals = ctx.extra[v.get("values", "values_by_iso3")]
    w = land(canvas.proj).copy()
    w["val"] = w["ADM0_A3"].map(vals)
    vmin, vmax = float(min(vals.values())), float(max(vals.values()))  # skala dari SEMUA data, cocok dgn legenda
    # log: untuk data yang rentangnya berlipat-lipat (mis. PDB); warna = posisi pada skala logaritmik
    norm = LogNorm(vmin=vmin, vmax=vmax) if v.get("log") else Normalize(vmin=vmin, vmax=vmax)
    layers = [(w[w["val"].isna()], dict(facecolor=THEME["nodata"], edgecolor=THEME["edge"], linewidth=0.3)),
              (w[w["val"].notna()], dict(column="val", cmap=SEQ_CMAP, norm=norm,
                                         edgecolor=THEME["edge"], linewidth=0.3))]
    mlayers, labels, dots = _marks(canvas, v, vals)
    if v.get("_dlayer"):
        layers.append(v["_dlayer"])
    base, px = canvas.render(layers + mlayers, points=[p for p, _ in labels])
    img = base.copy()
    d = ImageDraw.Draw(img)
    _draw_dots(img, px, labels, dots, colorize=lambda val: THEME["nodata"] if val is None else tuple(
        int(c * 255) for c in SEQ_CMAP(float(norm(val)) if vmax > vmin else 1)[:3]))
    d = ImageDraw.Draw(img)
    # legenda: gradien + nilai min/max (nilai dari fakta, lewat v['legend'])
    (lx0, lx1), ly = L["legend"], MAP_BOX[3] - 40
    grad = (np.array([SEQ_CMAP(i / 255.0)[:3] for i in range(256)]) * 255).astype(np.uint8)
    bar = Image.fromarray(np.repeat(grad[None, :, :], 22, axis=0)).resize((lx1 - lx0, 22))
    img.paste(bar, (lx0, ly))
    lg = v.get("legend", {})
    f = font("Bold", 34)
    if lg.get("min"):
        d.text((lx0 - d.textlength(lg["min"], font=f) - 16, ly - 8), lg["min"], font=f, fill=THEME["muted"])
    if lg.get("max"):
        d.text((lx1 + 16, ly - 8), lg["max"], font=f, fill=THEME["muted"])
    if lg.get("title"):
        _center_text(d, ly - 52, lg["title"], font("Medium", 32), THEME["muted"])
    lbl = list(zip(px, [l for _, l in labels]))
    cuts = _cuts(v, 0.0, dur)
    return [(a, b, text_layer(img, v, a, lbl)) for a, b in zip(cuts, cuts[1:])]


def _ranking(v, dur):
    """Diagram batang horizontal (tanpa peta). Item: label, value (teks dari fakta), highlight."""
    items = v["items"]
    img = Image.new("RGBA", (W, H), THEME["bg"])
    d = ImageDraw.Draw(img)
    nums = [float(str(it["value"]).replace(",", "")) for it in items]
    vmax = max(nums)
    vmin_axis = float(v.get("axis_min", 0))
    top, bottom = MAP_BOX[1] + 60, MAP_BOX[3] - 20
    row = min(L["rank_row"], (bottom - top) / len(items))
    reveal = float(v.get("reveal", 0))
    segs, prev = [], 0.0
    rf = max(1, int(v.get("reveal_from", 1)))   # item yang sudah tampil sejak awal (lanjutan dari scene sebelumnya)
    steps = len(items) - rf + 1 if reveal else 1
    for s in range(steps):
        frame = img.copy()
        fd = ImageDraw.Draw(frame)
        upto = s + rf if reveal else len(items)
        for i, (it, n) in enumerate(zip(items, nums)):
            if i >= upto:
                break
            y = top + i * row
            c = THEME["accent"] if it.get("highlight") else THEME["accent2"]
            x0, x1, fsz = L["rank_x0"], L["rank_x1"], L["rank_font"]
            by, bh = round(fsz * 1.435), round(fsz * 0.74)          # portrait: 66 / 34 px (nilai lama)
            fd.text((x0, y), it["label"], font=font("Bold", fsz), fill=THEME["text"])
            val = it["value"] + it.get("unit", v.get("unit", ""))
            fv = font("ExtraBold", fsz)
            fd.text((x1 - fd.textlength(val, font=fv), y), val, font=fv, fill=c)
            frac = (n - vmin_axis) / (vmax - vmin_axis) if vmax > vmin_axis else 1
            fd.rounded_rectangle((x0, y + by, x0 + max(24, (x1 - x0 - 0) * frac), y + by + bh), 12, fill=c)
        t_next = (reveal * (s + 1) / steps) if (reveal and s + 1 < steps) else dur
        segs.append((prev, t_next, frame))
        prev = t_next
    out = []
    for a, b, fimg in segs:
        cuts = _cuts(v, a, b)
        out += [(x, y, text_layer(fimg, v, x)) for x, y in zip(cuts, cuts[1:])]
    return out


def _card(canvas, v, dur):
    """Kartu judul bab: peta dunia redup + 'kicker' (mis. Chapter 2) + judul besar."""
    layers = [(land(canvas.proj), dict(facecolor=THEME["land"], edgecolor=THEME["edge"], linewidth=0.3))]
    if v.get("_dlayer"):
        layers.append(v["_dlayer"])
    base, _ = canvas.render(layers)
    shade = Image.new("RGBA", base.size, (11, 18, 32, 190))
    img = Image.alpha_composite(base, shade)
    d = ImageDraw.Draw(img)
    l, tp, r, b = MAP_BOX
    cy = (tp + b) / 2
    if v.get("kicker"):
        _center_text(d, cy - L["head_size"] * 1.9, v["kicker"], font("Bold", L["sub_size"] + 6), THEME["accent"])
    _center_text(d, cy - L["head_size"] * 0.7, v["title"], font("Black", int(L["head_size"] * 1.5)), THEME["text"])
    if v.get("subtitle"):
        _center_text(d, cy + L["head_size"] * 1.2, v["subtitle"], font("Medium", L["sub_size"] + 4), THEME["muted"])
    return [(0.0, dur, text_layer(img, {k: x for k, x in v.items() if k not in ("headline", "subhead")}, 0.0))]


LAST_DISPUTED: list[str] = []   # nama area sengketa yang tampil di scene terakhir (dibaca build untuk QC)
DISPUTED_STYLE = dict(facecolor="none", edgecolor="#cbd5e1", hatch="///", linewidth=0.8, linestyle="--")


@lru_cache(maxsize=16)
def _disputed_in(proj: str, view: str):
    """Area sengketa yang terlihat di extent peta (dalam CRS peta)."""
    from shapely.geometry import box
    x0, x1, y0, y1 = extent(proj, view)
    d = near_center(facts.disputed_areas(), proj).to_crs(PROJ[proj])
    d = d[d.geometry.is_valid & ~d.geometry.is_empty]
    d = d[np.isfinite(d.geometry.bounds).all(axis=1)]
    return d[d.intersects(box(x0, y0, x1, y1))]


def _gradient(img, y0, y1, a0, a1):
    """Bayangan gelap vertikal (alpha a0 -> a1) agar teks putih terbaca di atas video."""
    h = y1 - y0
    col = np.linspace(a0, a1, h).astype(np.uint8)
    band = np.zeros((h, W, 4), dtype=np.uint8)
    band[..., :3] = (6, 10, 18)
    band[..., 3] = col[:, None]
    img.alpha_composite(Image.fromarray(band, "RGBA"), (0, y0))


def _footage_overlay(v: dict, dur: float, ctx=None):
    """Lapisan transparan untuk scene video/foto asli: bayangan atas-bawah, judul, dan (opsional) kartu peta kecil.
    Videonya sendiri dipasang di bawah lapisan ini oleh mapwise.motion."""
    global LAST_DISPUTED
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _gradient(img, 0, 440, 215, 0)
    _gradient(img, CAPTION_TOP - 260, H, 0, 200)
    inset = None
    if v.get("inset"):
        iv = {"type": "map", **v["inset"]}
        iv.pop("headline", None); iv.pop("subhead", None)
        segs = scene_segments(iv, dur, ctx)
        LAST_DISPUTED = list(LAST_DISPUTED)
        x0, y0, x1, y1 = MAP_BOX
        card = segs[-1][2].crop((x0, y0, x1, y1)).resize((440, int(440 * (y1 - y0) / (x1 - x0))), Image.LANCZOS)
        inset = card
    img = text_layer(img, {**{k: x for k, x in v.items() if k not in ("callouts", "_disputed")}, "_on_footage": True}, dur)
    if inset is not None:
        cw, ch = inset.size
        cx, cy = W - cw - 36, L["sub_y"] + 90
        frame = Image.new("RGBA", (cw + 12, ch + 12), (0, 0, 0, 0))
        ImageDraw.Draw(frame).rounded_rectangle((0, 0, cw + 11, ch + 11), 22, fill=THEME["accent"])
        mask = Image.new("L", (cw, ch), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw - 1, ch - 1), 18, fill=255)
        frame.paste(inset.convert("RGBA"), (6, 6), mask)
        img.alpha_composite(frame, (cx - 6, cy - 6))
    if (v.get("media") or {}).get("ai_generated"):   # wajib: adegan buatan AI diberi label di layar
        d = ImageDraw.Draw(img)
        _pill(d, 170, L["sub_y"] + 110, "AI recreation", font("Bold", 34), "#ffffff", bg="#b4232a")
    elif str((v.get("media") or {}).get("credit", "")).startswith("3D reconstruction"):   # ilustrasi, bukan rekaman asli
        d = ImageDraw.Draw(img)
        _pill(d, W / 2, L["sub_y"] + 40, "3D reconstruction", font("Bold", 30), "#ffffff", bg="#0b1220")
    if v.get("callouts"):
        d = ImageDraw.Draw(img)
        for i, co in enumerate(v["callouts"]):
            _pill(d, W / 2, CAPTION_TOP - 120 - i * 68, co["text"], font("Bold", L["callout_size"]), color(co.get("color", "text")))
    return [(0.0, dur, img)]


def scene_segments(v: dict, dur: float, ctx=None):
    """Kembalikan [(t0, t1, gambar RGBA tanpa subtitle)] untuk satu scene berdurasi dur.

    Semua scene peta otomatis menampilkan area sengketa yang terlihat dengan arsiran + catatan
    "Hatched: disputed areas" (QC memeriksa catatan ini lewat LAST_DISPUTED).
    """
    global LAST_DISPUTED
    LAST_DISPUTED = []
    if v["type"] == "footage":
        return _footage_overlay(v, dur, ctx)
    if v["type"] == "ranking":
        return _ranking(v, dur)
    canvas = MapCanvas(v.get("proj", "mercator"), v.get("view", "atlantic"))
    dis = _disputed_in(canvas.proj, canvas.view)
    if len(dis):
        LAST_DISPUTED = sorted(set(dis["name"]))
        v = {**v, "_disputed": LAST_DISPUTED, "_dlayer": (dis, DISPUTED_STYLE)}
    if v["type"] == "choropleth":
        return _choropleth(canvas, v, dur, ctx)
    if v["type"] == "card":
        return _card(canvas, v, dur)
    layers, labels = _base_layers(canvas, v, ctx)
    if v["type"] == "map":
        return _static_map(canvas, v, layers, labels, dur)
    if v["type"] == "true_size":
        return _true_size(canvas, v, layers, dur)
    if v["type"] == "neighbors":
        return _neighbors(canvas, v, layers, dur, ctx)
    raise ValueError(f"visual.type tidak dikenal: {v['type']}")
