# SPDX-License-Identifier: GPL-3.0-or-later
"""Adegan kapal Joyita (template `sea`, scene `joyita`) dan potongan ruang mesin (template `engine`), meter.

Haluan +Y, sisi kiri kapal -X. Semuanya rekonstruksi buatan kode, bukan rekaman dan bukan gambar teknik."""
import math

import bpy
import numpy as np
from mathutils import Vector

import scene_spec as sp
import sea
import ships
from render import Nodes, add, aim, grid_mesh, material

EXTRA = (("white", (.55, .57, .55), .5), ("raft", (.42, .24, .07), .85), ("leather", (.022, .014, .010), .35),
         ("bandage", (.55, .53, .48), .9), ("coral", (.23, .16, .10), .9), ("sand", (.52, .43, .28), .95))


class Joyita(sea.Sea):
    def paints(self):
        out = super().paints()
        for name, col, rough in EXTRA:
            m, k = material(name)
            co = k("ShaderNodeTexCoord").outputs["Object"]
            big = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", 1.3), ("Detail", 7)).outputs[0]
            lo = .8 if name in ("white", "bandage") else .55
            c = k("ShaderNodeMix", (0, k.ramp(big, .32, .7)), (6, (*[x * lo for x in col], 1)), (7, (*[x * 1.15 for x in col], 1)), data_type="RGBA").outputs[2]
            if name == "white":                                                   # lumut dan noda dekat garis air
                z = k("ShaderNodeSeparateXYZ", (0, co)).outputs[2]
                f = k.math("MULTIPLY", k.ramp(z, .55, -.05), k.ramp(big, .3, .6))
                c = k("ShaderNodeMix", (0, f), (6, c), (7, (.09, .085, .05, 1)), data_type="RGBA").outputs[2]
            bump = k("ShaderNodeBump", ("Height", big), ("Strength", .5), ("Distance", .06)).outputs[0]
            b = k("ShaderNodeBsdfPrincipled", ("Base Color", c), ("Roughness", rough), ("Normal", bump))
            self.fogged(k, b.outputs[0], *self.span)
            out[name] = m
        return out

    def body(self, parts, name="benda"):
        co, faces, mats = parts.mesh()
        me = bpy.data.meshes.new(name)
        me.from_pydata(co.tolist(), [], faces)
        names = list(dict.fromkeys(mats))
        for n in names:
            me.materials.append(self.paint[n])
        me.polygons.foreach_set("material_index", np.array([names.index(m) for m in mats], np.int32))
        me.set_sharp_from_angle(angle=math.radians(38))
        return add(me, name)

    def glow(self, color, strength):
        m, k = material("lampu")
        self.fogged(k, k("ShaderNodeEmission", (0, (*color, 1)), (1, strength)).outputs[0], *self.span)
        return m

    def stage(self, kind):
        s = self.s
        self.L, self.floating, self.flap, self.other = 21, [], None, None
        boat = s.get("boat")                                  # None: tidak ada kapal Joyita di adegan ini
        if boat is not False:
            self.ship(ships.joyita(s.get("damaged", False)), 0)
            self.main = self.movers.pop()[0]
        else:
            self.hull, self.main = ships.joyita()[1], None
        self.water(calm=True)
        if self.main and s.get("damaged"):
            self.awning()
        if self.main and s.get("bag"):
            self.bag()
        if self.main and s.get("lights"):
            self.lights()
        for i, (x, y, h) in enumerate(s.get("rafts", [])):
            self.drifting(self.body(ships.carley()[0], "rakit"), x, y, h, i)
        if s.get("dinghy"):
            x, y, h = s["dinghy"]
            self.drifting(self.body(ships.dinghy()[0], "sekoci"), x, y, h, 7)
        if s.get("merchant"):
            self.other = self.body(ships.freighter()[0], "kapal-dagang")
        if s.get("reef"):
            self.reef(*s["reef"])

    def drifting(self, o, x, y, heading, i):
        self.floating.append((o, x, y, math.radians(heading), i))

    def awning(self):
        """Kanvas penutup darurat di atas rumah geladak, berkibar pelan."""
        x, y = np.meshgrid(np.linspace(-1.75, 1.75, 22), np.linspace(-4.6, -1.4, 20))
        self.sheet = np.stack([x, y, 0 * x + 4.0], -1)
        me = grid_mesh("terpal", self.sheet, np.zeros((*x.shape, 2)))
        self.flap = add(me, "terpal", self.paint["canvas"])
        self.flap.parent = self.main
        p = ships.Parts()
        for px in (-1.7, 1.7):
            for py in (-4.6, -1.4):
                p.rod([px, py, 2.8], [px, py, 4.05], .04, "wood", n=6)
        self.body(p, "tiang-terpal").parent = self.main

    def bag(self):
        """Tas dokter, stetoskop, dan perban di geladak depan (tanpa darah terlihat)."""
        p, r = ships.Parts(), np.random.default_rng(3)
        d = .63
        p.box(0, 0, d, .5, .28, .22, "leather", top=(.9, .55))
        p.box(0, 0, d + .22, .44, .06, .03, "slats")
        for k in (-1, 1):
            p.rod([k * .08, 0, d + .24], [k * .05, 0, d + .33], .012, "leather", n=6)
        p.rod([-.05, 0, d + .33], [.05, 0, d + .33], .012, "leather", n=6)
        t = np.linspace(0, 1, 40)
        line = np.stack([.45 + .22 * np.sin(t * 7), -.15 + .5 * t, d + .015 + 0 * t], -1)
        for a, b in zip(line, line[1:]):
            p.rod(a, b, .012, "black", n=6)
        p.rod(line[0], line[0] + [0, 0, .03], .045, "slats", n=12)
        for _ in range(9):
            a = np.array([-.55 + r.uniform(-.2, .2), r.uniform(-.25, .25), d + .012])
            v = np.array([r.uniform(-.2, .2), r.uniform(-.2, .2), 0])
            p.rod(a, a + v, .022, "bandage", n=4)
        o = self.body(p, "tas")
        y = 8.0                                               # geladak depan lebih tinggi
        o.parent, o.location = self.main, (.6, y, float(self.hull.deck(y / self.L + .5)) - .65 - d + .01)

    def lights(self):
        warm = self.glow((1.0, .62, .24), self.s["lights"])
        p = []
        for x in (-1.73, 1.73):
            for y in np.arange(-6.2, .2, 1.25):
                p.append(((x, y, 1.95), (.02, .55, .48), warm))
        for x in (-.85, 0, .85):
            p.append(((x, 2.43, 2.4), (.52, .02, .47), warm))
        p.append(((0, 3.0, 9.2), (.14, .14, .14), self.glow((1, .9, .7), 14)))
        p.append(((-1.55, 1.4, 3.1), (.1, .12, .12), self.glow((1, .03, .02), 14)))
        p.append(((1.55, 1.4, 3.1), (.1, .12, .12), self.glow((.03, 1, .25), 14)))
        for loc, size, mat in p:
            q = ships.Parts()
            q.box(0, 0, -size[2] / 2, *size, "white")
            o = self.body(q, "nyala")
            o.data.materials[0] = mat
            o.parent, o.location = self.main, loc
        for loc, power in (((-2.4, -2.5, 2.2), 60), ((2.4, -2.5, 2.2), 60), ((0, 3.6, 2.6), 45)):
            lamp = bpy.data.lights.new("lampu", "POINT")
            lamp.color, lamp.energy, lamp.shadow_soft_size = (1, .6, .25), power, .25
            o = add(lamp, "lampu")
            o.parent, o.location = self.main, loc

    def reef(self, cx, cy, radius):
        """Gosong karang: batu menyembul di air dangkal berwarna toska."""
        n = 260
        x, y = np.meshgrid(np.linspace(-1.35, 1.35, n) * radius, np.linspace(-1.35, 1.35, n) * radius)
        r = np.hypot(x, y) / radius + (sea.fbm(x / 11, y / 11, 4, 3) - .5) * .7
        rock = sea.fbm(x / 2.3, y / 2.3, 5, 6)
        z = -.7 + np.clip(1.15 - r, 0, 1) ** .5 * .55 + np.clip(rock - .52, 0, 1) * 3.2 * np.clip((1.05 - r) * 3, 0, 1)
        add(grid_mesh("karang", np.stack([x + cx, y + cy, z], -1), np.zeros((n, n, 2))), "karang", self.paint["coral"])
        m, k = material("dangkal")                              # lapisan air dangkal: toska, tembus pandang
        co = k("ShaderNodeNewGeometry").outputs["Position"]
        a = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", .22), ("Detail", 8), ("Roughness", .65)).outputs[0]
        d = k("ShaderNodeVectorMath", (0, co), (1, (cx, cy, 0)), operation="DISTANCE").outputs["Value"]
        fade = k("ShaderNodeMapRange", (0, k.math("ADD", d, k.math("MULTIPLY", k.math("SUBTRACT", a, .5), radius))),
                 (1, radius * .8), (2, radius * 1.3), (3, .72), (4, 0)).outputs[0]
        col = k("ShaderNodeMix", (0, k.ramp(a, .38, .66)), (6, (.015, .16, .17, 1)), (7, (.10, .42, .37, 1)), data_type="RGBA").outputs[2]
        b = k("ShaderNodeBsdfPrincipled", ("Base Color", col), ("Roughness", .15))
        mix = k("ShaderNodeMixShader", (0, fade), (1, k("ShaderNodeBsdfTransparent").outputs[0]), (2, b.outputs[0]))
        self.fogged(k, mix.outputs[0], *self.span)
        add(grid_mesh("dangkal", np.stack([x + cx, y + cy, 0 * x + .09], -1), np.zeros((n, n, 2))), "dangkal", m)

    def update(self, t):
        super().update(t)
        s = self.s
        at = s.get("speed", 0) * t
        if self.main:
            q = np.linspace(-.42, .42, 9) * self.L
            h = self.heights(np.zeros(9), q + at, t)[0]
            w = 2 * math.pi * t / 7.0
            self.main.location = (0, at + s.get("aground_y", 0), float(h.mean()) * .8 - s.get("sink", 0) + .05 * math.sin(w))
            self.main.rotation_euler = (float(np.polyfit(q, h, 1)[0]) * .7 + .008 * math.sin(w + 1), s.get("list", 0) + s.get("roll", .02) * math.sin(w), 0)
        if self.flap:
            x, y = self.sheet[..., 0], self.sheet[..., 1]
            loose = np.clip((-1.4 - y) / 3.2, 0, 1)
            co = self.sheet.copy()
            co[..., 2] += .16 * np.sin(2.4 * y + 5.2 * t + .9 * x) * loose - .18 * loose * (x / 1.75) ** 2
            self.flap.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
            self.flap.data.update()
        for o, x, y, heading, i in self.floating:
            px, py = x + s.get("flow", [0, 0])[0] * t, y + s.get("flow", [0, 0])[1] * t
            z = float(self.heights(np.array([px]), np.array([py]), t)[0][0])
            o.location = (px, py, z + .03 * math.sin(1.7 * t + i))
            o.rotation_euler = (.05 * math.sin(1.3 * t + i), .06 * math.sin(1.1 * t + 2 * i), -heading + .12 * math.sin(.25 * t + i))
        if self.other:
            x, y, vx, vy = s["merchant"]
            self.other.location = (x + vx * t, y + vy * t, -.2)
            self.other.rotation_euler = (0, 0, math.atan2(-vx, vy))


