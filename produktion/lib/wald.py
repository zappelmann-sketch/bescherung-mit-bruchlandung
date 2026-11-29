# -*- coding: utf-8 -*-
"""Tannen aus Astquirlen mit Schneepolstern, Waldverteilung."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from . import werkzeug as W
from . import layout as LY


def _branch(bm, rnd, base, ang, L, droop, mi_needle, mi_snow, snowy, width=0.36, twigs=True, tips=None):
    """Hängender Ast als V-förmiger Streifen, optional mit Seitentrieben und Schneepolster."""
    ca, sa = math.cos(ang), math.sin(ang)
    out = Vector((ca, sa, 0))
    side = Vector((-sa, ca, 0))
    seg = 6

    def point(s):
        r = s * L
        z = 0.06 * L * s - droop * L * s * s
        return base + out * r + Vector((0, 0, z))

    def strip(s0, s1, wscale, lift, mi, centre_up, jag):
        left, mid, right = [], [], []
        for k in range(seg + 1):
            s = s0 + (s1 - s0) * k / seg
            p = point(s)
            w = L * width * wscale * math.sin(math.pi * min(1.0, 0.15 + s * 1.05)) ** 0.7
            j = rnd.uniform(-jag, jag) * w
            mid.append(bm.verts.new(p + Vector((0, 0, lift + centre_up * w))))
            left.append(bm.verts.new(p + side * (w / 2 + j) + Vector((0, 0, lift - 0.28 * w))))
            right.append(bm.verts.new(p - side * (w / 2 - j) + Vector((0, 0, lift - 0.28 * w))))
        for k in range(seg):
            for a, b in ((left, mid), (mid, right)):
                f = bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
                f.material_index = mi
                f.smooth = True
    strip(0.0, 1.0, 1.0, 0.0, mi_needle, 0.0, 0.18)
    if twigs and L > 0.08:
        for s_at, sgn in ((0.42, 1), (0.62, -1), (0.55, 1)):
            p0 = point(s_at)
            a2 = ang + sgn * math.radians(rnd.uniform(28, 42))
            _branch_simple(bm, rnd, p0, a2, L * rnd.uniform(0.3, 0.42), droop * 1.2, mi_needle, width)
    if snowy:
        strip(0.12, 0.92, 0.62, 0.012 * L + 0.004, mi_snow, 0.22, 0.12)
    if tips is not None:
        tips.append(point(0.97))


def _branch_simple(bm, rnd, base, ang, L, droop, mi, width):
    out = Vector((math.cos(ang), math.sin(ang), 0))
    side = Vector((-math.sin(ang), math.cos(ang), 0))
    left, right = [], []
    for k in range(5):
        s = k / 4
        p = base + out * (s * L) + Vector((0, 0, -droop * L * s * s))
        w = L * width * 0.9 * math.sin(math.pi * min(1.0, 0.2 + s)) ** 0.7
        left.append(bm.verts.new(p + side * w / 2 + Vector((0, 0, -0.2 * w))))
        right.append(bm.verts.new(p - side * w / 2 + Vector((0, 0, -0.2 * w))))
    for k in range(4):
        f = bm.faces.new((left[k], left[k + 1], right[k + 1], right[k]))
        f.material_index = mi
        f.smooth = True


def fir_mesh(name, seed, snowy=True, whorls=15, radius=0.4, light=False):
    """Einheitstanne (Höhe 1). Gibt Mesh und Astspitzen (für Lichterketten) zurück."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    W.cyl(bm, (0, 0, 0), (0, 0, 0.96), 0.03, 1, seg=10, rad2=0.004)
    tips = []
    z0 = 0.1
    for i in range(whorls):
        t = i / (whorls - 1)
        z = z0 + (0.94 - z0) * t ** 0.95 + rnd.uniform(-0.01, 0.01)
        L = radius * (1.0 - t) ** 0.85 * rnd.uniform(0.9, 1.1) + 0.035
        n_br = max(5, int(9 - 3 * t))
        a0 = rnd.uniform(0, 6.283)
        for k in range(n_br):
            ang = a0 + 2 * math.pi * k / n_br + rnd.uniform(-0.2, 0.2)
            droop = rnd.uniform(0.25, 0.4) * (1.1 - 0.5 * t)
            _branch(bm, rnd, Vector((0, 0, z)), ang, L * rnd.uniform(0.88, 1.08), droop, 0, 2, snowy and t < 0.97,
                    twigs=t < 0.9, tips=tips)
    W.cone(bm, (0, 0, 0.985), 0.012, 0.0, 0.06, 0, seg=6)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me, tips


