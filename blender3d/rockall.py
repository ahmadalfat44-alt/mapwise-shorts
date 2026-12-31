# SPDX-License-Identifier: GPL-3.0-or-later
"""Batu karang Rockall di laut lepas (template `sea`, `scene: rockall`), buatan kode, satuan meter. Batu di titik nol.

Ukuran mengikuti angka yang dikutip (tinggi sekitar 17 m, dasar sekitar 25 x 31 m); bentuknya disederhanakan, bukan pindaian.
`items` berisi benda dengan `kind`: box, pod, barrels, plaque, flag, person, spy, helicopter, dinghy, vessel, reef."""
import math

import bpy
import numpy as np
from mathutils import Vector

import scene_spec as sp
import sea
import ships
from render import add, aim, grid_mesh, material, Nodes

HEIGHT, RX, RY = 17.0, 12.5, 15.5
LEDGE = 10.6                      # tinggi tonjolan datar di sisi +X, tempat plakat, kotak, dan kapsul
SPOT = (7.2, 0.0, LEDGE)          # titik di atas tonjolan


def radius(theta, h):
    """Jari-jari batu pada arah theta dan tinggi h (meter). Sisi barat (-X) lebih tegak daripada sisi lain."""
    theta, h = np.broadcast_arrays(np.asarray(theta, float), np.asarray(h, float))
    base = 1 / np.sqrt((np.cos(theta) / RX) ** 2 + (np.sin(theta) / RY) ** 2)
    u = np.clip(h / HEIGHT, 0, 1)
    west = np.clip(-np.cos(theta), 0, 1)
    prof = np.clip(1 - u ** (2.0 + 2.2 * west), 0, 1) ** (.62 - .25 * west)
    prof = prof * (1 - .26 * np.clip((u - .45) / .55, 0, 1) * (1 - np.clip((np.cos(theta) - .55) / .25, 0, 1)))
    cx, cy = np.cos(theta) * 3, np.sin(theta) * 3
    rough = (sea.fbm(cx + 11, cy + h * .22, 4, 3) - .47) * .34 + (sea.fbm(cx * 3 + 5, cy * 3 + h * .9, 4, 9) - .47) * .13
    r = base * prof * (1 + rough)
    east = np.clip((np.cos(theta) - .55) / .25, 0, 1)             # takik: tonjolan datar menghadap +X
    cut = np.minimum(r, 4.6 + 0 * r)
    r = np.where((h > LEDGE) & (h < LEDGE + 4.5), r * (1 - east) + cut * east, r)
    floor = np.where((h <= LEDGE) & (h > LEDGE - 2.2), np.maximum(r, 9.6), r)
    return r * (1 - east) + floor * east


