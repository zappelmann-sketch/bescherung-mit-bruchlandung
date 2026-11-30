# -*- coding: utf-8 -*-
"""Stubenhaus im Puppenhaus-Schnitt: Schichtwände, offener Dachstuhl, aufgeschnittener Kaminschacht, Stube mit Easter Eggs."""
import bpy, bmesh, math, random, calendar
from mathutils import Vector, Matrix
from . import werkzeug as W
from . import layout as LY
from . import dorf, wald
from .dorf import (I_WALL, I_ROOF, I_TRIM, I_BRICK, I_GLOW, I_DARK, I_STONE, I_DOOR, I_CURT, I_SHUT, I_GOLD,
                   I_WREATH, I_BOW, I_ICE, I_LAMP, I_STEEL)

I_CORE, I_PAPER_WALL, I_FLOOR, I_SOOT, I_EMBER, I_BLACK, I_RUG, I_CHAIR, I_LOG, I_CANDLE, I_FLAME, I_VELVET, I_FUR, I_COOKIE, I_CANVAS = range(16, 31)


def _extra_mats(M):
    if "keks" not in M:
        M["keks"] = W.simple("Keks", (0.45, 0.25, 0.1), rough=0.8)
        W.node_chain_noise_bump(M["keks"], scale=30, strength=0.4)
    if "leinwand" not in M:
        M["leinwand"] = W.simple("Leinwand Nachtblau", (0.03, 0.06, 0.14), rough=0.8)
    return [M["holz_hell"], M["tapete"], M["dielen"], M["russ_ziegel"], M["glut"], M["russ"], M["teppich"],
            M["samt_gruen"], M["birke"], M["kerze"], M["flamme"], M["samt_rot"], M["fell_weiss"], M["keks"], M["leinwand"]]


