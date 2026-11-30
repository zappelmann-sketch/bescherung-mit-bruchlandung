# -*- coding: utf-8 -*-
"""Tannen aus Astquirlen mit Schneepolstern, Waldverteilung."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from . import werkzeug as W
from . import layout as LY


NEEDLE_DENSITY = 150.0     # Nadelreihen je Längeneinheit der Einheitstanne


def _strip(bm, uvl, pts, side, widths, drop, mi, v0=0.0, flat=False):
    """Nadelzweig als Streifen (im Querschnitt ein flaches Dach). UV: u quer (0..1), v längs in Nadelreihen."""
    rows = []
    v = v0
    for k, (p, w) in enumerate(zip(pts, widths)):
        if k:
            v += (p - pts[k - 1]).length * NEEDLE_DENSITY
        dz = Vector((0, 0, -drop * w))
        if flat:
            rows.append(((bm.verts.new(p + side * w / 2 + dz), 0.0), (bm.verts.new(p - side * w / 2 + dz), 1.0), v))
        else:
            rows.append(((bm.verts.new(p + side * w / 2 + dz), 0.0), (bm.verts.new(p), 0.5), (bm.verts.new(p - side * w / 2 + dz), 1.0), v))
    for k in range(len(rows) - 1):
        a, b = rows[k], rows[k + 1]
        for j in range(len(a) - 2):
            quad = ((a[j], a[-1]), (b[j], b[-1]), (b[j + 1], b[-1]), (a[j + 1], a[-1]))
            f = bm.faces.new([q[0][0] for q in quad])
            f.material_index = mi
            f.smooth = True
            for lp, q in zip(f.loops, quad):
                lp[uvl].uv = (q[0][1], q[1])


def _snow_blob(bm, rnd, c, ang, a, b, h, mi, sub=1):
    Mx = Matrix.Translation(c) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal((a, b, h, 1.0))
    r = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0, matrix=Mx)
    for v in r["verts"]:
        d = v.co - c
        if d.z < 0:                       # Unterseite flach: der Schnee liegt auf
            v.co.z = c.z + d.z * 0.35
        v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * (0.06 * min(a, b))
        for f in v.link_faces:
            f.material_index = mi
            f.smooth = True


def _branch(bm, uvl, rnd, base, ang, L, droop, mi_needle, mi_snow, snowy, width=0.34, twigs=True, tips=None, lod=0):
    """Hängender Tannenast: Hauptzweig, Seitentriebe mit Nadelkamm, darauf Schneepolster."""
    out = Vector((math.cos(ang), math.sin(ang), 0))
    side = Vector((-math.sin(ang), math.cos(ang), 0))
    seg = 6 if lod == 0 else 4

    def point(s):
        return base + out * (s * L) + Vector((0, 0, 0.1 * L * s - droop * L * s * s + 0.07 * L * s ** 4))

    def wid(s):
        return L * width * math.sin(math.pi * min(1.0, 0.1 + s * 0.97)) ** 0.6
    ss = [k / seg for k in range(seg + 1)]
    pts = [point(s) for s in ss]
    _strip(bm, uvl, pts, side, [wid(s) * 0.62 for s in ss], 0.34, mi_needle, v0=rnd.uniform(0, 50))
    _strip(bm, uvl, [q - Vector((0, 0, 0.012 * L)) for q in pts], side, [wid(s) * 0.5 for s in ss], 0.0, mi_needle,
           v0=rnd.uniform(0, 50), flat=True)
    if twigs and L > 0.07:
        n_tw = (6 if L > 0.2 else 4) if lod == 0 else 3
        for k in range(n_tw):
            s_at = 0.2 + 0.7 * (k + rnd.uniform(-0.2, 0.2)) / (n_tw - 1)
            sgn = 1 if k % 2 else -1
            a2 = ang + sgn * math.radians(rnd.uniform(32, 52))
            o2 = Vector((math.cos(a2), math.sin(a2), 0))
            s2 = Vector((-math.sin(a2), math.cos(a2), 0))
            L2 = L * rnd.uniform(0.3, 0.42) * (1.15 - 0.6 * s_at)
            p0 = point(s_at)
            d2 = droop * rnd.uniform(0.9, 1.5)
            tp = [p0 + o2 * (L2 * j / 4) + Vector((0, 0, -d2 * L2 * (j / 4) ** 2)) for j in range(5)]
            tw = [L2 * 0.42 * math.sin(math.pi * min(1.0, 0.18 + j / 4 * 0.9)) ** 0.6 for j in range(5)]
            _strip(bm, uvl, tp, s2, tw, 0.3, mi_needle, v0=rnd.uniform(0, 50))
            if snowy and lod == 0 and rnd.random() < 0.3:
                _snow_blob(bm, rnd, tp[2] + Vector((0, 0, 0.012 * L)), a2, L2 * 0.26, L2 * 0.19, L2 * 0.11, mi_snow)
    if snowy:
        n_b = (3 if L > 0.12 else 2) if lod == 0 else 2
        for k in range(n_b):
            s_at = 0.24 + 0.6 * k / max(1, n_b - 1) + rnd.uniform(-0.05, 0.05)
            w = wid(s_at)
            _snow_blob(bm, rnd, point(s_at) + Vector((0, 0, 0.06 * w)), ang + rnd.uniform(-0.2, 0.2),
                       L * rnd.uniform(0.12, 0.19), w * rnd.uniform(0.3, 0.44), w * rnd.uniform(0.16, 0.26), mi_snow)
    if tips is not None:
        tips.append(point(0.97))


def fir_mesh(name, seed, snowy=True, whorls=15, radius=0.4, light=False, lod=0):
    """Einheitstanne (Höhe 1). Gibt Mesh und Astspitzen (für Lichterketten) zurück."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    W.cyl(bm, (0, 0, 0), (0, 0, 0.96), 0.028, 1, seg=10, rad2=0.004)
    tips = []
    z0 = 0.09
    whorls = whorls + (2 if lod == 0 else -2)
    for i in range(whorls):
        t = i / (whorls - 1)
        z = z0 + (0.95 - z0) * t ** 0.92 + rnd.uniform(-0.008, 0.008)
        L = radius * (1.0 - t) ** 0.8 * rnd.uniform(0.9, 1.1) + 0.03
        n_br = max(5, int((8 if lod == 0 else 7) - 3.0 * t))
        a0 = rnd.uniform(0, 6.283)
        for k in range(n_br):
            ang = a0 + 2 * math.pi * k / n_br + rnd.uniform(-0.25, 0.25)
            droop = rnd.uniform(0.3, 0.48) * (1.15 - 0.7 * t)
            _branch(bm, uvl, rnd, Vector((0, 0, z + rnd.uniform(-0.012, 0.012))), ang, L * rnd.uniform(0.82, 1.1), droop, 0, 2,
                    snowy and t < 0.97 and rnd.random() < 0.9, twigs=t < 0.93, tips=tips, lod=lod)
    W.cone(bm, (0, 0, 0.985), 0.012, 0.0, 0.07, 0, seg=6)
    if snowy:
        _snow_blob(bm, rnd, Vector((0, 0, 0.965)), 0.0, 0.018, 0.018, 0.022, 2)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me, tips


