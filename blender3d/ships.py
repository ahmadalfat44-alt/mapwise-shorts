# SPDX-License-Identifier: GPL-3.0-or-later
"""Kapal buatan kode, satuan meter: haluan +Y, permukaan air z = 0. Bentuk umum tahun 1940-an, bukan replika kapal tertentu."""
import math

import numpy as np


class Parts:
    """Kumpulan potongan bentuk dalam satu mesh dengan beberapa bahan."""

    def __init__(self):
        self.v, self.f, self.m, self.n = [], [], [], 0

    def put(self, co, faces, mat):
        self.v.append(np.asarray(co, float).reshape(-1, 3))
        self.f += [[i + self.n for i in q] for q in faces]
        self.m += [mat] * len(faces)
        self.n += len(self.v[-1])

    def grid(self, co, mat, flip=False):
        h, w = co.shape[:2]
        q = [[j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i] for j in range(h - 1) for i in range(w - 1)]
        self.put(co, [x[::-1] for x in q] if flip else q, mat)

    def box(self, x, y, z, sx, sy, sz, mat, top=(1, 1), lean=0.0):
        """Balok berdiri di z; `top` = skala atap, `lean` = atap bergeser ke arah haluan."""
        c = [[x + a * sx / 2 * k, y + b * sy / 2 * l + d, z + h] for h, k, l, d in ((0, 1, 1, 0), (sz, *top, lean))
             for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.put(c, [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], mat)

    def rod(self, a, b, r, mat, r2=None, n=8):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = (b - a) / np.linalg.norm(b - a)
        u = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0])
        u /= np.linalg.norm(u)
        w, t = np.cross(d, u), np.arange(n) * 2 * np.pi / n
        ring = np.cos(t)[:, None] * u + np.sin(t)[:, None] * w
        self.put(np.vstack([a + ring * r, b + ring * (r if r2 is None else r2)]),
                 [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n))[::-1], list(range(n, 2 * n))], mat)

    def rail(self, pts, mat, h=1.05, gap=2.2, r=.03):
        for a, b in zip(pts, pts[1:]):
            a, b = np.asarray(a, float), np.asarray(b, float)
            k = max(1, round(np.linalg.norm(b - a) / gap))
            for i in range(k + 1):
                p = a + (b - a) * i / k
                self.rod(p, p + [0, 0, h], r, mat, n=4)
            for q in (h, h * .55):
                self.rod(a + [0, 0, q], b + [0, 0, q], r * .8, mat, n=4)

    def mesh(self):
        return np.vstack(self.v), self.f, self.m


class Hull:
    """Lambung dari penampang: s 0 buritan sampai 1 haluan, f 0 lunas sampai 1 geladak."""

    def __init__(self, L, B, draft, free, fwd=2.5, aft=.6, bow=.32, stern=.22, rake=5.0, over=3.0, rise=.2, full=.75):
        self.__dict__.update(locals())

    def deck(self, s):
        return self.free + self.fwd * np.clip((s - .45) / .55, 0, 1) ** 2 + self.aft * np.clip((.4 - s) / .4, 0, 1) ** 2

    def at(self, s, f):
        s, f = np.broadcast_arrays(np.asarray(s, float), np.asarray(f, float))
        keel = -self.draft * (1 - np.clip((s - (1 - self.rise)) / self.rise, 0, 1) ** 1.5 * .97)
        keel = keel * (1 - np.clip((.12 - s) / .12, 0, 1) ** 2 * .6)
        z = keel + (self.deck(s) - keel) * f
        a = np.clip((s - 1 + self.bow) / self.bow, 0, 1)
        b = np.clip((self.stern - s) / self.stern, 0, 1)
        plan = (1 - a ** (1.55 + 1.3 * f)) * (1 - b ** (2 + 2 * f)) ** (.5 + .5 * (1 - f))
        sec = (1 - (1 - np.minimum(f / self.full, 1)) ** 2.4) ** .55
        w = self.B / 2 * plan * sec * (1 + .05 * np.clip(f - self.full, 0, 1))
        y = self.L * (s - .5) + self.rake * f ** 1.3 * a ** 3 - self.over * f ** 2 * b ** 2
        return w, y, z

    def build(self, p, mat, deckmat, bulwark=1.0, ns=90, nf=22):
        s, f = np.meshgrid(np.linspace(0, 1, ns), np.linspace(0, 1, nf), indexing="ij")
        w, y, z = self.at(s, f)
        for k in (1, -1):
            p.grid(np.stack([k * w, y, z], -1), mat, flip=k < 0)
        w, y, z = self.at(np.linspace(0, 1, ns), 1.0)
        w = np.maximum(w - .12, 0)
        for k in (1, -1):                                   # sisi dalam pagar lambung
            p.grid(np.stack([np.stack([k * w, y, z], -1), np.stack([k * w, y, z - bulwark], -1)], 1), mat, flip=k > 0)
        x = np.linspace(-1, 1, 5)[None] * w[:, None]
        p.grid(np.stack([x, np.repeat(y[:, None], 5, 1), np.repeat((z - bulwark)[:, None], 5, 1)], -1), deckmat, flip=True)

    def ports(self, p, mat, f, s0, s1, gap, r=.24):
        for s in np.arange(s0, s1, gap / self.L):
            w, y, z = (float(q) for q in self.at(s, f))
            for k in (1, -1):
                p.rod([k * (w - .1), y, z], [k * (w + .05), y, z], r, mat, n=8)


