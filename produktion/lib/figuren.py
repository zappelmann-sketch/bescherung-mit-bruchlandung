# -*- coding: utf-8 -*-
"""Gliederfiguren: Weihnachtsmann, grüner Muffel, Elfen der Pannenhilfe. Jede Figur: Root -> Becken -> Gelenke."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Quaternion
from . import werkzeug as W

MB = W.metaball_mesh
B, E, C = W.mb_ball, W.mb_ellipsoid, W.mb_capsule


def _part(col, parent, name, ob):
    W.attach(ob, parent)
    ob.name = name
    return ob


def _bm_obj(col, parent, name, build_fn, mats, smooth=60, bevel=0.0):
    bm = bmesh.new()
    build_fn(bm)
    ob = W.mesh_obj(name, bm, mats, col, smooth_angle=smooth, bevel=bevel)
    return _part(col, parent, name, ob)


def _girth(ob, z, band=0.035):
    """Tatsächlicher Umfang eines Metaball-Meshes in Höhe z: (halbe Breite, vorderstes y, hinterstes y)."""
    vs = [v.co for v in ob.data.vertices if abs(v.co.z - z) < band]
    if not vs:
        return 0.3, -0.3, 0.3
    return max(abs(v.x) for v in vs), min(v.y for v in vs), max(v.y for v in vs)


def add_fur(ob, length=0.06, count=1500, children=8, droop=0.02, clump=0.35, seed=1, radius=0.006):
    """Echtes Zottelfell als Haar-Partikel (Strähnen hängen leicht nach unten)."""
    ob.modifiers.new("Fell", "PARTICLE_SYSTEM")
    ps = ob.particle_systems[-1]
    ps.seed = seed
    st = ps.settings
    st.name = f"Fell_{ob.name}"
    st.type = "HAIR"
    st.count = count
    st.hair_length = length
    st.hair_step = 3
    st.emit_from = "FACE"
    st.use_advanced_hair = True
    st.normal_factor = 0.03
    st.factor_random = 0.012
    st.object_align_factor = (0.0, 0.0, -droop)
    st.child_type = "INTERPOLATED"
    st.child_percent = 2
    st.rendered_child_count = children
    st.clump_factor = clump
    st.clump_shape = 0.2
    st.roughness_1 = 0.02
    st.roughness_endpoint = 0.02
    st.child_length = 1.0
    st.root_radius = 1.0
    st.tip_radius = 0.15
    st.radius_scale = radius
    st.material = 1
    try:
        st.display_step = 2
        st.render_step = 3
    except Exception:
        pass
    return ps


def limb(col, parent, prefix, side, pivot, seg1, seg2, r1, r2, mat_upper, mat_lower, end_fn=None, end_mats=None, res=0.02):
    """Zweigliedriger Arm/Bein. seg1/seg2: Vektoren vom Gelenk zum nächsten Gelenk."""
    j1 = W.joint(f"{prefix}_{side}_1", col, parent, pivot, size=0.05)
    o = MB(f"{prefix}_{side}_oben", [C((0, 0, 0), seg1, r1), B((0, 0, 0), r1 * 1.15)], col, [mat_upper], resolution=res)
    _part(col, j1, f"{prefix}_{side}_oben", o)
    j2 = W.joint(f"{prefix}_{side}_2", col, j1, seg1, size=0.04)
    o = MB(f"{prefix}_{side}_unten", [C((0, 0, 0), seg2, r2), B((0, 0, 0), r2 * 1.1)], col, [mat_lower], resolution=res)
    _part(col, j2, f"{prefix}_{side}_unten", o)
    j3 = W.joint(f"{prefix}_{side}_3", col, j2, seg2, size=0.03)
    if end_fn:
        _bm_obj(col, j3, f"{prefix}_{side}_Ende", end_fn, end_mats)
    return j1, j2, j3


# ------------------------------------------------------------------ Weihnachtsmann
def santa(M, col, name="Weihnachtsmann"):
    root = W.joint(name, col, None, (0, 0, 0), size=0.3)
    hips = W.joint(f"{name}_Becken", col, root, (0, 0, 0.85), size=0.12)
    torso = MB(f"{name}_Rumpf", [
        B((0, -0.02, 0.14), 0.7), B((0, 0, 0.46), 0.52), C((-0.27, 0, 0.62), (0.27, 0, 0.62), 0.27),
        E((0, 0.0, -0.08), 0.6, (1.0, 1.0, 0.7)),
    ], col, [M["samt_rot"]], resolution=0.025)
    _part(col, hips, f"{name}_Rumpf", torso)

    def trims(bm):
        rx, y0, y1 = _girth(torso, -0.22)
        W.torus(bm, (0, (y0 + y1) / 2, -0.22), max(rx, (y1 - y0) / 2) + 0.01, 0.075, 0, seg=32, seg2=10)
        rx, y0, y1 = _girth(torso, 0.1)
        W.torus(bm, (0, (y0 + y1) / 2, 0.1), max(rx, (y1 - y0) / 2) + 0.005, 0.042, 1, seg=36, seg2=8)
        W.box(bm, (0, y0 - 0.03, 0.1), (0.19, 0.045, 0.14), 2)
        W.box(bm, (0, y0 - 0.04, 0.1), (0.115, 0.03, 0.075), 1)
    _bm_obj(col, hips, f"{name}_Saum", trims, [M["fell_weiss"], M["leder_schwarz"], M["gold"]])
    fy = [_girth(torso, z)[1] + 0.02 for z in (-0.18, 0.1, 0.36, 0.62)]
    strip = MB(f"{name}_Fellleiste", [C((0, fy[0], -0.18), (0, fy[1], 0.1), 0.085), C((0, fy[1], 0.1), (0, fy[2], 0.36), 0.085),
                                       C((0, fy[2], 0.36), (0, fy[3], 0.62), 0.08)], col, [M["fell_weiss"]], resolution=0.015)
    _part(col, hips, f"{name}_Fellleiste", strip)
    neck = W.joint(f"{name}_Hals", col, hips, (0, 0, 0.7), size=0.08)
    neck.scale = (1.7, 1.7, 1.7)
    head = MB(f"{name}_Kopf", [E((0, 0, 0.18), 0.16, (0.95, 0.95, 1.1)), B((0, -0.155, 0.17), 0.045),
                               B((-0.07, -0.13, 0.13), 0.05), B((0.07, -0.13, 0.13), 0.05)], col, [M["haut"]], resolution=0.015)
    _part(col, neck, f"{name}_Kopf", head)
    beard = MB(f"{name}_Bart", [B((0, -0.1, 0.06), 0.16), B((0, -0.13, -0.04), 0.15), B((0, -0.11, -0.15), 0.11),
                                B((-0.1, -0.07, 0.04), 0.11), B((0.1, -0.07, 0.04), 0.11),
                                C((0.0, -0.17, 0.14), (-0.1, -0.15, 0.11), 0.035), C((0.0, -0.17, 0.14), (0.1, -0.15, 0.11), 0.035),
                                B((-0.13, 0.03, 0.17), 0.07), B((0.13, 0.03, 0.17), 0.07), B((0, 0.1, 0.16), 0.12),
                                C((-0.08, -0.15, 0.25), (-0.03, -0.155, 0.255), 0.018), C((0.03, -0.155, 0.255), (0.08, -0.15, 0.25), 0.018)],
              col, [M["bart"]], resolution=0.015)
    _part(col, neck, f"{name}_Bart", beard)
    add_fur(beard, 0.05, 1800, droop=0.03, clump=0.5, seed=4, radius=0.005)

    def face(bm):
        for s in (-1, 1):
            W.sphere(bm, (s * 0.055, -0.142, 0.21), 0.019, 0, seg=12, rings=8)
            W.torus(bm, (s * 0.055, -0.158, 0.21), 0.036, 0.004, 1, R=W.rot(x=90), seg=20, seg2=5)
        W.cyl(bm, (-0.02, -0.162, 0.215), (0.02, -0.162, 0.215), 0.004, 1, seg=5)
        W.sphere(bm, (0, -0.2, 0.17), 0.045, 2, seg=14, rings=8)
    _bm_obj(col, neck, f"{name}_Gesicht", face, [M["auge"], M["gold"], M["wange"]])

    def hat(bm):
        W.torus(bm, (0, 0, 0.31), 0.155, 0.045, 0, seg=28, seg2=8)
        W.sphere(bm, (0, 0.33, 0.2), 0.065, 0, seg=14, rings=8)
    _bm_obj(col, neck, f"{name}_Mützenrand", hat, [M["fell_weiss"]])
    cap = MB(f"{name}_Mütze", [C((0, 0, 0.33), (0, 0.05, 0.48), 0.14), C((0, 0.05, 0.48), (0, 0.18, 0.55), 0.1),
                               C((0, 0.18, 0.55), (0, 0.3, 0.42), 0.06), C((0, 0.3, 0.42), (0, 0.33, 0.24), 0.035)],
            col, [M["samt_rot"]], resolution=0.015)
    _part(col, neck, f"{name}_Mütze", cap)

    def mitten(bm):
        W.sphere(bm, (0, -0.01, -0.09), (0.1, 0.085, 0.115), 0, seg=14, rings=8)
        W.sphere(bm, (0, -0.09, -0.05), (0.04, 0.04, 0.06), 0, seg=10, rings=6)
        W.torus(bm, (0, 0, 0.0), 0.115, 0.045, 1, seg=20, seg2=6)

    def boot(bm):
        W.sphere(bm, (0, -0.09, -0.06), (0.14, 0.23, 0.1), 0, seg=16, rings=8)
        W.cyl(bm, (0, 0, -0.08), (0, 0, 0.2), 0.15, 0, seg=16)
        W.torus(bm, (0, 0, 0.2), 0.15, 0.045, 1, seg=20, seg2=6)
    arms = {}
    legs = {}
    for side, s in (("L", -1), ("R", 1)):
        arms[side] = limb(col, hips, f"{name}_Arm", side, (s * 0.43, 0, 0.58), Vector((s * 0.05, 0, -0.29)), Vector((s * 0.02, -0.05, -0.25)),
                          0.23, 0.2, M["samt_rot"], M["samt_rot"], mitten, [M["leder_schwarz"], M["fell_weiss"]])
        legs[side] = limb(col, hips, f"{name}_Bein", side, (s * 0.2, 0, -0.12), Vector((0, 0, -0.33)), Vector((0, 0, -0.28)),
                          0.29, 0.24, M["samt_rot"], M["samt_rot"], boot, [M["leder_schwarz"], M["fell_weiss"]])
    return dict(root=root, hips=hips, neck=neck, arms=arms, legs=legs)


def santa_sit(fig, lean=0.0):
    fig["hips"].rotation_euler = (math.radians(lean), 0, 0)
    for side, s in (("L", -1), ("R", 1)):
        j1, j2, j3 = fig["legs"][side]
        j1.rotation_euler = (math.radians(-85), 0, math.radians(s * 4))
        j2.rotation_euler = (math.radians(85), 0, 0)
        a1, a2, a3 = fig["arms"][side]
        a1.rotation_euler = (math.radians(-40), 0, math.radians(-s * 10))
        a2.rotation_euler = (math.radians(-50), 0, 0)


# ------------------------------------------------------------------ Grüner Muffel (eigene Figur)
def muffel(M, col, name="Muffel"):
    """Zotteliger, birnenförmiger Waldschrat mit breitem Grinsen, Hörnchen und Ringelschal."""
    fur = M["fell_gruen"]
    root = W.joint(name, col, None, (0, 0, 0), size=0.3)
    hips = W.joint(f"{name}_Becken", col, root, (0, 0, 0.62), size=0.12)
    body = MB(f"{name}_Rumpf", [E((0, 0.0, 0.1), 0.4, (1.0, 0.92, 1.0)), E((0, 0.02, 0.4), 0.31, (1.05, 0.92, 1.0)),
                                C((-0.2, 0.01, 0.56), (0.2, 0.01, 0.56), 0.15), E((0, -0.1, 0.08), 0.3, (1.0, 0.8, 0.9))],
              col, [fur], resolution=0.022)
    _part(col, hips, f"{name}_Rumpf", body)
    add_fur(body, 0.075, 2600, seed=2)

    def scarf(bm):
        n = 18
        pts = [Vector((0.2 * math.cos(2 * math.pi * k / n), 0.0 + 0.17 * math.sin(2 * math.pi * k / n), 0.66)) for k in range(n)]
        for k in range(n):
            W.cyl(bm, pts[k], pts[(k + 1) % n], 0.075, k % 2, seg=10)
            W.sphere(bm, pts[k], 0.075, k % 2, seg=10, rings=6)
        for k in range(6):
            W.box(bm, (0.1, -0.2 - 0.012 * k, 0.56 - k * 0.075), (0.15, 0.045, 0.076), k % 2, R=W.rot(y=-6))
        for k in range(5):
            W.cyl(bm, (0.04 + 0.03 * k, -0.27, 0.15), (0.04 + 0.03 * k, -0.28, 0.07), 0.008, 0, seg=4)
    _bm_obj(col, hips, f"{name}_Schal", scarf, [M["papier_rot"], M["boje_weiss"]])
    neck = W.joint(f"{name}_Hals", col, hips, (0, 0, 0.7), size=0.08)
    head = MB(f"{name}_Kopf", [E((0, -0.01, 0.22), 0.27, (1.12, 1.0, 0.98)), E((0, -0.17, 0.11), 0.19, (1.25, 0.9, 0.78)),
                               B((-0.15, -0.12, 0.1), 0.11), B((0.15, -0.12, 0.1), 0.11),
                               C((-0.13, -0.19, 0.33), (0.13, -0.19, 0.33), 0.075)], col, [fur], resolution=0.016)
    _part(col, neck, f"{name}_Kopf", head)
    add_fur(head, 0.022, 2600, seed=3, droop=0.004, children=6)

    def face(bm):
        for s in (-1, 1):
            W.sphere(bm, (s * 0.1, -0.235, 0.25), (0.068, 0.045, 0.062), 0, seg=16, rings=10)        # Augapfel gelb
            W.sphere(bm, (s * 0.092, -0.274, 0.245), (0.022, 0.012, 0.04), 1, seg=10, rings=6)            # Schlitzpupille
            W.box(bm, (s * 0.105, -0.255, 0.325), (0.17, 0.07, 0.04), 2, R=W.rot(y=s * 24))               # schwere Braue
            # spitze Ohren
            W.cone(bm, (s * 0.33, 0.02, 0.3), 0.075, 0.0, 0.3, 4, R=W.rot(y=s * 68, z=s * 12), seg=10)
            # kleine gebogene Hörner
            W.cyl(bm, (s * 0.13, 0.0, 0.44), (s * 0.19, -0.01, 0.56), 0.035, 3, seg=8, rad2=0.026)
            W.cyl(bm, (s * 0.19, -0.01, 0.56), (s * 0.17, -0.05, 0.66), 0.026, 3, seg=8, rad2=0.008)
        W.sphere(bm, (0, -0.37, 0.165), (0.065, 0.05, 0.05), 2, seg=14, rings=8)                        # Nase
        # breites Grinsen: dunkler Mundspalt, Zahnreihe, hochgezogene Mundwinkel
        W.sphere(bm, (0, -0.345, 0.05), (0.18, 0.04, 0.05), 2, seg=18, rings=8)
        for k in range(7):
            x = -0.12 + 0.04 * k
            W.box(bm, (x, -0.385 + 0.025 * abs(k - 3) / 3, 0.07), (0.034, 0.02, 0.045), 5)
        for s in (-1, 1):
            W.cyl(bm, (s * 0.15, -0.3, 0.06), (s * 0.21, -0.25, 0.12), 0.018, 2, seg=6, rad2=0.008)
        # Haarbüschel
        for k in range(7):
            a = k * 0.9
            W.cyl(bm, (0.04 * math.cos(a), 0.02 + 0.04 * math.sin(a), 0.46), (0.1 * math.cos(a), 0.06 + 0.1 * math.sin(a), 0.62 + 0.03 * (k % 3)),
                  0.022, 4, seg=5, rad2=0.004)
    _bm_obj(col, neck, f"{name}_Gesicht", face, [M["auge_gelb"], M["auge"], M["muetze_dunkel"], M["geweih"], fur, M["boje_weiss"]])

    def hand(bm):
        W.sphere(bm, (0, 0, -0.07), (0.085, 0.06, 0.09), 0, seg=14, rings=8)
        for k in range(4):
            x = -0.06 + 0.04 * k
            W.cyl(bm, (x, -0.01, -0.13), (x * 1.3, -0.05, -0.25), 0.027, 0, seg=7, rad2=0.018)
            W.sphere(bm, (x * 1.3, -0.05, -0.25), 0.02, 0, seg=8, rings=5)
        W.cyl(bm, (0.07, -0.02, -0.06), (0.14, -0.07, -0.12), 0.027, 0, seg=7, rad2=0.018)

    def foot(bm):
        W.sphere(bm, (0, -0.12, -0.02), (0.14, 0.25, 0.1), 0, seg=16, rings=8)
        for k in range(3):
            W.sphere(bm, (-0.08 + 0.08 * k, -0.35, -0.04), (0.05, 0.06, 0.05), 0, seg=10, rings=6)
    arms, legs = {}, {}
    for side, s in (("L", -1), ("R", 1)):
        arms[side] = limb(col, hips, f"{name}_Arm", side, (s * 0.32, 0, 0.52), Vector((s * 0.07, 0, -0.3)), Vector((s * 0.02, -0.05, -0.27)),
                          0.115, 0.095, fur, fur, hand, [fur])
        legs[side] = limb(col, hips, f"{name}_Bein", side, (s * 0.17, 0, -0.08), Vector((0, 0, -0.26)), Vector((0, 0, -0.24)),
                          0.15, 0.125, fur, fur, foot, [fur])
        for j in arms[side][:2] + legs[side][:2]:
            for ch in j.children:
                if ch.type == "MESH":
                    add_fur(ch, 0.06, 700, seed=7)
    return dict(root=root, hips=hips, neck=neck, arms=arms, legs=legs)


# ------------------------------------------------------------------ Elf der Pannenhilfe
def elf(M, col, name, cap_mat="papier_rot", tool="Hammer"):
    root = W.joint(name, col, None, (0, 0, 0), size=0.2)
    hips = W.joint(f"{name}_Becken", col, root, (0, 0, 0.45), size=0.08)
    body = MB(f"{name}_Rumpf", [B((0, 0, 0.1), 0.34), B((0, 0, 0.24), 0.26), C((-0.13, 0, 0.3), (0.13, 0, 0.3), 0.14)], col,
              [M["elf_gruen"]], resolution=0.015)
    _part(col, hips, f"{name}_Rumpf", body)
    vest = MB(f"{name}_Weste", [B((0, 0, 0.1), 0.365), B((0, 0, 0.22), 0.28)], col,
              [M["warnweste"]], resolution=0.014)
    _part(col, hips, f"{name}_Weste", vest)

    def stripes(bm):
        for z in (0.04, 0.2):
            rx, y0, y1 = _girth(vest, z, 0.025)
            W.torus(bm, (0, 0, z), max(rx, (y1 - y0) / 2) + 0.002, 0.016, 0, seg=28, seg2=5)
    _bm_obj(col, hips, f"{name}_Reflex", stripes, [M["reflex"]])
    neck = W.joint(f"{name}_Hals", col, hips, (0, 0, 0.36), size=0.05)
    neck.scale = (1.45, 1.45, 1.45)
    head = MB(f"{name}_Kopf", [E((0, 0, 0.12), 0.12, (1.0, 0.95, 1.05)), B((0, -0.11, 0.1), 0.028),
                               C((-0.11, 0.0, 0.13), (-0.2, 0.03, 0.2), 0.022), C((0.11, 0.0, 0.13), (0.2, 0.03, 0.2), 0.022)],
              col, [M["haut"]], resolution=0.011)
    _part(col, neck, f"{name}_Kopf", head)

    def face(bm):
        for s in (-1, 1):
            W.sphere(bm, (s * 0.04, -0.105, 0.14), 0.013, 0, seg=10, rings=6)
        W.cone(bm, (0, 0.02, 0.33), 0.12, 0.0, 0.3, 1, R=W.rot(x=-18), seg=16)
        W.torus(bm, (0, 0.0, 0.2), 0.115, 0.025, 2, seg=24, seg2=6)
        W.sphere(bm, (0, 0.1, 0.46), 0.03, 3, seg=10, rings=6)
    _bm_obj(col, neck, f"{name}_Mütze", face, [M["auge"], M[cap_mat], M["fell_weiss"], M["glocke"]])

    def hand_tool(bm):
        W.sphere(bm, (0, 0, -0.04), 0.06, 0, seg=10, rings=6)
        if tool == "Hammer":
            W.cyl(bm, (0, 0, -0.03), (0, -0.25, -0.05), 0.012, 1, seg=6)
            W.box(bm, (0, -0.27, -0.05), (0.03, 0.05, 0.11), 2)
        else:
            W.cyl(bm, (0, 0, -0.03), (0, -0.2, -0.04), 0.01, 2, seg=6)
            W.torus(bm, (0, -0.22, -0.04), 0.025, 0.008, 2, seg=12, seg2=4)

    def boot(bm):
        W.sphere(bm, (0, -0.07, -0.02), (0.085, 0.14, 0.06), 0, seg=12, rings=6)
        W.cone(bm, (0, -0.22, 0.0), 0.035, 0.0, 0.09, 0, R=W.rot(x=-60), seg=8)
    arms, legs = {}, {}
    for side, s in (("L", -1), ("R", 1)):
        arms[side] = limb(col, hips, f"{name}_Arm", side, (s * 0.22, 0, 0.28), Vector((s * 0.03, 0, -0.17)), Vector((0, -0.03, -0.15)),
                          0.125, 0.11, M["elf_gruen"], M["elf_gruen"],
                          hand_tool if side == "R" else (lambda bm: W.sphere(bm, (0, 0, -0.04), 0.06, 0, seg=10, rings=6)),
                          [M["haut"], M["holz_hell"], M["stahl"]] if side == "R" else [M["haut"]], res=0.012)
        legs[side] = limb(col, hips, f"{name}_Bein", side, (s * 0.1, 0, -0.05), Vector((0, 0, -0.19)), Vector((0, 0, -0.19)),
                          0.16, 0.14, M["elf_gruen"], M["leder"], boot, [M["leder_schwarz"]], res=0.012)
    return dict(root=root, hips=hips, neck=neck, arms=arms, legs=legs)


def build(M, col, ctx):
    figs = {}
    try:
        bpy.context.scene.render.hair_type = "STRIP"
        bpy.context.scene.render.hair_subdiv = 1
    except Exception:
        pass
    figs["santa"] = santa(M, col)
    figs["muffel"] = muffel(M, col)
    figs["elf1"] = elf(M, col, "Elf_Hammer", "papier_rot", "Hammer")
    figs["elf2"] = elf(M, col, "Elf_Schlüssel", "papier_gruen", "Schlüssel")
    # Standardposen für Standbilder: Weihnachtsmann sitzt im Schlitten, Muffel auf dem Flaksitz
    if "gespann" in ctx:
        from . import gespann
        s = figs["santa"]
        s["root"].parent = ctx["gespann"]["sleigh"]
        s["root"].location = gespann.SEAT_SANTA - Vector((0, 0, 0.85))
        s["root"].rotation_euler = (0, 0, math.pi)
        santa_sit(s)
    if "flak" in ctx:
        from . import flak
        m = figs["muffel"]
        m["root"].parent = ctx["flak"]["turret"]
        m["root"].location = flak.SEAT + Vector((0, 0.05, -0.55))
        m["root"].rotation_euler = (0, 0, math.pi)
        m["hips"].location = (0, 0, 0.6)
        for side, s_ in (("L", -1), ("R", 1)):
            j1, j2, j3 = m["legs"][side]
            j1.rotation_euler = (math.radians(-80), 0, math.radians(s_ * 6))
            j2.rotation_euler = (math.radians(80), 0, 0)
            a1, a2, a3 = m["arms"][side]
            a1.rotation_euler = (math.radians(-60), 0, math.radians(s_ * 10))
            a2.rotation_euler = (math.radians(-30), 0, 0)
    # Elfen stehen an der Pannenhilfe
    from . import layout as LY
    for key, (ex, ey, rz) in (("elf1", (11.0, -8.3, 200)), ("elf2", (13.4, -8.0, 160))):
        r = figs[key]["root"]
        r.location = (ex, ey, LY.H(ex, ey) - 0.04)
        r.rotation_euler = (0, 0, math.radians(rz))
    return figs
