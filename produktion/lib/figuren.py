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
        E((0, 0.03, 0.2), 0.34, (1.0, 0.95, 1.1)), B((0, 0, 0.5), 0.28), C((-0.22, 0, 0.64), (0.22, 0, 0.64), 0.13),
        E((0, 0.02, -0.02), 0.33, (1.05, 1.0, 0.7)),
    ], col, [M["samt_rot"]], resolution=0.025)
    _part(col, hips, f"{name}_Rumpf", torso)

    def trims(bm):
        W.torus(bm, (0, 0.02, -0.12), 0.35, 0.065, 0, seg=32, seg2=10)
        W.torus(bm, (0, 0.03, 0.14), 0.355, 0.035, 1, seg=32, seg2=8)
        W.box(bm, (0, -0.36, 0.14), (0.15, 0.04, 0.11), 2)
        W.box(bm, (0, -0.37, 0.14), (0.09, 0.03, 0.06), 1)
    _bm_obj(col, hips, f"{name}_Saum", trims, [M["fell_weiss"], M["leder_schwarz"], M["gold"]])
    strip = MB(f"{name}_Fellleiste", [C((0, -0.335, -0.08), (0, -0.345, 0.12), 0.05), C((0, -0.345, 0.12), (0, -0.33, 0.34), 0.05),
                                       C((0, -0.33, 0.34), (0, -0.27, 0.6), 0.045)], col, [M["fell_weiss"]], resolution=0.015)
    _part(col, hips, f"{name}_Fellleiste", strip)
    neck = W.joint(f"{name}_Hals", col, hips, (0, 0, 0.75), size=0.08)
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
        W.sphere(bm, (0, -0.01, -0.07), (0.065, 0.055, 0.08), 0, seg=14, rings=8)
        W.sphere(bm, (0, -0.06, -0.04), (0.025, 0.025, 0.04), 0, seg=10, rings=6)
        W.torus(bm, (0, 0, 0.0), 0.075, 0.03, 1, seg=20, seg2=6)

    def boot(bm):
        W.sphere(bm, (0, -0.07, -0.06), (0.095, 0.17, 0.08), 0, seg=16, rings=8)
        W.cyl(bm, (0, 0, -0.08), (0, 0, 0.16), 0.1, 0, seg=16)
        W.torus(bm, (0, 0, 0.16), 0.1, 0.03, 0, seg=20, seg2=6)
    arms = {}
    legs = {}
    for side, s in (("L", -1), ("R", 1)):
        arms[side] = limb(col, hips, f"{name}_Arm", side, (s * 0.3, 0, 0.62), Vector((s * 0.05, 0, -0.29)), Vector((s * 0.02, -0.05, -0.25)),
                          0.085, 0.075, M["samt_rot"], M["samt_rot"], mitten, [M["leder_schwarz"], M["fell_weiss"]])
        legs[side] = limb(col, hips, f"{name}_Bein", side, (s * 0.13, 0, -0.05), Vector((0, 0, -0.36)), Vector((0, 0, -0.32)),
                          0.115, 0.095, M["samt_rot"], M["samt_rot"], boot, [M["leder_schwarz"]])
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
    root = W.joint(name, col, None, (0, 0, 0), size=0.3)
    hips = W.joint(f"{name}_Becken", col, root, (0, 0, 0.62), size=0.12)
    body = MB(f"{name}_Rumpf", [E((0, 0, 0.15), 0.3, (1.0, 0.9, 1.15)), E((0, 0.02, 0.42), 0.22, (1.05, 0.9, 1.0)),
                                C((-0.18, 0, 0.55), (0.18, 0, 0.55), 0.09)], col, [M["fell_gruen"]], resolution=0.022)
    _part(col, hips, f"{name}_Rumpf", body)

    def scarf(bm):
        for k in range(14):
            a = 2 * math.pi * k / 14
            W.sphere(bm, (0.15 * math.cos(a), 0.01 + 0.13 * math.sin(a), 0.62), (0.07, 0.07, 0.055), k % 2, seg=10, rings=6)
        for k in range(5):
            W.box(bm, (0.08, -0.15, 0.5 - k * 0.07), (0.1, 0.03, 0.07), k % 2, R=W.rot(y=-8))
    _bm_obj(col, hips, f"{name}_Schal", scarf, [M["papier_rot"], M["boje_weiss"]])
    neck = W.joint(f"{name}_Hals", col, hips, (0, 0, 0.66), size=0.08)
    head = MB(f"{name}_Kopf", [E((0, -0.02, 0.17), 0.21, (1.15, 1.0, 0.95)), E((0, -0.13, 0.1), 0.13, (1.3, 0.8, 0.7)),
                               C((-0.18, 0.0, 0.22), (-0.38, 0.05, 0.12), 0.05), C((0.18, 0.0, 0.22), (0.38, 0.05, 0.12), 0.05),
                               B((-0.38, 0.05, 0.12), 0.06), B((0.38, 0.05, 0.12), 0.06)], col, [M["fell_gruen"]], resolution=0.016)
    _part(col, neck, f"{name}_Kopf", head)

    def face(bm):
        for s in (-1, 1):
            W.sphere(bm, (s * 0.075, -0.19, 0.22), (0.045, 0.03, 0.035), 0, seg=14, rings=8)
            W.sphere(bm, (s * 0.075, -0.215, 0.22), 0.016, 1, seg=10, rings=6)
            W.box(bm, (s * 0.075, -0.2, 0.275), (0.1, 0.03, 0.022), 2, R=W.rot(y=s * 22))
        W.cyl(bm, (-0.1, -0.21, 0.07), (0.1, -0.21, 0.07), 0.012, 1, seg=6)
        W.cyl(bm, (-0.1, -0.21, 0.07), (-0.13, -0.2, 0.05), 0.012, 1, seg=6)
        W.cyl(bm, (0.1, -0.21, 0.07), (0.13, -0.2, 0.09), 0.012, 1, seg=6)
        W.sphere(bm, (0, -0.25, 0.14), (0.04, 0.035, 0.03), 3, seg=12, rings=6)
    _bm_obj(col, neck, f"{name}_Gesicht", face, [M["auge_gelb"], M["auge"], M["muetze_dunkel"], M["fell_gruen"]])
    hat = MB(f"{name}_Mütze", [E((0, 0.0, 0.33), 0.2, (1.1, 1.05, 0.7)), B((0, 0.02, 0.5), 0.08)], col, [M["muetze_dunkel"]],
             resolution=0.016)
    _part(col, neck, f"{name}_Mütze", hat)

    def hand(bm):
        W.sphere(bm, (0, 0, -0.05), (0.06, 0.04, 0.07), 0, seg=12, rings=8)
        for k in range(3):
            a = math.radians(-25 + 25 * k)
            W.cyl(bm, (0.03 * math.sin(a), -0.01, -0.09), (0.07 * math.sin(a), -0.03, -0.17), 0.016, 0, seg=6, rad2=0.008)

    def foot(bm):
        W.sphere(bm, (0, -0.1, -0.03), (0.1, 0.19, 0.07), 0, seg=14, rings=8)
    arms, legs = {}, {}
    for side, s in (("L", -1), ("R", 1)):
        arms[side] = limb(col, hips, f"{name}_Arm", side, (s * 0.24, 0, 0.53), Vector((s * 0.06, 0, -0.3)), Vector((s * 0.02, -0.05, -0.28)),
                          0.055, 0.045, M["fell_gruen"], M["fell_gruen"], hand, [M["fell_gruen"]])
        legs[side] = limb(col, hips, f"{name}_Bein", side, (s * 0.12, 0, -0.05), Vector((0, 0, -0.27)), Vector((0, 0, -0.25)),
                          0.08, 0.065, M["fell_gruen"], M["fell_gruen"], foot, [M["fell_gruen"]])
    return dict(root=root, hips=hips, neck=neck, arms=arms, legs=legs)