def windows(p, x, y0, y1, z, mat, gap=1.5, size=(.7, .75)):
    """Deret jendela di kedua sisi bangunan selebar 2x."""
    for y in np.arange(y0, y1, gap):
        for k in (1, -1):
            p.box(k * x, y, z, .08, size[0], size[1], mat)


def boat(p, x, y, z, mat, top, L=7.5):
    h = Hull(L, 2.2, .8, .5, fwd=.35, aft=.25, bow=.45, stern=.35, rake=.3, over=.2, rise=.35)
    q = Parts()
    h.build(q, mat, top, bulwark=.1, ns=16, nf=6)
    v, f, m = q.mesh()
    p.v.append(v + [x, y, z + .8])
    p.f += [[i + p.n for i in k] for k in f]
    p.m += m
    p.n += len(v)
    for k in (-2.4, 2.4):
        p.rod([x * .82, y + k, z - 1], [x * .86, y + k, z + 2.6], .1, mat, n=6)
        p.rod([x * .86, y + k, z + 2.6], [x, y + k, z + 2.8], .09, mat, n=6)


def icebreaker():
    """Pemecah es sekitar 82 m: lambung lebar membulat, haluan landai, bangunan atas bertingkat."""
    p, h = Parts(), Hull(82, 19.4, 8, 4.6, fwd=3.4, aft=.5, bow=.42, stern=.34, rake=7.5, over=2.5, rise=.3, full=.7)
    h.build(p, "hull", "deck")
    h.ports(p, "glass", .86, .2, .84, 2.6)
    h.ports(p, "glass", .73, .26, .74, 3.4)
    d = 3.7
    p.box(0, -2, d, 14.6, 34, 2.7, "paint")
    p.box(0, 1.5, d + 2.7, 12.6, 25, 2.6, "paint")
    p.box(0, 5.5, d + 5.3, 11, 14, 2.6, "paint")
    p.box(0, 8, d + 7.9, 15.4, 5.6, 2.7, "paint", top=(.98, .94))          # anjungan dengan sayap kiri kanan
    p.box(0, 7.4, d + 10.6, 6, 3.6, 1.3, "paint")
    for x in np.arange(-6.6, 6.7, 1.1):
        p.box(x, 10.72, d + 9.2, .8, .16, .95, "glass")
    windows(p, 7.64, 6.2, 10.4, d + 9.2, "glass", 1.1)
    windows(p, 7.31, -17, 14, d + 1.2, "glass", 2.3, (.55, .55))
    windows(p, 6.31, -9.5, 13, d + 3.9, "glass", 2.1, (.6, .6))
    windows(p, 5.51, .5, 11.5, d + 6.5, "glass", 1.9, (.6, .6))
    p.rail([[-7.2, -18.5, d + 2.7], [-7.2, 14.6, d + 2.7], [7.2, 14.6, d + 2.7], [7.2, -18.5, d + 2.7], [-7.2, -18.5, d + 2.7]], "paint")
    p.rail([[-6.2, -10.8, d + 5.3], [-6.2, 13.8, d + 5.3], [6.2, 13.8, d + 5.3], [6.2, -10.8, d + 5.3], [-6.2, -10.8, d + 5.3]], "paint")
    p.box(0, -4.6, d + 5.3, 4.4, 6.4, 7.6, "paint", top=(.86, .86), lean=-.5)      # cerobong
    p.box(0, -5.05, d + 12.4, 4.0, 5.8, .9, "black", top=(.97, .97))
    p.rod([0, 4.2, d + 10], [0, 3.6, d + 27], .36, "paint", .16)                # tiang depan
    p.rod([-4.4, 3.8, d + 21], [4.4, 3.8, d + 21], .1, "paint")
    p.rod([-2.6, 3.7, d + 24], [2.6, 3.7, d + 24], .08, "paint")
    p.rod([0, 3.9, d + 17.6], [0, 3.9, d + 19.4], .95, "paint", 1.15, n=14)
    for k in (-1, 1):
        p.rod([k * 1.9, 1.6, d + 10.6], [0, 3.8, d + 20], .13, "paint")
        for a, b in (((k * 4.4, 3.8, d + 21), (k * 6.5, -8, d + 5.4)), ((0, 3.6, d + 26.6), (k * 7, 14, d + 3))):
            p.rod(a, b, .035, "black", n=4)
    p.rod([0, -21, d], [0, -21, d + 17], .34, "paint", .2)                      # tiang belakang dan derek
    for k in (-1, 1):
        p.rod([k * .6, -21.4, d + 1.5], [k * 4.6, -33, d + 9], .2, "paint", .12)
        p.rod([0, -21, d + 16.4], [k * 4.6, -33, d + 9], .035, "black", n=4)
        boat(p, k * 7.7, -8.5, d + 4.2, "paint", "canvas")
        p.box(k * 3.4, 22.5, d + .3, 1.3, 1.6, 1.0, "paint")                 # mesin jangkar
        p.rod([k * 5.6, -14, d + 2.7], [k * 5.6, -14, d + 4.1], .75, "paint", n=12)
    p.rod([0, 21, d], [0, 21, d + 1.4], 2.1, "paint", 1.9, n=18)                 # meriam depan
    p.box(0, 21.2, d + 1.4, 3.4, 4, 2.3, "paint", top=(.8, .72), lean=-.3)
    p.rod([0, 22.8, d + 2.8], [0, 28.4, d + 3.7], .15, "paint", .11)
    p.box(0, -29, d, 7, 9, .7, "deck")
    for x, y, a, b, c in ((-3, -27, 2.2, 3, 1.6), (.4, -30, 2.4, 2.4, 1.3), (2.8, -26.6, 1.8, 2.6, 1.9), (-2.2, 17, 1.6, 1.2, 1)):
        p.box(x, y, d + .6, a, b, c, "canvas", top=(.9, .92))
    return p, h