class Rockall(sea.Sea):
    def stage(self, kind):
        s = self.s
        self.L, self.anim = 67, []
        self.extra = self.colors()
        items = s.get("items", [])
        self.has_rock = s.get("rock", True)
        self.water(calm=False)
        if self.has_rock:
            self.rock()
        for i, it in enumerate(items):
            getattr(self, "item_" + it["kind"])(it, i)
        self.spray()

    # --- bahan ------------------------------------------------------------------------------------------------------
    def plain(self, name, col, rough=.7, metal=0.0, emit=0.0):
        m, k = material(name)
        if emit:
            out = k("ShaderNodeEmission", (0, (*col, 1)), (1, emit)).outputs[0]
        else:
            out = k("ShaderNodeBsdfPrincipled", ("Base Color", (*col, 1)), ("Roughness", rough), ("Metallic", metal)).outputs[0]
        self.fogged(k, out, *self.span)
        return m

    def colors(self):
        return {n: self.plain(n, *v) for n, v in {
            "wood": ((.16, .085, .032), .75), "dark": ((.018, .019, .022), .8), "skin": ((.33, .18, .11), .6),
            "orange": ((.75, .16, .015), .5), "yellow": ((.80, .50, .02), .42), "blue": ((.015, .10, .36), .45),
            "red": ((.45, .012, .012), .6), "white": ((.78, .78, .76), .6), "navy": ((.006, .012, .11), .6),
            "brass": ((.55, .36, .09), .32, .9), "steel": ((.25, .27, .28), .4, .7), "green": ((.02, .14, .05), .6),
            "grey": ((.13, .16, .17), .55), "lamp": ((1.0, .55, .16), 1, 0, 3.5), "spray": ((.78, .83, .86), .9),
        }.items()}

    def rock(self):
        n_t, n_h = 560, 300
        th = np.linspace(0, 2 * np.pi, n_t)
        h = np.concatenate([np.linspace(-6, HEIGHT - 1.2, n_h - 40), np.linspace(HEIGHT - 1.19, HEIGHT, 40)])
        T, H = np.meshgrid(th, h)
        r = radius(T, H)
        r[-1] = 0
        r[:, -1] = r[:, 0]
        top = np.clip((H - 12) / 5, 0, 1)
        co = np.stack([r * np.cos(T) - 1.2 * top, r * np.sin(T), H + (sea.fbm(np.cos(T) * r * .5, np.sin(T) * r * .5, 4, 17) - .47) * 2.2 * top
                       + 2.4 * np.exp(-((r * np.cos(T) + 3.0) ** 2 + (r * np.sin(T)) ** 2) / 16) * top], -1)
        m, k = material("batu")
        g = k("ShaderNodeNewGeometry")
        pos = g.outputs["Position"]
        z = k("ShaderNodeSeparateXYZ", (0, pos)).outputs[2]
        up = k("ShaderNodeSeparateXYZ", (0, g.outputs["Normal"])).outputs[2]
        big = k("ShaderNodeTexNoise", ("Vector", pos), ("Scale", .28), ("Detail", 9), ("Roughness", .66)).outputs[0]
        streak = k("ShaderNodeTexNoise", ("Vector", k("ShaderNodeMapping", ("Vector", pos), ("Scale", (1.4, 1.4, .13))).outputs[0]),
                   ("Scale", 1.0), ("Detail", 8), ("Roughness", .68)).outputs[0]
        grain = k("ShaderNodeTexNoise", ("Vector", pos), ("Scale", 6.0), ("Detail", 5)).outputs[0]
        col = k("ShaderNodeMix", (0, k.ramp(big, .38, .66)), (6, (.045, .034, .028, 1)), (7, (.17, .135, .11, 1)), data_type="RGBA").outputs[2]
        col = k("ShaderNodeMix", (0, k.ramp(grain, .5, .72, 0, .6)), (6, col), (7, (.26, .21, .18, 1)), data_type="RGBA").outputs[2]
        guano = k.math("MULTIPLY", k.ramp(streak, .46, .62), k.ramp(z, 7.0, 15.5))
        guano = k.math("MAXIMUM", guano, k.math("MULTIPLY", k.ramp(up, .45, .85), k.ramp(z, 12.0, 14.5)))
        col = k("ShaderNodeMix", (0, guano), (6, col), (7, (.55, .55, .50, 1)), data_type="RGBA").outputs[2]
        wet = k.ramp(z, 2.8, .6)
        col = k("ShaderNodeMix", (0, wet), (6, col), (7, (.008, .012, .008, 1)), data_type="RGBA").outputs[2]
        warp = k("ShaderNodeVectorMath", (0, pos), (1, k("ShaderNodeVectorMath", (0, k("ShaderNodeTexNoise", ("Vector", pos), ("Scale", .45), ("Detail", 6)).outputs[1]), (3, 4.5), operation="SCALE").outputs[0]), operation="ADD").outputs[0]
        crack = k("ShaderNodeTexVoronoi", ("Vector", k("ShaderNodeMapping", ("Vector", warp), ("Scale", (1, 1, .3))).outputs[0]), ("Scale", .42), feature="DISTANCE_TO_EDGE").outputs[0]
        hgt = k.math("ADD", k.math("MULTIPLY", grain, .12), k.math("ADD", k.math("MULTIPLY", big, .9), k.ramp(crack, 0, .09, 0, .16)))
        nrm = k("ShaderNodeBump", ("Height", hgt), ("Strength", .85), ("Distance", .7)).outputs[0]
        b = k("ShaderNodeBsdfPrincipled", ("Base Color", col), ("Roughness", k.ramp(wet, 0, 1, .82, .22)), ("Normal", nrm))
        self.fogged(k, b.outputs[0], *self.span)
        add(grid_mesh("batu", co, np.zeros((len(h), n_t, 2))), "batu", m)

    # --- bentuk dasar -----------------------------------------------------------------------------------------------
    def mesh(self, verts, faces, mat, name="benda", parent=None, smooth=False):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
        me.polygons.foreach_set("use_smooth", np.full(len(faces), smooth))
        o = add(me, name, self.extra[mat])
        if parent:
            o.parent = parent
        return o

    def box(self, size, at, mat, parent=None):
        x, y, z = (v / 2 for v in size)
        v = [(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)]
        f = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
        o = self.mesh(v, f, mat, parent=parent)
        o.location = at
        return o

    def ball(self, r, at, mat, scale=(1, 1, 1), parent=None, n=20):
        v, f = [], []
        for i in range(n + 1):
            a = math.pi * i / n - math.pi / 2
            for j in range(2 * n):
                b = math.pi * j / n
                v.append((r * scale[0] * math.cos(a) * math.cos(b), r * scale[1] * math.cos(a) * math.sin(b), r * scale[2] * math.sin(a)))
        for i in range(n):
            for j in range(2 * n):
                k = (j + 1) % (2 * n)
                f.append([i * 2 * n + j, i * 2 * n + k, (i + 1) * 2 * n + k, (i + 1) * 2 * n + j])
        o = self.mesh(v, f, mat, parent=parent, smooth=True)
        o.location = at
        return o

    def rod(self, a, b, r, mat, parent=None, n=10):
        a, b = Vector(a), Vector(b)
        d = b - a
        u = d.orthogonal().normalized()
        w = d.normalized().cross(u)
        ring = [u * math.cos(2 * math.pi * i / n) * r + w * math.sin(2 * math.pi * i / n) * r for i in range(n)]
        v = [a + p for p in ring] + [b + p for p in ring]
        f = [[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)] + [list(range(n))[::-1], list(range(n, 2 * n))]
        return self.mesh(v, f, mat, parent=parent)

    def empty(self, at, heading=0.0):
        o = bpy.data.objects.new("pegangan", None)
        bpy.context.scene.collection.objects.link(o)
        o.location = at
        o.rotation_euler = (0, 0, math.radians(heading))
        return o

    def figure(self, parent, coat="orange", arm=False):
        """Orang sederhana setinggi 1,75 m, tanpa wajah: tokohnya ilustrasi."""
        for y in (-.13, .13):
            self.rod((0, y, 0), (0, y * .8, .85), .10, "dark", parent)
        self.rod((0, 0, .82), (0, 0, 1.45), .23, coat, parent)
        self.ball(.15, (0, 0, 1.66), "skin", parent=parent, n=10)
        self.ball(.17, (-.02, 0, 1.71), coat, scale=(1, 1, .8), parent=parent, n=10)
        for y in (-.29, .29):
            if arm and y > 0:
                self.rod((0, .24, 1.36), (.42, .10, 1.58), .07, coat, parent)
            else:
                self.rod((0, y * .85, 1.36), (.03, y * 1.15, .82), .07, coat, parent)

    # --- benda ------------------------------------------------------------------------------------------------------
    def item_box(self, it, i):
        root = self.empty(it.get("at", SPOT), it.get("heading", 0))
        self.box((1.5, 2.7, 1.35), (0, 0, .72), "wood", root)
        self.box((1.66, 2.86, .12), (0, 0, 1.45), "dark", root)
        for y in (-1.0, 0, 1.0):
            self.box((1.56, .09, 1.41), (0, y, .72), "dark", root)
        self.box((.05, .62, .42), (.78, .5, .9), "lamp", root)
        for y in (-1.3, 1.3):                                     # tali pengikat ke batu
            self.rod((.6, y, 1.4), (1.9, y * 1.5, .0), .035, "white", root)
        lamp = bpy.data.lights.new("lampu", "POINT")
        lamp.energy, lamp.color, lamp.shadow_soft_size = it.get("light", 120), (1, .62, .28), .25
        o = add(lamp, "lampu")
        o.parent, o.location = root, (1.5, .5, 1.3)

    def item_pod(self, it, i):
        root = self.empty(it.get("at", SPOT), it.get("heading", 0))
        self.ball(1.0, (0, 0, 1.0), "yellow", scale=(1.05, 1.45, .95), parent=root)
        self.ball(.3, (.98, -.35, 1.15), "dark", scale=(.35, 1, 1), parent=root, n=12)
        self.box((.1, .7, .7), (-.2, 1.44, 1.0), "steel", root)
        for y in (-.9, .9):
            self.rod((0, y * .7, 1.95), (1.9, y * 1.8, 0), .03, "white", root)
            self.rod((0, y * .7, 1.95), (-1.6, y * 1.8, .1), .03, "white", root)
        if it.get("shake"):
            self.anim.append(lambda t, o=root, a=it["shake"]: self.shake(o, t, a))

    def shake(self, o, t, a):
        k = max(0.0, 1 - abs((t % 3.1) - 1.5) / .5)               # hentakan tiap ombak besar
        o.rotation_euler = (k * a * math.sin(23 * t), k * a * .7 * math.sin(19 * t), 0)

    def item_barrels(self, it, i):
        x, y, z = it.get("at", (8.4, -3.4, LEDGE))
        for n in range(it.get("count", 4)):
            root = self.empty((x + .15 * n, y - .8 * n, z))
            self.rod((0, 0, 0), (0, 0, .85), .32, "blue", root, n=16)
            self.rod((0, 0, .84), (0, 0, .93), .2, "dark", root, n=16)
            if it.get("fall_at") is not None:
                self.anim.append(lambda t, o=root, p=Vector((x + .15 * n, y - .8 * n, z)), at=it["fall_at"] + .45 * n, n=n:
                                 self.fall(o, p, max(0.0, t - at), n))

    def fall(self, o, p, u, n):
        o.location = p + Vector((3.4 * u, (n - 1.5) * .7 * u, max(-p.z - .6, 1.6 * u - 4.9 * u * u)))
        o.rotation_euler = (2.6 * u, 1.9 * u, 0) if o.location.z > 0 else (1.4, .5, 0)

    def item_plaque(self, it, i):
        root = self.empty(it.get("at", (8.2, 1.0, LEDGE)), it.get("heading", 0))
        self.box((.5, 1.25, .12), (.5, 0, .10), "steel", root)
        self.box((.34, 1.05, .09), (.52, 0, .19), "brass", root)
        for k in range(5):
            self.box((.028, .86 - .08 * (k % 2), .012), (.40 + .06 * k, 0, .242), "dark", root)

    def item_flag(self, it, i):
        """Bendera Union sederhana yang berkibar; `plain` = spanduk polos satu warna."""
        root = self.empty(it.get("at", (7.0, -1.7, LEDGE)), it.get("heading", 0))
        self.rod((0, 0, 0), (0, 0, 3.6), .05, "steel", root)
        w, h, z0 = 2.7, 1.55, 2.0
        nu, nv = 120, 70
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
        a, b = u * 2 - 1, v * 2 - 1
        if it.get("plain"):
            names = [it["plain"]]
            pick = np.zeros((nv - 1, nu - 1), int)
        else:
            names = ["navy", "white", "red"]
            ac, bc = (a[:-1, :-1] + a[1:, 1:]) / 2, (b[:-1, :-1] + b[1:, 1:]) / 2
            diag = np.minimum(np.abs(ac - bc), np.abs(ac + bc))
            pick = np.zeros_like(ac, int)
            pick[diag < .26] = 1
            pick[diag < .09] = 2
            pick[(np.abs(ac) < .22) | (np.abs(bc) < .36)] = 1
            pick[(np.abs(ac) < .12) | (np.abs(bc) < .20)] = 2
        co = np.stack([u * w, 0 * u, z0 + v * h], -1).reshape(-1, 3)
        faces = [[j * nu + k, j * nu + k + 1, (j + 1) * nu + k + 1, (j + 1) * nu + k] for j in range(nv - 1) for k in range(nu - 1)]
        o = self.mesh(co, faces, names[0], "bendera", root, smooth=True)
        for n in names[1:]:
            o.data.materials.append(self.extra[n])
        o.data.polygons.foreach_set("material_index", pick.ravel().astype(np.int32))
        flat = co.astype(np.float32)

        def wave(t, o=o, flat=flat):
            p = flat.copy()
            x = p[:, 0]
            p[:, 1] = (np.sin(x * 3.1 - t * 9) * .20 + np.sin(x * 5.3 - t * 13 + p[:, 2] * 2) * .07) * x / w
            p[:, 2] -= .14 * (x / w) ** 2
            o.data.vertices.foreach_set("co", p.ravel())
            o.data.update()
        self.anim.append(wave)

    def item_person(self, it, i):
        root = self.empty(it.get("at", SPOT), it.get("heading", 0))
        self.figure(root, it.get("coat", "orange"), it.get("arm", False))

    def item_spy(self, it, i):
        root = self.empty(it.get("at", (-.6, 0, HEIGHT - .25)), it.get("heading", 0))
        self.figure(root, "dark", arm=True)
        self.rod((.38, .03, 1.58), (.62, .03, 1.60), .06, "steel", root)
        self.rod((-.7, -.8, 0), (-.7, -.8, 3.2), .035, "steel", root)
        for z in (2.6, 3.0):
            self.rod((-1.1, -.8, z), (-.3, -.8, z), .02, "steel", root)
        if it.get("gone_at") is not None:
            objs = [o for o in bpy.context.scene.collection.objects if o.parent == root]

            def hide(t, objs=objs, at=it["gone_at"]):
                for o in objs:
                    o.hide_render = t >= at
            self.anim.append(hide)

    def item_helicopter(self, it, i):
        """Helikopter generik era 1950-an, tanpa lambang. `from`/`to` letak badan, `winch` = orang turun dengan kabel."""
        root = self.empty(it["from"], it.get("heading", 90))
        self.ball(1.0, (0, 0, 0), "grey", scale=(3.3, 1.35, 1.35), parent=root)
        self.ball(.9, (2.35, 0, .1), "dark", scale=(1.05, 1.2, 1.05), parent=root)
        self.rod((-2.4, 0, .25), (-8.0, 0, .7), .3, "grey", root)
        self.box((.9, .1, 1.7), (-8.1, 0, 1.2), "grey", root)
        for y in (-1.3, 1.3):
            self.rod((1.0, y * .6, -1.0), (1.1, y, -2.1), .07, "steel", root)
            self.ball(.34, (1.1, y, -2.15), "dark", scale=(1, .6, 1), parent=root, n=10)
        self.rod((-.1, 0, 1.2), (-.1, 0, 2.0), .14, "steel", root)
        rotor = self.empty((-.1, 0, 2.05))
        rotor.parent = root
        for k in range(3):
            a = 2 * math.pi * k / 3
            self.box((6.6, .34, .045), (3.3 * math.cos(a), 3.3 * math.sin(a), 0), "dark", rotor).rotation_euler = (0, 0, a)
        tail = self.empty((-8.1, .28, 1.2))
        tail.parent = root
        for k in range(2):
            self.box((.13, .03, 2.3), (0, 0, 0), "dark", tail).rotation_euler = (0, k * math.pi / 2, 0)
        man = cable = None
        if it.get("winch"):
            man = self.empty((0, 0, 0), it.get("heading", 90))
            self.figure(man, "orange")
            cable = self.rod((0, 0, 0), (0, 0, 1), .07, "white")
        p0, p1 = Vector(it["from"]), Vector(it["to"])
        arrive = it.get("arrive", 3.0)

        def fly(t):
            p = p0.lerp(p1, sp.smooth(t / arrive)) + Vector((.18 * math.sin(1.3 * t), .14 * math.sin(.9 * t), .22 * math.sin(1.7 * t)))
            root.location = p
            rotor.rotation_euler = (0, 0, 17.0 * t)
            tail.rotation_euler = (0, 31.0 * t, 0)
            if man:
                w = it["winch"]
                k = sp.smooth((t - w.get("start", arrive)) / w.get("seconds", 4.0))
                hook = Vector((p.x, p.y, p.z - 1.6))
                feet = Vector((hook.x + .35 * math.sin(1.9 * t), hook.y, hook.z - 1.9))
                end = Vector(w.get("land", SPOT))
                pos = feet.lerp(end, k)
                man.location = pos
                man.rotation_euler = (0, 0, math.radians(it.get("heading", 90)) + .5 * math.sin(.8 * t) * (1 - k))
                top = pos + Vector((0, 0, 1.75))
                d = hook - top
                cable.location = top
                cable.rotation_mode = "QUATERNION"
                cable.rotation_quaternion = d.to_track_quat("Z", "Y")
                cable.scale = (1, 1, max(d.length, .01))
        self.anim.append(fly)

    def item_dinghy(self, it, i):
        root = self.empty((*it["from"], 0), it.get("heading", 0))
        for y in (-.85, .85):
            self.rod((-1.9, y, .3), (1.5, y, .3), .34, "orange", root, n=16)
            self.rod((1.5, y, .3), (2.3, 0, .42), .32, "orange", root, n=16)
        self.box((3.4, 1.5, .1), (-.2, 0, .15), "dark", root)
        self.box((.4, .5, .6), (-2.1, 0, .4), "dark", root)
        for k, x in enumerate((-1.0, .1, 1.0)):
            man = self.empty((x, (-.3, .3, -.2)[k], -.25))
            man.parent = root
            man.scale = (.82, .82, .82)
            self.figure(man, "dark")
        self.float_(root, it)

    def item_vessel(self, it, i):
        """Kapal generik dari ships.py (tanpa nama atau lambang): freighter, drifter, schooner, icebreaker."""
        parts, hull = getattr(ships, it.get("ship", "freighter"))()
        co, faces, mats = parts.mesh()
        me = bpy.data.meshes.new("kapal")
        me.from_pydata(co.tolist(), [], faces)
        names = list(dict.fromkeys(mats))
        for n in names:
            me.materials.append(self.paint[n])
        me.polygons.foreach_set("material_index", np.array([names.index(m) for m in mats], np.int32))
        me.set_sharp_from_angle(angle=math.radians(38))
        o = add(me, "kapal")
        o.location = (*it["from"], 0)
        o.rotation_euler = (0, 0, -math.radians(it.get("heading", 0)))       # 0 = haluan ke +Y, 90 = ke +X
        if it.get("lights"):
            for dy in (-6, 0, 7):
                self.ball(.45, (0, dy, it.get("mast", 7.0)), "lamp", parent=o, n=8)
        self.float_(o, it, swing=.6)

    def float_(self, o, it, swing=1.0):
        p0, p1 = Vector((*it["from"], 0)), Vector((*it.get("to", it["from"]), 0))
        rz = o.rotation_euler.z

        def move(t):
            p = p0.lerp(p1, t / self.s["duration"])
            h = self.heights(np.array([p.x]), np.array([p.y]), t)[0]
            o.location = (p.x, p.y, float(h[0]) * .7 * swing + it.get("z", 0))
            o.rotation_euler = (.04 * swing * math.sin(1.3 * t + p0.x), .06 * swing * math.sin(1.05 * t + p0.y), rz)
        self.anim.append(move)

    def item_reef(self, it, i):
        """Karang rendah di bawah dan di sekitar permukaan."""
        r = np.random.default_rng(31 + i)
        cx, cy = it["at"]
        for _ in range(it.get("count", 16)):
            x, y = cx + r.normal(0, it.get("spread", 9)), cy + r.normal(0, it.get("spread", 9))
            self.ball(r.uniform(1.2, 4.2), (x, y, r.uniform(-1.4, -.2)), "dark", scale=(1, r.uniform(.6, 1.4), r.uniform(.35, .7)), n=9)

    # --- air di sekitar batu ----------------------------------------------------------------------------------------
    def waves(self, t, at):
        X, Y = self.wx.astype(np.float32), self.wy.astype(np.float32)
        z, dx, dy, j = self.heights(X, Y, t, self.gap)
        foam = np.clip((j - .34) * 2.2, 0, .7)
        if self.has_rock:
            th = np.arctan2(Y, X)
            d = np.hypot(X, Y) - 1 / np.sqrt((np.cos(th) / RX) ** 2 + (np.sin(th) / RY) ** 2)
            surge = .5 + .5 * np.sin(2.1 * t - 3 * th) * np.sin(1.3 * t + 2 * th)
            near = np.exp(-np.maximum(d, 0) / (2.2 + 2.5 * surge))
            foam = np.maximum(foam, near * (.62 + .4 * surge))
            z = z + np.exp(-(np.maximum(d, 0) / 4.0) ** 2) * (surge - .35) * self.s.get("surge", 1.6)
            z = np.where(d < -2.0, np.minimum(z, 1.0), z)          # ombak tidak menembus batu
        me = self.sea.data
        me.vertices.foreach_set("co", np.stack([X + dx, Y + dy, z], -1).astype(np.float32).ravel())
        me.attributes["buih"].data.foreach_set("value", foam.astype(np.float32).ravel())
        me.update()
        self.phase.default_value = t * .55

    def spray(self):
        """Percikan: tiap `hits` = [detik, tinggi meter, arah derajat (90 = +X)] melempar dinding air dari sisi batu."""
        self.hits = self.s.get("hits", [])
        if not self.hits:
            return
        n = 2200
        r = self.rng
        self.sp_u = r.uniform(0, 1, (n, 4))
        size = r.uniform(.015, .075, n)[:, None, None]
        self.sp_o = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 2.6], [0, 0, -2.6]], float)[None] * size     # memanjang: kabur gerak
        f = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
        self.drops = []
        for _ in self.hits:
            me = bpy.data.meshes.new("percik")
            me.from_pydata(np.zeros((n * 6, 3)).tolist(), [], (f[None] + np.arange(n)[:, None, None] * 6).reshape(-1, 3).tolist())
            m, k = material("percik")                             # air tembus pandang, bukan butiran padat
            white = k("ShaderNodeBsdfDiffuse", (0, (.72, .80, .85, 1))).outputs[0]
            k("ShaderNodeOutputMaterial", (0, k("ShaderNodeMixShader", (0, .6), (1, white), (2, k("ShaderNodeBsdfTransparent").outputs[0])).outputs[0]))
            o = add(me, "percik", m)
            o.visible_shadow = False
            self.drops.append(o)

    def splash(self, t):
        for (at, height, deg), o in zip(self.hits, getattr(self, "drops", [])):
            u = self.sp_u
            age = t - at - u[:, 0] * .45
            vz = np.sqrt(2 * 9.81 * height) * (.12 + .88 * u[:, 1] ** 1.6)
            life = 2 * vz / 9.81
            on = (age > 0) & (age < life)
            o.hide_render = not on.any()
            if o.hide_render:
                continue
            th = math.radians(90 - deg) + (u[:, 2] - .5) * (.5 + 1.3 * u[:, 3])
            base = 1 / np.sqrt((np.cos(th) / RX) ** 2 + (np.sin(th) / RY) ** 2) if self.has_rock else 0 * th
            rad = base + 1.0 + (u[:, 3] - .7) * 2.4 * np.clip(age, 0, 3)
            p = np.stack([rad * np.cos(th), rad * np.sin(th), vz * age - 4.905 * age ** 2], -1)
            p[~on] = (0, 0, -40)
            o.data.vertices.foreach_set("co", (p[:, None] + self.sp_o).astype(np.float32).ravel())
            o.data.update()

    def update(self, t):
        c = sp.camera_at(self.s, t)
        self.waves(t, 0)
        for f in self.anim:
            f(t)
        self.splash(t)
        aim(self.cam, Vector((c["x"], c["y"], c["z"])), Vector((c["tx"], c["ty"], c["tz"])))
