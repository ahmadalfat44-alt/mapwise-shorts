# SPDX-License-Identifier: GPL-3.0-or-later
"""Adegan darat Arktik buatan kode (template `arctic`), meter: tenda, orang bermantel bulu, anak, beruang, kereta anjing,
perangkap, jejak, rumah kayu, koran beterbangan, dan garis pantai. Semuanya rekonstruksi; tidak ada orang atau tempat tertentu."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import person
import polar
import scene_spec as sp
import ships
from render import add, aim, grid_mesh, material
from sea import fbm

COLORS = {"parka": ((.21, .115, .052), .95), "parka2": ((.07, .13, .16), .9), "trousers": ((.035, .027, .02), .9), "mukluk": ((.11, .075, .045), .9),
          "skin": ((.30, .14, .085), .6), "ruff": ((.42, .36, .29), 1.0), "bear": ((.72, .66, .50), .9), "dog": ((.09, .07, .055), .95),
          "dog2": ((.30, .26, .22), .95), "nose": ((.012, .01, .01), .4), "wood": ((.11, .062, .03), .75), "canvas": ((.36, .31, .22), .85),
          "rope": ((.045, .038, .028), .9), "steel": ((.09, .085, .08), .45), "roof": ((.028, .025, .024), .8), "window": ((.02, .022, .028), .1),
          "paper": ((.84, .76, .57), .85), "ink": ((.10, .085, .065), .9)}


def shape(name, parts, mat, voxel):
    """Gabungan bola lonjong [(pusat, jari-jari xyz)] yang dilebur jadi satu permukaan halus."""
    V, F, n = [], [], 0
    t, u = np.meshgrid(np.linspace(0, 2 * np.pi, 17)[:-1], np.linspace(-np.pi / 2, np.pi / 2, 11))
    ball = np.stack([np.cos(u) * np.cos(t), np.cos(u) * np.sin(t), np.sin(u)], -1).reshape(-1, 3)
    faces = [[j * 16 + i, j * 16 + (i + 1) % 16, (j + 1) * 16 + (i + 1) % 16, (j + 1) * 16 + i] for j in range(10) for i in range(16)]
    for c, r in parts:
        V.append(ball * r + c)
        F += [[k + n for k in f] for f in faces]
        n += len(ball)
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.vstack(V).tolist(), [], F)
    o = add(me, name, mat)
    md = o.modifiers.new("lebur", "REMESH")
    md.mode, md.voxel_size, md.use_smooth_shade = "VOXEL", voxel, True
    return o


def chain(a, b, r0, r1, n=6):
    a, b = np.array(a, float), np.array(b, float)
    return [(a + (b - a) * u, [r0 + (r1 - r0) * u] * 3) for u in np.linspace(0, 1, n)]


class Arctic(polar.Polar):
    def paints(self):
        out = {}
        for name, (col, rough) in COLORS.items():
            m, k = material(name)
            co = k("ShaderNodeTexCoord").outputs["Object"]
            big = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", 7), ("Detail", 6)).outputs[0]
            lo, hi = (.93, 1.05) if name in ("bear", "paper") else (.72, 1.22)
            c = k("ShaderNodeMix", (0, k.ramp(big, .3, .7)), (6, (*[x * lo for x in col], 1)), (7, (*[min(x * hi, 1) for x in col], 1)), data_type="RGBA").outputs[2]
            fur = name in ("parka", "ruff", "bear", "dog", "dog2")
            nz = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", 55 if fur else 14), ("Detail", 4)).outputs[0]
            bump = k("ShaderNodeBump", ("Height", nz), ("Strength", .8 if fur else .4), ("Distance", .03 if fur else .012)).outputs[0]
            b = k("ShaderNodeBsdfPrincipled", ("Base Color", c), ("Roughness", rough), ("Metallic", .7 if name == "steel" else 0), ("Normal", bump))
            sh = b.outputs[0]
            if name == "canvas" and self.s.get("lamp"):          # tenda diterangi lampu dari dalam
                em = k("ShaderNodeEmission", (0, (1.0, .50, .17, 1)), (1, k.ramp(big, .2, .8, self.s["lamp"] * .55, self.s["lamp"])))
                sh = k("ShaderNodeAddShader", (0, sh), (1, em.outputs[0])).outputs[0]
            self.fogged(k, sh, *self.span)
            out[name] = m
        return out

    # --- tanah, air ----------------------------------------------------------------------------------------------------
    def ground(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        r = np.hypot(x, y)
        z = (fbm(x / 40, y / 40, 3, 2) - .5) * 1.6 * np.clip(r / 25, .12, 1) + (fbm(x / 6 + y / 25, y / 14, 4, 5) - .5) * .22
        far = np.clip((r - 500) / 2500, 0, 1)
        z = z + 120 * far * fbm(x / 1500 + 3, y / 1500, 5, 7) ** 1.7
        shore = self.s.get("shore")
        if shore is not None:                                   # di balik garis pantai tanah turun ke bawah air
            edge = shore + (fbm(x / 18, x / 55 + 9, 4, 8) - .5) * 9
            d = np.clip((y - edge) / 2.5, 0, 1)
            z = z * (1 - d) - 1.1 * d
        for px, py, depth, rx, ry, ang in self.dents:
            if x.ndim:
                q = np.hypot(((x - px) * math.cos(ang) + (y - py) * math.sin(ang)) / rx, (-(x - px) * math.sin(ang) + (y - py) * math.cos(ang)) / ry)
                z = z - depth * np.exp(-q ** 4) + depth * .3 * np.exp(-((q - 1.4) / .3) ** 2)
        return z

    def water(self):
        m, k = material("air")
        co = k("ShaderNodeNewGeometry").outputs["Position"]
        n = k("ShaderNodeTexNoise", ("Vector", k("ShaderNodeMapping", ("Vector", co), ("Scale", (.6, 1.8, 1))).outputs[0]), ("Scale", .9), ("Detail", 7)).outputs[0]
        bump = k("ShaderNodeBump", ("Height", n), ("Strength", .25), ("Distance", .25)).outputs[0]
        b = k("ShaderNodeBsdfPrincipled", ("Base Color", (.006, .022, .032, 1)), ("Roughness", .1), ("IOR", 1.33), ("Normal", bump))
        self.fogged(k, b.outputs[0], *self.span)
        x, y = np.meshgrid(np.linspace(-9000, 9000, 40), np.linspace(self.s["shore"] - 8, 12000, 40))
        add(grid_mesh("air", np.stack([x, y, np.full_like(x, -.35)], -1), np.zeros((40, 40, 2))), "air", m)
        r = np.random.default_rng(6)                            # bongkah es mengapung
        p = ships.Parts()
        for _ in range(self.s.get("floes", 260)):
            d = r.uniform(0, 1) ** 2 * 500 + 3
            cx, cy, s = r.uniform(-1, 1) * (30 + d), self.s["shore"] + 4 + d, r.uniform(.4, 2.6) * (1 + d / 250)
            t = np.sort(r.uniform(0, 6.283, 7))
            ring = np.c_[cx + np.cos(t) * s, cy + np.sin(t) * s * r.uniform(.5, 1), np.full(7, -.35)]
            top = ring * [1, 1, 0] + [0, 0, -.35 + s * r.uniform(.06, .16)]
            p.put(np.vstack([ring, top]), [[i, (i + 1) % 7, 7 + (i + 1) % 7, 7 + i] for i in range(7)] + [list(range(7, 14))], "ice")
        self.paint["ice"] = self.snowmat("es")
        self.solid(p)

    # --- benda ---------------------------------------------------------------------------------------------------------
    def place(self, obj, at, heading=0.0, z=None):
        obj.location = (at[0], at[1], float(self.ground(at[0], at[1])) if z is None else z)
        obj.rotation_euler = (0, 0, -math.radians(heading))
        return obj

    def group(self, at, heading):
        e = add(None, "kelompok")
        return self.place(e, at, heading)

    def stage(self, kind):
        s = self.s
        self.dents, self.actors, self.movers, self.papers = [], [], [], []
        items = s["items"]
        for it in items:
            if it["kind"] == "tracks":                          # jejak sepatu dari titik a ke b
                a, b = np.array(it["from"], float), np.array(it["to"], float)
                n = int(np.linalg.norm(b - a) / .55)
                side = np.array([(b - a)[1], -(b - a)[0]]) / np.linalg.norm(b - a) * .13
                ang = math.atan2(-(b - a)[0], (b - a)[1])
                for i in range(n):
                    p = a + (b - a) * i / n + side * (1 if i % 2 else -1)
                    self.dents.append((p[0], p[1], .09, .09, .17, ang))
        q = np.linspace(-1, 1, 760)
        ax = 26 * q + 5000 * np.sign(q) * np.abs(q) ** 8
        self.lay(ax, ax + 8)
        if s.get("shore") is not None:
            self.water()
        for it in items:
            k = it["kind"]
            if k == "tent":
                self.tent(it)
            elif k in ("person", "child"):
                self.human(it, .62 if k == "child" else .93)
            elif k in ("bear", "cub"):
                self.animal(it, "bear", .62 if k == "cub" else 1.0)
            elif k == "sled":
                self.sled(it)
            elif k == "trap":
                self.trap(it)
            elif k == "cabin":
                self.cabin(it)
            elif k == "wood_pile":
                self.place(self.solid(self.logs(14, 1.1)), it["at"], it.get("heading", 0))
            elif k == "papers":
                self.newspapers(it)
        self.snowfall()

    def tent(self, it):
        p, w, L, wall, ridge = ships.Parts(), 1.35, 1.7, .85, 1.95
        prof = [(-w, 0), (-w * .96, wall), (0, ridge), (w * .96, wall), (w, 0)]
        ys = np.linspace(-L, L, 9)
        for side in range(4):
            (x0, z0), (x1, z1) = prof[side], prof[side + 1]
            u = np.linspace(0, 1, 7)
            co = np.array([[[x0 + (x1 - x0) * a, y, z0 + (z1 - z0) * a - .05 * math.sin(math.pi * a) * math.sin(math.pi * (y + L) / (2 * L))] for a in u] for y in ys])
            p.grid(co, "canvas")
        back = [[x, -L, z] for x, z in prof]
        p.put(back, [[0, 1, 2, 3, 4]], "canvas")
        for k in (-1, 1):                                       # tirai depan terbuka
            p.put([[k * w, L, 0], [k * w * .96, L, wall], [0, L, ridge], [k * w * .55, L + .25, wall * .8], [k * w * .72, L + .45, 0]], [[0, 1, 2, 3, 4]], "canvas")
            for y in (-L, L):
                p.rod([k * w * .96, y, wall], [k * (w + 1.0), y * 1.35, 0], .012, "rope", n=4)
        for y in (-L, L):
            p.rod([0, y, 0], [0, y, ridge + .12], .035, "wood")
        p.rod([0, -L, ridge], [0, L, ridge], .03, "wood")
        o = self.solid(p)
        for f in o.data.polygons:
            f.use_smooth = False
        self.place(o, it["at"], it.get("heading", 0), float(self.ground(*it["at"])) - .03)
        if self.s.get("lamp"):
            lamp = bpy.data.lights.new("lampu", "POINT")
            lamp.color, lamp.energy, lamp.shadow_soft_size = (1, .52, .2), 40 * self.s["lamp"], .15
            add(lamp, "lampu").location = (it["at"][0], it["at"][1], float(self.ground(*it["at"])) + .9)

    def logs(self, n, length):
        p, r = ships.Parts(), np.random.default_rng(12)
        for i in range(n):
            a = np.array([r.uniform(-.14, .14), r.uniform(-.1, .1), r.uniform(0, .2)])
            d = np.array([length / 2, r.uniform(-.09, .09), r.uniform(-.05, .05)])
            p.rod(a - d, a + d, r.uniform(.022, .045), "wood", n=7)
        return p

    def human(self, it, scale):
        root = self.group(it["at"], it.get("heading", 0))
        root.scale = (scale,) * 3
        base, th = np.array(root.location), math.radians(it.get("heading", 0))
        R = np.array([[math.cos(th), math.sin(th)], [-math.sin(th), math.cos(th)]])

        def ground(x, y):
            wx, wy = R @ (np.array([x, y]) * scale) + base[:2]
            return (float(self.ground(wx, wy)) - base[2]) / scale

        coat = "parka2" if it.get("coat") == 2 else "parka"
        mats = {"suit": self.paint[coat], "dark": self.paint["mukluk"], "boot": self.paint["mukluk"], "mask": self.paint["skin"]}
        h = person.Person(ground, mats, gear=False)
        h.obj.parent = root
        head, hip = h.head_of("eye.L"), h.head_of("root")[2]
        face = h.rest[(abs(h.rest[:, 0]) < .03) & (abs(h.rest[:, 2] - head[2]) < .03), 1].max()
        t, u = np.meshgrid(np.linspace(0, 2 * np.pi, 25), np.linspace(-1.1, np.pi / 2, 12))     # tudung, terbuka di depan
        dome = np.stack([np.cos(u) * np.cos(t) * .165, np.cos(u) * np.sin(t) * .175, np.sin(u) * .19], -1)
        dome[..., 1] = np.minimum(dome[..., 1], .085)
        h.part("tudung", grid_mesh("tudung", dome, np.zeros((*t.shape, 2))), self.paint[coat], "head", (0, face - .11, head[2] + .0))
        a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 33), np.linspace(0, 2 * np.pi, 9))        # pinggiran bulu
        rr = .122 + .036 * np.cos(b)
        h.part("bulu", grid_mesh("bulu", np.stack([rr * np.cos(a), .036 * np.sin(b), rr * np.sin(a) * 1.12], -1), np.zeros((*a.shape, 2))), self.paint["ruff"], "head", (0, face - .02, head[2] - .01))
        t, u = np.meshgrid(np.linspace(0, 2 * np.pi, 33), np.linspace(0, 1, 8))                 # bagian bawah parka
        rad = .205 + .085 * u + .006 * np.sin(t * 9) * u
        z = hip + .20 - u * (.20 + hip * .40)
        h.part("rok", grid_mesh("rok", np.stack([np.cos(t) * rad, np.sin(t) * rad * .78, z - hip], -1), np.zeros((*t.shape, 2))), self.paint[coat], "root", (0, -.01, hip))
        for name, z0, r0 in (("keliman", hip + .20 - (.20 + hip * .40) + .02, .29), ):          # pinggiran bulu di keliman
            a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 41), np.linspace(0, 2 * np.pi, 9))
            rr = r0 + .03 * np.cos(b)
            h.part(name, grid_mesh(name, np.stack([rr * np.cos(a), rr * np.sin(a) * .79, .042 * np.sin(b)], -1), np.zeros((*a.shape, 2))), self.paint["ruff"], "root", (0, -.01, z0))
        for o, _, _ in h.parts:
            o.parent = root
        act = it.get("action", "stand")
        if act == "aim":
            p = ships.Parts()
            p.rod([0, -.20, -.02], [0, .22, 0], .035, "wood", .025)
            p.rod([0, .2, .005], [0, .92, .02], .016, "steel")
            self.solid(p)
            gun = bpy.context.scene.collection.objects[-1]
            gun.parent, gun.location = root, (.09, .22, hip + .42)
            stick = ships.Parts()
            for dx, dy in ((-.22, .1), (.2, .12), (0, -.18)):
                stick.rod([.08, .70, hip + .38], [.08 + dx, .70 + dy, ground(.08 + dx, .70 + dy)], .02, "wood", n=6)
            o = self.solid(stick)
            o.parent = root
        if act == "carry":
            o = self.solid(self.logs(9, .9))
            o.parent, o.location = root, (0, .36, hip + .07)
        self.actors.append((h, root, act, it.get("start", 0.0)))

    def animal(self, it, kind, size):
        """Beruang atau anjing: badan lebur plus empat kaki yang berayun. Dipakai dari jauh."""
        root = self.group(it["at"], it.get("heading", 0))
        root.scale = (size,) * 3
        bear = kind == "bear"
        mat = self.paint["bear" if bear else it.get("coat", "dog")]
        if bear:
            body = [((0, -.45, .98), (.42, .62, .45)), ((0, .08, .97), (.37, .6, .39)), ((0, .48, 1.02), (.34, .42, .38))]
            body += chain((0, .72, 1.05), (0, 1.12, 1.02), .23, .16) + [((0, 1.30, 1.03), (.155, .19, .15))] + chain((0, 1.36, .99), (0, 1.55, .95), .095, .065, 4)
            body += [((k * .11, 1.23, 1.17), (.045, .03, .055)) for k in (-1, 1)]
            hips, leg, voxel = [(k * .27, y, .86) for k in (-1, 1) for y in (-.55, .50)], (.19, .11, .86), .045
            nose = ((0, 1.60, .95), (.045, .04, .038))
        else:
            body = [((0, -.18, .50), (.13, .27, .15)), ((0, .14, .52), (.15, .24, .18))] + chain((0, .30, .58), (0, .46, .70), .10, .08, 4)
            body += [((0, .52, .72), (.085, .10, .08))] + chain((0, .58, .70), (0, .68, .69), .048, .03, 3) + chain((0, -.40, .56), (0, -.50, .84), .06, .03, 5)
            body += [((k * .05, .48, .82), (.022, .018, .05)) for k in (-1, 1)]
            hips, leg, voxel = [(k * .09, y, .46) for k in (-1, 1) for y in (-.28, .24)], (.065, .038, .46), .02
            nose = ((0, .70, .70), (.024, .022, .02))
        parts = [shape(kind, body, mat, voxel), shape("hidung", [nose], self.paint["nose"], voxel / 3)]
        legs = []
        for x, y, z in hips:
            o = shape("kaki", chain((0, 0, .05), (0, .02, -z + leg[1]), leg[0], leg[1], 9) + [((0, .06, -z + leg[1] * .7), (leg[1] * 1.1, leg[1] * 1.6, leg[1] * .75))], mat, voxel)
            o.location = (x, y, z)
            legs.append(o)
        for o in parts + legs:
            o.parent = root
        start = np.array(root.location)
        self.movers.append((root, legs, start, it.get("heading", 0), it.get("walk", 0.0), 2.4 if bear else 7.5, it.get("look", 0.0)))
        return root

    def sled(self, it):
        """Lima anjing berpasangan dan kereta kayu berisi muatan, bergerak searah heading."""
        at, th, v = np.array(it["at"], float), math.radians(it.get("heading", 0)), it.get("walk", .4)
        fwd, side = np.array([math.sin(th), math.cos(th)]), np.array([math.cos(th), -math.sin(th)])
        spots = [(5.6, 0), (4.4, -.45), (4.4, .45), (3.1, -.45), (3.1, .45)]
        for i, (d, x) in enumerate(spots[:it.get("dogs", 5)]):
            self.animal({"at": list(at + fwd * d + side * x), "heading": it.get("heading", 0), "walk": v, "coat": "dog2" if i % 2 else "dog"}, "dog", 1.0)
        p = ships.Parts()
        for k in (-1, 1):
            p.rod([k * .34, -1.2, .06], [k * .34, 1.0, .06], .035, "wood")
            p.rod([k * .34, 1.0, .06], [k * .22, 1.45, .34], .035, "wood")
            for y in (-1.0, -.2, .6):
                p.rod([k * .34, y, .06], [k * .34, y, .36], .03, "wood")
            p.rod([k * .34, -1.15, .36], [k * .34, -1.3, 1.05], .03, "wood")
        p.rod([-.34, -1.3, 1.05], [.34, -1.3, 1.05], .03, "wood")
        p.box(0, -.1, .36, .76, 2.0, .06, "wood")
        for y, a, b, c, m in ((.55, .62, .55, .35, "canvas"), (-.1, .66, .6, .45, "parka"), (-.7, .55, .5, .3, "canvas")):
            p.box(0, y, .42, a, b, c, m, top=(.78, .8))
        p.rod([0, 1.45, .34], [0, 5.9, .5], .012, "rope", n=4)
        o = self.solid(p)
        self.place(o, it["at"], it.get("heading", 0))
        self.movers.append((o, [], np.array(o.location), it.get("heading", 0), v, 0, 0))

    def trap(self, it):
        """Perangkap rahang baja berantai, setengah tertutup salju."""
        p = ships.Parts()
        t = np.linspace(0, np.pi, 14)
        for k in (-1, 1):
            arc = np.stack([np.cos(t) * .17, k * np.sin(t) * .13, .02 + np.sin(t) * .075], -1)
            for a, b in zip(arc, arc[1:]):
                p.rod(a, b, .011, "steel", n=6)
            for q in arc[2:-2]:
                p.rod(q, q + [0, -k * .012, .045], .007, "steel", .001, n=5)
        p.rod([-.2, 0, .02], [.2, 0, .02], .014, "steel")
        p.rod([0, 0, .02], [0, 0, .045], .07, "steel", n=14)
        for i in range(16):
            c = np.array([.22 + i * .048, .03 * math.sin(i * .9), .016])
            a = np.arange(9) * math.pi / 4
            link = c + np.stack([np.cos(a) * .032, np.sin(a) * .018 * (i % 2), np.sin(a) * .018 * (1 - i % 2)], -1)
            for u, w in zip(link, link[1:]):
                p.rod(u, w, .006, "steel", n=4)
        p.rod([1.0, 0, -.1], [1.02, 0, .32], .03, "wood")
        self.place(self.solid(p), it["at"], it.get("heading", 0), float(self.ground(*it["at"])) + .015)

    def cabin(self, it):
        p, w, L, h = ships.Parts(), it.get("w", 2.4), it.get("l", 3.2), 2.4
        p.box(0, 0, 0, w * 2, L * 2, h, "wood")
        for z in np.arange(.2, h, .24):
            for k in (-1, 1):
                p.rod([k * w, -L, z], [k * w, L, z], .06, "wood", n=6)
        for y in (-L, L):
            p.put([[-w, y, h], [w, y, h], [0, y, h + 1.3]], [[0, 1, 2]], "wood")
        for k in (-1, 1):
            p.put([[k * (w + .3), -L - .3, h - .15], [k * (w + .3), L + .3, h - .15], [0, L + .3, h + 1.4], [0, -L - .3, h + 1.4]], [[0, 1, 2, 3]], "roof")
            for y in (-L * .5, L * .5):
                p.box(k * w, y, 1.0, .12, .8, .8, "window")
        p.box(1.0, L * .3, h + .6, .4, .4, 1.3, "roof")
        o = self.solid(p)
        for f in o.data.polygons:
            f.use_smooth = False
        self.place(o, it["at"], it.get("heading", 0), float(self.ground(*it["at"])) - .12)

    def newspapers(self, it):
        """Lembaran koran jatuh dan berputar di sekitar titik `at`. Tanpa tulisan asli, hanya garis."""
        r = np.random.default_rng(17)
        sheets = [self.sheet(r, bend) for bend in (.9, -.6, 1.5)]              # tiga lengkungan berbeda
        for i in range(it.get("count", 46)):
            o = sheets[i % 3] if i < 3 else add(sheets[i % 3].data.copy(), "koran")
            start = np.array([it["at"][0] + r.normal(0, 1.5), it["at"][1] + r.normal(0, 1.2), r.uniform(1.6, 7.0)])
            self.papers.append((o, start, r.uniform(.28, .6), r.uniform(0, 6.3, 3), r.uniform(.6, 2.2, 3) * r.choice([-1, 1], 3)))

    def sheet(self, r, bend):
        """Satu lembar koran melengkung: kertas krem, judul, lalu baris tulisan tipis yang panjangnya tidak rata."""
        def z(x, y):
            return bend * (x * x - .015) * .9 + .02 * math.sin(7 * y + bend)
        p = ships.Parts()
        x, y = np.meshgrid(np.linspace(-.21, .21, 13), np.linspace(-.29, .29, 9))
        p.grid(np.stack([x, y, np.vectorize(z)(x, y)], -1), "paper")

        def line(x0, x1, yy, h):
            u = np.linspace(x0, x1, max(2, int((x1 - x0) / .03) + 1))
            for side in (.0012, -.0012):                                       # terbaca dari dua sisi
                p.grid(np.stack([np.stack([u, 0 * u + yy + k, [z(a, yy + k) + side for a in u]], -1) for k in (-h / 2, h / 2)]), "ink")
        line(-.17, .17, .245, .022)
        line(-.12, .12, .212, .008)
        for x0 in (-.185, -.058, .069):                                        # tiga kolom
            yy = .18
            while yy > -.26:
                end = r.uniform(.05, .075) if r.uniform() < .18 else r.uniform(.104, .116)
                line(x0, x0 + end, yy, .0035)
                yy -= .0125 if r.uniform() > .07 else .028
        return self.solid(p)

    # --- per frame -----------------------------------------------------------------------------------------------------
    def update(self, t):
        c = sp.camera_at(self.s, t)
        for h, root, act, start in self.actors:
            h.pose(t + start, act)
        for root, legs, base, heading, v, rate, look in self.movers:
            th = math.radians(heading)
            x, y = base[0] + math.sin(th) * v * t, base[1] + math.cos(th) * v * t
            root.location = (x, y, float(self.ground(x, y)))
            root.rotation_euler = (0, 0, -th - look * math.sin(.5 * t))
            for i, o in enumerate(legs):
                o.rotation_euler = (.34 * math.sin(rate * t + (0, math.pi, math.pi * .5, math.pi * 1.5)[i]) if v else 0, 0, 0)
        for o, start, fall, ph, w in self.papers:
            z = start[2] - fall * t
            g = float(self.ground(start[0], start[1])) + .02
            flying = min(max((z - g) / .8, 0), 1)
            o.location = (start[0] + .35 * math.sin(ph[0] + t * w[0] * .7) * flying, start[1] + .25 * math.cos(ph[1] + t * .9) * flying, max(z, g))
            o.rotation_euler = ((ph[0] + w[0] * t) * flying, (ph[1] + w[1] * t) * flying, ph[2] + w[2] * t * flying * .4)
        pos, to = Vector((c["x"], c["y"], c["z"])), Vector((c["tx"], c["ty"], c["tz"]))
        pos.z = max(pos.z, float(self.ground(pos.x, pos.y)) + .2)
        aim(self.cam, pos, to)
        dof = self.s.get("fstop")
        if dof:
            self.cam.data.dof.use_dof, self.cam.data.dof.aperture_fstop = True, dof
            self.cam.data.dof.focus_distance = (to - pos).length
        o = np.array(pos) * [1, 1, 0] + [0, 0, 1.9]
        p = (self.mp + self.wind * t - o) % self.box - self.box / 2 + o
        size = np.clip((np.linalg.norm(p - np.array(pos), axis=1) - 1.5) / 3, 0, 1)
        self.mote.hide_render = pos.z > 25 or bool(self.s.get("calm"))
        self.mote.data.vertices.foreach_set("co", (p[:, None] + self.octa * size[:, None, None]).astype(np.float32).ravel())
        self.mote.data.update()