PROTOS = []


def protos(M):
    if PROTOS:
        return PROTOS
    for i in range(8):
        me, tips = fir_mesh(f"Tanne_Proto_{i}", 100 + i, snowy=True, whorls=13 + i % 3, radius=0.36 + 0.03 * (i % 3),
                            lod=0 if i < 4 else 1)
        for m in (M["nadeln"] if i % 2 else M["nadeln_hell"], M["rinde"], M["schnee_ast"]):
            me.materials.append(m)
        PROTOS.append((me, tips))
    return PROTOS


def place_forest(M, col, obstacles, count_attempts=12000, seed=7):
    rnd = random.Random(seed)
    P = protos(M)
    placed = []
    tris = [0]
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
        near = y < 1.0 and abs(x) < 17.5                 # volle Detailstufe nur im Vordergrund
        me, _ = P[rnd.randrange(4) if near else 4 + rnd.randrange(4)]
        tris[0] += len(me.polygons)
        W.instance(f"Tanne_{len(placed):03d}", me, col, (x, y, LY.H(x, y) - 0.12), rz=rnd.uniform(0, 6.283),
                   scale=(s * rnd.uniform(0.85, 1.0), s * rnd.uniform(0.85, 1.0), s))
    print(f"Wald: {len(placed)} Tannen, {tris[0]} Flächen")
    return placed


def decorated_fir(M, col, name, loc, height, seed, snowy=True, bulbs=80, baubles=0, star=True, bulb_mat="lichterkette"):
    me, tips = fir_mesh(f"{name}_Mesh", seed, snowy=snowy, whorls=16, radius=0.38)
    for m in (M["nadeln"], M["rinde"], M["schnee_ast"] if snowy else M["nadeln"]):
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
