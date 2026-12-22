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
from mathutils import Vector

import scene_spec as sp
import textures as tx

KM = 0.1    # terrain: 1 unit Blender = 10 km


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
        m, n = material("clouds")
        sh = n("ShaderNodeMixShader", (0, n.img(c / "clouds.png", False)), (1, n("ShaderNodeBsdfTransparent").outputs[0]),
               (2, n("ShaderNodeBsdfDiffuse").outputs[0]))
        n("ShaderNodeOutputMaterial", (0, sh.outputs[0]))
        self.clouds = sphere("clouds", 1.006, 120, m)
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
        self.dots = []
        for lon, lat in s["markers"]:
            o = sphere("titik", .006, 16, dot)
            o.location = ll(lon, lat, 1.008)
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
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", .0024, 3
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

    def point(self, lon, lat):
        return ll(lon, lat)

    def uv_lonlat(self, u, v):
        return u * 360 - 180, v * 180 - 90


class Terrain:
    """Medan dari data elevasi asli, 1 unit = 10 km. Warna dari citra Sentinel-2, atau dari ketinggian dan kemiringan."""

    def __init__(self, s, cam, sun, world):
        self.s, self.cam = s, cam
        self.h, self.x0, self.y0 = tx.terrain(s)
        h, z, k = self.h, s["zoom"], s["tiles"]
        n0 = h.shape[0]
        self.size = 40075.017 * math.cos(math.radians(s["center"][1])) / 2 ** z * k * KM
        self.ex = s["exaggeration"]
        path = tx.CACHE / f"{s['id']}_warna.jpg"
        if s.get("imagery"):
            path = tx.CACHE / f"satelit_{z}-{self.x0}-{self.y0}-{k}_{'_'.join(s['imagery'])}.jpg"
            if not path.exists():
                tx.satellite(s, self.x0, self.y0, path)
        else:
            tx.terrain_albedo(h, self.size / KM * 1000 / n0, s.get("snowline", 5300), path)
        step = 1 if n0 <= 1536 else 2
        g = h[::step, ::step]
        r = (np.arange(g.shape[0]) * step + .5) / n0          # pusat piksel
        u, d = np.meshgrid(r, r)
        co = np.stack([(u - .5) * self.size, (.5 - d) * self.size, g / 1000 * KM * self.ex], -1)
        m, n = material("medan")
        b = n("ShaderNodeBsdfPrincipled", ("Base Color", n.img(path)), ("Roughness", .85))
        sky = tuple(s.get("sky", (.42, .5, .66)))
        far = self.size * .75
        fog = n.ramp(n("ShaderNodeCameraData").outputs["View Distance"], far * s.get("haze_start", .12), far, 0, .9)
        haze = n("ShaderNodeEmission", (0, (*sky, 1)), (1, .75))
        n("ShaderNodeOutputMaterial", (0, n("ShaderNodeMixShader", (0, fog), (1, b.outputs[0]), (2, haze.outputs[0])).outputs[0]))
        self.surface = add(grid_mesh("medan", co, np.stack([u, 1 - d], -1)), "medan", m)
        a, e = math.radians(s["sun"]["azimuth"]), math.radians(s["sun"]["elevation"])
        frm = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
        sun.data.energy, sun.data.angle, sun.data.color = 5, .01, tuple(s["sun"].get("color", (1, .82, .62)))
        sun.rotation_mode = "QUATERNION"
        sun.rotation_quaternion = (-frm).to_track_quat("-Z", "Y")
        w = Nodes(world.node_tree)
        up = w("ShaderNodeSeparateXYZ", (0, w("ShaderNodeTexCoord").outputs["Generated"])).outputs[2]
        grad = w("ShaderNodeMix", (0, w.ramp(up, 0, .17, 0, 1)))                  # pucat di cakrawala, biru pekat di atas
        grad.data_type = "RGBA"
        grad.inputs[6].default_value, grad.inputs[7].default_value = (*sky, 1), (*s.get("sky_top", (.05, .13, .34)), 1)
        w("ShaderNodeOutputWorld", (0, w("ShaderNodeBackground", (0, grad.outputs[2]), (1, .75)).outputs[0]))
        cam.data.lens = s.get("lens", 40)
        cam.data.clip_start = .01
        self.dots = []
        for p in s["markers"]:
            o = sphere("titik", s.get("marker_km", .25) * KM, 16, glow("titik", (1, .4, .08), 4))
            o.location = self.point(*p)
            self.dots.append(o)

    def point(self, lon, lat):
        x, y = sp.tile_xy(lon, lat, self.s["zoom"])
        u, d = (x - self.x0) / self.s["tiles"], (y - self.y0) / self.s["tiles"]
        if not (0 <= u < 1 and 0 <= d < 1):
            raise sp.SpecError(f"titik {lon},{lat} di luar area terrain")
        n = self.h.shape[0]
        return Vector(((u - .5) * self.size, (.5 - d) * self.size, self.h[int(d * n), int(u * n)] / 1000 * KM * self.ex))

    def uv_lonlat(self, u, v):
        k = self.s["tiles"]
        return sp.tile_lonlat(self.x0 + u * k, self.y0 + (1 - v) * k, self.s["zoom"])

    def update(self, t):
        c = sp.camera_at(self.s, t)
        p = self.point(*self.s["center"])
        a = math.radians(c["bearing"])      # arah kamera dari titik pusat: 0 = utara, 90 = timur
        aim(self.cam, p + Vector((math.sin(a) * c["dist_km"], math.cos(a) * c["dist_km"], c["height_km"])) * KM, p - Vector((0, 0, self.s.get("look_below_km", 0) * KM)))


def read_back(scene3d, cam, s):
    """Tembakkan sinar dari kamera lewat piksel tiap penanda, baca lon/lat dari tekstur yang kena."""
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
                r["visible"] = (loc - scene3d.point(lon, lat)).length < .03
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
    c.transparent_max_bounces, c.use_light_tree, c.use_auto_tile = 6, False, False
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
    return {"globe": Globe, "terrain": Terrain}[s["template"]](s, cam, sun, sc.world), cam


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
    main()
