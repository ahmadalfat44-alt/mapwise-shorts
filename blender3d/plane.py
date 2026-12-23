# SPDX-License-Identifier: GPL-3.0-or-later
"""Pesawat amfibi patroli bermesin dua gaya 1940-an, buatan kode. Meter, hidung ke +Y. Bentuk umum tanpa lambang apa pun."""
import math

import numpy as np

from ships import Hull, Parts

# y, setengah lebar, z bawah, z atas
BODY = np.array([[-12.9, .16, 1.2, 1.55], [-12, .42, .85, 1.75], [-9, .86, -.2, 2.0], [-5.5, 1.22, -1.2, 2.25], [-2.2, 1.45, -1.95, 2.45],
                 [-1.9, 1.5, -2.35, 2.45], [2, 1.6, -2.45, 2.5], [5, 1.58, -2.4, 2.45], [6.6, 1.55, -2.3, 2.75], [7.8, 1.5, -2.1, 2.3],
                 [9, 1.38, -1.75, 1.35], [10.2, 1.1, -1.2, 1.0], [11, .72, -.65, .75], [11.45, .3, -.15, .45], [11.55, .02, .1, .2]])
KNEE, TIP = 5.3, 18.0


def ring(w, lo, hi, n=48):
    t = np.arange(n + 1) * 2 * np.pi / n
    c, s = np.cos(t), np.sin(t)
    mid = lo + (hi - lo) * .52
    x = w * np.sign(c) * np.abs(c) ** .8
    up = mid + (hi - mid) * np.abs(s) ** .85
    dn = mid - (mid - lo) * (1 - np.abs(c) ** 1.5)                 # dasar berbentuk V seperti perahu
    return x, np.where(s >= 0, up, dn)