def freighter():
    """Kapal kargo sekitar 140 m: bangunan di tengah, palka dan tiang derek di depan dan belakang."""
    p, h = Parts(), Hull(138, 19, 7, 6, fwd=3, aft=1.2, bow=.26, stern=.2, rake=6, over=5, rise=.07, full=.45)
    h.build(p, "hull", "deck")
    h.ports(p, "glass", .82, .3, .62, 3.2)
    d = 5
    for w, y0, y1, z, t in ((16, -14, 16, 0, 2.8), (14.6, -11, 14, 2.8, 2.7), (13, -7, 12, 5.5, 2.7), (16.5, 4, 11, 8.2, 2.7)):
        p.box(0, (y0 + y1) / 2, d + z, w, y1 - y0, t, "paint")
        windows(p, w / 2 + .01, y0 + 1.5, y1 - 1, d + z + 1.2, "glass", 2.1)
    for x in np.arange(-7, 7.1, 1.25):
        p.box(x, 11.05, d + 9.4, .9, .16, .95, "glass")
    p.rod([0, -3.5, d + 8.2], [0, -4.2, d + 16.5], 2.4, "paint", 2.2, n=18)
    p.rod([0, -4.2, d + 16.2], [0, -4.25, d + 17], 2.25, "black", 2.25, n=18)
    p.rail([[-7.9, -13.6, d + 2.8], [-7.9, 15.6, d + 2.8], [7.9, 15.6, d + 2.8], [7.9, -13.6, d + 2.8]], "paint", gap=3)
    for y in (46, 27, -27, -47):
        for k in (-1, 1):
            p.rod([k * 4, y, d], [k * 4, y, d + 15], .5, "paint", .36)
            for e in (-1, 1):
                p.rod([k * 3.8, y + e * .7, d + 2], [k * 1.6, y + e * 11, d + 11], .2, "paint", .14)
                p.rod([k * 4, y, d + 14.8], [k * 1.6, y + e * 11, d + 11], .04, "black", n=4)
        p.rod([-4, y, d + 14], [4, y, d + 14], .28, "paint")
    for y in (53, 36.5, 20.5, -20, -37, -53):
        p.box(0, y, d, 7.4, 7.6, 1.2, "canvas")
    for k in (-1, 1):
        for y in (-8, 2):
            boat(p, k * 8.4, y, d + 6.4, "paint", "canvas", 8)
    p.rod([0, 7, d + 10.9], [0, 6.6, d + 23], .26, "paint", .12)
    return p, h


