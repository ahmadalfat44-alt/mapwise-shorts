# SPDX-License-Identifier: GPL-3.0-or-later
"""Adegan dataran es buatan kode: pesawat terbang rendah lalu semua memutih, dan bangkai pesawat di salju. Meter, rekonstruksi."""
import math

import bpy
import numpy as np
from mathutils import Euler, Vector

import plane
import scene_spec as sp
from render import add, aim, grid_mesh, material
from sea import Sea, fbm


class Polar(Sea):
    def __init__(self, s, cam, sun, world):
        self.fogs, self.hazes, self.thin = [], [], []
        self.flight = s["scene"] == "flight"
        super().__init__(s, cam, sun, world)

    def fogged(self, k, shader, near, far, most=.95):
        super().fogged(k, shader, near, far, 1.0)
        self.hazes += [n for n in k.t.nodes if n.type == "EMISSION" and n.outputs[0].links and n.outputs[0].links[0].to_socket.identifier.endswith("001")]
        self.fogs += [n for n in k.t.nodes if n.type == "MAP_RANGE" and n.interpolation_type == "SMOOTHSTEP"]

    @property
    def span(self):
        return tuple(self.s.get("clear", (300, 14000)))

    def paints(self):
        out = {}
        for name, col, rough, metal in (("navy", (.012, .026, .062), .36, 0), ("burnt", (.014, .028, .060), .5, 0), ("inside", (.10, .115, .075), .7, 0),
                                        ("glass", (.012, .016, .02), .08, 0), ("black", (.014, .014, .015), .55, 0), ("metal", (.42, .43, .44), .38, .85)):
            m, k = material(name)
            co = k("ShaderNodeTexCoord").outputs["Object"]
            big = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", .8), ("Detail", 7), ("Roughness", .6)).outputs[0]
            c = k("ShaderNodeMix", (0, k.ramp(big, .3, .7)), (6, (*[x * .7 for x in col], 1)), (7, (*[x * 1.5 for x in col], 1)), data_type="RGBA").outputs[2]
            h = k.math("MULTIPLY", big, .02)
            if name in ("navy", "burnt"):                          # sambungan pelat tiap sekitar satu meter
                y = k("ShaderNodeSeparateXYZ", (0, co))
                for ax, gap in ((0, 1.35), (1, 1.05)):
                    w = k.math("PINGPONG", y.outputs[ax], gap / 2)
                    seam = k.ramp(w, .022, 0)
                    h = k.math("SUBTRACT", h, k.math("MULTIPLY", seam, .012))
                    c = k("ShaderNodeMix", (0, k.math("MULTIPLY", seam, .5)), (6, c), (7, (.004, .006, .01, 1)), data_type="RGBA").outputs[2]
                streak = k("ShaderNodeTexNoise", ("Vector", k("ShaderNodeMapping", ("Vector", co), ("Scale", (2.2, .22, 2.2))).outputs[0]), ("Scale", 1.0), ("Detail", 6)).outputs[0]
                c = k("ShaderNodeMix", (0, k.ramp(streak, .52, .75, 0, .45)), (6, c), (7, (.09, .10, .115, 1)), data_type="RGBA").outputs[2]
            if name in ("burnt", "inside"):
                soot = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", .33), ("Detail", 7), ("Roughness", .65)).outputs[0]
                c = k("ShaderNodeMix", (0, k.ramp(soot, .47, .60, 0, .93)), (6, c), (7, (.008, .007, .007, 1)), data_type="RGBA").outputs[2]
            nrm = k("ShaderNodeBump", ("Height", h), ("Strength", .7), ("Distance", 1)).outputs[0]
            b = k("ShaderNodeBsdfPrincipled", ("Base Color", c), ("Roughness", rough), ("Metallic", metal), ("Normal", nrm)).outputs[0]
            if not self.flight and name != "inside":                # salju menempel di sisi yang menghadap ke atas
                g = k("ShaderNodeNewGeometry")
                up = k("ShaderNodeSeparateXYZ", (0, g.outputs["Normal"])).outputs[2]
                nz = k("ShaderNodeTexNoise", ("Vector", g.outputs["Position"]), ("Scale", 1.3), ("Detail", 8), ("Roughness", .65)).outputs[0]
                f = k.ramp(k.math("ADD", up, k.math("MULTIPLY", k.math("SUBTRACT", nz, .5), 1.5)), .72, .92)
                snow = k("ShaderNodeBsdfDiffuse", (0, (.84, .87, .92, 1)))
                b = k("ShaderNodeMixShader", (0, f), (1, b), (2, snow.outputs[0])).outputs[0]
            self.fogged(k, b, *self.span)
            out[name] = m
        return out

    def stage(self, kind):
        self.L = 24
        s = self.s
        if self.flight:
            self.lay(np.r_[np.linspace(-9000, -420, 60)[:-1], np.arange(-420, 420, 2.6), np.linspace(420, 9000, 60)[1:]],
                     np.r_[np.linspace(-9000, -500, 60)[:-1], np.arange(-500, 1500, 2.6), np.linspace(1500, 14000, 80)[1:]])
            self.body = self.solid(plane.whole())
            self.props = [self.disc(k) for k in (-1, 1)]
        else:
            q = np.linspace(-1, 1, 1100)
            ax = 34 * q + 9000 * np.sign(q) * np.abs(q) ** 8
            self.lay(ax, ax)
            for p, at, rot in plane.wreck():
                o = self.solid(p)
                o.location, o.rotation_euler = Vector(at), Euler(rot)
        self.snowfall()

    def solid(self, p):
        co, faces, mats = p.mesh()
        me = bpy.data.meshes.new("pesawat")
        me.from_pydata(co.tolist(), [], faces)
        names = list(dict.fromkeys(mats))
        for n in names:
            me.materials.append(self.paint[n])
        me.polygons.foreach_set("material_index", np.array([names.index(m) for m in mats], np.int32))
        me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
        me.set_sharp_from_angle(angle=math.radians(35))
        return add(me, "pesawat")

    def disc(self, k):
        """Baling-baling berputar: piringan tipis tembus pandang."""
        t, r = np.meshgrid(np.linspace(0, 2 * np.pi, 49), np.linspace(.2, 2.35, 6))
        m, n = material("baling")
        co = n("ShaderNodeTexCoord").outputs["Object"]
        x = n("ShaderNodeSeparateXYZ", (0, co))
        ang = n.math("ARCTAN2", x.outputs[2], x.outputs[0])
        f = n.math("POWER", n.math("ABSOLUTE", n("ShaderNodeMath", (0, n.math("MULTIPLY", ang, 2.0)), operation="COSINE").outputs[0], 0), 5)
        f = n.math("ADD", n.math("MULTIPLY", f, .30), .10)
        f = n.math("MULTIPLY", f, 1.0)
        self.thin.append(f.node.inputs[1])                      # ikut hilang saat semuanya memutih
        b = n("ShaderNodeMixShader", (0, f), (1, n("ShaderNodeBsdfTransparent").outputs[0]), (2, n("ShaderNodeBsdfDiffuse", (0, (.03, .03, .033, 1))).outputs[0]))
        n("ShaderNodeOutputMaterial", (0, b.outputs[0]))
        o = add(grid_mesh("baling", np.stack([np.cos(t) * r, 0 * r, np.sin(t) * r], -1), np.zeros((*r.shape, 2))), "baling", m)
        o.parent, o.location, o.visible_shadow = self.body, (k * plane.KNEE, 5.95, 3.95), False
        return o

    def ground(self, x, y):
        if self.flight:
            z = (fbm(x / 900, y / 900, 3, 1) - .5) * 90 + (fbm(x / 150, y / 150, 4, 4) - .5) * 15
            ridge = np.clip(1 - np.abs(fbm(x / 260 + 5, y / 420, 4, 9) - .5) * 16, 0, 1)      # celah dan punggungan es
            return z - 6 * ridge ** 2
        r = np.hypot(x, y)
        z = (fbm(x / 70, y / 70, 3, 1) - .5) * 2.0 * np.clip(r / 30, .25, 1) + (fbm(x / 9 + y / 30, y / 22, 4, 5) - .5) * .5
        for a, b, w, h in ((1.5, -6, 3.2, .75), (-1.7, -2, 2.5, .5), (7, 6.5, 3.4, .8), (2.5, 8.5, 2.4, .5), (-9, 14, 4, .45), (-14, 8, 3, .4)):
            z = z + h * np.exp(-(((x - a) / w) ** 2 + ((y - b) / (w * 1.5)) ** 2))             # salju menumpuk di bangkai
        far = np.clip((r - 900) / 6000, 0, 1)
        return z + 180 * far * fbm(x / 2600 + 3, y / 2600, 5, 7) ** 1.6

    def lay(self, ax, ay):
        x, y = np.meshgrid(ax, ay)
        z = self.ground(x, y)
        m, k = material("salju")
        co = k("ShaderNodeNewGeometry").outputs["Position"]
        big = .05 if self.flight else .9
        a = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", big), ("Detail", 10), ("Roughness", .6)).outputs[0]
        w = k("ShaderNodeTexNoise", ("Vector", k("ShaderNodeMapping", ("Vector", co), ("Rotation", (0, 0, .5)), ("Scale", (.22, 1.5, 1))).outputs[0]), ("Scale", big * 1.4), ("Detail", 9), ("Distortion", .4)).outputs[0]
        h = k.math("ADD", k.math("MULTIPLY", a, .1 / big), k.math("MULTIPLY", w, .14 / big))
        nrm = k("ShaderNodeBump", ("Height", h), ("Strength", .6), ("Distance", 1)).outputs[0]
        c = k("ShaderNodeMix", (0, k.ramp(w, .35, .65)), (6, (.72, .80, .88, 1)), (7, (.90, .92, .95, 1)), data_type="RGBA").outputs[2]
        b = k("ShaderNodeBsdfPrincipled", ("Base Color", c), ("Roughness", .55), ("Normal", nrm))
        self.fogged(k, b.outputs[0], *self.span)
        add(grid_mesh("salju", np.stack([x, y, z], -1), np.zeros((*x.shape, 2))), "salju", m)

    def snowfall(self):
        r, n = self.rng, 700
        self.box = np.array([24., 24., 5.]) if not self.flight else np.array([30., 40., 24.])
        self.mp = r.uniform(0, 1, (n, 3)) * self.box
        self.wind = np.array(self.s.get("gust", [7, 2, -.3] if not self.flight else [0, -30, -1]), float)
        rad = r.uniform(.002, .006, n)[:, None, None] * (1 if not self.flight else 1.6)
        self.octa = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)[None] * rad
        for i, g in ((0, 1), (1, -1)):                             # memanjang searah angin, seperti kabur gerak
            self.octa[:, i] += g * self.wind * .011
        f = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
        me = bpy.data.meshes.new("serpih")
        me.from_pydata(np.zeros((n * 6, 3)).tolist(), [], (f[None] + np.arange(n)[:, None, None] * 6).reshape(-1, 3).tolist())
        m, k = material("serpih")
        self.fogged(k, k("ShaderNodeEmission", (0, (.80, .84, .90, 1)), (1, .9)).outputs[0], *self.span)
        self.mote = add(me, "serpih", m)
        self.mote.visible_shadow = False

    def update(self, t):
        c = sp.camera_at(self.s, t)
        at = self.s.get("speed", 55) * t if self.flight else 0
        if self.flight:
            bob = np.array([.5 * math.sin(.7 * t), 0, .6 * math.sin(.9 * t + 1)])
            self.body.location = Vector((bob[0], at, self.s.get("alt", 70) + bob[2]))
            self.body.rotation_euler = (.01 * math.sin(.9 * t), .035 * math.sin(.55 * t + .6), .012 * math.sin(.5 * t))
            for i, o in enumerate(self.props):
                o.rotation_euler = (0, 2.4 * t * (1 + .06 * i), 0)
            a, b = self.s.get("whiteout", [6, 9.5])
            p = sp.smooth((t - a) / (b - a))
            n0, f0 = self.span
            for n in self.fogs:                                     # jarak pandang mengecil sampai hanya putih
                n.inputs[1].default_value = n0 * (.0008 / 1) ** p if n0 else 0
                n.inputs[2].default_value = f0 * (22 / f0) ** p
            for n in self.hazes:
                n.inputs[1].default_value = 1 + 1.1 * p
            self.white.default_value = (*[v * (1 + 1.1 * p) for v in self.haze], 1)
            for v in self.thin:
                v.default_value = max(1 - 1.25 * p, 0)
            self.veil.default_value = sp.smooth((t - a) / ((b - a) * .7))
        z = self.s.get("alt", 70) if self.flight else 0
        pos = Vector((c["x"], c["y"] + at, c["z"] + z))
        if not self.flight:
            pos.z = max(pos.z, float(self.ground(np.array(pos.x), np.array(pos.y))) + .5)
        aim(self.cam, pos, Vector((c["tx"], c["ty"] + at, c["tz"] + z)))
        o = np.array(pos)
        if not self.flight:
            o = o * [1, 1, 0] + [0, 0, 1.9]
        p = (self.mp + self.wind * t + np.array([0, at, 0]) - o) % self.box - self.box / 2 + o
        self.mote.hide_render = not self.flight and pos.z > 25
        d = np.linalg.norm(p - np.array(pos), axis=1)
        size = np.clip((d - 1.5) / 3, 0, 1)                      # serpih tepat di depan lensa akan jadi coretan besar
        if self.flight:
            size = size * (1 - self.veil.default_value)
        self.mote.data.vertices.foreach_set("co", (p[:, None] + self.octa * size[:, None, None]).astype(np.float32).ravel())
        self.mote.data.update()
