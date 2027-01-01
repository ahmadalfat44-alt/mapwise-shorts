# SPDX-License-Identifier: GPL-3.0-or-later
"""Render adegan JSON menjadi frame JPEG dengan Blender (bpy, Cycles CPU), tanpa layar.

    python blender3d/render.py blender3d/scenes/B001_globe.json out/ --range 0:150
    python blender3d/render.py blender3d/scenes/B001_globe.json out/ --stills 0,75,149 --scale 50

Frame yang sudah ada dilewati, jadi render yang terputus bisa dilanjutkan. Tiap potongan menulis geo_*.json:
koordinat titik lokasi yang dibaca balik dari gambar 3D, untuk dicek qc.py.
"""
import argparse
import json
import math
import time
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

import scene_spec as sp
import textures as tx



class Nodes:
    def __init__(self, tree):
        self.t = tree
        tree.nodes.clear()

    def __call__(self, kind, *links, **k):
        n = self.t.nodes.new(kind)
        for a, b in k.items():
            setattr(n, a, b)
        for i, v in links:
            sock = n.inputs[i]
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, sock)
            else:
                sock.default_value = v
        return n

    def img(self, path, color=True):
        im = bpy.data.images.load(str(path))
        if not color:
            im.colorspace_settings.name = "Non-Color"
        return self("ShaderNodeTexImage", image=im).outputs[0]

    def ramp(self, v, lo, hi, a=0.0, b=1.0):
        return self("ShaderNodeMapRange", (0, v), (1, lo), (2, hi), (3, a), (4, b)).outputs[0]

    def math(self, op, a, b):
        return self("ShaderNodeMath", (0, a), (1, b), operation=op).outputs[0]


def material(name):
    m = bpy.data.materials.new(name)
    return m, Nodes(m.node_tree)


def add(data, name, mat=None):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    if mat:
        data.materials.append(mat)
    return o


def grid_mesh(name, co, uv):
    """co, uv: array (baris, kolom, 3|2)."""
    h, w = co.shape[:2]
    j, i = np.mgrid[0:h - 1, 0:w - 1]
    a = (j * w + i).ravel()
    f = np.stack([a, a + 1, a + 1 + w, a + w], 1)
    me = bpy.data.meshes.new(name)
    me.from_pydata(co.reshape(-1, 3).tolist(), [], f.tolist())
    me.uv_layers.new().data.foreach_set("uv", uv.reshape(-1, 2)[f.ravel()].ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    return me


def ll(lon, lat, r=1.0):
    a, b = math.radians(lat), math.radians(lon)
    return Vector((math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a))) * r


def sphere(name, r, seg, mat):
    v, u = np.mgrid[0:seg + 1, 0:2 * seg + 1]
    u, v = u / (2 * seg), v / seg
    lon, lat = (u * 2 - 1) * np.pi, (v - .5) * np.pi
    co = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1) * r
    return add(grid_mesh(name, co, np.stack([u, v], -1)), name, mat)


def glow(name, color, strength):
    m, n = material(name)
    n("ShaderNodeOutputMaterial", (0, n("ShaderNodeEmission", (0, (*color, 1)), (1, strength)).outputs[0]))
    return m


def aim(cam, pos, target):
    cam.location = pos
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y")