SUB = np.array([[0, .22], [.1, .62], [.25, .9], [.42, 1], [.56, .93], [.68, .74], [.78, .56], [.9, .49], [1, .46]])


class SubHull(Hull):
    """Lambung kapal selam sekitar 67 m: tangki samping membulat, geladak sempit di atasnya."""

    def at(self, s, f):
        s, f = np.broadcast_arrays(np.asarray(s, float), np.asarray(f, float))
        a, b = np.clip((s - .58) / .42, 0, 1), np.clip((.46 - s) / .46, 0, 1)
        keel = -self.draft * (1 - .75 * a ** 4) * (1 - .5 * b ** 3)
        z = keel + (self.free + 1.0 * a ** 2 - .75 * b ** 2 - keel) * f
        up = np.clip((f - .75) / .25, 0, 1)
        tank = (1 - a ** 2.1) * (1 - b ** 2.3)
        deck = (1 - a ** 3.2) * (1 - b ** 2.6)
        w = self.B / 2 * np.interp(f, *SUB.T) * (tank * (1 - up) + deck * up)
        return w, self.L * (s - .5) + 1.6 * a ** 6 * f, z


def submarine(gun=True):
    p, h = Parts(), SubHull(67, 6.2, 4.7, 1.25)
    h.build(p, "sub", "slats", bulwark=.02, ns=120, nf=30)
    d = 1.23
    for s in np.arange(.2, .84, .0125):                                  # lubang aliran di sisi geladak
        w, y, z = (float(q) for q in h.at(s, .86))
        for k in (1, -1):
            p.box(k * (w + .0), y, z, .07, .5, .16, "black")
    t = np.linspace(0, 2 * np.pi, 41)[:-1]                               # menara, haluannya menyempit
    n, prof = len(t), []
    for z, k in ((0, 1.04), (.5, 1), (2.1, .97), (2.35, 1.06), (2.6, 1.0), (3.2, 1.04)):
        prof.append(np.stack([1.12 * k * np.sin(t) * (1 - .18 * np.cos(t)), 3 + 2.35 * k * np.cos(t), np.full(n, d + z)], -1))
    prof = np.array(prof)
    p.grid(np.concatenate([prof, prof[:, :1]], 1), "sub", flip=True)
    p.put(prof[-1] * [.9, 1, 1] + [0, 0, -1.05], [list(range(n))[::-1]], "slats")
    p.box(0, -1.9, d + 1.9, 2.5, 4.6, .14, "slats")                      # anjungan meriam udara di belakang menara
    p.box(0, -1.7, d, 1.2, 3.6, 1.9, "sub", top=(1, 1))
    p.rail([[-1.2, .4, d + 2], [-1.22, -3.2, d + 2], [-.7, -4.15, d + 2], [.7, -4.15, d + 2], [1.22, -3.2, d + 2], [1.2, .4, d + 2]], "sub", 1.1, .9, .028)
    p.rod([0, -2.5, d + 2], [0, -2.5, d + 3.1], .12, "sub", .08)
    p.rod([0, -2.9, d + 3.05], [0, -.9, d + 3.65], .05, "sub", .03)
    p.rod([0, 2.6, d + 2], [0, 2.6, d + 5.1], .13, "sub", .1)              # periskop
    p.rod([0, 1.7, d + 2], [0, 1.7, d + 4.5], .09, "sub", .06)
    p.rod([-.7, 1.2, d + 3], [-.7, 1.2, d + 6.4], .025, "sub", n=5)
    if gun:
        p.rod([0, 8.6, d], [0, 8.6, d + .95], .42, "sub", .3, n=12)             # meriam geladak
        p.box(0, 8.6, d + .9, .55, 1.3, .5, "sub")
        p.rod([0, 9, d + 1.2], [0, 12.6, d + 1.45], .085, "sub", .055)
    bow, stern = [0, 33.6, d + 1.2], [0, -31, d + .1]
    p.rod([0, 32.6, d + .85], bow, .06, "sub")
    for k in (-1, 1):
        p.rod([k * .25, 32.2, d + 1.1], [k * .75, 4.6, d + 3.1], .022, "black", n=4)
        p.rod([k * .75, .8, d + 3.1], [k * .3, -30, d + .4], .022, "black", n=4)
        p.box(k * 1.9, 27, -2.6, 2.4, 1.3, .14, "sub", top=(1, .8))          # sirip kendali
        p.box(k * 1.9, -29.5, -2.8, 3.0, 1.5, .14, "sub", top=(1, .8))
        p.box(k * .95, -31.6, -3.3, .1, 1.3, 2.3, "sub")
        for q in range(3):
            a = q * 2.094 + .4
            c = np.array([k * .95, -30.4, -2.5])
            p.rod(c, c + [math.sin(a) * .75, .1, math.cos(a) * .75], .17, "sub", .08, n=6)
    return p, h


