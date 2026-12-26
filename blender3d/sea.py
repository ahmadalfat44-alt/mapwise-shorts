# SPDX-License-Identifier: GPL-3.0-or-later
"""Adegan laut buatan kode, satuan meter: kapal di es laut, kapal selam di permukaan, dan kapal selam di bawah es.

Kapal utama di titik nol dan bergerak ke +Y dengan `speed`; kamera ikut kapal. Semuanya rekonstruksi, bukan rekaman."""
import math

import bpy
import numpy as np
from mathutils import Vector

import scene_spec as sp
import ships
from render import add, aim, grid_mesh, material, Nodes


def value_noise(x, y, seed=0):
    i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)

    def h(a, b):
        k = (a * 374761393 + b * 668265263 + seed * 974711) & 0xffffffff
        k = ((k ^ (k >> 13)) * 1274126177) & 0xffffffff
        return ((k ^ (k >> 16)) & 0xffff) / 65535
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v


def fbm(x, y, oct=5, seed=0):
    return sum(value_noise(x * 2 ** o, y * 2 ** o, seed + o) * .5 ** (o + 1) for o in range(oct))


def cell(p, near):
    """Sel Voronoi titik p terhadap tetangganya, sebagai poligon."""
    r = np.abs(near - p).max() * 1.5
    poly = [(-r, -r), (r, -r), (r, r), (-r, r)]
    for q in near - p:
        c = q @ q / 2
        out = []
        d = [a[0] * q[0] + a[1] * q[1] - c for a in poly]
        for i, a in enumerate(poly):
            b, da, db = poly[(i + 1) % len(poly)], d[i], d[(i + 1) % len(poly)]
            if da <= 0:
                out.append(a)
            if (da < 0) != (db < 0) and da != db:
                t = da / (da - db)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        poly = out
        if len(poly) < 3:
            return None
    return np.array(poly)