class Globe:
    """Bumi berjari-jari 1: daratan, laut, awan, atmosfer, jalur, penanda."""

    def __init__(self, s, cam, sun, world):
        self.s, self.cam = s, cam
        tx.globe()
        c = tx.CACHE
        m, n = material("earth")
        sea = n.img(c / "ocean.png", False)
        land = n("ShaderNodeGamma", (0, n.img(c / "earth.jpg")), (1, 2.3)).outputs[0]
        mix = n("ShaderNodeMix", (0, sea), (6, land), (7, (.004, .018, .05, 1)), data_type="RGBA").outputs[2]
        b = n("ShaderNodeBsdfPrincipled", ("Base Color", mix), ("Roughness", n.ramp(sea, 0, 1, .9, .5)), ("Specular IOR Level", .3))
        n("ShaderNodeOutputMaterial", (0, b.outputs[0]))
        self.surface = sphere("earth", 1, 180, m)
        dot_r = s.get("dot", .006)
        m, n = material("clouds")
        sh = n("ShaderNodeMixShader", (0, n.img(c / "clouds.png", False)), (1, n("ShaderNodeBsdfTransparent").outputs[0]),
               (2, n("ShaderNodeBsdfDiffuse").outputs[0]))
        n("ShaderNodeOutputMaterial", (0, sh.outputs[0]))
        self.clouds = sphere("clouds", 1.006, 120, m)
        self.clouds.hide_render = not s.get("clouds", True)
        sd = ll(s["sun"]["lon"], s["sun"]["lat"])
        self._atmosphere(sd)
        sun.data.energy, sun.data.angle = 4.2, .009
        sun.rotation_mode = "QUATERNION"
        sun.rotation_quaternion = (-sd).to_track_quat("-Z", "Y")
        w = Nodes(world.node_tree)
        env = w("ShaderNodeTexEnvironment", image=bpy.data.images.load(str(c / "stars.png")))
        w("ShaderNodeOutputWorld", (0, w("ShaderNodeBackground", (0, env.outputs[0]), (1, 2.5)).outputs[0]))
        cam.data.lens = s.get("lens", 45)
        cam.data.clip_start = .01
        self.route = self._route() if s.get("route") else None
        dot = glow("titik", (1, .5, .12), 6)
        self.bursts = [Burst(b, i) for i, b in enumerate(s.get("burst", []))]
        self.dots = []
        for lon, lat in s["markers"]:
            o = sphere("titik", dot_r, 16, dot)
            o.location = ll(lon, lat, 1 + dot_r * 1.3)
            self.dots.append(o)

    def _atmosphere(self, sd):
        r = 1.03
        edge = math.sqrt(1 - 1 / r ** 2)      # kosinus pandang tepat di tepi bumi
        m, n = material("atmo")
        g = n("ShaderNodeNewGeometry")
        view = n("ShaderNodeVectorMath", (0, g.outputs["Normal"]), (1, g.outputs["Incoming"]), operation="DOT_PRODUCT")
        ramp = n("ShaderNodeValToRGB", (0, view.outputs["Value"]))
        e = ramp.color_ramp.elements
        e[0].position, e[0].color = 0, (0, 0, 0, 1)
        e[1].position, e[1].color = .85, (.015, .015, .015, 1)
        for p, v in ((edge * .5, .16), (edge, .8), (edge * 1.5, .3), (edge * 2.2, .08)):
            e.new(p).color = (v, v, v, 1)
        lit = n("ShaderNodeVectorMath", (0, g.outputs["Normal"]), (1, sd), operation="DOT_PRODUCT").outputs["Value"]
        k = n.math("MULTIPLY", ramp.outputs[0], n.ramp(lit, -.2, .5))
        # hanya sisi depan cangkang yang bercahaya, supaya tepi tidak dihitung dua kali
        k = n.math("MULTIPLY", k, n.math("SUBTRACT", 1.0, g.outputs["Backfacing"]))
        em = n("ShaderNodeEmission", (0, (.13, .4, 1, 1)), (1, k))
        n("ShaderNodeOutputMaterial", (0, n("ShaderNodeAddShader", (0, em.outputs[0]),
                                            (1, n("ShaderNodeBsdfTransparent").outputs[0])).outputs[0]))
        a = sphere("atmo", r, 120, m)
        a.visible_shadow = a.visible_diffuse = a.visible_glossy = False

    def _route(self):
        """Lingkaran besar antar-titik, sedikit melengkung ke atas supaya terbaca di globe."""
        pts = [ll(*p) for p in self.s["route"]["points"]]
        out = []
        for a, b in zip(pts, pts[1:]):
            w = a.angle(b)
            steps = max(8, int(math.degrees(w) * 2))
            for i in range(steps + (b is pts[-1])):
                t = i / steps
                out.append((a * math.sin((1 - t) * w) + b * math.sin(t * w)) / math.sin(w))
        cu = bpy.data.curves.new("jalur", "CURVE")
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", self.s["route"].get("width", .0024), 3
        sp_ = cu.splines.new("POLY")
        sp_.points.add(len(out) - 1)
        lift = self.s["route"].get("lift", .03)
        for i, p in enumerate(out):
            sp_.points[i].co = (*(p * (1.01 + lift * math.sin(math.pi * i / (len(out) - 1)))), 1)
        o = add(cu, "jalur", glow("jalur", (1, .33, .05), 3))
        o.visible_shadow = False
        return o

    def update(self, t):
        c = sp.camera_at(self.s, t)
        aim(self.cam, ll(c["lon"], c["lat"], c["dist"]), ll(c["look_lon"], c["look_lat"]) * c["look"])
        self.clouds.rotation_euler = (0, 0, .002 * t)
        if self.route:
            a, b = self.s["route"]["draw"]
            p = sp.smooth((t - a) / (b - a))
            self.route.hide_render = p <= 0
            self.route.data.bevel_factor_end = max(p, .001)
        for b in self.bursts:
            b.update(t)

    def point(self, lon, lat):
        return ll(lon, lat)

    def uv_lonlat(self, u, v):
        return u * 360 - 180, v * 180 - 90