# ------------------------------------------------------------------ Elf der Pannenhilfe
def elf(M, col, name, cap_mat="papier_rot", tool="Hammer"):
    root = W.joint(name, col, None, (0, 0, 0), size=0.2)
    hips = W.joint(f"{name}_Becken", col, root, (0, 0, 0.45), size=0.08)
    body = MB(f"{name}_Rumpf", [E((0, 0, 0.12), 0.17, (1.0, 0.85, 1.25)), C((-0.12, 0, 0.3), (0.12, 0, 0.3), 0.06)], col,
              [M["elf_gruen"]], resolution=0.015)
    _part(col, hips, f"{name}_Rumpf", body)
    vest = MB(f"{name}_Weste", [E((0, 0, 0.17), 0.18, (1.02, 0.9, 1.0)), E((0, 0, 0.06), 0.17, (1.04, 0.92, 0.6))], col,
              [M["warnweste"]], resolution=0.014)
    _part(col, hips, f"{name}_Weste", vest)

    def stripes(bm):
        for z in (0.06, 0.2):
            W.torus(bm, (0, 0, z), 0.178, 0.012, 0, seg=28, seg2=5)
    _bm_obj(col, hips, f"{name}_Reflex", stripes, [M["reflex"]])
    neck = W.joint(f"{name}_Hals", col, hips, (0, 0, 0.36), size=0.05)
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
        W.sphere(bm, (0, 0, -0.03), 0.035, 0, seg=10, rings=6)
        if tool == "Hammer":
            W.cyl(bm, (0, 0, -0.03), (0, -0.25, -0.05), 0.012, 1, seg=6)
            W.box(bm, (0, -0.27, -0.05), (0.03, 0.05, 0.11), 2)
        else:
            W.cyl(bm, (0, 0, -0.03), (0, -0.2, -0.04), 0.01, 2, seg=6)
            W.torus(bm, (0, -0.22, -0.04), 0.025, 0.008, 2, seg=12, seg2=4)

    def boot(bm):
        W.sphere(bm, (0, -0.05, -0.02), (0.05, 0.09, 0.04), 0, seg=12, rings=6)
        W.cone(bm, (0, -0.15, 0.0), 0.02, 0.0, 0.06, 0, R=W.rot(x=-60), seg=8)
    arms, legs = {}, {}
    for side, s in (("L", -1), ("R", 1)):
        arms[side] = limb(col, hips, f"{name}_Arm", side, (s * 0.15, 0, 0.29), Vector((s * 0.03, 0, -0.17)), Vector((0, -0.03, -0.15)),
                          0.04, 0.035, M["elf_gruen"], M["elf_gruen"],
                          hand_tool if side == "R" else (lambda bm: W.sphere(bm, (0, 0, -0.03), 0.035, 0, seg=10, rings=6)),
                          [M["haut"], M["holz_hell"], M["stahl"]] if side == "R" else [M["haut"]], res=0.012)
        legs[side] = limb(col, hips, f"{name}_Bein", side, (s * 0.08, 0, -0.02), Vector((0, 0, -0.2)), Vector((0, 0, -0.2)),
                          0.05, 0.045, M["elf_gruen"], M["leder"], boot, [M["leder_schwarz"]], res=0.012)
    return dict(root=root, hips=hips, neck=neck, arms=arms, legs=legs)


def build(M, col, ctx):
    figs = {}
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