PROTOS = []


def protos(M):
    if PROTOS:
        return PROTOS
    for i in range(5):
        me, tips = fir_mesh(f"Tanne_Proto_{i}", 100 + i, snowy=True, whorls=13 + i % 3, radius=0.36 + 0.03 * (i % 3))
        for m in (M["nadeln"] if i % 2 else M["nadeln_hell"], M["rinde"], M["schnee"]):
            me.materials.append(m)
        PROTOS.append((me, tips))
    return PROTOS


def place_forest(M, col, obstacles, count_attempts=12000, seed=7):
    rnd = random.Random(seed)
    P = protos(M)
    placed = []
    for i in range(count_attempts):
        x = rnd.uniform(-19.4, 19.4)
        y = rnd.uniform(-13.5, 13.5)
        if math.hypot(x, y - LY.CY_BD) > LY.R_BD - 0.9 and y > LY.CY_BD:
            continue
        if math.hypot(x - LY.VC[0], (y - LY.VC[1]) * 1.1) < 10.5:
            continue
        if any(math.hypot(x - ox, y - oy) < r for ox, oy, r in obstacles):
            continue
        if y < -10.5 and abs(x) < 12:
            continue
        if y < LY.FLAK[1] + 3.5 and abs(x - LY.FLAK[0]) < 5.0:
            continue
        pref = 0.25 + 0.75 * W.sm(-4, 10, y) + 0.4 * W.sm(13, 18, abs(x))
        if rnd.random() > pref:
            continue
        s = rnd.uniform(2.6, 5.0) * (1.0 + 0.35 * W.sm(0, 14, y))
        if any(math.hypot(x - px, y - py) < 0.19 * (s + ps) for px, py, ps in placed):
            continue
        placed.append((x, y, s))
        me, _ = P[rnd.randrange(len(P))]
        W.instance(f"Tanne_{len(placed):03d}", me, col, (x, y, LY.H(x, y) - 0.12), rz=rnd.uniform(0, 6.283),
                   scale=(s * rnd.uniform(0.85, 1.0), s * rnd.uniform(0.85, 1.0), s))
    return placed


def decorated_fir(M, col, name, loc, height, seed, snowy=True, bulbs=80, baubles=0, star=True, bulb_mat="lichterkette"):
    me, tips = fir_mesh(f"{name}_Mesh", seed, snowy=snowy, whorls=16, radius=0.38)
    for m in (M["nadeln"], M["rinde"], M["schnee"] if snowy else M["nadeln"]):
        me.materials.append(m)
    tree = W.instance(name, me, col, loc, scale=height)
    rnd = random.Random(seed + 1)
    bm = bmesh.new()
    sel = rnd.sample(tips, min(len(tips), bulbs + baubles))
    for k, p in enumerate(sel):
        q = Vector(loc) + p * height + Vector((0, 0, -0.012 * height))
        if k < bulbs:
            W.ico(bm, q, 0.011 * height, 0, sub=1)
        else:
            W.sphere(bm, q - Vector((0, 0, 0.02 * height)), 0.022 * height, rnd.choice((1, 2, 3)), seg=12, rings=8)
    if star:
        top = Vector(loc) + Vector((0, 0, 1.03 * height))
        pts = []
        for k in range(10):
            a = math.pi / 2 + k * math.pi / 5
            r = (0.075 if k % 2 == 0 else 0.032) * height
            pts.append(top + Vector((math.cos(a) * r, 0, math.sin(a) * r)))
        for dy in (-0.012 * height, 0.012 * height):
            c = bm.verts.new(top + Vector((0, dy * 2.2, 0)))
            ring = [bm.verts.new(p) for p in pts]
            for k in range(10):
                f = bm.faces.new((c, ring[k], ring[(k + 1) % 10]))
                f.material_index = 4
    deco = W.mesh_obj(f"{name}_Schmuck", bm, [M[bulb_mat], M["kugel_rot"], M["kugel_gold"], M["kugel_silber"], M["stern"]], col)
    return tree, deco