class Burst:
    """Ledakan jauh di atas atmosfer: kilatan singkat, lalu cahaya menyebar mengikuti garis medan magnet dua kutub (dipol)."""

    AXIS = (-71.0, 78.5)                                         # sumbu dipol geomagnetik sekitar tahun 1958

    def __init__(self, b, i=0):
        self.b = b
        up = ll(*self.AXIS)
        p0 = ll(b["lon"], b["lat"], 1 + b["km"] / 6371)
        east = up.cross(p0).normalized()
        lat0 = math.asin(up.dot(p0) / p0.length)
        self.pos = p0
        rng = np.random.default_rng(3 + i)
        self.lines = []
        for i in range(b.get("lines", 60)):
            turn, dl = rng.normal(0, .10), rng.normal(0, .022)
            a = lat0 + dl
            L = p0.length / math.cos(a) ** 2
            out = (p0 - up * up.dot(p0)).normalized()
            out = Matrix.Rotation(turn, 3, up) @ out
            cu = bpy.data.curves.new("medan-magnet", "CURVE")
            cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", float(rng.uniform(.0004, .0012)), 1
            q = cu.splines.new("POLY")
            la = np.linspace(a, -a, 90)
            q.points.add(len(la) - 1)
            for k, x in enumerate(la):
                q.points[k].co = (*((out * math.cos(x) + up * math.sin(x)) * L * math.cos(x) ** 2), 1)
            m, gain = self.light("medan-magnet", [(.10, 1, .45), (.25, .9, .75), (.85, .22, .35)][int(rng.choice(3, p=[.55, .3, .15]))])
            o = add(cu, "medan-magnet", m)
            o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
            self.lines.append((cu, gain, abs(turn) * 9 + rng.uniform(0, .5), rng.uniform(.15, .8), rng.uniform(0, 6.3)))
        self.balls = []
        for at, r, col, pw in ((p0, .034, (1, .93, .78), 3), (p0, .16, (.45, .85, 1), 5), (p0, .42, (.10, .62, .45), 6)):
            m, gain = self.light("kilat", col, pw)
            o = sphere("kilat", r, 40, m)
            o.location = at
            o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
            self.balls.append((o, gain))
        lamp = bpy.data.lights.new("kilat", "POINT")
        lamp.shadow_soft_size = .03
        self.lamp = add(lamp, "kilat")
        self.lamp.location = p0

    @staticmethod
    def light(name, col, soft=0):
        """Bahan bercahaya yang menambah terang di belakangnya; `soft` = pangkat pudar ke tepi bola."""
        m, n = material(name)
        gain = n("ShaderNodeValue")
        k = gain.outputs[0]
        if soft:
            g = n("ShaderNodeNewGeometry")
            d = n("ShaderNodeVectorMath", (0, g.outputs["Normal"]), (1, g.outputs["Incoming"]), operation="DOT_PRODUCT").outputs["Value"]
            k = n.math("MULTIPLY", k, n.math("POWER", n.math("MAXIMUM", d, 0.0), float(soft)))
            k = n.math("MULTIPLY", k, n.math("SUBTRACT", 1.0, g.outputs["Backfacing"]))
        em = n("ShaderNodeEmission", (0, (*col, 1)), (1, k)).outputs[0]
        n("ShaderNodeOutputMaterial", (0, n("ShaderNodeAddShader", (0, em), (1, n("ShaderNodeBsdfTransparent").outputs[0])).outputs[0]))
        return m, gain.outputs[0]

    def update(self, t):
        u = t - self.b["at"]
        on = u >= 0
        flash = math.exp(-max(u, 0) / .38) * min(max(u, 0) / .07 + .3, 1) if on else 0
        rest = sp.smooth(u / 1.6) * math.exp(-max(u - 2, 0) / 9) if on else 0
        for (o, gain), a, b in zip(self.balls, (60, 7, 1.0), (2.2, .6, .16)):
            o.hide_render = not on
            gain.default_value = a * flash + b * rest
        self.lamp.data.energy = 26 * flash + .5 * rest
        self.lamp.data.color = (1, .95, .85)
        for cu, gain, wait, amp, ph in self.lines:
            p = sp.smooth((u - .25 - wait) / 2.6)
            cu.bevel_factor_end = max(p, .0005)
            gain.default_value = amp * p * .7 * (.8 + .2 * math.sin(1.7 * t + ph)) * math.exp(-max(u - 5, 0) / 12)


