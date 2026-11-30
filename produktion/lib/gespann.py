# -*- coding: utf-8 -*-
"""Schlitten und sechs Rentiere mit beweglichen Beinen. Alles hängt an 'Gespann_Root' (Fahrtrichtung +Y)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Quaternion
from . import werkzeug as W

REINDEER_POS = [Vector((-0.55, 3.0, 0.45)), Vector((0.55, 3.0, 0.45)), Vector((-0.55, 5.1, 0.6)), Vector((0.55, 5.1, 0.6)),
                Vector((-0.55, 7.2, 0.75)), Vector((0.55, 7.2, 0.75))]
SEAT_SANTA = Vector((0.0, -0.3, 0.55))       # Sitzpunkt (Becken) im Schlittenraum
SACK_POS = Vector((0.0, -1.62, 0.95))
LEG_JOINTS = {"VL": Vector((-0.16, 0.5, -0.12)), "VR": Vector((0.16, 0.5, -0.12)),
              "HL": Vector((-0.17, -0.45, -0.1)), "HR": Vector((0.17, -0.45, -0.1))}
LEG_LEN = 0.42

PROFILE = [(-1.2, 0.0), (1.0, 0.0), (1.25, 0.15), (1.42, 0.42), (1.48, 0.75), (1.4, 0.95), (1.25, 1.0), (1.15, 0.9),
           (1.18, 0.75), (1.1, 0.55), (0.9, 0.45), (-0.85, 0.45), (-0.95, 0.6), (-1.0, 0.95), (-1.05, 1.15),
           (-1.15, 1.22), (-1.27, 1.15), (-1.3, 0.9), (-1.28, 0.4)]


def sleigh_meshes(M, col):
    bm = bmesh.new()
    W.prism(bm, PROFILE, -0.62, 0.62, 0)
    for k in range(4):
        W.box(bm, (0, -1.38 - k * 0.0, 0.32), (1.1, 0.35, 0.05), 0)
    W.box(bm, (0, -1.45, 0.3), (1.15, 0.42, 0.06), 0)
    body = W.mesh_obj("Schlitten_Körper", bm, [M["lack_rot"]], col, uv_tile=1.0, bevel=0.035, bevel_seg=3, smooth_angle=35)
    bm = bmesh.new()
    # Goldzierlinien entlang des Seitenprofils
    for sx in (-0.635, 0.635):
        pts = [Vector((sx, y, z)) for y, z in PROFILE] + [Vector((sx, PROFILE[0][0], PROFILE[0][1]))]
        inset = []
        cy = sum(p.y for p in pts) / len(pts)
        cz = sum(p.z for p in pts) / len(pts)
        for p in pts:
            q = Vector((sx, cy + (p.y - cy) * 0.86, cz + (p.z - cz) * 0.8))
            inset.append(q)
        for a, b in zip(inset, inset[1:]):
            W.cyl(bm, a, b, 0.018, 0, seg=8)
        # Volute
        c = Vector((sx * 1.005, 0.6, 0.24))
        prev = None
        for k in range(40):
            t = k / 39
            ang = t * 4.0 * math.pi
            r = 0.02 + 0.13 * t
            p = c + Vector((0, r * math.cos(ang), r * math.sin(ang)))
            if prev is not None:
                W.cyl(bm, prev, p, 0.014, 0, seg=6)
            prev = p
    # Kufen mit Locke vorn, Streben
    for sx in (-0.55, 0.55):
        pts = [Vector((sx, -1.35, -0.5)), Vector((sx, 1.3, -0.5))]
        for k in range(1, 15):
            a = math.radians(-90 + k * 17)
            pts.append(Vector((sx, 1.3 + 0.36 * math.cos(a), -0.14 + 0.36 * math.sin(a))))
        pts.append(pts[-1] + Vector((0, -0.08, -0.08)))
        for a, b in zip(pts, pts[1:]):
            W.cyl(bm, a, b, 0.04, 0, seg=10)
        W.sphere(bm, pts[0], 0.04, 0, seg=10, rings=6)
        for yy in (-0.95, -0.1, 0.75):
            W.cyl(bm, (sx, yy, -0.5), (sx * 0.95, yy, 0.02), 0.03, 0, seg=8)
        W.cyl(bm, (sx, -1.35, -0.5), (sx * 0.95, -1.25, 0.3), 0.03, 0, seg=8)
    # Laterne vorn
    W.cyl(bm, (0, 1.4, 1.0), (0, 1.55, 1.15), 0.015, 0, seg=6)
    W.box(bm, (0, 1.58, 1.0), (0.12, 0.12, 0.16), 1)
    W.cone(bm, (0, 1.58, 1.11), 0.1, 0.02, 0.07, 0, seg=4, smooth=False)
    gold = W.mesh_obj("Schlitten_Gold", bm, [M["gold"], M["laterne"]], col, smooth_angle=60)
    bm = bmesh.new()
    W.box(bm, (0, -0.35, 0.53), (1.12, 0.95, 0.16), 0)
    W.box(bm, (0, -0.86, 0.86), (1.12, 0.16, 0.6), 0, R=W.rot(x=-10))
    cushion = W.mesh_obj("Schlitten_Polster", bm, [M["samt_gruen"]], col, uv_tile=0.5, bevel=0.06, bevel_seg=4, smooth_angle=60)
    # Geschenkesack mit Paketen
    el = [W.mb_ellipsoid(SACK_POS, 0.42, (1.0, 0.85, 1.05)), W.mb_ball(SACK_POS + Vector((0.12, 0.05, -0.18)), 0.32),
          W.mb_ball(SACK_POS + Vector((-0.14, -0.05, -0.12)), 0.3), W.mb_capsule(SACK_POS + Vector((0, 0, 0.35)), SACK_POS + Vector((0, 0.02, 0.55)), 0.1)]
    sack = W.metaball_mesh("Geschenkesack", el, col, [M["jute"]], resolution=0.03, uv_tile=0.6)
    bm = bmesh.new()
    W.torus(bm, SACK_POS + Vector((0, 0.01, 0.42)), 0.11, 0.025, 0, seg=20, seg2=6)
    for k, (dx, dy, mi) in enumerate(((-0.12, 0.05, 1), (0.1, -0.05, 2), (0.0, 0.12, 3))):
        W.box(bm, SACK_POS + Vector((dx, dy, 0.42 + 0.05 * k)), (0.18, 0.16, 0.16), mi, R=W.rot(x=15 * k, z=20 * k))
    sackdeko = W.mesh_obj("Sack_Pakete", bm, [M["leder"], M["papier_rot"], M["papier_blau"], M["papier_gold"]], col,
                          bevel=0.01, smooth_angle=40)
    return [body, gold, cushion, sack, sackdeko]


def reindeer_meshes(M, col):
    fur, light = M["fell_reh"], M["fell_hell"]
    el = [
        W.mb_ellipsoid((0, 0.45, 0.05), 0.36, (0.82, 1.0, 1.0)),
        W.mb_ellipsoid((0, 0.0, -0.02), 0.34, (0.84, 1.25, 0.9)),
        W.mb_ball((0, -0.45, 0.06), 0.33),
        W.mb_capsule((0, 0.6, 0.2), (0, 0.86, 0.62), 0.18),
        W.mb_ellipsoid((0, 0.98, 0.72), 0.15, (0.85, 1.3, 0.85), rot=Quaternion((1, 0, 0), math.radians(-25))),
        W.mb_ellipsoid((0, 1.17, 0.63), 0.09, (0.9, 1.3, 0.8)),
    ]
    for s in (-1, 1):
        el.append(W.mb_ellipsoid((s * 0.12, 0.93, 0.86), 0.07, (0.5, 0.35, 1.5),
                                 rot=Quaternion((0, 1, 0), math.radians(-40 * s))))
    body = W.metaball_mesh("Rentier_Körper", el, col, [fur], resolution=0.03, uv_tile=0.5)
    ruff = W.metaball_mesh("Rentier_Brustfell", [W.mb_ellipsoid((0, 0.7, 0.14), 0.18, (0.9, 0.8, 1.2)),
                                                  W.mb_ball((0, -0.79, 0.2), 0.08)], col, [light], resolution=0.03)
    bm = bmesh.new()
    for s in (-1, 1):
        W.sphere(bm, (s * 0.085, 1.07, 0.76), 0.03, 0, seg=12, rings=8)
        base = Vector((s * 0.07, 0.92, 0.9))
        tip = base + Vector((s * 0.22, -0.12, 0.42))
        mid = base + Vector((s * 0.1, -0.04, 0.2))
        W.cyl(bm, base, mid, 0.028, 2, seg=8, rad2=0.024)
        W.cyl(bm, mid, tip, 0.024, 2, seg=8, rad2=0.012)
        for t, off in ((0.3, Vector((s * 0.02, 0.16, 0.12))), (0.65, Vector((s * 0.06, 0.14, 0.16))), (0.9, Vector((s * 0.1, -0.05, 0.12)))):
            p = base.lerp(tip, t) if t > 0.5 else base.lerp(mid, t * 2)
            W.cyl(bm, p, p + off, 0.016, 2, seg=6, rad2=0.006)
    W.sphere(bm, (0, 1.27, 0.64), 0.035, 1, seg=12, rings=8)
    W.torus(bm, (0, 0.66, 0.22), 0.19, 0.035, 3, R=W.rot(x=50), seg=24, seg2=6)
    W.torus(bm, (0, 0.2, 0.0), 0.37, 0.03, 3, R=W.rot(y=0, x=90 - 90), seg=24, seg2=6)
    for k in range(5):
        a = math.radians(-60 + k * 30)
        p = Vector((0.19 * math.sin(a), 0.66 + 0.06 * math.cos(a) * 0, 0.22)) + Vector((0, -0.12 * math.cos(a), -0.15 * math.cos(a)))
        W.sphere(bm, p + Vector((0, 0, -0.03)), 0.035, 4, seg=10, rings=6)
    details = W.mesh_obj("Rentier_Details", bm, [M["auge"], M["nase"], M["geweih"], M["leder"], M["glocke"]], col, smooth_angle=60)
    legs = {}
    for kind, r_up, r_lo in (("V", 0.12, 0.075), ("H", 0.155, 0.08)):
        up = W.metaball_mesh(f"Rentier_Bein_{kind}_oben", [W.mb_capsule((0, 0, 0), (0, 0, -LEG_LEN), r_up),
                                                           W.mb_ball((0, 0, 0.02), r_up * 1.35)], col, [fur], resolution=0.022)
        lo = W.metaball_mesh(f"Rentier_Bein_{kind}_unten", [W.mb_capsule((0, 0, 0), (0, 0, -LEG_LEN + 0.04), r_lo),
                                                            W.mb_ball((0, 0, 0), r_lo * 1.4)], col, [fur], resolution=0.02)
        bm = bmesh.new()
        W.sphere(bm, (0, 0.02, -LEG_LEN + 0.03), (0.078, 0.095, 0.06), 0, seg=14, rings=8)
        W.sphere(bm, (0, -0.01, -LEG_LEN + 0.1), (0.085, 0.085, 0.05), 1, seg=12, rings=6)
        hoof = W.mesh_obj(f"Rentier_Huf_{kind}", bm, [M["huf"], light], col)
        legs[kind] = (up, lo, hoof)
    proto = [body, ruff, details] + [o for v in legs.values() for o in v]
    return body, ruff, details, legs, proto


def make_reindeer(col, name, parent, loc, meshes):
    body, ruff, details, legs = meshes
    root = W.joint(name, col, parent, loc, size=0.3)
    for src in (body, ruff, details):
        o = bpy.data.objects.new(f"{name}_{src.name.split('_', 1)[1]}", src.data)
        col.objects.link(o)
        W.attach(o, root)
    joints = {}
    for key, jp in LEG_JOINTS.items():
        kind = key[0]
        up, lo, hoof = legs[kind]
        hip = W.joint(f"{name}_{key}_Schulter", col, root, jp, size=0.06)
        o = bpy.data.objects.new(f"{name}_{key}_oben", up.data)
        col.objects.link(o)
        W.attach(o, hip)
        knee = W.joint(f"{name}_{key}_Knie", col, hip, (0, 0, -LEG_LEN), size=0.05)
        for src in (lo, hoof):
            o = bpy.data.objects.new(f"{name}_{key}_{src.name.split('_')[-1]}", src.data)
            col.objects.link(o)
            W.attach(o, knee)
        joints[key] = (hip, knee)
    return root, joints


def build(M, col):
    root = W.empty("Gespann_Root", col, (0, 0, 0), size=1.0)
    root.rotation_mode = "XYZ"
    sleigh = W.joint("Schlitten", col, root, (0, 0, 0), size=0.5)
    parts = sleigh_meshes(M, col)
    for p in parts:
        p.parent = sleigh
    body, ruff, details, legs, proto = reindeer_meshes(M, col)
    proto_col = W.collection("Prototypen")
    for o in proto:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        proto_col.objects.link(o)
    proto_col.hide_render = True
    proto_col.hide_viewport = True
    deer = []
    for i, pos in enumerate(REINDEER_POS):
        r, j = make_reindeer(col, f"Rentier_{i + 1}", root, pos, (body, ruff, details, legs))
        deer.append((r, j))
    # Zügel vom Schlitten zu den Geschirren
    bm = bmesh.new()
    for pos in REINDEER_POS:
        collar = pos + Vector((0, 0.66, 0.1))
        for sx in (-0.08, 0.08):
            W.cyl(bm, Vector((sx * 3, 1.15, 0.72)), collar + Vector((sx, 0, 0)), 0.01, 0, seg=5)
    for sx in (-0.55, 0.55):
        W.cyl(bm, (sx, 3.65, 0.5), (sx, 5.3, 0.62), 0.012, 0, seg=5)
        W.cyl(bm, (sx, 5.75, 0.65), (sx, 7.4, 0.77), 0.012, 0, seg=5)
    reins = W.mesh_obj("Zügel", bm, [M["leder"]], col)
    reins.parent = root
    return dict(root=root, sleigh=sleigh, deer=deer, reins=reins)


GALLOP = {  # Phasenversatz und Amplituden für einen fliegenden Galopp
    "VL": 0.0, "VR": 0.12, "HL": 0.5, "HR": 0.62,
}


def gallop_pose(joints, phase, amp=1.0):
    """Setzt Beinwinkel für Phase 0..1 (ein Sprungzyklus)."""
    for key, (hip, knee) in joints.items():
        ph = (phase + GALLOP[key]) * 2 * math.pi
        if key[0] == "V":
            hip.rotation_euler = (math.radians(35 + 45 * amp * math.sin(ph)), 0, 0)
            knee.rotation_euler = (math.radians(-40 - 40 * amp * max(0, math.cos(ph))), 0, 0)
        else:
            hip.rotation_euler = (math.radians(-30 + 40 * amp * math.sin(ph)), 0, 0)
            knee.rotation_euler = (math.radians(30 + 35 * amp * max(0, -math.cos(ph))), 0, 0)
