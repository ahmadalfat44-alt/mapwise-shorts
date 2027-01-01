# SPDX-License-Identifier: GPL-3.0-or-later
"""Eilean Mor dan mercusuar Flannan (template `sea`, `scene: flannan`), buatan kode, satuan meter.

Bentuk pulau, mercusuar, dermaga barat (-X), dan ruang dalam disederhanakan (bukan pindaian). Menara sekitar 23 m sesuai angka
yang dikutip. Orang tanpa wajah: tokohnya ilustrasi. Pilihan: `room` (kitchen, entry, lamp, desk, slate, coat) untuk adegan
dalam; `lit` lampu menyala; `damaged` kerusakan dermaga; `people` [[x, y, z, arah, mantel]]; `wave` ombak besar di dermaga;
`birds`; `items` memakai benda kapal dari rockall.py; `hits` percikan di `hit_at`."""
import math

import bpy
import numpy as np
from mathutils import Vector

import scene_spec as sp
import sea
import ships
from render import add, aim, grid_mesh, material, Nodes
from rockall import Rockall

RX, RY, TOP = 82.0, 62.0, 38.0        # setengah sumbu pulau dan tinggi dataran
LAND = .30                            # setengah lebar celah dermaga barat (radian)


def outline(th):
    base = 1 / np.sqrt((np.cos(th) / RX) ** 2 + (np.sin(th) / RY) ** 2)
    return base * (1 + (sea.fbm(np.cos(th) * 3 + 2, np.sin(th) * 3 + 7, 4, 5) - .47) * .42)


def west(th):
    """1 di celah dermaga barat, 0 di luar."""
    d = np.abs(np.angle(np.exp(1j * (th - math.pi))))
    return np.clip((LAND - d) / (LAND * .55), 0, 1)


def height(th, u):
    """Tinggi tanah pada arah th dan jarak relatif u (1 = tepi)."""
    th, u = np.broadcast_arrays(np.asarray(th, float), np.asarray(u, float))
    top = TOP + 3.5 * np.clip(1 - (u / .8) ** 2, 0, 1) - 3.5
    cliff = np.clip((1 - u) / .14, 0, 1) ** .42
    z = top * cliff
    ramp = TOP * np.clip((1.02 - u) / .62, 0, 1) ** 1.25 + 1.6 * (u < 1)
    w = west(th)
    z = z * (1 - w) + np.minimum(z, ramp) * w
    return np.where(u >= 1, -5 * np.clip((u - 1) / .06, 0, 1), z)


def ground(x, y):
    th = math.atan2(y, x)
    return float(height(th, math.hypot(x, y) / outline(np.array(th))))


def slope_point(u, off=0.0):
    """Titik di lereng dermaga barat: u = jarak relatif dari pusat, off = geser ke samping (meter)."""
    r = float(outline(np.array(math.pi))) * u
    return Vector((-r, off, float(height(math.pi, u))))