class Terrain:
    """Medan dari data elevasi asli, 1 unit = 10 km. Warna dari citra Sentinel-2, atau dari ketinggian dan kemiringan."""

    KM = .1                          # 1 unit Blender = 10 km

    def __init__(self, s, cam, sun, world):
        self.s, self.cam = s, cam
        self.h, self.x0, self.y0 = tx.terrain(s)
        h, z, k = self.h, s["zoom"], s["tiles"]
        n0 = h.shape[0]
        self.size = 40075.017 * math.cos(math.radians(s["center"][1])) / 2 ** z * k * self.KM
        self.ex = s["exaggeration"]
        path = tx.CACHE / f"{s['id']}_warna.jpg"
        if s.get("imagery"):
            path = tx.CACHE / f"satelit_{z}-{self.x0}-{self.y0}-{k}_{'_'.join(s['imagery'])}.jpg"
            if not path.exists():
                tx.satellite(s, self.x0, self.y0, path)
        else:
            tx.terrain_albedo(h, self.size / self.KM * 1000 / n0, s.get("snowline", 5300), path, sea=s.get("sea_color"))
        later = None
        if s.get("snowline_end") is not None:               # musim berganti: warna kedua dicampur seiring waktu
            later = tx.CACHE / f"{s['id']}_warna_akhir.jpg"
            tx.terrain_albedo(h, self.size / self.KM * 1000 / n0, s["snowline_end"], later, sea=s.get("sea_color_end", s.get("sea_color")))
        step = 1 if n0 <= 1536 else 2
        g = h[::step, ::step]
        r = (np.arange(g.shape[0]) * step + .5) / n0          # pusat piksel
        u, d = np.meshgrid(r, r)
        co = np.stack([(u - .5) * self.size, (.5 - d) * self.size, g / 1000 * self.KM * self.ex], -1)
        m, n = material("medan")
        base = n.img(path)
        self.season = None
        if later:
            mix = n("ShaderNodeMix", (0, 0.0), (6, base), (7, n.img(later)), data_type="RGBA")
            base, self.season = mix.outputs[2], mix.inputs[0]
        b = n("ShaderNodeBsdfPrincipled", ("Base Color", base), ("Roughness", .85))
        sky = tuple(s.get("sky", (.42, .5, .66)))
        far = self.size * .75
        fog = n.ramp(n("ShaderNodeCameraData").outputs["View Distance"], far * s.get("haze_start", .12), far, 0, .9)
        haze = n("ShaderNodeEmission", (0, (*sky, 1)), (1, .75))
        n("ShaderNodeOutputMaterial", (0, n("ShaderNodeMixShader", (0, fog), (1, b.outputs[0]), (2, haze.outputs[0])).outputs[0]))
        self.surface = add(grid_mesh("medan", co, np.stack([u, 1 - d], -1)), "medan", m)
        a, e = math.radians(s["sun"]["azimuth"]), math.radians(s["sun"]["elevation"])
        frm = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
        sun.data.energy, sun.data.angle, sun.data.color = s["sun"].get("energy", 5), .01, tuple(s["sun"].get("color", (1, .82, .62)))
        sun.rotation_mode = "QUATERNION"
        sun.rotation_quaternion = (-frm).to_track_quat("-Z", "Y")
        w = Nodes(world.node_tree)
        up = w("ShaderNodeSeparateXYZ", (0, w("ShaderNodeTexCoord").outputs["Generated"])).outputs[2]
        grad = w("ShaderNodeMix", (0, w("ShaderNodeMapRange", (0, up), (1, -.03), (2, s.get("sky_fade", .2)), interpolation_type="SMOOTHERSTEP").outputs[0]))                  # pucat di cakrawala, biru pekat di atas
        grad.data_type = "RGBA"
        grad.inputs[6].default_value, grad.inputs[7].default_value = (*sky, 1), (*s.get("sky_top", (.05, .13, .34)), 1)
        w("ShaderNodeOutputWorld", (0, w("ShaderNodeBackground", (0, grad.outputs[2]), (1, .75)).outputs[0]))
        cam.data.lens = s.get("lens", 40)
        cam.data.clip_start = .01
        self.dots = []
        for p in s["markers"] if s["template"] == "terrain" else []:
            o = sphere("titik", s.get("marker_km", .25) * self.KM, 16, glow("titik", (1, .4, .08), 4))
            o.location = self.point(*p)
            self.dots.append(o)

    def point(self, lon, lat):
        x, y = sp.tile_xy(lon, lat, self.s["zoom"])
        u, d = (x - self.x0) / self.s["tiles"], (y - self.y0) / self.s["tiles"]
        if not (0 <= u < 1 and 0 <= d < 1):
            raise sp.SpecError(f"titik {lon},{lat} di luar area terrain")
        n = self.h.shape[0]
        return Vector(((u - .5) * self.size, (.5 - d) * self.size, self.h[int(d * n), int(u * n)] / 1000 * self.KM * self.ex))

    def uv_lonlat(self, u, v):
        k = self.s["tiles"]
        return sp.tile_lonlat(self.x0 + u * k, self.y0 + (1 - v) * k, self.s["zoom"])

    def update(self, t):
        c = sp.camera_at(self.s, t)
        if self.season:
            self.season.default_value = sp.smooth((t / self.s["duration"] - .1) / .8)
        p = self.point(*self.s["center"])
        a = math.radians(c["bearing"])      # arah kamera dari titik pusat: 0 = utara, 90 = timur
        aim(self.cam, p + Vector((math.sin(a) * c["dist_km"], math.cos(a) * c["dist_km"], c["height_km"])) * self.KM, p - Vector((0, 0, self.s.get("look_below_km", 0) * self.KM)))