def sail(p, pts, belly, mat="sail", n=10):
    """Layar empat sudut (a, b atas; c, d bawah), menggembung ke arah +X sebesar `belly` meter."""
    a, b, c, d = (np.asarray(q, float) for q in pts)
    u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n))
    top, low = a + (b - a) * u[..., None], d + (c - d) * u[..., None]
    co = top + (low - top) * v[..., None]
    co[..., 0] += belly * np.sin(np.pi * u) * np.sin(np.pi * np.clip(v * .85 + .1, 0, 1))
    p.grid(co, mat)


def schooner():
    """Sekunar dua tiang gaya 1920-an, sekitar 34 m."""
    p, h = Parts(), Hull(34, 7.8, 3.2, 1.9, fwd=1.4, aft=.8, bow=.36, stern=.26, rake=3.6, over=2.6, rise=.25, full=.72)
    h.build(p, "wood", "deck", bulwark=.7)
    d = 1.4
    p.box(0, -8.5, d, 3.8, 5, 1.7, "paint", top=(.9, .92))
    windows(p, 1.9, -10.4, -6.4, d + .8, "glass", 1.3, (.5, .5))
    p.box(0, 1, d, 2.6, 3, .6, "canvas")
    for y, tall, boom in ((5.5, 23, 9.5), (-4.5, 26, 11.5)):
        p.rod([0, y, d - .5], [0, y - .7, d + tall], .28, "wood", .1)
        low, up = d + 2.6, d + tall * .62
        p.rod([0, y - .2, low], [0, y - boom, low + .3], .14, "wood")
        p.rod([0, y - .45, up], [0, y - boom * .68, up + 4.2], .11, "wood")
        sail(p, ([0, y - .55, up - .2], [0, y - boom * .66, up + 4], [0, y - boom + .2, low + .5], [0, y - .3, low + .2]), 1.3)
        for k in (-1, 1):
            for off in (-.9, .9):
                p.rod([0, y - .6, d + tall * .8], [k * 3.5, y + off, d + .3], .03, "black", n=4)
    bow = np.array([0, 21.5, d + 2.3])
    p.rod([0, 15, d + .6], bow, .16, "wood", .08)
    for a, foot in ((19, (13.5, 1.7)), (15.5, (9.5, 1.9))):
        head = np.array([0, 5.5 - .7 * a / 23, d + a])
        sail(p, (head, head + [0, .05, -.1], [0, foot[0], d + foot[1] + 1], [0, 6.2, d + 2.4]), .9)
        p.rod(head, [0, foot[0] + 2, d + 1.8], .03, "black", n=4)
    p.rail([[-3.0, -13, d + .2], [-3.6, -4, d], [-3.6, 4, d], [-2.4, 11, d + .2]], "wood", .9, 2.4, .05)
    p.rail([[3.0, -13, d + .2], [3.6, -4, d], [3.6, 4, d], [2.4, 11, d + .2]], "wood", .9, 2.4, .05)
    return p, h