def fuselage(p, y0=-13.0, y1=12.0, torn=0.0, seed=1, skin="navy"):
    """Badan pesawat antara y0 dan y1; `torn` = kasarnya tepi patahan dalam meter."""
    ys = np.linspace(BODY[0, 0], BODY[-1, 0], 190)
    co = []
    for y in ys:
        x, z = ring(*(np.interp(y, BODY[:, 0], BODY[:, k]) for k in (1, 2, 3)))
        co.append(np.stack([x, np.full_like(x, y), z], -1))
    co = np.array(co)
    n = co.shape[1]
    r = np.random.default_rng(seed)
    knots = np.arange(0, n + 2, 2)
    a, b = (y + np.interp(np.arange(n), knots, r.uniform(-1, 1, len(knots))) * torn for y in (y0, y1))
    f = [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(len(ys) - 1) for i in range(n - 1)
         if a[i] <= ys[j] and ys[j + 1] <= b[i]]
    if torn:                                                      # pelat di tepi patahan bengkok tak beraturan
        near = np.exp(-np.minimum(np.abs(ys[:, None] - a), np.abs(ys[:, None] - b)) / .3)[..., None]
        co = co + near * r.uniform(-1, 1, co.shape) * [.13, .10, .13]
    p.put(co, f, skin)
    if torn:
        k = [j for j in range(len(ys)) if y0 + torn < ys[j] < y1 - torn]
        p.put(co * [.94, 1, .94], [[i, j, m, q] for i, j, m, q in f if ys[i // n] > y0 + torn * .4 and ys[i // n] < y1 - torn * .4], "inside")
        for j in k[::9]:                                          # rusuk di dalam badan
            c = co[j] * [.92, 1, .92]
            for i in range(0, n - 1, 2):
                p.rod(c[i], c[min(i + 2, n - 1)], .035, "metal", n=4)
    if y1 > 10:
        nose(p)
    portholes(p, y0 + torn, y1 - torn)


def nose(p):
    for k in (-1, 1):                                             # kaca kokpit, terbagi rangka
        for i, y in enumerate((5.35, 6.05, 6.75)):
            p.box(k * .98, y, 1.98, .62, .56, .40, "glass", top=(.55, 1))
        p.box(k * .42, 7.42, 1.98, .72, .3, .56, "glass", lean=-.42)
        p.box(k * 1.0, 7.18, 1.98, .34, .3, .52, "glass", lean=-.34)
    dome(p, (0, 10.75, .72), .66)


def portholes(p, y0, y1):
    for y in (3.6, 1.2, -3.4, -5.2):
        if not y0 < y < y1:
            continue
        for k in (-1, 1):
            x = float(np.interp(y, BODY[:, 0], BODY[:, 1]))
            p.rod([k * (x - .06), y, .75], [k * (x + .03), y, .75], .2, "glass", n=12)


def dome(p, at, r, n=20):
    t, u = np.meshgrid(np.linspace(0, 2 * np.pi, n + 1), np.linspace(-.3, np.pi / 2, 9))
    p.grid(np.stack([np.cos(t) * np.cos(u), np.sin(t) * np.cos(u), np.sin(u)], -1) * r + at, "glass")


def foil(chord, thick, n=22):
    """Penampang sayap, x 0 di depan, searah jarum jam."""
    c = (1 - np.cos(np.linspace(0, np.pi, n))) / 2
    y = 5 * thick * (.2969 * np.sqrt(c) - .126 * c - .3516 * c ** 2 + .2843 * c ** 3 - .1036 * c ** 4)
    return np.r_[c, c[::-1]] * chord, np.r_[y * 1.15, -y[::-1] * .75] * chord


def surface(p, st, mat, normal=(0, 0, 1)):
    """st: daftar (titik depan, chord, tebal, arah tebal)."""
    co = []
    for lead, chord, th, nm in st:
        c, z = foil(chord, th)
        co.append(np.asarray(lead) + np.stack([0 * c, -c, 0 * c], -1) + z[:, None] * np.asarray(nm) / np.linalg.norm(nm))
    co = np.array(co)
    p.grid(co, mat)
    for e in (co[0], co[-1]):
        p.put(e, [list(range(len(e)))], mat)


def wing(p, k, x0=0.9, skin="navy", floats=True):
    st = []
    for x in np.unique(np.r_[np.linspace(x0, KNEE, 6), np.linspace(KNEE, TIP, 14)]):
        u = np.clip((x - KNEE) / (TIP - KNEE), 0, 1)
        z = 2.2 + 1.75 * np.clip((x - .9) / (KNEE - .9), 0, 1) ** 1.15 + .55 * u
        ch = 4.7 - 2.6 * u - (1.2 * np.clip((u - .93) / .07, 0, 1) ** 2)
        st.append(((k * x, 3.1 - .5 * u - (.5 * np.clip((u - .93) / .07, 0, 1) ** 2), z), ch, .17 - .06 * u, (0, 0, 1)))
    surface(p, st if k > 0 else st[::-1], skin)
    if floats:
        h, q = Hull(4.6, .95, .5, .42, fwd=.1, aft=.1, bow=.5, stern=.6, rake=.3, over=.1, rise=.4), Parts()
        h.build(q, skin, skin, bulwark=.02, ns=24, nf=10)
        v, f, m = q.mesh()
        p.put(v + [k * 13.6, 1.6, 2.0], f, skin)
        for y in (.9, 2.1):
            for s in (-1, 1):
                p.rod([k * 13.6, y, 2.4], [k * (13.6 + s * .7), y - .2, 4.15], .055, skin, n=6)


def engine(p, k, prop=True, skin="navy"):
    c = np.array([k * KNEE, 0, 3.95])
    prof = [(5.55, .55), (5.6, .82), (5.4, .98), (4.9, 1.06), (3.9, 1.05), (3.0, .98), (1.0, .8), (-1.6, .35), (-2.2, .05)]
    t = np.linspace(0, 2 * np.pi, 29)
    p.grid(np.array([np.stack([np.cos(t) * r, np.full_like(t, y), np.sin(t) * r * 1.05], -1) for y, r in prof]) + c, skin, flip=True)
    p.rod(c + [0, 5.2, 0], c + [0, 5.3, 0], .84, "black", n=20)
    for i in range(14):                                          # silinder mesin radial
        a = i * 2 * np.pi / 14
        d = np.array([math.cos(a), 0, math.sin(a)])
        p.rod(c + [0, 5.36, 0] + d * .28, c + [0, 5.36, 0] + d * .76, .085, "metal", n=6)
    p.rod(c + [0, 5.3, 0], c + [0, 6.15, 0], .3, "metal", .14, n=14)
    for s in (-1, 1):
        p.rod(c + [s * .95, 3.6, -.5], c + [s * 1.08, 2.7, -.55], .11, "black", n=8)
    if prop:
        blades(p, c + [0, 5.95, 0], 0)


def blades(p, c, turn, bend=0.0, L=2.35):
    for i in range(4):
        a = i * np.pi / 2 + turn
        d, e = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
        co = []
        for u in np.linspace(.08, 1, 9):
            w = .30 * math.sin(math.pi * min(u * .85 + .12, 1)) ** .6 * .75
            tw = np.radians(62 - 45 * u)
            q = c + d * L * u - np.array([0, bend * u ** 2, 0])
            co.append([q - (e * math.cos(tw) + np.array([0, math.sin(tw), 0])) * w * .5, q + (e * math.cos(tw) + np.array([0, math.sin(tw), 0])) * w * .5])
        p.grid(np.array(co), "black")


def tail(p, skin="navy", sides=(-1, 1)):
    for k in sides:
        di = np.array([math.cos(.27), 0, math.sin(.27)]) * [k, 1, 1]
        up = np.array([-k * math.sin(.27), 0, math.cos(.27)])
        st = [(np.array([0, -9.6 - .2 * u, 1.75]) + di * 4.7 * u, 2.5 - .5 * u, .11, up) for u in np.linspace(.04, 1, 7)]
        surface(p, st if k > 0 else st[::-1], skin)
        o, st = np.array([0, -9.5, 1.75]) + di * 4.7, []
        for v in np.linspace(-1, 1, 13):                          # sirip tegak lonjong, miring mengikuti ekor
            w = max(1 - abs(v) ** 2.6, .03) ** .5
            st.append((o + up * (v * 1.75 + .25) + [0, .55 * w - .35, 0], 2.55 * w, .1, di * [1, 1, 1]))
        surface(p, st, skin)


def whole():
    p = Parts()
    fuselage(p)
    for k in (-1, 1):
        wing(p, k)
        engine(p, k, prop=False)
    tail(p)
    dome(p, (0, -1.0, 2.35), .62)
    return p


def wreck():
    """Potongan bangkai: [(bagian, letak, putaran xyz)], letak dalam meter dari titik nol."""
    out = []
    a = Parts()                                                   # bagian belakang dengan ekor, rebah miring
    fuselage(a, -13, -1.2, .8, 3, "burnt")
    tail(a, "burnt")
    out.append((a, (0, 0, .55), (.05, .30, .15)))
    b = Parts()                                                   # bagian hidung, terpisah dan terputar
    fuselage(b, 2.2, 12, .9, 5, "burnt")
    out.append((b, (3.6, 3.8, 1.0), (-.10, -.38, -.62)))
    c = Parts()                                                   # satu sayap tergeletak
    wing(c, 1, KNEE - .8, "burnt", floats=False)
    engine(c, 1, prop=False, skin="burnt")
    blades(c, np.array([KNEE, 5.95, 3.95]), .5, bend=.9)
    out.append((c, (-15.5, 9.5, -3.15), (.03, .06, 1.12)))
    d, r = Parts(), np.random.default_rng(8)                     # serpihan
    for _ in range(150):
        q = r.normal(0, 1, 2) * [9, 7] + [2, 4]
        s = r.uniform(.2, .85) ** 1.9
        n = r.integers(4, 7)
        t = np.sort(r.uniform(0, 6.28, n))
        R = r.normal(0, .2, 2)
        x, y = np.cos(t) * s, np.sin(t) * s * r.uniform(.4, 1)
        d.put(np.stack([x + q[0], y + q[1], x * R[0] + y * R[1] + r.uniform(0, .12)], -1), [list(range(n))], ["burnt", "metal", "inside"][r.integers(3)])
    out.append((d, (0, 0, 0), (0, 0, 0)))
    return out