class Climber(Terrain):
    """Pendaki 3D berjalan di punggungan salju buatan, menghadap `look_at` di medan asli. Satuan meter, pendaki di titik nol."""

    KM = 1000

    def __init__(self, s, cam, sun, world):
        import person
        self.m = Matrix()
        super().__init__(s, cam, sun, world)
        eye = super().point(*s["center"]) + Vector((0, 0, s.get("above_m", 60)))
        d = super().point(*s["look_at"]) - eye
        turn = Matrix.Rotation(math.atan2(d.x, d.y), 4, "Z")            # +Y lokal menghadap look_at
        self.m = turn @ Matrix.Translation(-eye)
        self.surface.data.transform(self.m)
        sun.rotation_quaternion = turn.to_quaternion() @ sun.rotation_quaternion
        cam.data.clip_start, cam.data.clip_end = .05, 3e5
        cam.data.dof.use_dof, cam.data.dof.aperture_fstop = True, s.get("fstop", 2.8)
        rng = np.random.default_rng(11)
        self.bumps = [(rng.uniform(-1, 1, 2) * k, rng.uniform(0, 6.3), .05 / k ** .9) for k in (.35, .5, .8, 1.3, 2, 3.1) for _ in range(3)]
        self.walk = person
        bpy.context.scene.view_settings.exposure = .3
        self.snow(s)
        self.person = person.Person(self.ground, self.cloth())
        self.flakes = self.drift(rng)

    def ground(self, x, y):
        z = .07 * y - .012 * x * x + .05 * x
        for k, p, a in self.bumps:
            z = z + a * np.sin(k[0] * x + k[1] * y * .6 + p)
        far = np.maximum(np.hypot(x, y - 2) - 9, 0)                    # punggungan menurun di sekelilingnya
        return z - .035 * far ** 1.7

    def snow(self, s):
        n = 900
        q = np.linspace(-1, 1, n)
        ax = 5 * q + 45 * q ** 5                                       # rapat di dekat pendaki, renggang di tepi
        x, y = np.meshgrid(ax, ax + 1)
        rng = np.random.default_rng(4)
        z = self.ground(x, y)
        for span, amp in ((24, .16), (7, .045)):                        # gundukan dalam ukuran meter, bukan ukuran petak
            z = z + (self.lookup(tx.fbm(rng, 1024, 1024, 7, 4), x / span, y / span) - .5) * amp
        self.xyz, self.trail = np.stack([x, y, z], -1).astype(np.float32), None
        m, k = material("salju")
        co = k("ShaderNodeTexCoord").outputs["Object"]
        fine = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", 38), ("Detail", 6)).outputs[0]
        wave = k("ShaderNodeTexNoise", ("Vector", k("ShaderNodeMapping", ("Vector", co), ("Scale", (1.2, 5, 1))).outputs[0]), ("Scale", 2.2), ("Detail", 8)).outputs[0]
        h = k.math("ADD", k.math("MULTIPLY", fine, .012), k.math("MULTIPLY", wave, .07))
        nrm = k("ShaderNodeBump", ("Height", h), ("Strength", .8), ("Distance", 1)).outputs[0]
        b = k("ShaderNodeBsdfPrincipled", ("Base Color", (.86, .89, .94, 1)), ("Roughness", .55), ("Normal", nrm))
        k("ShaderNodeOutputMaterial", (0, b.outputs[0]))
        self.bed = add(grid_mesh("salju", self.xyz, np.zeros((n, n, 2))), "salju", m)

    @staticmethod
    def lookup(a, u, v):
        """Baca noise secara bilinear, diulang dengan cermin supaya tidak ada sambungan."""
        k = a.shape[0] - 1
        u, v = (np.abs((c + 1) % 2 - 1) * k for c in (u + .31, v + .47))
        i, j = np.minimum(u.astype(int), k - 1), np.minimum(v.astype(int), k - 1)
        p, q = u - i, v - j
        return (a[j, i] * (1 - p) + a[j, i + 1] * p) * (1 - q) + (a[j + 1, i] * (1 - p) + a[j + 1, i + 1] * p) * q

    def footprints(self, t):
        """Jejak muncul saat kaki menapak: langkah ke-i mendarat pada i kali STEP_T."""
        last = math.floor(t / self.walk.STEP_T + 1e-6)
        if last == self.trail:
            return
        self.trail, co = last, self.xyz.copy()
        for i in range(last - 16, last + 1):
            fx, fy = (-.125 if i % 2 == 0 else .125), i * self.walk.STEP
            r = np.hypot((co[..., 0] - fx) / .078, (co[..., 1] - fy - .03) / .175)
            co[..., 2] += .02 * np.exp(-((r - 1.4) / .3) ** 2) - .05 * np.exp(-r ** 6)
        self.bed.data.vertices.foreach_set("co", co.ravel())
        self.bed.data.update()

    def cloth(self):
        def plain(name, color, rough=.6, metal=0.0, bump=0.0):
            m, k = material(name)
            b = k("ShaderNodeBsdfPrincipled", ("Base Color", (*color, 1)), ("Roughness", rough), ("Metallic", metal))
            if bump:
                nz = k("ShaderNodeTexNoise", ("Vector", k("ShaderNodeTexCoord").outputs["Object"]), ("Scale", 22), ("Detail", 6)).outputs[0]
                k.t.links.new(k("ShaderNodeBump", ("Height", nz), ("Strength", .7), ("Distance", bump)).outputs[0], b.inputs["Normal"])
            k("ShaderNodeOutputMaterial", (0, b.outputs[0]))
            return m
        mats = {n: plain(n, *v) for n, v in {
            "dark": ((.022, .022, .026), .75, 0, .01), "boot": ((.035, .035, .04), .6, 0, .008), "mask": ((.03, .03, .035), .85, 0, .006),
            "pack": ((.012, .05, .10), .7, 0, .03), "pack2": ((.02, .09, .15), .7, 0, .03), "mat": ((.42, .30, .03), .8, 0, .01),
            "metal": ((.55, .56, .58), .3, .9), "lens": ((.05, .02, .01), .06, .8)}.items()}
        m, k = material("jaket")
        ring = k("ShaderNodeAttribute", attribute_name="ring").outputs["Fac"]
        pos = k("ShaderNodeAttribute", attribute_name="pos").outputs["Vector"]
        wob = k("ShaderNodeTexNoise", ("Vector", pos), ("Scale", 9), ("Detail", 3)).outputs[0]
        s = k.math("ADD", k.math("MULTIPLY", ring, math.pi / .07), k.math("MULTIPLY", wob, .9))
        puff = k.math("POWER", k.math("ABSOLUTE", k("ShaderNodeMath", (0, s), operation="SINE").outputs[0], 0), .45)
        fold = k("ShaderNodeTexNoise", ("Vector", pos), ("Scale", 30), ("Detail", 5), ("Distortion", .8)).outputs[0]
        fine = k("ShaderNodeBump", ("Height", fold), ("Strength", .8), ("Distance", .012)).outputs[0]
        col = k("ShaderNodeMix", (0, puff), data_type="RGBA")
        col.inputs[6].default_value, col.inputs[7].default_value = (.30, .03, .004, 1), (.80, .115, .012, 1)
        b = k("ShaderNodeBsdfPrincipled", ("Base Color", col.outputs[2]), ("Roughness", .42), ("Normal", fine))
        dis = k("ShaderNodeDisplacement", ("Height", puff), ("Midlevel", .6), ("Scale", .009)).outputs[0]
        k("ShaderNodeOutputMaterial", (0, b.outputs[0]), (2, dis))
        m.displacement_method = "BOTH"
        return {**mats, "suit": m}

    def drift(self, rng):
        n = 300
        self.fp = np.stack([rng.uniform(-7, 7, n), rng.uniform(-6, 9, n), rng.uniform(0, 1, n) ** 2 * .75], 1)
        self.fv = np.stack([rng.uniform(-3.4, -2, n), rng.uniform(.2, .8, n), rng.uniform(-.25, .1, n)], 1)
        r = rng.uniform(.0012, .003, n)[:, None, None]
        self.fo = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)[None] * r
        self.fo[:, 0] -= self.fv * .009                                 # memanjang searah angin, seperti kabur gerak
        self.fo[:, 1] += self.fv * .009
        f = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
        me = bpy.data.meshes.new("serpih")
        me.from_pydata(np.zeros((n * 6, 3)).tolist(), [], (f[None] + np.arange(n)[:, None, None] * 6).reshape(-1, 3).tolist())
        m, k = material("serpih")
        k("ShaderNodeOutputMaterial", (0, k("ShaderNodeBsdfPrincipled", ("Base Color", (.95, .96, 1, 1)), ("Roughness", .5)).outputs[0]))
        return add(me, "serpih", m)

    def point(self, lon, lat):
        return self.m @ super().point(lon, lat)

    def update(self, t):
        c = sp.camera_at(self.s, t)
        self.person.pose(t + self.s.get("start", 0))
        self.footprints(t + self.s.get("start", 0))
        at = Vector(self.person.at.tolist())
        a = math.radians(c["bearing"])                                 # 0 = tepat di belakang pendaki, positif = dari kanan
        pos = at + Vector((math.sin(a) * c["dist"], -math.cos(a) * c["dist"], c["height"]))
        pos.z = max(pos.z, float(self.ground(pos.x, pos.y)) + .25)
        aim(self.cam, pos, at + Vector((c["shift"], 6, c["tilt"])))
        self.cam.data.lens = self.s.get("lens", 35)
        self.cam.data.dof.focus_distance = (at - pos).length
        p = self.fp + self.fv * t
        lo, sz = np.array([-7, -6, -.2]), np.array([14, 15, 1.0])
        p = (p - lo) % sz + lo + np.array(at)[None] * [0, 1, 1] - [0, 0, .9]
        self.flakes.data.vertices.foreach_set("co", (p[:, None] + self.fo).astype(np.float32).ravel())
        self.flakes.data.update()


