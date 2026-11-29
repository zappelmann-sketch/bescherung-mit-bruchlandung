# -*- coding: utf-8 -*-
"""Elfen-Pannenhilfe: gelbes Kufen-Kettenfahrzeug mit Kran, Rundumleuchte und Kennzeichen LOTSE 1 (Easter Egg)."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from . import werkzeug as W
from . import layout as LY

I_YEL, I_STEEL, I_GLASS, I_BEACON, I_BLACK, I_WHITE, I_HEAD, I_REFLEX, I_BLUE = range(9)


def plate(col, M, name, F, text="LOTSE 1"):
    """Deutsches Kennzeichen: weiß, schwarze Schrift, blaues Euroband."""
    bm = bmesh.new()
    W.box(bm, (0, 0, 0), (0.52, 0.012, 0.12), 0, F=F)
    W.box(bm, (-0.235, -0.007, 0), (0.05, 0.004, 0.11), 1, F=F)
    W.mesh_obj(name, bm, [M["kennzeichen"], W.MATS.get("Euroband") or W.simple("Euroband", (0.02, 0.1, 0.45), rough=0.4)],
               col, bevel=0.004, smooth_angle=40)
    return W.text_mesh(name + "_Text", text, 0.075, col, M["tinte"], loc=(0.025, -0.008, -0.002),
                       rot_euler=(math.pi / 2, 0, 0), M=F)


def build(M, col):
    x, y = LY.TOW_PARK
    gz = LY.H(x, y) - 0.05
    root = W.empty("Pannenhilfe", col, (x, y, gz), size=0.6)
    root.rotation_euler = (0, 0, math.radians(-20))
    mats = [M["gelb"], M["stahl"], M["glas_dunkel"], M["rundum"], M["russ"], M["weiss_lack"], M["laterne"], M["reflex"],
            W.simple("Blaulicht Glas", (0.05, 0.15, 0.6), rough=0.2)]
    bm = bmesh.new()
    # Kufen und Kettenantrieb
    for s in (-1, 1):
        pts = [(s * 0.68, -1.5, 0.08), (s * 0.68, 1.15, 0.08)]
        for k in range(7):
            a = math.radians(-90 + k * 30)
            pts.append((s * 0.68, 1.15 + 0.35 * math.cos(a), 0.43 + 0.35 * math.sin(a)))
        for a, b in zip(pts, pts[1:]):
            W.cyl(bm, a, b, 0.045, I_STEEL, seg=10)
        for yy in (-1.1, -0.2, 0.7):
            W.cyl(bm, (s * 0.68, yy, 0.1), (s * 0.6, yy, 0.42), 0.035, I_STEEL, seg=8)
    W.box(bm, (0, -0.55, 0.3), (0.62, 1.3, 0.32), I_BLACK)
    for k in range(12):
        W.box(bm, (0, -1.15 + k * 0.11, 0.13), (0.64, 0.04, 0.03), I_BLACK)
    # Fahrgestell, Kabine, Pritsche
    W.box(bm, (0, 0, 0.55), (1.45, 3.1, 0.22), I_YEL)
    W.box(bm, (0, 0.78, 1.15), (1.38, 1.15, 1.0), I_YEL)
    W.box(bm, (0, 1.38, 0.86), (1.3, 0.12, 0.42), I_YEL)
    W.box(bm, (0, 1.36, 1.35), (1.15, 0.04, 0.5), I_GLASS, R=W.rot(x=-12))
    for s in (-1, 1):
        W.box(bm, (s * 0.7, 0.85, 1.35), (0.04, 0.75, 0.45), I_GLASS)
        W.box(bm, (s * 0.71, 0.4, 1.05), (0.02, 0.02, 0.85), I_BLACK)
        W.cyl(bm, (s * 0.5, 1.45, 0.88), (s * 0.5, 1.5, 0.88), 0.1, I_HEAD, seg=16)
        W.cyl(bm, (s * 0.5, 1.43, 0.88), (s * 0.5, 1.46, 0.88), 0.12, I_STEEL, seg=16)
        W.box(bm, (s * 0.735, 0.0, 0.66), (0.015, 2.9, 0.06), I_REFLEX)
    W.box(bm, (0, 0.78, 1.69), (1.4, 1.17, 0.08), I_WHITE)
    # Lichtbalken mit Rundumleuchte
    W.box(bm, (0, 0.8, 1.77), (1.0, 0.24, 0.08), I_STEEL)
    for s in (-1, 1):
        W.cyl(bm, (s * 0.35, 0.8, 1.8), (s * 0.35, 0.8, 1.95), 0.09, I_BEACON, seg=16)
    W.sphere(bm, (0, 0.8, 1.86), (0.11, 0.11, 0.08), I_BEACON, seg=16, rings=8)
    # Pritsche mit Kran, Haken, Werkzeugkiste, Warndreieck
    for s in (-1, 1):
        W.box(bm, (s * 0.7, -0.85, 0.78), (0.05, 1.35, 0.25), I_YEL)
    W.box(bm, (0, -1.52, 0.78), (1.45, 0.05, 0.25), I_YEL)
    W.cyl(bm, (0, 0.05, 0.66), (0, 0.05, 1.0), 0.13, I_STEEL, seg=16)
    W.cyl(bm, (0, 0.05, 0.95), (0, -1.7, 2.05), 0.075, I_YEL, seg=12)
    W.cyl(bm, (0, -0.4, 0.75), (0, -0.9, 1.6), 0.045, I_STEEL, seg=10)
    W.cyl(bm, (0, -1.7, 2.05), (0, -1.75, 1.15), 0.01, I_BLACK, seg=6)
    W.torus(bm, (0, -1.75, 1.08), 0.06, 0.016, I_STEEL, R=W.rot(x=90), seg=16, seg2=6)
    W.box(bm, (0.42, -0.4, 0.8), (0.5, 0.35, 0.28), I_STEEL)
    W.tri(bm, [(-0.45, -1.2, 0.68), (-0.15, -1.2, 0.68), (-0.3, -1.2, 0.95)], I_BEACON)
    body = W.mesh_obj("Pannenhilfe_Fahrzeug", bm, mats, col, uv_tile=1.0, bevel=0.035, bevel_seg=3, smooth_angle=40)
    body.parent = root
    # Beschriftung an den Türen
    for s in (-1, 1):
        F = Matrix.Translation((s * 0.705, 0.7, 0.86)) @ Matrix.Rotation(math.radians(90 * s), 4, "Z")
        t = W.text_mesh(f"Pannenhilfe_Schrift_{s}", "Elfen-Pannenhilfe", 0.1, col, M["tinte"], loc=(0, 0, 0),
                        rot_euler=(math.pi / 2, 0, 0))
        t.parent = root
        t.matrix_parent_inverse = Matrix.Identity(4)
        t.matrix_basis = F @ Matrix.Rotation(math.pi / 2, 4, "X")
    # Kennzeichen vorn und hinten
    for name, F in (("Kennzeichen_vorn", Matrix.Translation((0, 1.465, 0.62)) @ Matrix.Rotation(math.pi, 4, "Z")),
                    ("Kennzeichen_hinten", Matrix.Translation((0, -1.56, 0.62)))):
        p = plate(col, M, name, F)
        for o in (bpy.data.objects[name], p):
            o.parent = root
            o.matrix_parent_inverse = Matrix.Identity(4)
    beacon = W.add_light("Rundumleuchte_Licht", "POINT", (0, 0.8, 2.0), 12.0, (1.0, 0.45, 0.0), size=0.08, col=col)
    beacon.parent = root
    heads = []
    for s in (-1, 1):
        sp = W.add_light(f"Pannenhilfe_Scheinwerfer_{s}", "SPOT", (s * 0.5, 1.6, 0.88), 60.0, (1.0, 0.9, 0.75), size=0.05, col=col)
        sp.data.spot_size = math.radians(55)
        sp.data.spot_blend = 0.6
        sp.parent = root
        sp.rotation_euler = (math.radians(80), 0, 0)
        heads.append(sp)
    return dict(root=root, body=body, beacon=beacon)