def drifter():
    """Kapal motor kecil kosong sekitar 21 m (bukan replika kapal tertentu)."""
    p, h = Parts(), Hull(21, 6.2, 2.0, 1.5, fwd=1.1, aft=.3, bow=.38, stern=.2, rake=1.8, over=.8, rise=.3, full=.66)
    h.build(p, "paint", "deck", bulwark=.6)
    h.ports(p, "glass", .72, .25, .7, 2.2, .18)
    d = 1.0
    p.box(0, -3.5, d, 4.0, 7, 2.1, "paint", top=(.95, .96))
    p.box(0, -1.8, d + 2.1, 3.0, 3, 1.8, "paint", top=(.9, .85))
    windows(p, 2.0, -6.2, -.6, d + 1.0, "glass", 1.4, (.6, .55))
    for x in (-1.0, 0, 1.0):
        p.box(x, -.3, d + 2.9, .7, .1, .65, "glass")
    p.rod([0, 2.5, d], [0, 2.2, d + 7.5], .16, "wood", .08)
    p.rod([0, 2.3, d + 4.5], [0, 7.5, d + 3.2], .08, "wood")
    p.rail([[-2.4, -9, d + .2], [-2.8, 0, d + .1], [-1.9, 6, d + .4]], "black", .8, 2, .04)
    p.rail([[2.4, -9, d + .2], [2.8, 0, d + .1], [1.9, 6, d + .4]], "black", .8, 2, .04)
    return p, h


