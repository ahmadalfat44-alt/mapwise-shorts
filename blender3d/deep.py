# SPDX-License-Identifier: GPL-3.0-or-later
"""Adegan L007 (Glomar Explorer), satuan meter: kapal pengangkat, potongan kolam di lambungnya, capit di air dalam,
bangkai di dasar laut, dan dua kapal selam berpapasan. Bentuk disederhanakan dari ukuran yang diterbitkan, bukan gambar
teknik. Semuanya rekonstruksi, bukan rekaman.

Pilihan JSON (template `sea`): `glomar` (`tug` [x, y]), `moonpool`, `claw` (`lift` m/detik, `break_at` detik),
`wreck`, `subs` (dua kapal selam di kedalaman). Adegan bawah air: `lamps` [[x, y, z, watt], ...]."""
import math

import bpy
import numpy as np
from mathutils import Vector

import scene_spec as sp
import sea
import ships
from render import add, aim, grid_mesh, material, Nodes

SURFACE = {"glomar"}
UNDER = {"moonpool", "claw", "wreck", "subs"}


# --- bentuk -----------------------------------------------------------------------------------------------------------
def lattice(p, x, y, z, base, top, height, bays, mat, r=.45):
    """Menara rangka persegi: 4 kaki, gelang tiap tingkat, dan silang di tiap sisi."""
    def ring(i):
        f = i / bays
        h = (base + (top - base) * f) / 2
        return [np.array([x + a * h, y + b * h, z + height * f]) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(bays):
        lo, hi = ring(i), ring(i + 1)
        for k in range(4):
            n = (k + 1) % 4
            p.rod(lo[k], hi[k], r, mat, n=6)
            p.rod(hi[k], hi[n], r * .55, mat, n=4)
            p.rod(lo[k], hi[n], r * .4, mat, n=4)
            p.rod(lo[n], hi[k], r * .4, mat, n=4)


def glomar():
    """Kapal pengangkat 189 x 35 m: menara derek di tengah, dua tiang tinggi, rak pipa, anjungan depan, helipad belakang."""
    p, h = ships.Parts(), ships.Hull(189, 35, 11, 8.5, fwd=2.5, aft=.4, bow=.2, stern=.14, rake=6, over=4, rise=.08, full=.35)
    h.build(p, "dark", "deck", bulwark=1.2, ns=120)
    h.ports(p, "glass", .84, .2, .8, 4.0, .3)
    d = 7.3
    lattice(p, 0, 0, d + 4, 21, 8, 56, 8, "paint", .55)                      # derek utama
    p.box(0, 0, d, 24, 24, 4, "paint")
    p.box(0, 0, d + 60, 10, 10, 3, "black")
    p.rod([0, 0, d + 60], [0, 0, d + 4], .35, "black", n=8)                  # untai pipa
    for y in (-27, 27):                                                       # tiang dok di ujung kolam
        for x in (-12, 12):
            p.rod([x, y, d], [x, y, d + 38], 1.6, "paint", 1.3, n=14)
        p.box(0, y, d + 30, 27, 2.4, 2.4, "paint")
    for x in np.arange(-10, 10.1, 1.7):                                       # rak pipa
        for z in (0, 1.0):
            p.rod([x, 33, d + 1 + z], [x, 52, d + 1 + z], .42, "slats", n=8)
    p.rod([0, 33, d + 3], [0, 6, d + 24], .5, "paint")
    for w, y0, y1, z, t in ((28, 55, 76, 0, 3.4), (26, 57, 75, 3.4, 3.1), (23, 59, 74, 6.5, 3.1), (30, 66, 72, 9.6, 3.2)):
        p.box(0, (y0 + y1) / 2, d + z, w, y1 - y0, t, "white")
        ships.windows(p, w / 2 + .02, y0 + 1.5, y1 - 1, d + z + 1.3, "glass", 2.2, (.9, .8))
    for x in np.arange(-12, 12.1, 1.6):
        p.box(x, 72.06, d + 10.7, 1.1, .2, 1.2, "glass")
    p.rod([0, 63, d + 12.8], [0, 62, d + 30], .4, "paint", .18)
    for w, y0, y1, z, t in ((27, -76, -52, 0, 3.6), (24, -74, -54, 3.6, 3.2)):
        p.box(0, (y0 + y1) / 2, d + z, w, y1 - y0, t, "white")
        ships.windows(p, w / 2 + .02, y0 + 1.5, y1 - 1, d + z + 1.3, "glass", 2.4, (.9, .8))
    for x in (-8, 8):
        p.rod([x, -54, d + 6], [x, -55, d + 17], 2.0, "black", 1.8, n=16)
    p.box(0, -84, d + 8.0, 24, 18, .5, "deck")                                # helipad
    for x in (-9, 9):
        for y in (-90, -78):
            p.rod([x, y, d], [x, y, d + 8], .35, "paint")
    for y in (-42, 42):
        for x in (-13, 13):
            p.rod([x, y, d], [x, y, d + 12], .8, "paint", .6)
            p.rod([x, y, d + 12], [x * .2, y + (9 if y < 0 else -9), d + 17], .4, "paint", .25)
    p.rail([[-16.6, -68, d + 1.2], [-17.2, 0, d + 1], [-16.4, 60, d + 1.2]], "paint", gap=4, r=.07)
    p.rail([[16.6, -68, d + 1.2], [17.2, 0, d + 1], [16.4, 60, d + 1.2]], "paint", gap=4, r=.07)
    return p, h


def sub_piece(s0, s1, jag0=False, jag1=False, seed=3):
    """Potongan lambung kapal selam antara s0 dan s1 (0 buritan, 1 haluan), ujung robek bila jag."""
    p, h, r = ships.Parts(), ships.SubHull(67, 6.2, 4.7, 1.25), np.random.default_rng(seed)
    s, f = np.meshgrid(np.linspace(s0, s1, 50), np.linspace(0, 1, 22), indexing="ij")
    w, y, z = h.at(s, f)
    y = y.copy()
    if jag0:
        y[0] += r.uniform(-.2, 2.6, y.shape[1])
    if jag1:
        y[-1] += r.uniform(-2.6, .2, y.shape[1])
    for k in (1, -1):
        p.grid(np.stack([k * w, y, z], -1), "sub", flip=k < 0)
    p.grid(np.stack([np.linspace(-1, 1, 5)[None] * w[:, -1:], np.repeat(y[:, -1:], 5, 1), np.repeat(z[:, -1:], 5, 1)], -1), "slats", flip=True)
    for i, jag in ((0, jag0), (-1, jag1)):
        ring = np.concatenate([np.stack([w[i], y[i], z[i]], -1), np.stack([-w[i], y[i], z[i]], -1)[::-1]])
        p.put(ring * [.96, 1, .96], [list(range(len(ring)))], "black")
        if jag:                                                              # rusuk dan pelat bengkok di luka
            for _ in range(22):
                j = r.integers(len(ring))
                a = ring[j]
                p.rod(a, a + [r.uniform(-.8, .8), r.uniform(.3, 2.2) * (-1 if i == 0 else 1), r.uniform(-.9, .9)], .09, "slats", .02, n=5)
    y3 = 3.0
    if s0 < y3 / 67 + .5 < s1:                                               # menara
        p.box(0, y3, 1.2, 2.2, 4.8, 3.2, "sub", top=(.85, .9))
        p.rod([0, y3 - .4, 4.4], [0, y3 - .4, 6.8], .12, "sub", .08)
    return p, None


def arms(ys, side, mat="steel"):
    """Lengan pencengkeram melengkung di sisi `side`, memeluk lambung berjari-jari sekitar 3,4 m."""
    p = ships.Parts()
    for y in ys:
        a = np.linspace(.0, 2.25, 9)
        pts = [np.array([side * 4.1 * math.sin(t) if t > .35 else side * (1.4 + t * 2), y, -1.0 + 4.2 * math.cos(t)]) for t in a]
        pts = [np.array([side * 1.6, y, 4.6])] + pts
        for q, (u, v) in enumerate(zip(pts, pts[1:])):
            p.rod(u, v, .55 - q * .025, mat, .52 - q * .025, n=8)
        p.rod([side * 1.6, y, 4.6], [side * 4.4, y, 1.0], .22, "black", n=6)
    return p, None


def frame():
    """Kerangka induk capit sepanjang 55 m, lebar 9 m, dengan untai pipa ke atas."""
    p = ships.Parts()
    for x in (-3.8, 3.8):
        for z in (5.0, 8.0):
            p.rod([x, -27, z], [x, 27, z], .5, "steel", n=10)
    for y in np.arange(-27, 27.1, 4.5):
        for x in (-3.8, 3.8):
            p.rod([x, y, 5], [x, y, 8], .3, "steel", n=6)
        for z in (5.0, 8.0):
            p.rod([-3.8, y, z], [3.8, y, z], .3, "steel", n=6)
        if y < 27:
            p.rod([-3.8, y, 8], [3.8, y + 4.5, 8], .18, "steel", n=5)
    p.box(0, 0, 7.6, 5, 7, 2.2, "steel", top=(.6, .6))
    p.rod([0, 0, 9.6], [0, 0, 400], .42, "steel", n=10)
    for z in np.arange(10, 200, 18):                                          # sambungan pipa tiap 18 m
        p.rod([0, 0, z], [0, 0, z + 1.0], .7, "black", n=10)
    return p, None


def moonpool():
    """Potongan tengah lambung: kolam terbuka ke laut, pintu bawah, derek di atas, capit dan potongan haluan di dalam."""
    p = ships.Parts()
    p.box(-17, 0, -12, 1.2, 74, 20, "dark")                                   # sisi jauh
    for y in (-31, 31):
        p.box(-6, y, -12, 23, 1.2, 20, "rust")                                # dinding ujung kolam
        p.box(-6, y * 1.22, -12, 23, 12, 20, "dark")
    for y in np.arange(-28, 29, 7):
        p.box(-16, y, -11, .8, .8, 18, "rust")
    for z in (-7, -1, 5):
        p.box(-15.8, 0, z, .7, 61, .5, "rust")
    p.box(-6, 0, 8, 23, 74, .7, "deck")
    lattice(p, -6, 0, 8.7, 16, 7, 40, 6, "paint", .4)
    for y in (-30, 30):
        p.box(-4, y - (9 if y > 0 else -9), -14.5, 19, 18, .7, "steel")       # pintu bawah bergeser terbuka
    return p, None


# --- panggung ---------------------------------------------------------------------------------------------------------
class Deep(sea.Sea):
    under_kinds = UNDER

    def __init__(self, s, cam, sun, world):
        self.lift = []
        super().__init__(s, cam, sun, world)

    def extra_paints(self):
        for name, col, rough, metal in (("white", (.55, .57, .58), .55, 0), ("dark", (.055, .065, .075), .5, 0), ("steel", (.16, .14, .11), .42, .7),
                                        ("rust", (.075, .045, .03), .7, .2), ("silt", (.085, .075, .06), .95, 0)):
            m, k = material(name)
            co = k("ShaderNodeTexCoord").outputs["Object"]
            nz = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", .45), ("Detail", 8), ("Roughness", .62)).outputs[0]
            c = k("ShaderNodeMix", (0, k.ramp(nz, .32, .68)), data_type="RGBA")
            a, b_ = (.93, 1.05) if name == "white" else (.6, 1.35)
            c.inputs[6].default_value = (*[x * a for x in col], 1)
            c.inputs[7].default_value = (*[x * b_ for x in col], 1)
            fine = k("ShaderNodeTexNoise", ("Vector", co), ("Scale", 2.2), ("Detail", 5)).outputs[0]
            bump = k("ShaderNodeBump", ("Height", fine), ("Strength", .5), ("Distance", .15)).outputs[0]
            b = k("ShaderNodeBsdfPrincipled", ("Base Color", c.outputs[2]), ("Roughness", rough), ("Metallic", metal), ("Normal", bump))
            self.fogged(k, b.outputs[0], *self.span)
            self.paint[name] = m

    @property
    def span(self):
        return tuple(self.s.get("clear", (30, 260) if self.s["scene"] in UNDER else (500, 9000)))

    def piece(self, built, x=0.0, y=0.0, z=0.0, rot=(0, 0, 0), group="fixed"):
        parts, _ = built
        co, faces, mats = parts.mesh()
        me = bpy.data.meshes.new("benda")
        me.from_pydata(co.tolist(), [], faces)
        names = list(dict.fromkeys(mats))
        for n in names:
            me.materials.append(self.paint[n])
        me.polygons.foreach_set("material_index", np.array([names.index(m) for m in mats], np.int32))
        me.polygons.foreach_set("use_smooth", np.array([m in ("hull", "sub") for m in mats]))
        me.set_sharp_from_angle(angle=math.radians(38))
        o = add(me, "benda")
        o.location, o.rotation_euler = (x, y, z), rot
        self.lift.append((o, Vector((x, y, z)), rot, group))
        return o

    def stage(self, kind):
        self.extra_paints()
        if kind == "glomar":
            self.L = 189
            self.ship(glomar(), 0)
            if self.s.get("tug"):
                x, y = self.s["tug"]
                self.ship(ships.drifter(), y, x)
                o = self.movers[-1][0]
                o.scale = (1.7, 1.7, 1.7)
            self.water(calm=False)
            return
        self.under = True
        self.motes()
        if kind == "claw":
            br = self.s.get("break_at")
            self.piece(frame(), group="rig")
            if br is None:                                                    # seluruh potongan sasaran masih dipegang
                self.piece(sub_piece(.4, 1.0, jag0=True), y=-2, group="rig")
                for k in (-1, 1):
                    self.piece(arms((-4, 6, 16, 26), k), group="rig")
                if self.s.get("floor") is not None:
                    self.floor(self.s["floor"])
            else:
                self.piece(sub_piece(.84, 1.0, jag0=True), y=-2, group="rig")
                self.piece(sub_piece(.4, .84, jag0=True, jag1=True), y=-2, group="fall")
                for k in (-1, 1):
                    self.piece(arms((16, 26), k), group="rig")
                self.piece(arms((-4, 6), -1), group="rig")
                self.piece(arms((-4, 6), 1), group="snap")
        elif kind == "wreck":
            self.floor(-6.5)
            self.piece(sub_piece(.0, .55, jag1=True), x=-3, y=-9, z=-3.2, rot=(.04, -.32, .12))
            self.piece(sub_piece(.62, 1.0, jag0=True, seed=9), x=6, y=13, z=-3.8, rot=(-.07, .55, -.38))
            r = np.random.default_rng(17)
            junk = ships.Parts()
            for _ in range(240):
                a = np.array([r.normal(2, 12), r.normal(2, 16), 0.0])
                a[2] = self.ground(-6.5, a[0], a[1]) + .03
                if r.uniform() < .5:
                    junk.rod(a, a + [r.normal(0, 1.5), r.normal(0, 1.5), r.uniform(-.2, .7)], r.uniform(.05, .2), "rust", n=5)
                else:
                    junk.box(*a, *r.uniform(.2, 1.4, 2), r.uniform(.05, .35), "rust" if r.uniform() < .6 else "sub")
            self.piece((junk, None))
        elif kind == "subs":
            self.piece((ships.submarine(gun=False)[0], None), x=0, y=0, group="a")
            self.piece((ships.submarine(gun=False)[0], None), x=self.s.get("gap", 26), y=46, z=self.s.get("above", 7), rot=(0, 0, math.pi * .93), group="b")
        elif kind == "moonpool":
            self.piece(moonpool())
            self.piece(sub_piece(.83, 1.0, jag0=True), x=-6, y=-27.5, z=-18, group="up")
            self.piece(frame(), x=-6, y=0, z=-18, group="up")
            for k in (-1, 1):
                self.piece(arms((-4, 4), k), x=-6, y=0, z=-18, group="up")

    @staticmethod
    def ground(z0, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        return z0 + 2.6 * (sea.fbm(x * .028, y * .028, 6, 4) - .5) + .5 * (sea.fbm(x * .2, y * .2, 4, 8) - .5)

    def floor(self, z0):
        n = 500
        q = np.linspace(-1, 1, n)
        ax = 90 * q + 310 * q ** 5
        x, y = np.meshgrid(ax, ax)
        z = self.ground(z0, x, y)
        add(grid_mesh("dasar", np.stack([x, y, z], -1), np.zeros((n, n, 2))), "dasar", self.paint["silt"])

    def deep(self, world):
        w = Nodes(world.node_tree)
        cam = w("ShaderNodeLightPath").outputs["Is Camera Ray"]
        z = w("ShaderNodeSeparateXYZ", (0, w("ShaderNodeTexCoord").outputs["Generated"])).outputs[2]
        sky = w("ShaderNodeMix", (0, w.ramp(z, -.2, .9)), data_type="RGBA")
        sky.inputs[6].default_value = (.002, .008, .012, 1)
        sky.inputs[7].default_value = (*self.s.get("light", (.06, .22, .30)), 1)
        col = w("ShaderNodeMix", (0, cam), (6, sky.outputs[2]), (7, (*self.haze, 1)), data_type="RGBA").outputs[2]
        w("ShaderNodeOutputWorld", (0, w("ShaderNodeBackground", (0, col), (1, 1)).outputs[0]))

    def update(self, t):
        if self.s["scene"] in SURFACE:
            return super().update(t)
        c = sp.camera_at(self.s, t)
        up = self.s.get("lift", 0) * t
        br = self.s.get("break_at")
        u = max(0.0, t - br) if br is not None else 0.0
        jolt = .35 * math.exp(-u * 1.6) * math.sin(22 * u) if u else 0.0
        for o, home, rot, group in self.lift:
            loc, r = Vector(home), Vector(rot)
            if group in ("rig", "snap", "up"):
                loc.z += up + (jolt if group != "up" else 0)
            if group == "snap" and u:                                         # lengan patah, terpelintir lalu jatuh
                loc += Vector((.9 * u, 0, -.55 * u * u))
                r += Vector((.05 * u, .5 * min(u, 2.5), 0))
            if group == "fall":
                base = up if not u else self.s.get("lift", 0) * br
                fall = min(u, 9)
                loc.z += base - .7 * fall * fall / (1 + .08 * fall)
                r += Vector((-.085 * fall, .06 * fall, .02 * fall))
            if group == "a":
                loc.y += 1.6 * t
            if group == "b":
                loc.y -= 3.4 * t
                loc.z -= .25 * t
            o.location, o.rotation_euler = loc, tuple(r)
        pos = Vector((c["x"], c["y"], c["z"]))
        aim(self.cam, pos, Vector((c["tx"], c["ty"], c["tz"])))
        if not hasattr(self, "lamps"):
            self.lamps = []
            for x, y, z, watt in self.s.get("lamps", []):
                lamp = bpy.data.lights.new("lampu", "POINT")
                lamp.shadow_soft_size, lamp.energy, lamp.color = .7, watt, (.78, .92, 1.0)
                o = add(lamp, "lampu")
                o.location = (x, y, z)
                self.lamps.append((o, z))
        for o, z in self.lamps:
            o.location.z = z + up
        if self.sunlamp:
            self.sunlamp.energy = self.s["sun"].get("energy", 1.2)
        box = np.array([26, 26, 16.])
        p = (self.mp + np.array([.12, .05, -.12]) * t - np.array(pos)) % box - box / 2 + np.array(pos)
        self.mote.data.vertices.foreach_set("co", (p[:, None] + self.octa).astype(np.float32).ravel())
        self.mote.data.update()


def build(s, cam, sun, world):
    under = s["scene"] in UNDER
    d = Deep.__new__(Deep)
    d.sunlamp = sun.data if under else None
    d.__init__(s, cam, sun, world)
    if under:
        sun.data.angle, sun.data.color = .3, (.45, .75, .95)
        sun.rotation_quaternion = Vector((-.25, -.15, -1)).to_track_quat("-Z", "Y")
    return d