class Flannan(Rockall):
    def stage(self, kind):
        s = self.s
        self.L, self.anim, self.has_rock = 67, [], False
        self.extra = self.colors()
        self.extra.update({n: self.plain(n, *v) for n, v in {
            "wall": ((.72, .70, .64), .8), "stone": ((.16, .14, .12), .9), "roof": ((.035, .037, .042), .7),
            "plaster": ((.30, .25, .18), .9), "floor": ((.07, .04, .022), .7), "slate": ((.018, .024, .028), .45),
            "paper": ((.62, .54, .38), .85), "rope": ((.33, .24, .12), .95), "glow": ((1.0, .62, .25), 1, 0, 6.0),
            "beam": ((1.0, .85, .55), 1, 0, .5), "chalk": ((.75, .77, .74), .9), "iron": ((.035, .03, .028), .5, .8),
            "oilskin": ((.20, .13, .015), .35), "coat": ((.022, .03, .045), .85),
        }.items()})
        room = s.get("room")
        if room:
            getattr(self, "room_" + room)()
        else:
            self.water(calm=False)
            self.island()
            self.station()
            self.landing(s.get("damaged", False))
            if s.get("birds", False):
                self.birds()
            if s.get("wave"):
                self.bigwave(s["wave"])
        for i, it in enumerate(s.get("items", [])):
            getattr(self, "item_" + it["kind"])(it, i)
        for p in s.get("people", []):
            self.figure(self.empty(p[:3], p[3] if len(p) > 3 else 0), p[4] if len(p) > 4 else "dark")
        self.spray()
        at = Vector(s.get("hit_at", (-float(outline(np.array(math.pi))), 0, 0)))
        for o in getattr(self, "drops", []):
            o.location = at

    def figure(self, parent, coat="orange", arm=False):
        super().figure(parent, coat, arm)
        self.rod((0, 0, 1.42), (0, 0, 1.58), .07, "skin", parent)
        self.ball(.24, (0, 0, 1.40), coat, scale=(.85, 1.2, .55), parent=parent, n=10)

    # --- pulau ------------------------------------------------------------------------------------------------------
    def island(self):
        n_t, n_u = 900, 240
        th = np.linspace(0, 2 * np.pi, n_t)
        u = np.concatenate([np.linspace(0, .80, n_u - 170), np.linspace(.802, 1.07, 170)])
        T, U = np.meshgrid(th, u)
        Z = height(T, U)
        cliffy = np.clip((U - .80) / .06, 0, 1)
        r = outline(T) * U
        cx, cy = np.cos(T) * r * .16, np.sin(T) * r * .16
        r = r + cliffy * (1 - .85 * west(T)) * ((sea.fbm(cx, cy + Z * .11, 4, 21) - .47) * 9 + (sea.fbm(cx * 4, cy * 4 + Z * .5, 4, 2) - .47) * 2.6)
        flat = np.clip((np.hypot(r * np.cos(T), r * np.sin(T)) - 24) / 14, 0, 1)
        Z = Z + (sea.fbm(r * np.cos(T) * .09, r * np.sin(T) * .09, 4, 31) - .47) * 3.2 * flat * (1 - west(T))
        co = np.stack([r * np.cos(T), r * np.sin(T), Z], -1)
        co[:, -1] = co[:, 0]
        m, k = material("tanah")
        g = k("ShaderNodeNewGeometry")
        pos = g.outputs["Position"]
        z = k("ShaderNodeSeparateXYZ", (0, pos)).outputs[2]
        up = k("ShaderNodeSeparateXYZ", (0, g.outputs["Normal"])).outputs[2]
        big = k("ShaderNodeTexNoise", ("Vector", pos), ("Scale", .09), ("Detail", 9), ("Roughness", .68)).outputs[0]
        strata = k("ShaderNodeTexNoise", ("Vector", k("ShaderNodeMapping", ("Vector", pos), ("Scale", (.12, .12, .9))).outputs[0]),
                   ("Scale", 1.0), ("Detail", 8), ("Roughness", .65)).outputs[0]
        grain = k("ShaderNodeTexNoise", ("Vector", pos), ("Scale", 1.7), ("Detail", 6)).outputs[0]
        col = k("ShaderNodeMix", (0, k.ramp(big, .38, .66)), (6, (.030, .026, .023, 1)), (7, (.14, .115, .095, 1)), data_type="RGBA").outputs[2]
        col = k("ShaderNodeMix", (0, k.ramp(strata, .50, .68, 0, .7)), (6, col), (7, (.22, .18, .14, 1)), data_type="RGBA").outputs[2]
        turf = k("ShaderNodeMix", (0, k.ramp(grain, .38, .68)), (6, (.028, .050, .010, 1)), (7, (.14, .12, .030, 1)), data_type="RGBA").outputs[2]
        green = k.math("MULTIPLY", k.ramp(up, .55, .85), k.ramp(z, 24, 32))
        col = k("ShaderNodeMix", (0, green), (6, col), (7, turf), data_type="RGBA").outputs[2]
        wet = k.ramp(z, 5.0, 1.0)
        col = k("ShaderNodeMix", (0, wet), (6, col), (7, (.006, .009, .007, 1)), data_type="RGBA").outputs[2]
        hgt = k.math("ADD", k.math("MULTIPLY", grain, .25), k.math("ADD", k.math("MULTIPLY", strata, .8), k.math("MULTIPLY", big, 1.4)))
        nrm = k("ShaderNodeBump", ("Height", hgt), ("Strength", .9), ("Distance", 1.1)).outputs[0]
        b = k("ShaderNodeBsdfPrincipled", ("Base Color", col), ("Roughness", k.ramp(wet, 0, 1, .88, .3)), ("Normal", nrm))
        self.fogged(k, b.outputs[0], *self.span)
        add(grid_mesh("pulau", co, np.zeros((len(u), n_t, 2))), "pulau", m)

    def station(self):
        z, lit = TOP - .2, self.s.get("lit", False)
        for a, b, r, mat in ((0, 2.2, 3.5, "stone"), (2.2, 17.4, 2.7, "wall"), (17.4, 18.0, 3.6, "roof")):
            self.rod((0, 0, z + a), (0, 0, z + b), r, mat, n=32)
        for k in range(20):                                     # pagar galeri
            a = 2 * math.pi * k / 20
            self.rod((3.4 * math.cos(a), 3.4 * math.sin(a), z + 18), (3.4 * math.cos(a), 3.4 * math.sin(a), z + 19.1), .05, "iron")
            b = 2 * math.pi * (k + 1) / 20
            self.rod((3.4 * math.cos(a), 3.4 * math.sin(a), z + 19.1), (3.4 * math.cos(b), 3.4 * math.sin(b), z + 19.1), .06, "iron")
        self.rod((0, 0, z + 18), (0, 0, z + 20.8), 1.75, "glow" if lit else "slate", n=16)
        for k in range(8):
            a = 2 * math.pi * k / 8
            self.rod((1.8 * math.cos(a), 1.8 * math.sin(a), z + 18), (1.8 * math.cos(a), 1.8 * math.sin(a), z + 20.9), .07, "iron")
        self.ball(2.0, (0, 0, z + 20.9), "roof", scale=(1, 1, .75))
        self.rod((0, 0, z + 22), (0, 0, z + 23), .12, "iron")
        for h in (6.0, 11.5):
            self.box((.25, .8, 1.3), (-2.68, 0, z + h), "slate")
        self.box((17, 8, 4.4), (11.0, 0, z + 2.2), "wall")        # rumah penjaga beratap datar
        self.box((17.4, 8.4, .35), (11.0, 0, z + 4.5), "roof")
        for x in (5.5, 9.0, 12.5, 16.0):
            for y in (-4.03, 4.03):
                self.box((1.1, .08, 1.5), (x, y, z + 2.3), "slate")
        for x in (7.5, 15.5):
            self.box((1.2, .8, 1.4), (x, 0, z + 5.3), "stone")
        self.box((.12, 1.5, 2.4), (19.55, 0, z + 1.2), "wood")
        for x0, y0, x1, y1 in ((-9, -11, 23, -11), (-9, 11, 23, 11), (-9, -11, -9, -1.6), (-9, 1.6, -9, 11), (23, -11, 23, 11)):
            self.box((abs(x1 - x0) + .45, abs(y1 - y0) + .45, 1.5), ((x0 + x1) / 2, (y0 + y1) / 2, z + .6), "stone")
        cz = ground(20, 30)                                     # kapel batu kecil
        self.box((5.5, 3.6, 2.2), (20, 30, cz + 1.0), "stone")
        self.mesh([(17.2, 28.1, cz + 2.1), (22.8, 28.1, cz + 2.1), (22.8, 31.9, cz + 2.1), (17.2, 31.9, cz + 2.1),
                   (17.2, 30, cz + 3.8), (22.8, 30, cz + 3.8)], [[0, 1, 5, 4], [2, 3, 4, 5], [0, 4, 3], [1, 2, 5]], "roof")
        if lit:
            lamp = bpy.data.lights.new("suar", "POINT")
            lamp.energy, lamp.color, lamp.shadow_soft_size = self.s.get("light", 30000), (1, .74, .4), 1.0
            o = add(lamp, "suar")
            o.location = (0, 0, z + 23.6)
            pivot = self.empty((0, 0, z + 19.4))
            m, k = material("sinar")
            em = k("ShaderNodeEmission", (0, (1, .82, .5, 1)), (1, .45)).outputs[0]
            k("ShaderNodeOutputMaterial", (0, k("ShaderNodeMixShader", (0, .11), (1, k("ShaderNodeBsdfTransparent").outputs[0]), (2, em)).outputs[0]))
            for side in (-1, 1):
                n, L = 24, 150.0
                v = [(0, 0, 0)] + [(side * L, 6 * math.cos(2 * math.pi * i / n), 6 * math.sin(2 * math.pi * i / n)) for i in range(n)]
                me = bpy.data.meshes.new("sinar")
                me.from_pydata(v, [], [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)])
                b = add(me, "sinar", m)
                b.parent, b.visible_shadow = pivot, False
            self.anim.append(lambda t, p=pivot: setattr(p, "rotation_euler", (0, 0, .7 * t + .6)))

    def landing(self, damaged):
        """Dermaga barat: tangga beton, rel trem, pagar besi, derek, kotak tali, pelampung."""
        for i in range(70):
            p = slope_point(.46 + .52 * i / 69, 3.0)
            self.box((1.1, 2.4, .5), (p.x, p.y, p.z + .15), "stone")
        for y in (-1.2, 0.0):
            pts = [slope_point(.44 + .52 * i / 16, y) + Vector((0, 0, .35)) for i in range(17)]
            for a, b in zip(pts, pts[1:]):
                self.rod(a, b, .09, "iron")
        rng = np.random.default_rng(7)
        posts = [slope_point(.50 + .46 * i / 22, 4.6) for i in range(23)]
        tops = []
        for i, p in enumerate(posts):
            bend = Vector((0, 0, 1.25))
            if damaged and 9 <= i <= 17:
                bend = Vector((rng.uniform(-.9, .3), rng.uniform(.2, 1.1), rng.uniform(.15, .8)))
            self.rod(p, p + bend, .07, "iron")
            tops.append(p + bend)
        for i, (a, b) in enumerate(zip(tops, tops[1:])):
            if not (damaged and i in (11, 14)):
                self.rod(a, b, .055, "iron")
        base = slope_point(.88, -5.0)                           # derek
        self.box((4.5, 4.5, .8), (base.x, base.y, base.z + .2), "stone")
        self.rod(base, base + Vector((0, 0, 6)), .28, "iron")
        self.rod(base + Vector((0, 0, 5.6)), base + Vector((-6.5, -1.5, 7.2)), .18, "iron")
        self.rod(base + Vector((-6.5, -1.5, 7.2)), base + Vector((-6.5, -1.5, 3.0)), .035, "rope")
        box = slope_point(.74, -4.4)
        if damaged:
            for _ in range(26):                                 # tali berserakan
                p = box + Vector((rng.uniform(-9, 5), rng.uniform(-2.5, 3), 0))
                p.z = float(height(math.pi, -p.x / float(outline(np.array(math.pi))))) + .35
                q = p + Vector((rng.uniform(-2.5, 2.5), rng.uniform(-1.5, 1.5), rng.uniform(-.4, .3)))
                self.rod(p, q, .09, "rope")
            stone = slope_point(.69, -.6)
            o = self.box((3.0, 2.2, 1.5), (stone.x, stone.y, stone.z + .7), "stone")
            o.rotation_euler = (.25, -.4, .6)
        else:
            self.box((1.5, 2.0, 1.0), (box.x, box.y, box.z + .6), "wood")
        hook = slope_point(.72, 4.6) + Vector((0, 0, .85))
        if damaged:
            for y in (-.5, .5):                                 # hanya tali putus yang tersisa
                self.rod(hook + Vector((0, y, .2)), hook + Vector((.2, y * 1.4, -.7)), .045, "rope")
        else:
            n = 20
            pts = [hook + Vector((0, .55 * math.cos(2 * math.pi * i / n), .55 * math.sin(2 * math.pi * i / n))) for i in range(n + 1)]
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                self.rod(a, b, .13, "white" if (i // 5) % 2 else "red")

    def birds(self):
        rng = np.random.default_rng(12)
        for _ in range(46):
            root = self.empty((0, 0, 0))
            for side in (-1, 1):
                self.mesh([(0, 0, 0), (-.25, side * .95, .22), (-.55, 0, 0)], [[0, 1, 2]], "white", parent=root)
            r, a, z, w = rng.uniform(30, 95), rng.uniform(0, 6.28), rng.uniform(20, 70), rng.uniform(.09, .22)

            def fly(t, o=root, r=r, a=a, z=z, w=w):
                th = a + w * t
                o.location = (r * math.cos(th), r * math.sin(th), z + 2 * math.sin(1.7 * t + a))
                o.rotation_euler = (.4 * math.sin(6 * t + a), 0, th + math.pi / 2)
            self.anim.append(fly)

    def bigwave(self, w):
        """Dinding air yang naik ke dermaga: {from, to, height}. Berhenti sebelum mencapai orang."""
        nx, ny = 160, 220
        xs, ys = np.linspace(-26, 22, nx), np.linspace(-55, 55, ny)
        X, Y = np.meshgrid(xs, ys)
        m, k = material("ombak")
        att = k("ShaderNodeAttribute", attribute_name="buih").outputs["Fac"]
        noise = k("ShaderNodeTexNoise", ("Vector", k("ShaderNodeNewGeometry").outputs["Position"]), ("Scale", .5), ("Detail", 10), ("Roughness", .7)).outputs[0]
        foam = k.math("MINIMUM", k.math("MULTIPLY", att, k.ramp(noise, .36, .62, .1, 1.8)), 1.0)
        col = k("ShaderNodeMix", (0, foam), (6, (.006, .035, .042, 1)), (7, (.72, .78, .80, 1)), data_type="RGBA").outputs[2]
        bump = k("ShaderNodeBump", ("Height", noise), ("Strength", .8), ("Distance", 1.4)).outputs[0]
        b = k("ShaderNodeBsdfPrincipled", ("Base Color", col), ("Roughness", k.ramp(foam, 0, 1, .08, .9)), ("Normal", bump))
        self.fogged(k, b.outputs[0], *self.span)
        o = add(grid_mesh("ombak", np.stack([X, Y, X * 0 - 6], -1), np.zeros((ny, nx, 2))), "ombak", m)
        o.data.attributes.new("buih", "FLOAT", "POINT")
        dur = self.s["duration"]

        def move(t):
            p = sp.smooth(t / dur)
            x0 = w["from"] + (w["to"] - w["from"]) * p
            hgt = w["height"] * (.25 + .75 * p) * (.78 + .44 * sea.fbm(Y * .07 + t * .25, Y * .03, 4, 8))
            prof = np.where(X < 0, np.exp(-(X / 13.0) ** 2), np.exp(-(X / 5.0) ** 2))
            z = hgt * prof * np.exp(-(Y / 52.0) ** 6) - 1.5
            crest = np.clip((z / np.maximum(hgt, 1) - .74) / .22, 0, 1)
            lean = crest * 5.0 * p
            co = np.stack([x0 + X + lean, Y, z + (sea.fbm(X * .25 + t, Y * .25, 4, 4) - .47) * 2.4 * prof], -1)
            o.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
            o.data.attributes["buih"].data.foreach_set("value", (crest + .05 * prof).astype(np.float32).ravel())
            o.data.update()
        self.anim.append(move)

    def waves(self, t, at):
        X, Y = self.wx.astype(np.float32), self.wy.astype(np.float32)
        z, dx, dy, j = self.heights(X, Y, t, self.gap)
        foam = np.clip((j - .34) * 2.2, 0, .7)
        if not hasattr(self, "dist"):
            th = np.arctan2(Y, X)
            self.dist = (np.hypot(X, Y) - outline(th), th)
        d, th = self.dist
        surge = .5 + .5 * np.sin(1.7 * t - 7 * th) * np.sin(1.1 * t + 3 * th)
        near = np.exp(-np.maximum(d, 0) / (3.0 + 5.0 * surge))
        foam = np.maximum(foam, near * (.55 + .45 * surge))
        z = z + np.exp(-(np.maximum(d, 0) / 7.0) ** 2) * (surge - .4) * self.s.get("surge", 2.2)
        z = np.where(d < -6.0, np.minimum(z, 0.5), z)
        me = self.sea.data
        me.vertices.foreach_set("co", np.stack([X + dx, Y + dy, z], -1).astype(np.float32).ravel())
        me.attributes["buih"].data.foreach_set("value", foam.astype(np.float32).ravel())
        me.update()
        self.phase.default_value = t * .55

    def update(self, t):
        if not self.s.get("room"):
            return super().update(t)
        c = sp.camera_at(self.s, t)
        for f in self.anim:
            f(t)
        aim(self.cam, Vector((c["x"], c["y"], c["z"])), Vector((c["tx"], c["ty"], c["tz"])))

    # --- ruang dalam ------------------------------------------------------------------------------------------------
    def bulb(self, at, energy, col=(1, .62, .3), size=.12, flicker=False):
        lamp = bpy.data.lights.new("lampu", "POINT")
        lamp.energy, lamp.color, lamp.shadow_soft_size = energy, col, size
        o = add(lamp, "lampu")
        o.location = at
        if flicker:
            self.anim.append(lambda t, d=lamp, e=energy: setattr(d, "energy", e * (1 + .07 * math.sin(11 * t) + .05 * math.sin(23 * t))))

    def shell(self):
        """Ruang 6 x 5 m, sisi kamera (-Y) terbuka."""
        self.box((8, 7, .1), (0, 0, -.05), "floor")
        for i in range(-13, 14):
            self.box((.02, 7, .004), (i * .3, 0, .004), "dark")
        self.box((8, .2, 3.4), (0, 2.6, 1.7), "plaster")
        for x in (-4, 4):
            self.box((.2, 7, 3.4), (x, 0, 1.7), "plaster")
        self.box((8, 7, .1), (0, 0, 3.45), "plaster")

    def window(self, x):
        self.box((1.25, .1, 1.45), (x, 2.48, 1.75), "wood")
        self.box((1.05, .1, 1.25), (x, 2.45, 1.75), "slate")
        self.box((.06, .1, 1.25), (x, 2.40, 1.75), "wood")
        self.box((1.05, .1, .06), (x, 2.40, 1.75), "wood")

    def table(self, at, w=2.0, d=1.1, h=.78):
        x, y = at
        self.box((w, d, .08), (x, y, h), "wood")
        for dx in (-w / 2 + .1, w / 2 - .1):
            for dy in (-d / 2 + .1, d / 2 - .1):
                self.box((.09, .09, h), (x + dx, y + dy, h / 2), "wood")

    def chair(self, at, heading):
        root = self.empty((*at, 0), heading)
        self.box((.5, .5, .06), (0, 0, .46), "wood", root)
        for dx in (-.21, .21):
            for dy in (-.21, .21):
                self.box((.05, .05, .46), (dx, dy, .23), "wood", root)
            self.box((.05, .05, .6), (dx, .22, .76), "wood", root)
        self.box((.5, .04, .18), (0, .22, .98), "wood", root)

    def clock(self, at):
        x, y, z = at
        self.rod((x, y, z), (x, y - .08, z), .27, "wood", n=32)
        self.rod((x, y - .08, z), (x, y - .095, z), .22, "paper", n=32)
        for k in range(12):
            a = 2 * math.pi * k / 12
            self.box((.015, .006, .035), (x + .18 * math.sin(a), y - .1, z + .18 * math.cos(a)), "dark").rotation_euler = (0, a, 0)
        self.rod((x, y - .11, z), (x - .10, y - .11, z + .06), .012, "dark")
        self.rod((x, y - .11, z), (x + .02, y - .11, z + .17), .008, "dark")

    def peg_coat(self, x, mat="coat", sway=.015):
        self.rod((x, 2.5, 2.05), (x, 2.3, 2.08), .025, "iron")
        root = self.empty((x, 2.33, 2.05))
        prof = ((0, .06), (-.12, .22), (-.45, .24), (-.85, .30), (-1.15, .33))
        n = 40
        v = []
        for k, (z, r) in enumerate(prof):
            for i in range(n):
                a = 2 * math.pi * i / n
                fold = 1 + .10 * math.sin(7 * a + k) * (k / 4)
                v.append((r * math.cos(a) * fold, r * .45 * math.sin(a) * fold, z))
        f = [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i] for k in range(len(prof) - 1) for i in range(n)]
        self.mesh(v, f, mat, parent=root, smooth=True)
        for side in (-1, 1):
            self.rod((side * .19, 0, -.18), (side * .32, 0, -.86), .075, mat, root)
        self.anim.append(lambda t, o=root, s=sway: setattr(o, "rotation_euler", (0, s * math.sin(2.1 * t), 0)))

    def oil_lamp(self, at, energy=40):
        x, y, z = at
        self.rod((x, y, z), (x, y, z + .05), .11, "brass", n=20)
        self.ball(.09, (x, y, z + .12), "brass", parent=None, n=10)
        self.ball(.035, (x, y, z + .25), "glow", scale=(1, 1, 2.0), n=8)
        for k in range(4):
            a = math.pi / 4 + math.pi / 2 * k
            self.rod((x + .07 * math.cos(a), y + .07 * math.sin(a), z + .16), (x + .04 * math.cos(a), y + .04 * math.sin(a), z + .40), .006, "brass")
        self.bulb((x, y - .02, z + .34), energy, flicker=True)

    def room_kitchen(self):
        self.shell()
        self.window(-1.7)
        self.table((0, .6))
        self.chair((-.6, -.2), 180)
        self.chair((.7, 1.45), 0)
        for x in (-.5, .15, .65):
            self.rod((x, .6, .82), (x, .6, .835), .15, "white", n=24)
        self.rod((.35, .35, .82), (.35, .35, .94), .055, "white")
        self.clock((.5, 2.5, 2.35))
        self.peg_coat(2.2)
        self.box((.9, .6, .9), (-3.2, 2.0, .45), "iron")
        self.rod((-3.2, 2.1, .9), (-3.2, 2.1, 3.4), .09, "iron")
        self.oil_lamp((-.15, .8, .82), 55)
        self.bulb((-1.7, 2.1, 1.9), 35, (.55, .68, 1), .5)
        self.bulb((2.5, -1.5, 2.6), 45, (.8, .82, .9), .8)

    def doorway(self, x, y, open_at=1.0, seconds=3.5):
        for dx in (-.72, .72):
            self.box((.18, .25, 2.6), (x + dx, y, 1.3), "wood")
        self.box((1.62, .25, .2), (x, y, 2.65), "wood")
        hinge = self.empty((x - .63, y, 0))
        self.box((1.26, .08, 2.52), (.63, 0, 1.27), "wood", hinge)
        for z in (.5, 1.3, 2.1):
            self.box((1.2, .04, .1), (.63, -.06, z), "dark", hinge)
        self.ball(.04, (1.1, -.08, 1.2), "brass", parent=hinge, n=8)
        self.anim.append(lambda t, o=hinge: setattr(o, "rotation_euler", (0, 0, math.radians(82) * sp.smooth((t - open_at) / seconds))))

    def room_entry(self):
        """Dilihat dari luar: dinding dengan pintu yang dibuka seorang pria (dari belakang), di dalam gelap."""
        self.box((14, 10, .1), (0, 0, -.05), "stone")
        for x in (-4.0, 4.0):
            self.box((6.4, .4, 5), (x, 0, 2.5), "wall")
        self.box((1.6, .4, 2.3), (0, 0, 3.9), "wall")
        self.box((8, .2, 3.2), (0, 3.4, 1.6), "plaster")
        self.table((.35, 2.2), 1.1, .7)
        self.clock((-.25, 3.28, 2.0))
        self.chair((-.55, 2.1), 200)
        self.doorway(0, 0, 2.0, 4.0)
        man = self.empty((.98, -1.1, 0), 105)
        self.figure(man, "coat")
        self.bulb((.3, 2.6, 2.4), 25, (.5, .62, .9), .4)
        self.bulb((-3, -3.5, 3.5), 240, (.72, .8, 1), 1.0)

    def room_coat(self):
        self.shell()
        self.box((1.9, .12, 2.7), (-1.5, 2.46, 1.35), "glow" if False else "slate")
        for dx in (-.95, .95):
            self.box((.16, .2, 2.75), (-1.5 + dx, 2.42, 1.37), "wood")
        leaf = self.empty((-2.4, 2.42, 0), -68)
        self.box((1.7, .08, 2.6), (.85, 0, 1.3), "wood", leaf)
        self.peg_coat(.75, sway=.06)
        self.box((.5, .06, .1), (.75, 2.47, 2.1), "wood")
        for x in (.35, 1.75, 2.35):
            self.rod((x, 2.5, 2.05), (x, 2.3, 2.08), .025, "iron")
        man = self.empty((-1.5, 2.0, 0), 90)
        self.figure(man, "dark")
        self.anim.append(lambda t, o=man: setattr(o, "location", (-1.5 - .05 * t, 1.2 + .11 * t, 0)))
        self.bulb((-1.9, 2.1, 2.3), 45, (.55, .68, 1), .3)
        self.bulb((2.4, -.6, 2.5), 80, (1, .66, .36), .5, flicker=True)

    def room_desk(self):
        self.shell()
        self.window(1.6)
        self.table((0, .4), 2.2, 1.3)
        for side in (-1, 1):                                    # buku terbuka: garis-garis, tanpa tulisan terbaca
            self.box((.40, .56, .035), (side * .205, .25, .845), "paper")
            for k in range(11):
                self.box((.30 - .05 * ((k * side) % 3 == 0), .008, .002), (side * .21, .47 - .044 * k, .865), "dark")
        self.box((.86, .6, .02), (0, .25, .825), "red")
        self.rod((.55, .15, .83), (.80, .42, .83), .008, "dark")
        self.rod((-.72, .55, .82), (-.72, .55, .90), .05, "slate")
        self.oil_lamp((.70, .65, .82), 28)
        self.chair((0, -.75), 180)
        self.bulb((1.6, 2.0, 1.9), 30, (.5, .65, 1), .4)

    def room_slate(self):
        self.shell()
        self.window(-1.4)
        self.table((0, .4), 2.2, 1.3)
        self.box((.86, .62, .04), (0, .3, .845), "wood")
        self.box((.76, .52, .01), (0, .3, .871), "slate")
        rng = np.random.default_rng(3)
        strokes = []
        for row in range(6):
            x = -.32
            while x < .30 - .06 * (row % 3):
                w = rng.uniform(.025, .075)
                o = self.box((w, .012, .003), (x + w / 2, .50 - .075 * row, .878), "chalk")
                strokes.append(o)
                x += w + .022
        hand = self.empty((0, 0, 0))
        self.rod((0, 0, .02), (.02, -.01, .09), .008, "chalk", hand)
        self.ball(.05, (.03, -.04, .09), "skin", scale=(1, 1.2, .7), parent=hand, n=10)
        self.rod((.04, -.06, .09), (.30, -.42, .40), .028, "coat", hand)
        # baris terakhir ditulis: kapur tumbuh halus dari kiri ke kanan (tanpa loncatan antar-frame)
        dur = self.s["duration"]
        low = min(o.location.y for o in strokes)
        row = [(o, o.location.x, float(np.ptp([v.co.x for v in o.data.vertices]))) for o in strokes if abs(o.location.y - low) < .01]
        x0, x1 = row[0][1] - row[0][2] / 2, row[-1][1] + row[-1][2] / 2

        def write(t):
            tip = x0 + (x1 - x0) * min(1.0, t / (dur * .95))
            for o, x, w in row:
                k = min(1.0, max(.001, (tip - (x - w / 2)) / w))
                o.scale.x = k
                o.location.x = x - w / 2 * (1 - k)
            hand.location = (tip, low + .004 * math.sin(9 * t), .87)
        self.anim.append(write)
        self.oil_lamp((.82, .7, .82), 22)
        self.bulb((-1.4, 2.0, 1.9), 60, (.75, .82, 1), .4)

    def room_lamp(self):
        """Ruang lampu: lensa bertingkat yang berputar, penjaga dari belakang."""
        self.rod((0, 0, -.1), (0, 0, 0), 3.2, "iron", n=48)
        self.rod((0, 0, 0), (0, 0, .75), .55, "iron", n=32)
        m, k = material("kaca")
        k("ShaderNodeOutputMaterial", (0, k("ShaderNodeBsdfGlass", ("Color", (.86, .95, .92, 1)), ("Roughness", .03), ("IOR", 1.45)).outputs[0]))
        lens = self.empty((0, 0, 0))
        for i in range(17):
            z = .85 + i * .095
            r = .62 * math.sqrt(max(.18, 1 - ((z - 1.6) / 1.0) ** 2))
            bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.032, major_segments=96, location=(0, 0, z))
            o = bpy.context.object
            o.data.materials.append(m)
            o.parent = lens
        for j in range(8):
            a = 2 * math.pi * j / 8
            self.rod((.66 * math.cos(a), .66 * math.sin(a), .8), (.66 * math.cos(a), .66 * math.sin(a), 2.45), .018, "brass", lens)
        self.anim.append(lambda t, o=lens: setattr(o, "rotation_euler", (0, 0, .35 * t)))
        self.ball(.13, (0, 0, 1.6), "glow", n=12)
        self.bulb((0, 0, 1.6), 90, (1, .68, .34), .15, flicker=True)
        for j in range(12):
            a = 2 * math.pi * (j + .5) / 12
            if math.sin(a) > -.6:
                self.rod((3.0 * math.cos(a), 3.0 * math.sin(a), 0), (3.0 * math.cos(a), 3.0 * math.sin(a), 3.4), .06, "iron")
        man = self.empty((1.05, -.45, 0), 155)
        self.figure(man, "coat", arm=True)
        self.bulb((-2.5, -2.5, 2.8), 60, (.45, .6, 1), .8)
