# SPDX-License-Identifier: GPL-3.0-or-later
"""Manusia 3D: tubuh dari MakeHuman, pakaian pendaki dan gerak langkah dibuat dengan kode. Satuan meter.

Ini ilustrasi, bukan orang tertentu. Data tubuh diunduh saat render (blender3d/cache), tidak disimpan di repo.
Sumbu lokal: +Y arah jalan, +X kanan, +Z atas.
"""
import hashlib
import json
import math
import subprocess
import tempfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

import textures as tx

DEB = "http://archive.ubuntu.com/ubuntu/pool/universe/m/makehuman/makehuman-data_1.1.1-1_all.deb"
SHA = "881a79c3a6640e2ecc579093f6895d161fd902856504b123ef750e843f4304a7"
ROOT = "usr/share/makehuman/data/"
NEED = ["3dobjs/base.npz", "targets.npz", "rigs/default.mhskel", "rigs/default_weights.mhw"]
AX = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float) * .1      # MakeHuman (desimeter, Y atas) ke sumbu lokal
SIDE = {"L": -1, "R": 1}
STEP, STEP_T, SWING = .46, 1.15, .42                               # langkah lambat khas dataran tinggi


def body_files():
    d = tx.CACHE / "makehuman"
    if not all((d / f).exists() for f in NEED):
        raw = tx.get(DEB)
        if hashlib.sha256(raw).hexdigest() != SHA:
            raise RuntimeError("paket MakeHuman berubah: sha256 tidak cocok")
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "a.deb").write_bytes(raw)
            subprocess.run(["dpkg-deb", "-x", "a.deb", "x"], cwd=t, check=True)
            for f in NEED:
                (d / f).parent.mkdir(parents=True, exist_ok=True)
                (d / f).write_bytes((Path(t) / "x" / ROOT / f).read_bytes())
    return d


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def frame(d, pole):
    """Matriks basis: kolom 0 searah d, kolom 1 sedekat mungkin ke pole."""
    a = unit(d)
    b = unit(pole - a * np.dot(a, pole))
    return np.stack([a, b, np.cross(a, b)], 1)


def rot(axis, deg):
    return np.array(Matrix.Rotation(math.radians(deg), 3, axis))


def foot_path(t, side):
    """(y, angkat, fase ayun 0-1 atau None). Kaki yang menapak tidak bergeser."""
    p = t / (2 * STEP_T) + (0 if side == "L" else .5)
    n, q = math.floor(p), p % 1
    y = 2 * STEP * n - (0 if side == "L" else STEP)
    if q < 1 - SWING:
        return y, 0.0, None
    u = (q - 1 + SWING) / SWING
    e = u * u * (3 - 2 * u)
    return y + 2 * STEP * e, .17 * math.sin(math.pi * u) ** 1.2, u


def body_y(t):
    return 2 * STEP * (t / (2 * STEP_T)) - STEP * (1 - SWING)