def joyita(damaged=False):
    """Kapal motor kayu putih sekitar 21 m (rekonstruksi bentuk umum MV Joyita, bukan gambar teknik). `damaged`: flying
    bridge hancur, hanya tiang patah dan papan berserak."""
    p, h = Parts(), Hull(21, 5.6, 1.9, 1.25, fwd=1.0, aft=.35, bow=.38, stern=.22, rake=1.7, over=1.0, rise=.28, full=.68)
    h.build(p, "white", "deck", bulwark=.65)
    h.ports(p, "glass", .72, .3, .66, 2.0, .17)
    d = .62
    p.box(0, -3.2, d, 3.5, 7.4, 2.1, "white", top=(.97, .97))               # rumah geladak
    p.box(0, 1.4, d, 3.0, 2.0, 2.45, "white", top=(.9, .85))                # ruang kemudi
    windows(p, 1.71, -6.2, .2, d + 1.05, "glass", 1.25, (.62, .55))
    windows(p, 1.47, .9, 2.0, d + 1.45, "glass", .8, (.55, .55))
    for x in (-.85, 0, .85):
        p.box(x, 2.38, d + 1.5, .6, .08, .55, "glass")
    p.box(0, -3.2, d + 2.1, 3.7, 7.6, .09, "wood")
    top = d + 2.2
    if damaged:
        r = np.random.default_rng(8)
        for x, y in ((-1.6, .2), (1.6, .2), (-1.6, -3.0), (1.6, -5.8), (-1.6, -5.8)):
            p.rod([x, y, top], [x + r.uniform(-.25, .25), y + r.uniform(-.3, .3), top + r.uniform(.25, .9)], .05, "wood", .02, n=5)
        for _ in range(26):
            a = np.array([r.uniform(-1.6, 1.6), r.uniform(-6.4, .8), top + r.uniform(0, .18)])
            t = r.uniform(0, 6.3)
            p.rod(a, a + [np.cos(t) * r.uniform(.4, 1.5), np.sin(t) * r.uniform(.4, 1.5), r.uniform(-.05, .35)], r.uniform(.025, .06), "wood", n=4)
    else:                                                                   # flying bridge: pagar, meja kemudi, atap kanvas
        p.rail([[-1.6, -2.6, top], [-1.6, 1.0, top], [1.6, 1.0, top], [1.6, -2.6, top], [-1.6, -2.6, top]], "white", .95, 1.2, .035)
        p.box(0, .55, top, 1.3, .5, .95, "wood")
        for x in (-1.45, 1.45):
            for y in (-2.45, .2):
                p.rod([x, y, top], [x, y, top + 2.0], .035, "white", n=6)
        p.box(0, -1.1, top + 2.0, 3.2, 3.0, .07, "canvas")
    p.rod([0, -5.4, top], [0, -5.6, top + 1.4], .28, "white", .26, n=14)    # cerobong
    p.rod([0, -5.59, top + 1.35], [0, -5.62, top + 1.65], .28, "black", .28, n=14)
    p.rod([0, 3.2, d], [0, 3.0, d + 8.5], .13, "wood", .07)
    p.rod([0, 3.1, d + 3.6], [0, 8.2, d + 2.6], .07, "wood")
    p.rod([-1.1, 3.05, d + 6.6], [1.1, 3.05, d + 6.6], .04, "wood")
    for a, b in (((0, 3.0, d + 8.4), (0, 10.6, d + 1.9)), ((0, 3.0, d + 8.4), (0, -5.0, top + .2))):
        p.rod(a, b, .015, "black", n=4)
    for k in (-1, 1):
        p.rail([[k * 2.35, -9.6, d + .15], [k * 2.7, -4, d], [k * 2.7, 2, d], [k * 2.05, 6.5, d + .25], [k * .5, 10.0, d + 1.0]], "white", .95, 1.6, .035)
    for x, y, a, b, c in ((.9, 5.6, 1.1, 1.3, .7), (-.8, 4.6, .9, .9, .6), (0, -8.2, 1.6, 1.4, .55)):
        p.box(x, y, d, a, b, c, "canvas", top=(.9, .92))
    for x, y in ((-1.0, 6.9), (1.3, 3.8)):                                  # drum minyak kosong
        p.rod([x, y, d], [x, y, d + .85], .3, "slats", n=14)
    return p, h


def carley():
    """Rakit Carley: cincin lonjong berlapis kanvas dengan lantai bilah kayu."""
    p = Parts()
    t = np.linspace(0, 2 * np.pi, 33)
    c = np.stack([np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .6 * .85, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .6 * 1.35, 0 * t + .12], -1)
    for a, b in zip(c, c[1:]):
        p.rod(a, b, .2, "raft", n=10)
    for y in np.arange(-.95, 1.0, .22):
        p.box(0, y, -.05, 1.3, .15, .05, "wood")
    for i in range(0, 32, 4):
        p.rod(c[i] + [0, 0, .2], c[i + 4] + [0, 0, .12], .016, "black", n=4)
    return p, None


def dinghy():
    p, h = Parts(), Hull(4.6, 1.7, .25, .42, fwd=.2, aft=.1, bow=.45, stern=.2, rake=.3, over=.1, rise=.35)
    h.build(p, "wood", "deck", bulwark=.34, ns=24, nf=8)
    for y in (-1.1, .1, 1.1):
        p.box(0, y, .18, 1.35 - abs(y) * .2, .22, .05, "wood")
    return p, h