def read_back(scene3d, cam, s):
    """Tembakkan sinar dari kamera lewat piksel tiap penanda, baca lon/lat dari tekstur yang kena."""
    if not s["markers"]:
        return []
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    o = scene3d.surface
    me = o.data
    uv = me.uv_layers[0].data
    out = []
    for lon, lat in s["markers"]:
        v = world_to_camera_view(sc, cam, scene3d.point(lon, lat))
        r = {"want": [lon, lat], "px": [round(v.x * s["size"][0], 1), round((1 - v.y) * s["size"][1], 1)], "got": None}
        if v.z > 0 and 0 <= v.x <= 1 and 0 <= v.y <= 1:
            f = cam.data.view_frame(scene=sc)          # kanan-atas, kanan-bawah, kiri-bawah, kiri-atas
            d = f[2] + (f[1] - f[2]) * v.x + (f[3] - f[2]) * v.y
            org = cam.matrix_world.translation
            ok, loc, _, fi = o.ray_cast(org, (cam.matrix_world @ d - org).normalized())
            if ok:
                li = me.polygons[fi].loop_indices
                p = [me.vertices[me.loops[i].vertex_index].co for i in li]
                w = np.array([1 / max((loc - q).length, 1e-9) for q in p])
                if len(p) == 4:                        # bilinear di dalam petak
                    e1, e2 = p[1] - p[0], p[3] - p[0]
                    a = (loc - p[0]).dot(e1) / max(e1.length_squared, 1e-12)
                    b = (loc - p[0]).dot(e2) / max(e2.length_squared, 1e-12)
                    w = np.array([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b])
                q = (np.array([uv[i].uv[:] for i in li]) * (w / w.sum())[:, None]).sum(0)
                r["got"] = [round(x, 4) for x in scene3d.uv_lonlat(*q)]
                r["visible"] = (loc - scene3d.point(lon, lat)).length < getattr(scene3d, "KM", .1) * .3
        out.append(r)
    return out