def build(M, col):
    x, y, w, d, Hw, rh, rot = LY.STUBE
    rnd = random.Random(77)
    z0 = LY.ground_min(x, y, w, d, rot) - 0.05
    Mw = Matrix.Translation((x, y, z0)) @ Matrix.Rotation(math.radians(rot), 4, "Z")
    bm, sbm = bmesh.new(), bmesh.new()
    zf, t = 0.45, 0.3
    zt = zf + Hw
    zr = zt + rh
    # Fundament und Boden
    W.box(bm, (0, 0, (zf - 0.65) / 2), (w + 0.3, d + 0.3, zf + 0.6), I_STONE)
    W.box(bm, (0, -t / 2 + 0.0, zf - 0.04), (w - 2 * t + 0.02, d - t, 0.08), I_FLOOR)
    # Schichtwände: außen Bretter, Kern Holz, innen Tapete
    layers = ((0.0, 0.06, I_WALL), (0.06, 0.24, I_CORE), (0.24, 0.3, I_PAPER_WALL))
    for a, b, mi in layers:
        W.box(bm, (0, d / 2 - (a + b) / 2, zf + Hw / 2), (w - 2 * a, b - a, Hw), mi)
        for s in (-1, 1):
            inner = mi == I_PAPER_WALL
            W.box(bm, (s * (w / 2 - (a + b) / 2), -t / 2 if inner else 0.0, zf + Hw / 2),
                  (b - a, d - t if inner else d, Hw), mi)
            W.prism(bm, [(-d / 2, zt), (d / 2 - (t if mi == I_PAPER_WALL else 0), zt), (0, zr - (0.12 if mi == I_PAPER_WALL else 0))],
                    s * (w / 2 - a), s * (w / 2 - b), mi)
    for sx in (-1, 1):
        W.box(bm, (sx * (w / 2 + 0.02), d / 2 + 0.02, zf + Hw / 2), (0.16, 0.16, Hw), I_TRIM)
    # Fußleisten
    W.box(bm, (0, d / 2 - t - 0.02, zf + 0.06), (w - 2 * t, 0.04, 0.12), I_TRIM)
    for s in (-1, 1):
        W.box(bm, (s * (w / 2 - t - 0.02), -t / 2, zf + 0.06), (0.04, d - t, 0.12), I_TRIM)
    # Dach: nur Rückseite gedeckt, vorne offener Dachstuhl
    dorf.roof(bm, sbm, w, d, zt, rh, rnd, front=False, back=True)
    a = math.atan2(rh, d / 2)
    L0 = math.hypot(d / 2, rh) + 0.45
    ridge = Vector((0, 0, zr))
    sgn = 1
    down = Vector((0, sgn * d / 2, -rh)).normalized()
    R = Matrix.Rotation(-sgn * a, 3, "X")
    nrm = Vector((0, sgn * rh, d / 2)).normalized()
    for k in range(6):
        bx = -w / 2 + 0.35 + k * (w - 0.7) / 5
        W.box(bm, ridge + down * (L0 / 2) - nrm * 0.1 + Vector((bx, 0, 0)), (0.12, L0, 0.18), I_CORE, R=R)
    W.box(bm, ridge + down * (L0 / 2) - nrm * 0.2, (w + 0.1, L0, 0.03), I_CORE, R=R)   # Dachschalung innen
    W.box(bm, (0, 0, zr - 0.1), (w + 0.5, 0.2, 0.22), I_CORE)
    # Kamin mit aufgeschnittenem Schacht
    cx = 0.9
    yb = d / 2 - t - 0.45
    zs = zt + 1.15
    for s in (-1, 1):
        W.box(bm, (cx + s * 0.74, yb, (zf + zs) / 2), (0.5, 0.9, zs - zf), I_BRICK)
        W.box(bm, (cx + s * 0.48, yb + 0.05, (zf + zs) / 2), (0.02, 0.8, zs - zf), I_SOOT)
    W.box(bm, (cx, d / 2 - t - 0.12, (zf + zs) / 2), (0.98, 0.24, zs - zf), I_SOOT)
    W.box(bm, (cx, yb - 0.35, zf + 1.03), (0.98, 0.2, 0.45), I_BRICK)
    W.box(bm, (cx, yb - 0.5, zf + 1.31), (2.5, 0.4, 0.1), I_CORE)
    W.box(bm, (cx, yb - 0.62, zf + 0.03), (2.5, 0.7, 0.06), I_STONE)
    zc_top = zr + 0.95
    W.box(bm, (cx, yb + 0.05, (zt + 0.6 + zc_top) / 2), (1.48, 1.0, zc_top - zt - 0.6), I_BRICK)
    W.box(bm, (cx, yb + 0.05, zc_top + 0.05), (1.64, 1.16, 0.1), I_STONE)
    W.box(bm, (cx, yb + 0.05, zc_top + 0.07), (0.96, 0.6, 0.1), I_BLACK)
    W.box(sbm, (cx - 0.66, yb + 0.05, zc_top + 0.13), (0.26, 1.1, 0.08), 0)
    W.box(sbm, (cx + 0.66, yb + 0.05, zc_top + 0.13), (0.26, 1.1, 0.08), 0)
    # Feuer: Scheite und Glut
    for k, (ox, oy, rz) in enumerate(((-0.12, 0.0, 15), (0.12, 0.05, -20), (0.0, -0.08, 80))):
        p = Vector((cx + ox, yb - 0.1 + oy, zf + 0.12 + (0.1 if k == 2 else 0)))
        dv = Matrix.Rotation(math.radians(rz), 3, "Z") @ Vector((0, 0.22, 0))
        W.cyl(bm, p - dv, p + dv, 0.06, I_LOG, seg=10)
    W.box(bm, (cx, yb - 0.1, zf + 0.04), (0.5, 0.45, 0.06), I_EMBER)
    for k in range(11):
        fx_, fy_ = cx + rnd.uniform(-0.26, 0.26), yb - 0.1 + rnd.uniform(-0.12, 0.1)
        hgt = rnd.uniform(0.2, 0.46) * (1.0 - 0.8 * abs(fx_ - cx))
        W.cone(bm, (fx_, fy_, zf + 0.16 + hgt / 2), rnd.uniform(0.05, 0.085), 0.0, hgt, I_FLAME, seg=8,
               R=W.rot(x=rnd.uniform(-8, 8), y=rnd.uniform(-10, 10)))
    # Strümpfe am Sims
    for sx in (-0.9, 0.9):
        p = Vector((cx + sx, yb - 0.72, zf + 1.05))
        W.box(bm, p + Vector((0, 0, 0)), (0.16, 0.08, 0.32), I_VELVET)
        W.box(bm, p + Vector((0.06, 0, -0.17)), (0.26, 0.08, 0.12), I_VELVET)
        W.box(bm, p + Vector((0, 0, 0.18)), (0.2, 0.1, 0.08), I_FUR)
    # Kerzen auf dem Sims
    for sx in (-1.1, 1.1):
        W.cyl(bm, (cx + sx, yb - 0.5, zf + 1.36), (cx + sx, yb - 0.5, zf + 1.56), 0.035, I_CANDLE, seg=10)
        W.cone(bm, (cx + sx, yb - 0.5, zf + 1.6), 0.016, 0.0, 0.07, I_FLAME, seg=6)
    # Teppich, Sessel, Beistelltisch mit Milch und Keksen
    W.box(bm, (0.3, -0.5, zf + 0.012), (2.9, 1.9, 0.025), I_RUG)
    ax, ay = w / 2 - t - 0.95, -0.4
    Fa = Matrix.Translation((ax, ay, zf)) @ Matrix.Rotation(math.radians(-35), 4, "Z")
    W.box(bm, (0, 0, 0.32), (0.85, 0.8, 0.26), I_CHAIR, F=Fa)
    W.box(bm, (0.36, 0, 0.75), (0.16, 0.8, 0.85), I_CHAIR, R=W.rot(y=-8), F=Fa)
    for s in (-1, 1):
        W.box(bm, (0.02, s * 0.42, 0.5), (0.85, 0.14, 0.42), I_CHAIR, F=Fa)
        for sx in (-0.35, 0.35):
            W.cyl(bm, (sx, s * 0.35, 0.0), (sx, s * 0.35, 0.2), 0.03, I_CORE, seg=8, F=Fa)
    tx2, ty2 = w / 2 - t - 0.55, 0.85
    W.cyl(bm, (tx2, ty2, zf + 0.62), (tx2, ty2, zf + 0.66), 0.32, I_CORE, seg=24)
    W.cyl(bm, (tx2, ty2, zf), (tx2, ty2, zf + 0.62), 0.04, I_CORE, seg=10)
    W.cyl(bm, (tx2, ty2, zf), (tx2, ty2, zf + 0.03), 0.18, I_CORE, seg=16)
    W.cyl(bm, (tx2 - 0.08, ty2, zf + 0.66), (tx2 - 0.08, ty2, zf + 0.82), 0.04, I_TRIM, seg=12)
    W.cyl(bm, (tx2 + 0.1, ty2 - 0.05, zf + 0.66), (tx2 + 0.1, ty2 - 0.05, zf + 0.675), 0.13, I_TRIM, seg=20)
    for k in range(3):
        W.cyl(bm, (tx2 + 0.08 + 0.05 * k, ty2 - 0.05, zf + 0.675 + 0.012 * k), (tx2 + 0.08 + 0.05 * k, ty2 - 0.05, zf + 0.687 + 0.012 * k),
              0.05, I_COOKIE, seg=12)
    W.cyl(bm, (tx2 - 0.15, ty2 + 0.12, zf + 0.66), (tx2 - 0.15, ty2 + 0.12, zf + 0.86), 0.03, I_CANDLE, seg=10)
    W.cone(bm, (tx2 - 0.15, ty2 + 0.12, zf + 0.9), 0.014, 0.0, 0.06, I_FLAME, seg=6)
    # Bild an der Rückwand: Papierschiffchen auf Nachtblau (zweites Easter Egg)
    pxw, pzw = -1.0, zf + 1.85
    yw = d / 2 - t - 0.02
    W.box(bm, (pxw, yw, pzw), (0.9, 0.04, 0.68), I_CORE)
    W.box(bm, (pxw, yw - 0.025, pzw), (0.76, 0.02, 0.54), I_CANVAS)
    W.tri(bm, [(pxw - 0.18, yw - 0.04, pzw - 0.1), (pxw + 0.18, yw - 0.04, pzw - 0.1), (pxw + 0.1, yw - 0.04, pzw - 0.17)], I_TRIM)
    W.tri(bm, [(pxw - 0.18, yw - 0.04, pzw - 0.1), (pxw + 0.1, yw - 0.04, pzw - 0.17), (pxw - 0.1, yw - 0.04, pzw - 0.17)], I_TRIM)
    W.tri(bm, [(pxw - 0.08, yw - 0.041, pzw - 0.1), (pxw + 0.08, yw - 0.041, pzw - 0.1), (pxw, yw - 0.041, pzw + 0.08)], I_TRIM)
    W.cyl(bm, (pxw + 0.26, yw - 0.035, pzw - 0.17), (pxw + 0.26, yw - 0.035, pzw - 0.05), 0.025, I_BOW, seg=8)
    W.cone(bm, (pxw - 0.25, yw - 0.035, pzw + 0.15), 0.035, 0.035, 0.01, I_LAMP, R=W.rot(x=90), seg=16)
    # Fenster in den Seitenwänden (außen leuchtend, innen mit Vorhängen)
    lights = []
    for side, s in (("left", -1), ("right", 1)):
        dorf.window(bm, sbm, Vector((s * w / 2, 0.9, zf + Hw * 0.55)), side, True, True, lights=lights)
        inner = "right" if s == -1 else "left"
        F = dorf.wall_frame(Vector((s * (w / 2 - t), 0.9, zf + Hw * 0.55)), inner)
        W.box(bm, (0, 0.005, 0), (0.8, 0.01, 1.05), I_DARK, F=F)
        for k in (-1, 1):
            W.box(bm, (0, 0.04, k * 0.56), (0.94, 0.08, 0.07), I_TRIM, F=F)
            W.box(bm, (k * 0.435, 0.04, 0), (0.07, 0.08, 1.19), I_TRIM, F=F)
            W.box(bm, (k * 0.5, 0.09, -0.05), (0.32, 0.03, 1.35), I_CURT, F=F)
        W.cyl(bm, F @ Vector((-0.7, 0.12, 0.66)), F @ Vector((0.7, 0.12, 0.66)), 0.015, I_GOLD, seg=8)
    mats = dorf.house_mats(M, "falu", M["weiss_lack"]) + _extra_mats(M)
    ob = W.mesh_obj("Stubenhaus", bm, mats, col, M=Mw, uv_tile=2.0, bevel=0.015, bevel_seg=2, smooth_angle=40)
    sn = W.mesh_obj("Stubenhaus_Schnee", sbm, [M["schnee"]], col, M=Mw, uv_tile=2.0, bevel=0.07, bevel_seg=3, smooth_angle=60)
    R3 = Mw.to_3x3()
    for k, (p, dv) in enumerate(lights):
        W.add_light(f"Stube_Fenster_{k}", "AREA", Mw @ p, 14.0, (1.0, 0.62, 0.3), size=0.75, direction=R3 @ dv, col=col)

    # Weihnachtsbaum mit Rock und Geschenken
    tx, ty = -w / 2 + t + 1.0, d / 2 - t - 1.0
    tree, deco = wald.decorated_fir(M, col, "Stubenbaum", Mw @ Vector((tx, ty, zf + 0.12)), 2.45, 55, snowy=False,
                                    bulbs=70, baubles=34)
    bm = bmesh.new()
    W.cone(bm, (tx, ty, zf + 0.01), 0.8, 0.75, 0.02, 0, seg=32)
    W.cyl(bm, (tx, ty, zf), (tx, ty, zf + 0.15), 0.14, 1, seg=12)
    papers = [2, 3, 4, 5]
    for k in range(8):
        ang = rnd.uniform(0, 6.283)
        r = rnd.uniform(0.5, 0.95)
        sz = Vector((rnd.uniform(0.22, 0.45), rnd.uniform(0.22, 0.4), rnd.uniform(0.15, 0.35)))
        p = Vector((tx + r * math.cos(ang), ty + r * math.sin(ang) * 0.8, zf + sz.z / 2 + 0.01))
        if p.y > d / 2 - t - 0.2 or p.x < -w / 2 + t + 0.2:
            continue
        R = W.rot(z=rnd.uniform(-30, 30))
        mi = papers[k % 4]
        band = 6 if mi != 5 else 7
        W.box(bm, p, sz, mi, R=R)
        W.box(bm, p, (sz.x + 0.012, 0.035, sz.z + 0.012), band, R=R)
        W.box(bm, p, (0.035, sz.y + 0.012, sz.z + 0.012), band, R=R)
        top = p + Vector((0, 0, sz.z / 2 + 0.03))
        for s in (-1, 1):
            W.sphere(bm, top + R @ Vector((s * 0.045, 0, 0)), (0.05, 0.022, 0.03), band, R=R @ W.rot(y=s * 25), seg=10, rings=6)
    W.mesh_obj("Geschenke_Stube", bm, [M["samt_rot"], M["holz_hell"], M["papier_rot"], M["papier_gruen"], M["papier_blau"],
                                         M["papier_gold"], M["band_gold"], M["band_weiss"]], col, M=Mw, bevel=0.008, smooth_angle=40)

    # Wandkalender Dezember 2026 (Easter Egg: 02.12. rot eingekreist)
    Fc = Mw @ Matrix.Translation((2.45, d / 2 - t - 0.012, zf + 1.8))
    bm = bmesh.new()
    W.box(bm, (0, 0, 0), (0.56, 0.008, 0.78), 0, F=Fc)
    W.box(bm, (0, -0.006, 0.36), (0.58, 0.012, 0.06), 1, F=Fc)
    W.box(bm, (0, -0.006, 0.12), (0.5, 0.004, 0.26), 2, F=Fc)
    W.cyl(bm, Fc @ Vector((0, -0.01, 0.395)), Fc @ Vector((0, 0.005, 0.42)), 0.01, 3, seg=6)
    W.mesh_obj("Wandkalender", bm, [M["papier"], M["papier_rot"], M["papier_gruen"], M["stahl"]], col)
    texts = []
    Rt = (math.pi / 2, 0, 0)
    texts.append(W.text_mesh("Kalender_Titel", "DEZEMBER 2026", 0.045, col, M["tinte"], loc=(0, -0.013, -0.02), rot_euler=Rt, M=Fc))
    days = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
    cw, ch = 0.068, 0.05
    x0, z0g = -3 * cw, -0.08
    for i, dname in enumerate(days):
        texts.append(W.text_mesh(f"Kalender_{dname}", dname, 0.022, col, M["tinte_rot" if dname == "So" else "tinte"],
                                 loc=(x0 + i * cw, -0.013, z0g), rot_euler=Rt, M=Fc))
    first = calendar.weekday(2026, 12, 1)
    for day in range(1, 32):
        idx = first + day - 1
        cxp, czp = x0 + (idx % 7) * cw, z0g - ch * (1 + idx // 7)
        texts.append(W.text_mesh(f"Kalender_{day:02d}", str(day), 0.026, col,
                                 M["tinte_rot" if idx % 7 == 6 or day in (24, 25, 26) else "tinte"],
                                 loc=(cxp, -0.013, czp), rot_euler=Rt, M=Fc))
        if day == 2:
            bm = bmesh.new()
            W.torus(bm, (cxp, -0.016, czp + 0.004), 0.03, 0.004, 0, R=W.rot(x=90), F=Fc, seg=24, seg2=6)
            W.mesh_obj("Kalender_Kreis", bm, [M["tinte_rot"]], col)
            texts.append(W.text_mesh("Kalender_Abgabe", "Abgabe!", 0.02, col, M["tinte_rot"],
                                     loc=(cxp + 0.07, -0.016, czp + 0.04), rot_euler=(math.pi / 2, math.radians(-12), 0), M=Fc))
    # Licht in der Stube
    W.add_light("Stube_Raumlicht", "POINT", Mw @ Vector((0.2, -0.4, zt - 0.35)), 110.0, (1.0, 0.66, 0.38), size=0.4, col=col)
    bpy.data.lights["Stube_Raumlicht"].specular_factor = 0.0      # sonst spiegelt sich die Lampe als heller Kreis an der Decke
    W.add_light("Stube_Kaminfeuer", "POINT", Mw @ Vector((cx, yb - 0.55, zf + 0.35)), 30.0, (1.0, 0.42, 0.12), size=0.15, col=col)
    W.add_light("Stube_Baumlicht", "POINT", Mw @ Vector((tx + 0.3, ty - 0.4, zf + 1.3)), 18.0, (1.0, 0.75, 0.45), size=0.5, col=col)
    W.add_light("Stube_Kerzen", "POINT", Mw @ Vector((tx2 - 0.15, ty2 + 0.12, zf + 0.95)), 2.5, (1.0, 0.6, 0.25), size=0.03, col=col)
    info = dict(
        M=Mw, zf=zf, zt=zt, zr=zr,
        chimney_top=Mw @ Vector((cx, yb + 0.05, zc_top + 0.1)),
        shaft_x=cx, shaft_y=yb + 0.05, shaft_top_z=zc_top,
        firebox=Mw @ Vector((cx, yb - 0.2, zf + 0.1)),
        hearth=Mw @ Vector((cx, yb - 0.9, zf)),
        tree=Mw @ Vector((tx, ty, zf)),
        roof_land=Mw @ Vector((-0.5, 1.2, zt + rh * (1 - 1.2 / (d / 2)) + 0.35)),
        obj=ob, snow=sn,
    )
    return info