class Engine:
    """Potongan ruang mesin kayu: pipa pendingin keropos menyemburkan air, air naik melewati lantai."""

    def __init__(self, s, cam, sun, world):
        self.s, self.cam = s, cam
        cam.data.lens, cam.data.clip_start = s.get("lens", 30), .05
        sun.data.energy = 0
        w = Nodes(world.node_tree)
        w("ShaderNodeOutputWorld", (0, w("ShaderNodeBackground", (0, (.004, .007, .010, 1)), (1, 1)).outputs[0]))
        paint = self.paints()
        p, r = ships.Parts(), np.random.default_rng(4)
        for x in np.arange(-3.0, 3.01, .34):                    # papan lambung dan sekat belakang
            p.box(x, 3.15 + r.uniform(-.01, .01), -.8, .32, .12, 3.6, "wood")
        for k in (-1, 1):
            for z in np.arange(-.8, 2.8, .26):
                lean = .55 * max(0, 1 - (z + .8) / 1.6) ** 2
                p.box(k * (3.05 - lean), .2, z, .12, 6.0, .24, "wood")
            for y in np.arange(-2.4, 3.1, 1.1):
                pts = [(k * (2.95 - .55 * max(0, 1 - (z + .8) / 1.6) ** 2), y, z) for z in np.linspace(-.8, 2.8, 9)]
                for a, b in zip(pts, pts[1:]):
                    p.rod(a, b, .075, "rib", n=6)
        for y in np.arange(-2.4, 3.1, 1.1):
            p.box(0, y, 2.72, 6.2, .16, .2, "rib")
        p.box(0, .2, -.95, 6.4, 6.4, .15, "rib")                # dasar kapal
        for x in np.arange(-2.3, 2.31, .14):                    # lantai kisi
            for y0, y1 in ((-2.6, -.9),) if abs(x) < 1.0 else ((-2.6, 3.0),):
                p.box(x, (y0 + y1) / 2, -.04, .09, y1 - y0, .04, "iron")
        for y in np.arange(-2.6, 3.01, .8):
            p.box(0, y, -.1, 4.7, .07, .06, "iron")
        for x in (-.0,):                                        # mesin diesel
            p.box(x, 1.2, -.6, 1.15, 2.3, .95, "engine", top=(.9, .95))
            p.box(x, 1.2, .35, .75, 2.0, .42, "engine", top=(.85, .97))
            for i in range(6):
                y = .38 + i * .33
                p.rod([x, y, .7], [x, y, 1.02], .12, "engine", n=12)
                p.rod([x, y, 1.02], [x, y, 1.09], .07, "iron", n=8)
                p.rod([x + .1, y, .9], [x + .55, y, 1.05], .045, "rust", n=8)
            p.rod([x + .55, .3, 1.05], [x + .55, 2.2, 1.05], .08, "rust", n=12)
            p.rod([x, -.12, .05], [x, .06, .05], .52, "iron", n=28)         # roda gila
            p.rod([x, -.2, .05], [x, -.12, .05], .12, "iron", n=12)
        self.leak = np.array(s.get("leak", [-1.45, .25, .62]))
        lx, ly, lz = self.leak
        for a, b, rad, mat in (((lx, -2.6, lz), (lx, ly - .09, lz), .085, "rust"), ((lx, ly + .09, lz), (lx, 2.4, lz), .085, "rust"),
                               ((lx, ly - .09, lz), (lx, ly + .09, lz), .062, "black"), ((lx, 2.4, lz), (-.55, 2.1, .55), .085, "rust"),
                               ((lx, -1.6, lz), (lx, -1.6, -.7), .07, "rust"), ((2.2, -2.6, 1.5), (2.2, 3.0, 1.5), .06, "rust"),
                               ((2.45, -2.6, 1.75), (2.45, 3.0, 1.75), .04, "iron")):
            p.rod(a, b, rad, mat, n=16)
        for y in (-1.6, -.6, 1.4):
            p.rod([lx, y - .05, lz], [lx, y + .05, lz], .12, "iron", n=16)
        for x, y in ((1.7, 1.9), (2.1, 2.4), (-2.1, 2.3)):      # drum dan peti
            p.rod([x, y, 0], [x, y, .9], .3, "rust", n=20)
        p.box(1.8, .2, 0, .7, .9, .5, "wood")
        co, faces, mats = p.mesh()
        me = bpy.data.meshes.new("ruang-mesin")
        me.from_pydata(co.tolist(), [], faces)
        names = list(dict.fromkeys(mats))
        for n in names:
            me.materials.append(paint[n])
        me.polygons.foreach_set("material_index", np.array([names.index(m) for m in mats], np.int32))
        me.set_sharp_from_angle(angle=math.radians(38))
        add(me, "ruang-mesin")
        for loc, color, power, size in (((-.4, -.8, 2.35), (1, .66, .32), 75, .12), ((1.9, 2.2, 2.0), (1, .55, .22), 30, .1),
                                        ((-2.0, -2.8, 1.4), (.35, .55, 1.0), 18, .6)):
            lamp = bpy.data.lights.new("lampu", "AREA")
            lamp.color, lamp.energy, lamp.size = color, power, max(size, .25)
            o = add(lamp, "lampu")
            o.location = loc
            aim(o, Vector(loc), Vector((0, .6, 0)))
        m, k = material("genangan")                             # air keruh yang naik
        co_ = k("ShaderNodeTexCoord").outputs["Object"]
        noise = k("ShaderNodeTexNoise", ("Vector", co_), ("Scale", 2.2), ("Detail", 4), noise_dimensions="4D")
        self.phase = noise.inputs["W"]
        bump = k("ShaderNodeBump", ("Height", noise.outputs[0]), ("Strength", .35), ("Distance", .12)).outputs[0]
        b = k("ShaderNodeBsdfPrincipled", ("Base Color", (.012, .035, .032, 1)), ("Roughness", .04), ("IOR", 1.33), ("Normal", bump))
        k("ShaderNodeOutputMaterial", (0, b.outputs[0]))
        x, y = np.meshgrid(np.linspace(-3.1, 3.1, 2), np.linspace(-3.0, 3.1, 2))
        self.flood = add(grid_mesh("genangan", np.stack([x, y, 0 * x], -1), np.zeros((2, 2, 2))), "genangan", m)
        n = 2600                                                # semburan: butir air mengikuti lintasan parabola
        self.phase0 = r.uniform(0, 1, n)
        self.vel = np.array([1.5, -.45, .75]) + r.normal(0, [.22, .2, .24], (n, 3))
        rad = r.uniform(.006, .017, n)[:, None, None]
        self.octa = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)[None] * rad
        f = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
        me = bpy.data.meshes.new("semburan")
        me.from_pydata(np.zeros((n * 6, 3)).tolist(), [], (f[None] + np.arange(n)[:, None, None] * 6).reshape(-1, 3).tolist())
        m, k = material("butir")
        b = k("ShaderNodeBsdfPrincipled", ("Base Color", (.5, .7, .72, 1)), ("Roughness", .1), ("Emission Color", (.3, .45, .5, 1)), ("Emission Strength", .35))
        k("ShaderNodeOutputMaterial", (0, b.outputs[0]))
        self.jet = add(me, "semburan", m)

    def paints(self):
        out = {}
        for name, col, rough, metal in (("wood", (.11, .058, .028), .7, 0), ("rib", (.065, .034, .017), .7, 0), ("iron", (.07, .07, .072), .45, .8),
                                        ("engine", (.035, .075, .06), .4, .5), ("rust", (.17, .065, .022), .65, .45), ("black", (.008, .006, .005), .8, 0)):
            m, k = material(name)
            co = k("ShaderNodeTexCoord").outputs["Object"]
            big = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", 3.0), ("Detail", 9), ("Roughness", .65)).outputs[0]
            c = k("ShaderNodeMix", (0, k.ramp(big, .34, .68)), (6, (*[x * .5 for x in col], 1)), (7, (*[x * 1.35 for x in col], 1)), data_type="RGBA").outputs[2]
            if name in ("engine", "iron", "rust"):
                spot = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", 6.0), ("Detail", 8)).outputs[0]
                c = k("ShaderNodeMix", (0, k.ramp(spot, .55, .66, 0, .9)), (6, c), (7, (.24, .09, .025, 1)), data_type="RGBA").outputs[2]
            bump = k("ShaderNodeBump", ("Height", big), ("Strength", .6), ("Distance", .02)).outputs[0]
            b = k("ShaderNodeBsdfPrincipled", ("Base Color", c), ("Roughness", rough), ("Metallic", metal), ("Normal", bump))
            k("ShaderNodeOutputMaterial", (0, b.outputs[0]))
            out[name] = m
        return out

    def update(self, t):
        c = sp.camera_at(self.s, t)
        a, b = self.s.get("water", [-.35, .28])
        level = a + (b - a) * sp.smooth(t / self.s["duration"])
        self.flood.location.z = level
        self.flood.rotation_euler = (*self.s.get("tilt", [0, 0]), 0)     # kapal miring: lantai tergenang bertahap, bukan sekaligus
        self.phase.default_value = t * .9
        tau = np.mod(self.phase0 * .8 + t, .8)[:, None]
        p = self.leak + self.vel * tau + np.array([0, 0, -4.9]) * tau ** 2
        size = np.where(p[:, 2] < level, 0, 1)[:, None, None]
        self.jet.data.vertices.foreach_set("co", (p[:, None] + self.octa * size).astype(np.float32).ravel())
        self.jet.data.update()
        aim(self.cam, Vector((c["x"], c["y"], c["z"])), Vector((c["tx"], c["ty"], c["tz"])))