def setup(s, scale):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    r, c = sc.render, sc.cycles
    r.engine = "CYCLES"
    c.device, c.samples, c.adaptive_threshold = "CPU", s["samples"], .03
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.max_bounces = 1 if s["template"] == "globe" else 2
    c.transparent_max_bounces, c.use_light_tree, c.use_auto_tile = 24 if s.get("burst") else 6, False, False
    c.seed = 7                       # sama di tiap frame dan tiap server: sambungan potongan tidak terlihat
    r.use_persistent_data = True
    r.resolution_x, r.resolution_y = s["size"]
    r.resolution_percentage, r.fps = scale, s["fps"]
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 95
    sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
    cam = add(bpy.data.cameras.new("kamera"), "kamera")
    sc.camera = cam
    sun = add(bpy.data.lights.new("matahari", "SUN"), "matahari")
    sc.world = bpy.data.worlds.new("langit")
    if s["template"] == "engine" or s.get("scene") == "joyita":
        import joyita
        return (joyita.Engine if s["template"] == "engine" else joyita.Joyita)(s, cam, sun, sc.world), cam
    if s["template"] == "sea" and s.get("scene") == "flannan":
        import flannan
        return flannan.Flannan(s, cam, sun, sc.world), cam
    if s["template"] == "sea" and s.get("scene") == "rockall":
        import rockall
        return rockall.Rockall(s, cam, sun, sc.world), cam
    if s["template"] == "sea" and s.get("scene") in ("glomar", "moonpool", "claw", "wreck", "subs"):
        import deep
        return deep.build(s, cam, sun, sc.world), cam
    if s["template"] in ("sea", "polar", "arctic"):
        import arctic
        return {"sea": arctic.polar.Sea, "polar": arctic.polar.Polar, "arctic": arctic.Arctic}[s["template"]](s, cam, sun, sc.world), cam
    return {"globe": Globe, "terrain": Terrain, "climber": Climber}[s["template"]](s, cam, sun, sc.world), cam


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("out")
    ap.add_argument("--range", help="awal:akhir")
    ap.add_argument("--stills", help="0,75,149")
    ap.add_argument("--scale", type=int, default=100)
    a = ap.parse_args()
    s = sp.load(a.spec)
    n = sp.n_frames(s)
    if a.stills:
        frames = [int(x) for x in a.stills.split(",")]
    else:
        lo, hi = map(int, a.range.split(":")) if a.range else (0, n)
        frames = range(max(lo, 0), min(hi, n))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    scene3d, cam = setup(s, a.scale)
    print(f"adegan {s['id']} siap {time.time() - t0:.1f} dtk, Blender {bpy.app.version_string}", flush=True)
    geo, secs = {}, []
    for f in frames:
        scene3d.update(f / s["fps"])
        bpy.context.view_layer.update()
        geo[f] = read_back(scene3d, cam, s)
        p = out / f"{f:05d}.jpg"
        if p.exists():
            continue
        t = time.time()
        tmp = out / f"tmp_{f:05d}.jpg"
        bpy.context.scene.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        tmp.rename(p)
        secs.append(round(time.time() - t, 2))
        print(f"frame {f} {secs[-1]} dtk", flush=True)
    (out / f"geo_{frames[0]:05d}.json").write_text(json.dumps({"seconds": secs, "geo": geo}))


if __name__ == "__main__":
    import sys
    sys.modules["render"] = sys.modules["__main__"]        # sea.py memakai alat bantu dari berkas ini
    main()
