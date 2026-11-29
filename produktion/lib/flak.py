# -*- coding: utf-8 -*-
"""Schneeball-Flak im Tarnfleck: Unterlafette, drehbare Oberlafette, kippbare Wiege, Sandsackwall, Munitionskiste."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from . import werkzeug as W
from . import layout as LY

I_CAMO, I_STEEL, I_SNOW, I_BLACK, I_WOOD, I_LEATHER = range(6)

PIVOT_BASE = 0.85      # Drehkranz über Boden
PIVOT_CRADLE = 0.6     # Schildzapfen über Drehkranz
MUZZLES = (Vector((-0.24, 3.62, 0.03)), Vector((0.24, 3.62, 0.03)))   # Mündungen im Wiegen-Raum
SIGHT_RING = Vector((-0.62, 1.35, 0.5))
SIGHT_EYE = Vector((-0.62, 0.15, 0.5))
SEAT = Vector((-0.88, -0.62, 0.28))   # im Oberlafetten-Raum


def handwheel(bm, c, axis, r=0.17, mi=I_STEEL):
    R = W.look_rot(axis)
    W.torus(bm, c, r, 0.018, mi, R=R, seg=24, seg2=6)
    Fm = W.frame(None, c, R)
    for k in range(4):
        a = k * math.pi / 2
        W.cyl(bm, Fm @ Vector((0, 0, 0)), Fm @ Vector((r * math.cos(a), r * math.sin(a), 0)), 0.012, mi, seg=6)
    W.cyl(bm, Fm @ Vector((r * 0.75, 0, 0)), Fm @ Vector((r * 0.75, 0, 0.12)), 0.018, I_BLACK, seg=8)
    W.cyl(bm, Fm @ Vector((0, 0, -0.08)), Fm @ Vector((0, 0, 0.03)), 0.035, mi, seg=10)


def build(M, col):
    gx, gy = LY.FLAK
    gz = LY.H(gx, gy) - 0.05
    rnd = random.Random(5)
    mats = [M["tarn"], M["stahl"], M["schnee"], M["russ"], M["holz_hell"], M["leder_schwarz"]]
    # ---------------- Unterlafette
    bm = bmesh.new()
    for k in range(4):
        a = math.radians(45 + 90 * k)
        dvec = Vector((math.cos(a), math.sin(a), 0))
        W.box(bm, dvec * 1.05 + Vector((0, 0, 0.18)), (2.1, 0.3, 0.2), I_CAMO, R=W.rot(z=math.degrees(a)))
        foot = dvec * 2.05
        W.cone(bm, foot + Vector((0, 0, 0.04)), 0.24, 0.2, 0.08, I_STEEL, seg=16)
        W.cyl(bm, foot + Vector((0, 0, 0.05)), foot + Vector((0, 0, 0.42)), 0.05, I_STEEL, seg=10)
        W.cyl(bm, foot + Vector((-0.12, 0, 0.42)), foot + Vector((0.12, 0, 0.42)), 0.018, I_STEEL, seg=6)
    W.cone(bm, (0, 0, 0.45), 0.58, 0.42, 0.7, I_CAMO, seg=24)
    W.cone(bm, (0, 0, 0.8), 0.48, 0.48, 0.08, I_STEEL, seg=24)
    base = W.mesh_obj("Flak_Unterlafette", bm, mats, col, M=Matrix.Translation((gx, gy, gz)), uv_tile=1.0,
                      bevel=0.03, bevel_seg=3, smooth_angle=40)
    # ---------------- Oberlafette (dreht um Z)
    bm = bmesh.new()
    W.cone(bm, (0, 0, 0.06), 0.85, 0.85, 0.12, I_CAMO, seg=32)
    for s in (-1, 1):
        W.prism(bm, [(-0.45, 0.1), (0.45, 0.1), (0.3, 0.75), (-0.2, 0.75)], s * 0.43, s * 0.55, I_CAMO)
        W.cyl(bm, (s * 0.42, 0, PIVOT_CRADLE), (s * 0.62, 0, PIVOT_CRADLE), 0.1, I_STEEL, seg=16)
    handwheel(bm, Vector((-0.72, -0.35, 0.45)), (1, 0, 0))
    handwheel(bm, Vector((0.72, -0.3, 0.55)), (1, 0, 0))
    W.cyl(bm, SEAT + Vector((0, 0, -0.28)), SEAT + Vector((0, 0, -0.04)), 0.04, I_STEEL, seg=10)
    W.cyl(bm, SEAT + Vector((0, 0, -0.28)), Vector((-0.35, -0.2, 0.08)), 0.035, I_STEEL, seg=10)
    W.box(bm, SEAT, (0.46, 0.42, 0.07), I_LEATHER)
    W.box(bm, SEAT + Vector((0, -0.2, 0.25)), (0.42, 0.06, 0.4), I_LEATHER, R=W.rot(x=-12))
    turret = W.mesh_obj("Flak_Oberlafette", bm, mats, col, uv_tile=1.0, bevel=0.025, bevel_seg=3, smooth_angle=40)
    turret.parent = base
    turret.location = (0, 0, PIVOT_BASE)
    # ---------------- Wiege mit Rohren (kippt um X)
    bm = bmesh.new()
    W.box(bm, (0, 0.25, 0), (0.78, 1.6, 0.46), I_CAMO)
    W.box(bm, (0, -0.45, -0.05), (0.6, 0.4, 0.3), I_CAMO)
    for s in (-1, 1):
        bx = s * 0.24
        W.cyl(bm, (bx, 0.3, 0.03), (bx, 1.5, 0.03), 0.155, I_CAMO, seg=20)
        W.cyl(bm, (bx, 1.5, 0.03), (bx, 3.32, 0.03), 0.115, I_STEEL, seg=20)
        for k in range(4):
            W.cyl(bm, (bx, 1.7 + k * 0.4, 0.03), (bx, 1.76 + k * 0.4, 0.03), 0.13, I_STEEL, seg=20)
        W.cyl(bm, (bx, 3.3, 0.03), (bx, 3.62, 0.03), 0.13, I_STEEL, seg=20, rad2=0.18)
        W.cyl(bm, (bx, 3.6, 0.03), (bx, 3.625, 0.03), 0.15, I_BLACK, seg=20)
        W.cyl(bm, (bx, 0.4, -0.2), (bx, 1.3, -0.2), 0.05, I_STEEL, seg=10)
    # Schneeball-Magazin mit sichtbaren Schneebällen
    for s in (-1, 1):
        W.box(bm, (s * 0.3, 0.2, 0.42), (0.04, 0.62, 0.36), I_CAMO)
    for s in (-1, 1):
        W.box(bm, (0, 0.2 + s * 0.3, 0.42), (0.64, 0.04, 0.36), I_CAMO)
    for i in range(3):
        for j in range(4):
            W.sphere(bm, (-0.18 + i * 0.18, -0.02 + j * 0.15, 0.55 + 0.03 * ((i + j) % 2)), 0.085, I_SNOW, seg=12, rings=8)
    # Ringvisier mit Fadenkreuz und Lochkimme
    W.cyl(bm, (-0.36, SIGHT_RING.y, 0.15), (SIGHT_RING.x, SIGHT_RING.y, SIGHT_RING.z - 0.33), 0.02, I_STEEL, seg=8)
    Rr = W.rot(x=90)
    W.torus(bm, SIGHT_RING, 0.32, 0.013, I_STEEL, R=Rr, seg=40, seg2=6)
    W.torus(bm, SIGHT_RING, 0.16, 0.009, I_STEEL, R=Rr, seg=32, seg2=6)
    W.cyl(bm, SIGHT_RING - Vector((0.32, 0, 0)), SIGHT_RING + Vector((0.32, 0, 0)), 0.006, I_STEEL, seg=6)
    W.cyl(bm, SIGHT_RING - Vector((0, 0, 0.32)), SIGHT_RING + Vector((0, 0, 0.32)), 0.006, I_STEEL, seg=6)
    W.cyl(bm, (-0.36, 0.15, 0.2), (SIGHT_EYE.x, SIGHT_EYE.y, SIGHT_EYE.z - 0.06), 0.02, I_STEEL, seg=8)
    W.torus(bm, SIGHT_EYE, 0.035, 0.01, I_STEEL, R=Rr, seg=16, seg2=6)
    cradle = W.mesh_obj("Flak_Wiege", bm, mats, col, uv_tile=1.0, bevel=0.02, bevel_seg=3, smooth_angle=40)
    cradle.parent = turret
    cradle.location = (0, 0, PIVOT_CRADLE)
    # ---------------- Sandsackwall mit Schneehauben
    bm, sbm = bmesh.new(), bmesh.new()
    for layer in range(2):
        for k in range(18):
            a = 2 * math.pi * (k + 0.5 * layer) / 18
            if -0.55 < math.atan2(math.sin(a - math.radians(60)), math.cos(a - math.radians(60))) < 0.55:
                continue
            px, py = gx + 2.6 * math.cos(a), gy + 2.6 * math.sin(a)
            pz = LY.H(px, py) - 0.02 + 0.15 + layer * 0.26
            R = W.rot(z=math.degrees(a) + 90 + rnd.uniform(-6, 6))
            vs = W.sphere(bm, (px, py, pz), (0.44, 0.21, 0.15), 0, R=R, seg=18, rings=10)
            for v in vs:
                v.co.z = max(v.co.z, pz - 0.11)
            if layer == 1 or rnd.random() < 0.3:
                W.sphere(sbm, (px, py, pz + 0.11), (0.36, 0.16, 0.05), 0, R=R, seg=16, rings=8)
    W.mesh_obj("Flak_Sandsäcke", bm, [M["jute"]], col, uv_tile=0.8, smooth_angle=80)
    W.mesh_obj("Flak_Sandsäcke_Schnee", sbm, [M["schnee"]], col, smooth_angle=80)
    # ---------------- Munitionskiste mit Schneebällen
    cxp, cyp = gx - 1.55, gy - 0.9
    cz = LY.H(cxp, cyp) - 0.05
    Fk = Matrix.Translation((cxp, cyp, cz)) @ Matrix.Rotation(math.radians(20), 4, "Z")
    bm = bmesh.new()
    W.box(bm, (0, 0, 0.04), (0.9, 0.6, 0.08), 0, F=Fk)
    for s in (-1, 1):
        W.box(bm, (s * 0.43, 0, 0.25), (0.04, 0.6, 0.42), 0, F=Fk)
        W.box(bm, (0, s * 0.28, 0.25), (0.9, 0.04, 0.42), 0, F=Fk)
        W.box(bm, (s * 0.47, 0, 0.3), (0.04, 0.2, 0.05), 2, F=Fk)
    for i in range(4):
        for j in range(3):
            W.sphere(bm, (-0.3 + i * 0.2, -0.17 + j * 0.17, 0.44 + 0.02 * ((i * j) % 2)), 0.09, 1, F=Fk, seg=12, rings=8)
    for k in range(5):
        a = rnd.uniform(0, 6.28)
        W.sphere(bm, (0.75 + 0.25 * math.cos(a), 0.3 * math.sin(a), 0.09), 0.09, 1, F=Fk, seg=12, rings=8)
    W.mesh_obj("Flak_Munitionskiste", bm, [M["holz_hell"], M["schnee"], M["stahl"]], col, uv_tile=1.0, bevel=0.012, smooth_angle=40)
    return dict(base=base, turret=turret, cradle=cradle, ground=gz)


def aim(info, target, scene=None):
    """Richtet Oberlafette und Wiege auf einen Weltpunkt aus. Gibt (Gier, Nick) in Radiant zurück."""
    base, turret, cradle = info["base"], info["turret"], info["cradle"]
    piv = base.matrix_world @ Vector((0, 0, PIVOT_BASE + PIVOT_CRADLE))
    dv = Vector(target) - piv
    yaw = math.atan2(-dv.x, dv.y)
    pitch = math.atan2(dv.z, math.hypot(dv.x, dv.y))
    turret.rotation_euler = (0, 0, yaw)
    cradle.rotation_euler = (pitch, 0, 0)
    return yaw, pitch