class Sea:
    KM = 1000
    under_kinds = ()

    def __init__(self, s, cam, sun, world):
        self.s, self.cam = s, cam
        self.rng = np.random.default_rng(5)
        cam.data.lens, cam.data.clip_start, cam.data.clip_end = s.get("lens", 35), .2, 6e4
        a, e = math.radians(s["sun"]["azimuth"]), math.radians(s["sun"]["elevation"])
        self.sun = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
        sun.rotation_mode = "QUATERNION"
        sun.rotation_quaternion = (-self.sun).to_track_quat("-Z", "Y")
        self.movers, self.surface = [], None
        kind = s["scene"]
        self.under = kind == "under_ice" or kind in self.under_kinds
        self.haze = tuple(s.get("haze", (.004, .035, .05) if self.under else (.62, .60, .60)))
        self.paint = self.paints()
        if self.under:
            sun.data.energy = 0
            self.deep(world)
        else:
            sun.data.energy, sun.data.angle = s["sun"].get("energy", 3.2), .012
            sun.data.color = tuple(s["sun"].get("color", (1, .72, .48)))
            self.sky(world)
        self.stage(kind)
        bpy.context.scene.view_settings.exposure = s.get("exposure", 0)

    def stage(self, kind):
        s = self.s
        if kind == "icebreaker":
            self.L = 82
            self.ship(ships.icebreaker(), 0)
            for x, y in s.get("convoy", [[2, -230], [-5, -470]]):
                self.ship(ships.freighter(), y, x)
            self.water(calm=True)
            self.floes()
            self.bergs()
        elif kind in ("schooner", "drifter"):               # kapal layar 1920-an; kapal motor kecil terombang-ambing
            self.L = 34 if kind == "schooner" else 21
            self.ship(ships.schooner() if kind == "schooner" else ships.drifter(), 0)
            self.water(calm=True)
            if s.get("ice", kind == "schooner"):
                self.floes()
        else:
            self.L = 67
            self.ship(ships.submarine(self.s.get("gun", True)), 0, z=s.get("depth", 0) * -1)
            if self.under:
                self.ceiling()
                self.motes()
            else:
                self.water(calm=False)

    # --- bahan dan cahaya -------------------------------------------------------------------------------------------
    def fogged(self, k, shader, near, far, most=.95):
        """Campur bahan dengan warna kabut menurut jarak pandang."""
        d = k("ShaderNodeCameraData").outputs["View Distance"]
        f = k("ShaderNodeMapRange", (0, d), (1, near), (2, far), (3, 0), (4, most), interpolation_type="SMOOTHSTEP").outputs[0]
        em = k("ShaderNodeEmission", (0, (*self.haze, 1)), (1, 1))
        k("ShaderNodeOutputMaterial", (0, k("ShaderNodeMixShader", (0, f), (1, shader), (2, em.outputs[0])).outputs[0]))

    @property
    def span(self):
        return tuple(self.s.get("clear", (4, 95) if self.under else (400, 9000)))

    def paints(self):
        out = {}
        for name, col, rough in (("hull", (.20, .225, .245), .5), ("paint", (.30, .33, .35), .5), ("deck", (.10, .11, .115), .8),
                                 ("glass", (.01, .013, .016), .1), ("black", (.015, .015, .016), .6), ("canvas", (.17, .165, .13), .9),
                                 ("sub", (.085, .10, .105), .48), ("slats", (.035, .037, .037), .75),
                                 ("wood", (.085, .045, .022), .7), ("sail", (.46, .40, .28), .85)):
            m, k = material(name)
            co = k("ShaderNodeTexCoord").outputs["Object"]
            big = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", .35), ("Detail", 6)).outputs[0]
            run = k("ShaderNodeTexNoise", ("Vector", k("ShaderNodeMapping", ("Vector", co), ("Scale", (1.6, 1.6, .12))).outputs[0]),
                    ("Scale", 1.0), ("Detail", 7), ("Roughness", .65)).outputs[0]
            c = k("ShaderNodeMix", (0, k.ramp(big, .3, .7)), data_type="RGBA")
            c.inputs[6].default_value = (*[x * .78 for x in col], 1)
            c.inputs[7].default_value = (*[x * 1.12 for x in col], 1)
            col_ = c.outputs[2]
            if name in ("hull", "sub", "paint"):
                rust = k("ShaderNodeMix", (0, k.ramp(run, .57, .72, 0, .55 if name != "paint" else .25)), (6, col_), (7, (.10, .042, .018, 1)), data_type="RGBA")
                col_ = rust.outputs[2]
            if name == "hull":                                          # es dan garam menempel dekat garis air
                z = k("ShaderNodeSeparateXYZ", (0, co)).outputs[2]
                f = k.math("MULTIPLY", k.ramp(z, 2.6, .3), k.ramp(run, .42, .6))
                col_ = k("ShaderNodeMix", (0, f), (6, col_), (7, (.62, .68, .72, 1)), data_type="RGBA").outputs[2]
            nz = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", .9), ("Detail", 4)).outputs[0]
            bump = k("ShaderNodeBump", ("Height", nz), ("Strength", .35), ("Distance", .12)).outputs[0]
            b = k("ShaderNodeBsdfPrincipled", ("Base Color", col_), ("Roughness", rough), ("Normal", bump))
            self.fogged(k, b.outputs[0], *self.span)
            out[name] = m
        return out

    def sky(self, world):
        w = Nodes(world.node_tree)
        up = w("ShaderNodeTexCoord").outputs["Generated"]
        z = w("ShaderNodeSeparateXYZ", (0, up)).outputs[2]
        ramp = w("ShaderNodeValToRGB", (0, w.ramp(z, -.02, .6)))
        e = ramp.color_ramp.elements
        top, mid = self.s.get("sky_top", (.07, .15, .30)), self.s.get("sky_mid", (.33, .42, .55))
        e[0].position, e[0].color = .0, (*self.haze, 1)
        e[1].position, e[1].color = 1, (*top, 1)
        e.new(.3).color = (*mid, 1)
        toward = w("ShaderNodeVectorMath", (0, up), (1, self.sun), operation="DOT_PRODUCT").outputs["Value"]
        halo = w.math("POWER", w.math("MAXIMUM", toward, 0.0), 9.0)
        halo = w.math("ADD", w.math("MULTIPLY", halo, .55), w.math("MULTIPLY", w.math("POWER", w.math("MAXIMUM", toward, 0.0), 220.0), 5.0))
        low = w.ramp(z, .5, 0)
        warm = w("ShaderNodeMix", (0, 1.0), (6, ramp.outputs[0]), (7, w("ShaderNodeVectorMath", (0, tuple(self.s.get("glow", (1, .50, .22)))), (3, w.math("MULTIPLY", halo, low)), operation="SCALE").outputs[0]),
                 data_type="RGBA", blend_type="ADD").outputs[2]
        # awan tipis: arah pandang diproyeksikan ke lapisan datar supaya merapat ke cakrawala
        flat = w("ShaderNodeVectorMath", (0, up), (3, w.math("DIVIDE", 1.0, w.math("ADD", w.math("MAXIMUM", z, 0.0), .09))), operation="SCALE").outputs[0]
        cl = w("ShaderNodeTexNoise", ("Vector", w("ShaderNodeMapping", ("Vector", flat), ("Scale", (.55, .9, 0))).outputs[0]), ("Scale", 1.0), ("Detail", 9), ("Roughness", .58), ("Distortion", .5)).outputs[0]
        amt = w.math("MULTIPLY", w.ramp(cl, self.s.get("cloud", .5), .72, 0, .8), w.ramp(z, .0, .06))
        lit = w("ShaderNodeMix", (0, w.math("MINIMUM", w.math("ADD", halo, .1), 1.0)), (6, tuple(self.s.get("cloud_dark", (.42, .43, .49))) + (1,)), (7, tuple(self.s.get("cloud_lit", (1.3, .86, .58))) + (1,)), data_type="RGBA").outputs[2]
        col = w("ShaderNodeMix", (0, amt), (6, warm), (7, lit), data_type="RGBA").outputs[2]
        veil = w("ShaderNodeMix", (0, 0.0), (6, col), (7, (*self.haze, 1)), data_type="RGBA")
        self.white = veil.inputs[7]
        self.veil = veil.inputs[0]                              # 1 = seluruh langit tertutup kabut
        w("ShaderNodeOutputWorld", (0, w("ShaderNodeBackground", (0, veil.outputs[2]), (1, self.s.get("sky", 1.0))).outputs[0]))

    # --- kapal ------------------------------------------------------------------------------------------------------
    def ship(self, built, y, x=0.0, z=0.0):
        parts, hull = built
        co, faces, mats = parts.mesh()
        me = bpy.data.meshes.new("kapal")
        me.from_pydata(co.tolist(), [], faces)
        names = list(dict.fromkeys(mats))
        for n in names:
            me.materials.append(self.paint[n])
        me.polygons.foreach_set("material_index", np.array([names.index(m) for m in mats], np.int32))
        me.polygons.foreach_set("use_smooth", np.array([m in ("hull", "sub") for m in mats]))
        me.set_sharp_from_angle(angle=math.radians(38))
        o = add(me, "kapal")
        self.movers.append((o, x, y, z, len(self.movers)))
        self.hull = hull if len(self.movers) == 1 else self.hull

    # --- air --------------------------------------------------------------------------------------------------------
    def water(self, calm):
        n = 420 if calm else 1000
        q = np.linspace(-1, 1, n)
        ax = 60 * q + 9000 * np.sign(q) * np.abs(q) ** 7
        self.wx, self.wy = np.meshgrid(ax, ax)
        gap = np.gradient(ax)
        self.gap = np.maximum(*np.meshgrid(gap, gap))
        r = self.rng
        hs = self.s.get("waves", .12 if calm else 1.5)
        wl = np.geomspace(3 if not calm else 6, 95 if not calm else 40, 14 if calm else 44)
        th = math.radians(self.s.get("wind", 215)) + r.normal(0, .42, len(wl))
        kk = 2 * np.pi / wl
        amp = wl ** 1.05 * np.exp(-(wl / 60) ** 2)
        amp *= hs / 4 / math.sqrt((amp ** 2).sum() / 2)
        self.wave = [(k * math.sin(a), k * math.cos(a), k, h, math.sqrt(9.81 * k), p) for k, a, h, p in zip(kk, th, amp, r.uniform(0, 6.3, len(wl)))]
        m, k = material("laut")
        co = k("ShaderNodeTexCoord").outputs["Object"]
        mv = k("ShaderNodeMapping", ("Vector", co))
        self.drift = mv.inputs["Location"]
        n1 = k("ShaderNodeTexNoise", ("Vector", mv.outputs[0]), ("Scale", .9), ("Detail", 8), ("Roughness", .62), noise_dimensions="4D")
        self.phase = n1.inputs["W"]
        dist = k("ShaderNodeCameraData").outputs["View Distance"]
        bump = k("ShaderNodeBump", ("Height", n1.outputs[0]), ("Strength", k.ramp(dist, 30, 900, .55 if not calm else .3, .12)), ("Distance", .5 if not calm else .2)).outputs[0]
        deep = tuple(self.s.get("water", (.004, .020, .028)))
        b = k("ShaderNodeBsdfPrincipled", ("Base Color", (*deep, 1)), ("Roughness", k.ramp(dist, 20, 2500, .08, .32)), ("IOR", 1.33), ("Normal", bump)).outputs[0]
        foam = k("ShaderNodeAttribute", attribute_name="buih").outputs["Fac"]
        lace = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", 1.1), ("Detail", 10), ("Roughness", .72), ("Distortion", 1.2)).outputs[0]
        f = k.ramp(k.math("ADD", foam, k.math("MULTIPLY", k.math("SUBTRACT", lace, .5), 1.5)), .5, .85)
        f = k.math("MULTIPLY", f, k.ramp(foam, .02, .15))
        white = k("ShaderNodeBsdfDiffuse", (0, (.72, .78, .80, 1)))
        self.fogged(k, k("ShaderNodeMixShader", (0, f), (1, b), (2, white.outputs[0])).outputs[0], *self.span)
        me = grid_mesh("laut", np.stack([self.wx, self.wy, 0 * self.wx], -1), np.zeros((n, n, 2)))
        me.attributes.new("buih", "FLOAT", "POINT")
        self.sea = add(me, "laut", m)

    def heights(self, x, y, t, gap=None):
        """Tinggi, geser datar, dan rapatan puncak gelombang di titik dunia (x, y)."""
        z, dx, dy, j = (np.zeros(np.shape(x), np.float32) for _ in range(4))
        for kx, ky, k, a, w, p in self.wave:
            fade = 1 if gap is None else np.clip(2 * np.pi / k / gap / 2.5 - 1, 0, 1)
            ph = kx * x + ky * y - w * t + p
            c, s = np.cos(ph) * a * fade, np.sin(ph) * a * fade
            z += c
            dx -= s * kx / k * .8
            dy -= s * ky / k * .8
            j += c * k
        return z, dx, dy, j

    def waves(self, t, at):
        X, Y = self.wx.astype(np.float32), (self.wy + at).astype(np.float32)
        z, dx, dy, j = self.heights(X, Y, t, self.gap)
        foam = np.clip((j - .34) * 2.2, 0, .7) if not hasattr(self, "ice") else 0 * z
        ly = self.wy                                            # buih di sisi lambung dan jejak di belakang
        s = np.clip(ly / self.L + .5, 0, 1)
        half = np.where(np.abs(ly) < self.L / 2 + 3, self.hull.at(s, .72 if self.L == 67 else .6)[0], 0)
        side = np.abs(self.wx) - half
        along = (np.abs(ly) < self.L / 2 + 1.5)
        foam = np.maximum(foam, np.where(along, np.exp(-np.maximum(side, 0) / (1.0 + 2.2 * np.clip(.5 - ly / self.L, 0, 1))) * .95, 0))
        back = -ly - self.L / 2 + 2
        wake = np.exp(-(self.wx / (2.2 + .05 * np.maximum(back, 0))) ** 2) * np.exp(-np.maximum(back, 0) / 130) * (back > 0) * .85
        for k in (-1, 1):                                       # gelombang haluan melebar
            b = self.L * .47 - ly
            arm = np.exp(-((k * self.wx - half - .30 * b + .4) / (.7 + .05 * np.maximum(b, 0))) ** 2) * np.exp(-np.maximum(b, 0) / 26) * (b > 0)
            wake = np.maximum(wake, arm * .8)
            z = z + arm * .45 * self.s.get("wake", 1)
        foam = np.maximum(foam * self.s.get("wake", 1), wake * self.s.get("wake", 1))
        me = self.sea.data
        me.vertices.foreach_set("co", np.stack([X + dx, Y + dy, z], -1).astype(np.float32).ravel())
        me.attributes["buih"].data.foreach_set("value", foam.astype(np.float32).ravel())
        me.update()
        self.phase.default_value = t * .55

    # --- es laut ----------------------------------------------------------------------------------------------------
    def snowmat(self, name):
        m, k = material(name)
        g = k("ShaderNodeNewGeometry")
        co = g.outputs["Position"]
        a = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", .16), ("Detail", 9), ("Roughness", .6)).outputs[0]
        d = k("ShaderNodeTexNoise", ("Vector", k("ShaderNodeMapping", ("Vector", co), ("Rotation", (0, 0, .7)), ("Scale", (.25, 1.3, 1))).outputs[0]), ("Scale", .8), ("Detail", 7)).outputs[0]
        h = k.math("ADD", k.math("MULTIPLY", a, 1.1), k.math("MULTIPLY", d, .28))
        nrm = k("ShaderNodeBump", ("Height", h), ("Strength", .75), ("Distance", 1.0)).outputs[0]
        up = k("ShaderNodeSeparateXYZ", (0, g.outputs["True Normal"])).outputs[2]
        top = k("ShaderNodeMix", (0, k.ramp(a, .35, .62)), data_type="RGBA")
        top.inputs[6].default_value, top.inputs[7].default_value = (.66, .75, .82, 1), (.90, .92, .95, 1)
        col = k("ShaderNodeMix", (0, k.ramp(up, .35, .8)), (6, (.30, .52, .60, 1)), (7, top.outputs[2]), data_type="RGBA").outputs[2]
        b = k("ShaderNodeBsdfPrincipled", ("Base Color", col), ("Roughness", .6), ("Normal", nrm))
        self.fogged(k, b.outputs[0], *self.span)
        return m

    def floes(self):
        r, pts = self.rng, []
        self.ice = True
        y0 = self.s["duration"] * self.s.get("speed", 3) / 2
        rad = 9.0
        while rad < 9000:                                       # makin jauh makin besar, supaya jumlahnya wajar
            d = 9 + rad * .055
            n = int(2 * np.pi * rad / d)
            th = (np.arange(n) + r.uniform(-.38, .38, n) + r.uniform()) * 2 * np.pi / n
            q = rad + r.uniform(-.38, .38, n) * d
            pts.append(np.stack([np.cos(th) * q, np.sin(th) * q + y0], -1))
            rad += d
        pts = np.vstack(pts)
        wide = 13.5
        pts = pts[~((np.abs(pts[:, 0]) < wide) & (pts[:, 1] > -1500) & (pts[:, 1] < 260))]
        gy, gx = np.mgrid[-1500:260:5.2, -wide + 2.2:wide - 1:4.9]
        lane = np.stack([gx.ravel(), gy.ravel()], -1) + r.uniform(-1.9, 1.9, (gx.size, 2))
        pts = np.vstack([lane, pts])
        nl = len(lane)
        big = pts.astype(np.float32)
        V, F, own, n0, info = [], [], [], 0, []
        blocks = []
        for lo in range(0, len(pts), 1500):
            d2 = ((big[lo:lo + 1500, None] - big[None]) ** 2).sum(-1)
            nb = np.argpartition(d2, 19, 1)[:, :19]
            for i, row in enumerate(nb):
                i += lo
                po = cell(pts[i], pts[row[row != i]])
                if po is None:
                    continue
                size = math.sqrt(max((po ** 2).sum(1).mean(), 1e-6))
                lane_ = i < nl
                if not lane_ and size > 40 + .2 * np.hypot(*pts[i]):
                    continue
                e = np.roll(po, -1, 0) - po                     # tepi dipecah supaya tidak lurus sempurna
                k = 4 if lane_ else 5
                t = np.arange(k)[None, :, None] / k
                ring = (po[:, None] + e[:, None] * t).reshape(-1, 2)
                w = pts[i] + ring
                ring = ring + (np.stack([value_noise(w[:, 0] * .4, w[:, 1] * .4, 3), value_noise(w[:, 0] * .4, w[:, 1] * .4, 4)], -1) - .5) * min(size * .14, 2.4)
                c0 = ring.mean(0)
                rr = np.roll(ring, 1, 0) * .25 + ring * .5 + np.roll(ring, -1, 0) * .25
                lead = value_noise(pts[i, 0] * .004 + 9, pts[i, 1] * .004, 8)
                gap = .985 if lead < .62 else .985 - (lead - .62) * .9
                ring = c0 + (rr - c0) * (1.0 if lane_ else gap)
                th = r.uniform(.35, .6) if lane_ else r.uniform(.5, 1.05)
                m = len(ring)
                mid = c0 + (ring - c0) * .8
                bump = th + .18 + .25 * fbm((pts[i, 0] + mid[:, 0]) * .15, (pts[i, 1] + mid[:, 1]) * .15, 3)
                V.append(np.vstack([np.c_[ring * 1.0, np.full(m, -.5)], np.c_[ring, np.full(m, th)], np.c_[mid, bump], [[*c0, th + .3]]]))
                q = np.arange(m)
                q1 = (q + 1) % m
                F += (np.stack([q, q1, q1 + m, q + m], 1) + n0).tolist() + (np.stack([q + m, q1 + m, q1 + 2 * m, q + 2 * m], 1) + n0).tolist()
                F += (np.stack([q + 2 * m, q1 + 2 * m, np.full(m, 3 * m)], 1) + n0).tolist()
                own.append(np.full(3 * m + 1, len(info)))
                info.append((*pts[i], lane_))
                n0 += 3 * m + 1
                if not lane_ and size < 34 and r.uniform() < .30:   # punggungan tekanan: bongkah di sepanjang satu tepi
                    j = r.integers(len(po))
                    for u in np.arange(0, 1, 1.1 / max(np.linalg.norm(e[j]), 1.2)):
                        blocks.append((*(pts[i] + po[j] + e[j] * u + r.normal(0, .55, 2)), th, r.uniform(.35, 1.15)))
        V = np.vstack(V).astype(np.float32)
        self.fown, self.finfo = np.concatenate(own), np.array(info, float)
        me = bpy.data.meshes.new("es")
        me.from_pydata(V.tolist(), [], F)
        me.polygons.foreach_set("use_smooth", np.array([len(f) == 3 for f in F]))
        self.floe = add(me, "es", self.snowmat("es"))
        self.fv = V
        nr = len(self.finfo)
        self.fr = np.stack([r.uniform(-1, 1, nr), r.uniform(-1, 1, nr), r.uniform(-1, 1, nr), r.uniform(.42, .8, nr)], -1)
        # sisi jalur yang baru dilewati: bongkah kecil terdorong
        for y in np.arange(-900, self.L * .3, .8):
            for k in (-1, 1):
                if r.uniform() < .75:
                    blocks.append((k * (12.6 + abs(r.normal(0, 1.1))), y, .5, r.uniform(.3, 1.0)))
        cube = np.array([[a, b, c] for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)], float)
        cf = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
        B = np.array(blocks)
        ang = r.uniform(-.6, .6, (len(B), 3)) + np.c_[np.zeros((len(B), 2)), r.uniform(0, 6.3, len(B))]
        c, s_ = np.cos(ang), np.sin(ang)
        R = np.einsum("nij,njk->nik", np.stack([np.stack([c[:, 2], -s_[:, 2], 0 * c[:, 0]], -1), np.stack([s_[:, 2], c[:, 2], 0 * c[:, 0]], -1), np.stack([0 * c[:, 0], 0 * c[:, 0], 1 + 0 * c[:, 0]], -1)], 1),
                      np.stack([np.stack([1 + 0 * c[:, 0], 0 * c[:, 0], 0 * c[:, 0]], -1), np.stack([0 * c[:, 0], c[:, 0], -s_[:, 0]], -1), np.stack([0 * c[:, 0], s_[:, 0], c[:, 0]], -1)], 1))
        shp = cube[None] * B[:, None, 3:4] * r.uniform(.35, 1, (len(B), 8, 3)) * [1, .8, .38]
        co = np.einsum("nij,nkj->nki", R, shp) + B[:, None, :3] + [0, 0, .15]
        me = bpy.data.meshes.new("bongkah")
        me.from_pydata(co.reshape(-1, 3).tolist(), [], (np.array(cf)[None] + np.arange(len(B))[:, None, None] * 8).reshape(-1, 4).tolist())
        self.block = add(me, "bongkah", self.snowmat("bongkah"))

    def breaking(self, at):
        """Lempeng di jalur pecah saat haluan tiba, terdorong ke samping, lalu kembali mengisi alur di belakang."""
        x, y, lane = self.finfo.T
        r = self.fr
        s = at + self.L * .40 - y
        hit = np.clip((s + 2) / 9, 0, 1) * lane
        hit = hit * hit * (3 - 2 * hit)
        back = np.clip((s - self.L * .75) / 70, 0, 1) * lane
        back = back * back * (3 - 2 * back)
        side = np.where(x >= 0, 1, -1)
        out = side * (10.6 + 1.6 * np.abs(r[:, 0]) + .08 * np.abs(x)) - x
        dx = hit * out * (1 - back) + back * (r[:, 0] * 10.5 - x)
        size = 1 - hit * (1 - r[:, 3])
        roll, pitch = hit * (.30 * r[:, 1] * (1 - back) + .05 * r[:, 1]), hit * (.22 * r[:, 2] * (1 - back) + .04 * r[:, 2])
        o, v = self.fown, self.fv * [1, 1, 1]
        v = v * np.stack([size, size, 1 - .35 * hit], -1)[o]
        z = v[:, 2] + v[:, 0] * roll[o] + v[:, 1] * pitch[o] - (.12 * hit)[o]
        co = np.stack([v[:, 0] + (x + dx)[o], v[:, 1] + (y + back * r[:, 1] * 3)[o], z], -1)
        self.floe.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
        self.floe.data.update()

    def bergs(self):
        """Gunung es papak di kejauhan."""
        r, mat = np.random.default_rng(21), self.snowmat("gunung-es")
        for bx, by, w, d, h in self.s.get("bergs", [[-2600, 2400, 1500, 600, 38], [1700, 4300, 2300, 700, 45], [3600, 900, 900, 500, 32], [-5200, -900, 2600, 900, 50], [2900, -3000, 1500, 700, 40], [-1500, -4200, 1800, 700, 42]]):
            t = np.linspace(0, 2 * np.pi, 241)
            rad = (np.abs(np.cos(t)) ** 5 + np.abs(np.sin(t)) ** 5) ** (-1 / 5)
            j = fbm(np.cos(t) * 6 + bx, np.sin(t) * 6 + by, 5) - .5
            ring = np.stack([np.cos(t) * rad * w / 2, np.sin(t) * rad * d / 2], -1) * (1 + j * .16)[:, None]
            rows = [np.c_[ring * k, np.full(241, z)] for k, z in ((1.01, -3), (1.0, h * .5), (.995, h), (.9, h + 2), (.4, h + 4), (0, h + 4))]
            co = np.array(rows) + [bx, by, 0]
            co[1:3, :, :2] += (r.uniform(-1, 1, (2, 241, 2)) * 4)
            co[:, -1] = co[:, 0]
            add(grid_mesh("gunung-es", co, np.zeros((6, 241, 2))), "gunung-es", mat)

    # --- bawah air --------------------------------------------------------------------------------------------------
    def deep(self, world):
        w = Nodes(world.node_tree)
        z = w("ShaderNodeSeparateXYZ", (0, w("ShaderNodeTexCoord").outputs["Generated"])).outputs[2]
        up, down = self.s.get("light", (.10, .42, .50)), (.0006, .006, .010)
        cam = w("ShaderNodeLightPath").outputs["Is Camera Ray"]
        lit = w("ShaderNodeMix", (0, w.ramp(z, -.1, .9)), data_type="RGBA")
        lit.inputs[6].default_value, lit.inputs[7].default_value = (*down, 1), (*up, 1)
        col = w("ShaderNodeMix", (0, cam), (6, lit.outputs[2]), (7, (*self.haze, 1)), data_type="RGBA").outputs[2]
        w("ShaderNodeOutputWorld", (0, w("ShaderNodeBackground", (0, col), (1, 1)).outputs[0]))

    def ceiling(self):
        """Sisi bawah lapisan es: bergelombang, lebih terang di tempat tipis dan retakan."""
        n = 1000
        q = np.linspace(-1, 1, n)
        ax = 70 * q + 330 * q ** 5
        x, y = np.meshgrid(ax, ax + 20)
        f = fbm(x * .035, y * .035, 6, 2)
        ridge = 1 - np.abs(fbm(x * .02 + 7, y * .02, 5, 9) - .48) * 9
        keel = np.clip(ridge, 0, 1) ** 2 * (1 + 3.2 * fbm(x * .3, y * .3, 4, 5))
        self.cz = -(1.2 + 4.2 * f + 1.3 * keel)
        m, k = material("langit-es")
        co = k("ShaderNodeNewGeometry").outputs["Position"]
        z = k("ShaderNodeSeparateXYZ", (0, co)).outputs[2]
        a = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", .12), ("Detail", 8), ("Roughness", .6)).outputs[0]
        warp = k("ShaderNodeVectorMath", (0, co), (1, k("ShaderNodeVectorMath", (0, k("ShaderNodeTexNoise", ("Vector", co), ("Scale", .15), ("Detail", 4)).outputs[1]), (3, 7.0), operation="SCALE").outputs[0]), operation="ADD").outputs[0]
        vo = k("ShaderNodeTexVoronoi", ("Vector", k("ShaderNodeMapping", ("Vector", warp), ("Scale", (1, 1, 0))).outputs[0]), ("Scale", .035), feature="DISTANCE_TO_EDGE").outputs[0]
        crack = k.math("MULTIPLY", k.ramp(vo, .03, .0), k.ramp(a, .38, .62, .1, 1))
        thin = k.math("MULTIPLY", k.ramp(z, -5.2, -2.2), k.ramp(a, .32, .7, .25, 1))
        e = k.math("ADD", k.math("MULTIPLY", thin, .32), k.math("MULTIPLY", crack, .30))
        up = tuple(self.s.get("light", (.10, .42, .50)))
        em = k("ShaderNodeEmission", (0, (*up, 1)), (1, k.math("MULTIPLY", e, self.s.get("ice_glow", 1.6))))
        nrm = k("ShaderNodeBump", ("Height", a), ("Strength", .6), ("Distance", 1.2)).outputs[0]
        df = k("ShaderNodeBsdfDiffuse", (0, (.30, .42, .45, 1)), ("Normal", nrm))
        sh = k("ShaderNodeAddShader", (0, em.outputs[0]), (1, df.outputs[0])).outputs[0]
        near, far = self.s.get("clear", [8, 170])
        self.fogged(k, sh, near, far, 1.0)
        o = add(grid_mesh("langit-es", np.stack([x, y, self.cz], -1), np.zeros((n, n, 2))), "langit-es", m)
        o.visible_shadow = False

    def motes(self):
        """Partikel halus melayang di depan kamera."""
        r, n = self.rng, 420
        self.mp = r.uniform(0, 1, (n, 3)) * [26, 26, 16]
        self.mr = r.uniform(.006, .02, n)[:, None, None]
        self.octa = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)[None] * self.mr
        f = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
        me = bpy.data.meshes.new("partikel")
        me.from_pydata(np.zeros((n * 6, 3)).tolist(), [], (f[None] + np.arange(n)[:, None, None] * 6).reshape(-1, 3).tolist())
        m, k = material("partikel")
        self.fogged(k, k("ShaderNodeEmission", (0, (.25, .55, .6, 1)), (1, .35)).outputs[0], 3, 22, 1.0)
        self.mote = add(me, "partikel", m)
        self.mote.visible_shadow = False

    # --- per frame --------------------------------------------------------------------------------------------------
    def update(self, t):
        c = sp.camera_at(self.s, t)
        at = self.s.get("speed", 3) * t
        for o, x, y, z, i in self.movers:
            o.rotation_mode = "XYZ"
            if self.under:
                o.location, o.rotation_euler = (x, y + at, z), (.004 * math.sin(.5 * t), .01 * math.sin(.4 * t), 0)
            elif hasattr(self, "ice"):                          # es menahan kapal: hanya anggukan kecil
                w = .9 * t + i * 2
                o.location, o.rotation_euler = (x, y + at, .12 * math.sin(w)), (.006 * math.sin(w), .008 * math.sin(.7 * w) + self.s.get("list", 0), 0)
            else:                                               # rata-rata air di bawah lambung
                q = np.linspace(-.42, .42, 9) * self.L
                h = self.heights(np.zeros(9), q + y + at, t)[0]
                side = [self.heights(np.full(5, k * 2.2), np.linspace(-15, 15, 5) + at, t)[0].mean() for k in (-1, 1)]
                o.location = (x, y + at, float(h.mean()) * .8)
                o.rotation_euler = (float(np.polyfit(q, h, 1)[0]) * .7, float(side[0] - side[1]) / 4.4 * .5 + self.s.get("list", 0), 0)
        if hasattr(self, "sea"):
            self.waves(t, at)
        if hasattr(self, "ice"):
            self.breaking(at)
        pos = Vector((c["x"], c["y"] + at, c["z"]))
        aim(self.cam, pos, Vector((c["tx"], c["ty"] + at, c["tz"])))
        if self.under:
            box = np.array([26, 26, 16.])
            p = (self.mp + np.array([.12, .05, -.05]) * t - np.array(pos)) % box - box / 2 + np.array(pos)
            self.mote.data.vertices.foreach_set("co", (p[:, None] + self.octa).astype(np.float32).ravel())
            self.mote.data.update()

    def point(self, lon, lat):
        raise sp.SpecError("template sea tidak memakai koordinat")