class Person:
    def __init__(self, ground, mats, gear=True):
        """ground(x, y) = tinggi salju; mats = bahan: suit, dark, boot, mask."""
        self.ground = ground
        d = body_files()
        z = np.load(d / NEED[0])
        co = z["coord"].astype(float)
        t = np.load(d / NEED[1])
        for name in ("asian-male-young", "universal-male-young-averagemuscle-averageweight"):
            k = f"targets/macrodetails/{name}"
            if t[k + ".index"].size:
                co[t[k + ".index"]] += t[k + ".vector"] * 1e-3
        raw, ix = z["fgstr"].tobytes().decode(), list(z["fgidx"])
        names = [raw[i:j] for i, j in zip(ix, ix[1:] + [len(raw)])]
        faces = z["fvert"][z["group"] == names.index("body")].astype(int)
        nv = faces.max() + 1
        co = co @ AX.T
        co[:, 2] -= co[:nv, 2].min()
        rig = json.loads((d / NEED[2]).read_text())
        joint = {k: co[v].mean(0) for k, v in rig["joints"].items()}
        self.bones = {}
        todo = dict(rig["bones"])
        while todo:                                  # induk selalu lebih dulu
            for k, b in list(todo.items()):
                if not b["parent"] or b["parent"] in self.bones:
                    self.bones[k] = (b["parent"], joint[b["head"]], joint[b["tail"]])
                    del todo[k]
        self.idx = {k: i for i, k in enumerate(self.bones)}
        w = np.zeros((nv, len(self.bones)), np.float32)
        for k, rows in json.loads((d / NEED[3]).read_text())["weights"].items():
            for v, x in rows:
                if v < nv:
                    w[v, self.idx[k]] = x
        w[w.sum(1) == 0, self.idx["root"]] = 1
        self.w = w / w.sum(1, keepdims=True)
        self.rest = self.dress(co[:nv], faces, mats)
        self.parts, self.poles = [], []
        if gear:
            self.gear(mats)

    def head_of(self, b):
        return self.bones[b][1]

    def dress(self, co, faces, mats):
        """Tubuh menjadi pakaian tebal: haluskan otot dan jari, lalu tebalkan menurut bagian tubuh."""
        dom = np.array(list(self.bones))[self.w.argmax(1)]
        part = np.array(["torso"] * len(co), dtype=object)
        low = self.head_of("foot.L")[2] + .16
        for i, b in enumerate(dom):
            if b.startswith(("foot", "toe")) or (b.startswith("lowerleg") and co[i, 2] < low):
                part[i] = "boot"
            elif b.startswith(("upperleg", "lowerleg")):
                part[i] = "leg"
            elif b.startswith(("upperarm", "lowerarm", "shoulder")):
                part[i] = "arm"
            elif b.startswith(("wrist", "metacarpal", "finger")):
                part[i] = "hand"
            elif not b.startswith(("spine", "root", "pelvis", "clavicle", "breast")):
                part[i] = "head"
        e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 3]], faces[:, [3, 0]]])
        e = np.concatenate([e, e[:, ::-1]])
        deg = np.bincount(e[:, 0], minlength=len(co))[:, None]

        def spread(a):
            return np.stack([np.bincount(e[:, 0], a[e[:, 1], c], len(co)) for c in range(a.shape[1])], 1) / deg

        thick = np.array([{"torso": .062, "leg": .05, "arm": .045, "hand": .014, "boot": .026, "head": .042}[p] for p in part])
        soft = np.array([{"hand": .25, "boot": .6}.get(p, 1) for p in part])[:, None]
        out, th = co.copy(), thick[:, None]
        for _ in range(40):
            out += (spread(out) - out) * soft * .6
            th = spread(th)
        n = np.zeros_like(out)
        fn = np.cross(out[faces[:, 2]] - out[faces[:, 0]], out[faces[:, 3]] - out[faces[:, 1]])
        for c in range(4):
            np.add.at(n, faces[:, c], fn)
        out += n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12) * th
        # jarak sepanjang anggota badan untuk jahitan jaket bulu
        ring = co[:, 2].copy()
        for s in "LR":
            a, b = self.head_of(f"upperarm01.{s}"), self.head_of(f"wrist.{s}")
            m = (part == "arm") & (np.sign(co[:, 0]) == SIDE[s])
            ring[m] = (co[m] - a) @ unit(b - a)
        eye = self.head_of("eye.L")
        face = (part == "head") & (co[:, 1] > eye[1] - .035) & (co[:, 2] < eye[2] + .045) & (abs(co[:, 0]) < .062)
        kind = np.where(face, 3, np.where(part == "hand", 1, np.where(part == "boot", 2, 0)))
        me = bpy.data.meshes.new("pendaki")
        me.from_pydata(out.tolist(), [], faces.tolist())
        for m in ("suit", "dark", "boot", "mask"):
            me.materials.append(mats[m])
        me.polygons.foreach_set("material_index", np.median(kind[faces], axis=1).astype(int))
        me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
        at = me.attributes.new("ring", "FLOAT", "POINT")
        at.data.foreach_set("value", ring.astype(np.float32))
        at = me.attributes.new("pos", "FLOAT_VECTOR", "POINT")
        at.data.foreach_set("vector", out.astype(np.float32).ravel())
        self.obj = bpy.data.objects.new("pendaki", me)
        bpy.context.scene.collection.objects.link(self.obj)
        self.obj.modifiers.new("halus", "SUBSURF").render_levels = 2
        return out

    def part(self, name, me, mat, bone, loc, bevel=0.0, r=(0, 0, 0)):
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        if bevel:
            o.modifiers.new("b", "BEVEL").width = bevel
            o.modifiers["b"].segments = 4
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        base = Matrix.Translation(loc) @ (Matrix.Rotation(r[2], 4, "Z") @ Matrix.Rotation(r[1], 4, "Y") @ Matrix.Rotation(r[0], 4, "X"))
        self.parts.append((o, bone, base))
        return o

    def gear(self, mats):
        self.parts = []
        back = self.head_of("spine02")
        y = self.rest[(abs(self.rest[:, 0]) < .1) & (abs(self.rest[:, 2] - back[2]) < .1), 1].min()
        zc = back[2] - .03
        self.part("ransel", box(.33, .21, .54), mats["pack"], "spine02", (0, y - .085, zc), .07)
        self.part("tutup", box(.30, .23, .13), mats["pack2"], "spine02", (0, y - .085, zc + .31), .05)
        self.part("matras", tube(.062, .40), mats["mat"], "spine02", (0, y - .10, zc - .33), .012, (0, math.pi / 2, 0))
        for s in (-1, 1):
            self.part("saku", box(.07, .15, .26), mats["pack2"], "spine02", (s * .19, y - .085, zc - .10), .03)
            self.part("tali", box(.022, .02, .50), mats["dark"], "spine02", (s * .09, y - .195, zc - .02), .006)
        self.part("kapak", tube(.011, .62), mats["metal"], "spine02", (.12, y - .215, zc + .10), 0, (0, math.radians(8), 0))
        self.part("kapak2", box(.24, .012, .028), mats["metal"], "spine02", (.165, y - .215, zc + .41), .005, (0, math.radians(14), 0))
        eye = self.head_of("eye.L")
        f = self.rest[(abs(self.rest[:, 0]) < .03) & (abs(self.rest[:, 2] - eye[2]) < .03), 1].max()
        self.part("kacamata", box(.165, .07, .085), mats["lens"], "head", (0, f - .012, eye[2] + .005), .03)
        self.poles = [self.part("tongkat", tube(.0085, 1.0), mats["metal"], None, (0, 0, 0)) for _ in "LR"]

    def pose(self, t, action="climb"):
        """action: climb (tongkat), walk, carry, stand, aim, wave. Selain climb dipakai adegan arctic."""
        g = self.ground
        moving = action in ("climb", "walk", "carry")
        feet = foot_path if moving else lambda t, s: (.07 if s == "L" else -.07, 0.0, None)
        by = body_y(t) if moving else 0.0
        ph = 2 * math.pi * t / (2 * STEP_T) if moving else math.pi / 2
        gz = g(0, by)
        sway = .022 * math.cos(ph - .9) if moving else 0                       # berat badan pindah ke kaki yang menapak
        pelvis = self.head_of("root")
        W, G = {}, {}                                         # rotasi dunia dan matriks 4x4 tiap tulang
        spin = {"root": rot("Z", 5 * math.sin(ph) if moving else 0) @ rot("X", -9 if action == "climb" else -2)}
        for i, b in enumerate(("spine05", "spine04", "spine03", "spine02", "spine01")):
            spin[b] = rot("X", -3.2 if action == "climb" else -.6) @ rot("Z", -2 * math.sin(ph) if moving else .3 * math.sin(1.3 * t))
        spin["neck01"], spin["head"] = rot("X", 9), rot("X", 6) @ rot("Z", 7 * math.sin(t * .8 + .4))
        self.at = np.array([-sway, by + .05, gz + pelvis[2] - .04 + .018 * math.cos(2 * ph)])
        ik = {}

        def place(b, R, head):
            m = np.eye(4)
            m[:3, :3], m[:3, 3] = R, head - R @ self.head_of(b)
            W[b], G[b] = R, m

        tips = {}
        for b, (par, head, _) in self.bones.items():
            if par is None:
                place(b, spin.get(b, np.eye(3)), self.at)
                continue
            h = G[par][:3, :3] @ head + G[par][:3, 3]
            R = W[par]
            s = b[-1]
            if b in ("upperleg01.L", "upperleg01.R"):
                y, lift, u = feet(t, s)
                x = SIDE[s] * .125
                foot = "foot." + s
                sole = self.head_of(foot)[2]
                tilt = math.degrees(math.atan2(g(x, y + .12) - g(x, y - .12), .24))
                pitch = tilt if u is None else tilt - 38 * math.sin(math.pi * min(u * 1.5, 1)) * (1 - u) + 8 * u * (1 - u)
                goal = np.array([x, y - .06, g(x, y) + lift + sole - .012])
                ik[s] = self.limb(h, goal, ("upperleg01." + s, "lowerleg01." + s, foot), np.array([.10 * SIDE[s], 1, .1]))
                ik["foot." + s] = rot("Z", -7 * SIDE[s]) @ rot("X", pitch)
                R = ik[s][0]
            elif b in ("lowerleg01.L", "lowerleg01.R"):
                R = ik[s][1]
            elif b in ("foot.L", "foot.R"):
                R = ik[b]
            elif b in ("upperarm01.L", "upperarm01.R"):
                o = "R" if s == "L" else "L"                    # tongkat maju bersama kaki seberang
                y, lift, _ = feet(t, o)
                x = SIDE[s] * .40
                tip = np.array([x, y + .30, g(x, y + .30) + lift * .55 - .03])
                swing = (y - by) * .40
                hand = np.array([SIDE[s] * .33 + self.at[0], by + .33 + swing, gz + 1.03 + lift * .25])
                pole = np.array([.55 * SIDE[s], -.6, -.7])
                if action != "climb":
                    hand = np.array([SIDE[s] * .31, by + .03 + swing * .7, gz + .80])
                    if action == "carry":
                        hand = np.array([SIDE[s] * .20, by + .34, gz + 1.02])
                    elif action == "aim":
                        hand = np.array([.10, .16, gz + 1.36] if s == "R" else [.06, .50, gz + 1.33])
                    elif action == "wave" and s == "R":
                        hand = np.array([.46 + .13 * math.sin(5.5 * t), .05, gz + 1.82])
                tips[s] = (tip, hand)
                ik["a" + s] = self.limb(h, hand, ("upperarm01." + s, "lowerarm01." + s, "wrist." + s), pole)
                R = ik["a" + s][0]
            elif b in ("lowerarm01.L", "lowerarm01.R"):
                R = ik["a" + s][1]
            elif b.startswith("finger") and not b.startswith("finger1"):
                R = W[par] @ self.curl(s, 52)
            elif b in spin:
                R = W[par] @ spin[b]
            place(b, R, h)
        self.G = G
        M = np.stack([G[b] for b in self.bones])[:, :3]
        T = np.tensordot(self.w, M, 1)
        co = np.einsum("nij,nj->ni", T[:, :, :3], self.rest) + T[:, :, 3]
        self.obj.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
        self.obj.data.update()
        for o, b, base in self.parts:
            if b:
                o.matrix_basis = Matrix(G[b].tolist()) @ base
        for o, s in zip(self.poles, "LR"):
            tip, wrist = tips[s]
            palm = G["metacarpal3." + s] @ np.append(self.bones["metacarpal3." + s][2], 1)
            a = palm[:3] + unit(palm[:3] - tip) * .09
            o.matrix_basis = Matrix.LocRotScale(((a + tip) / 2).tolist(), Matrix(frame(a - tip, np.array([0, 1., 0]))[:, [1, 2, 0]].tolist()).to_quaternion(),
                                                (1, 1, float(np.linalg.norm(a - tip))))

    def curl(self, s, deg):
        a = unit(self.head_of("finger2-1." + s) - self.head_of("finger5-1." + s))
        return np.array(Matrix.Rotation(math.radians(deg * SIDE[s]), 3, a.tolist()))

    def limb(self, h, goal, names, pole):
        """Dua ruas: kembalikan rotasi dunia ruas atas dan bawah supaya ujungnya sampai di goal."""
        a, b, c = (self.head_of(n) for n in names)
        l1, l2 = np.linalg.norm(b - a), np.linalg.norm(c - b)
        v = goal - h
        d = min(np.linalg.norm(v), (l1 + l2) * .995)
        u = unit(v)
        k = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        side = unit(pole - u * np.dot(u, pole))
        mid = h + u * k + side * math.sqrt(max(l1 * l1 - k * k, 0))
        end = h + u * d
        rp = np.array([0, 1., 0]) if "leg" in names[0] else np.array([0, -1., 0])
        return (frame(mid - h, side) @ frame(b - a, rp).T, frame(end - mid, side) @ frame(c - b, rp).T)


def box(x, y, z):
    me = bpy.data.meshes.new("kotak")
    v = [(a * x / 2, b * y / 2, c * z / 2) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    return me


def tube(r, h, n=20):
    me = bpy.data.meshes.new("tabung")
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    v = [(r * math.cos(x), r * math.sin(x), z) for z in (-h / 2, h / 2) for x in a]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    me.from_pydata(v, [], f)
    return me
