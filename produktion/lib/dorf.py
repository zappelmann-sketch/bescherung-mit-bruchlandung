# -*- coding: utf-8 -*-
"""Dorfhäuser mit Details, Laternen, Dorfbaum, Teich mit Easter Egg."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from . import werkzeug as W
from . import layout as LY
from . import wald

# Materialindizes im Hausmesh
I_WALL, I_ROOF, I_TRIM, I_BRICK, I_GLOW, I_DARK, I_STONE, I_DOOR, I_CURT, I_SHUT, I_GOLD, I_WREATH, I_BOW, I_ICE, I_LAMP, I_STEEL = range(16)


def house_mats(M, wall, shutter):
    return [M[wall], M["dach"], M["weiss_lack"], M["ziegel"], M["fenster_warm"], M["glas_dunkel"], M["stein"],
            M["dunkelholz"], M["vorhang"], shutter, M["gold"], M["nadeln_hell"], M["papier_rot"], M["eis"],
            M["laterne"], M["stahl"]]


FACING = {
    "front": (Vector((1, 0, 0)), Vector((0, -1, 0))),
    "back": (Vector((-1, 0, 0)), Vector((0, 1, 0))),
    "left": (Vector((0, -1, 0)), Vector((-1, 0, 0))),
    "right": (Vector((0, 1, 0)), Vector((1, 0, 0))),
}


def wall_frame(center, facing):
    u, n = FACING[facing]
    R = Matrix((u, n, Vector((0, 0, 1)))).transposed()
    return Matrix.Translation(center) @ R.to_4x4()


def window(bm, sbm, center, facing, lit, shutters=False, w=0.8, h=1.05, lights=None, rnd=None):
    F = wall_frame(center, facing)
    W.box(bm, (0, 0.012, 0), (w, 0.02, h), I_GLOW if lit else I_DARK, F=F)
    if lit:
        for s in (-1, 1):
            W.box(bm, (s * (w / 2 - w * 0.12), 0.03, 0.02), (w * 0.24, 0.02, h * 0.94), I_CURT, F=F)
    for s in (-1, 1):
        W.box(bm, (0, 0.05, s * (h / 2 + 0.035)), (w + 0.14, 0.1, 0.07), I_TRIM, F=F)
        W.box(bm, (s * (w / 2 + 0.035), 0.05, 0), (0.07, 0.1, h + 0.14), I_TRIM, F=F)
    W.box(bm, (0, 0.045, 0), (0.035, 0.05, h), I_TRIM, F=F)
    W.box(bm, (0, 0.045, h * 0.14), (w, 0.05, 0.035), I_TRIM, F=F)
    W.box(bm, (0, 0.12, -h / 2 - 0.095), (w + 0.32, 0.22, 0.05), I_TRIM, F=F)
    W.box(sbm, (0, 0.12, -h / 2 - 0.05), (w + 0.26, 0.19, 0.07), 0, F=F)
    if shutters:
        for s in (-1, 1):
            W.box(bm, (s * (w / 2 + 0.1 + w * 0.26), 0.035, 0), (w * 0.5, 0.045, h + 0.12), I_SHUT, F=F)
            for k in (-1, 0, 1):
                W.box(bm, (s * (w / 2 + 0.1 + w * 0.26), 0.06, k * h * 0.3), (w * 0.44, 0.012, 0.02), I_SHUT, F=F)
    if lit and lights is not None:
        lights.append((F @ Vector((0, 0.45, 0)), F.to_3x3() @ Vector((0, 1, 0))))


def door(bm, sbm, center, facing, rnd, lantern=True, wreath=True):
    F = wall_frame(center, facing)
    W.box(bm, (0, 0.03, 0.95), (0.95, 0.06, 1.9), I_DOOR, F=F)
    for k in range(3):
        W.box(bm, (0, 0.065, 0.35 + k * 0.6), (0.75, 0.015, 0.45), I_DOOR, F=F)
    for s in (-1, 1):
        W.box(bm, (s * 0.53, 0.05, 0.98), (0.1, 0.1, 2.06), I_TRIM, F=F)
    W.box(bm, (0, 0.05, 1.98), (1.16, 0.1, 0.1), I_TRIM, F=F)
    W.sphere(bm, (0.33, 0.1, 0.95), 0.035, I_GOLD, F=F, seg=10, rings=6)
    # Vordach
    Rc = W.rot(x=-18)
    W.box(bm, (0, 0.38, 2.22), (1.5, 0.8, 0.07), I_ROOF, R=Rc, F=F)
    W.box(sbm, (0, 0.38, 2.31), (1.46, 0.76, 0.12), 0, R=Rc, F=F)
    for s in (-1, 1):
        W.cyl(bm, (s * 0.62, 0.7, 2.05), (s * 0.62, 0.05, 1.7), 0.035, I_TRIM, F=F)
    # Stufe
    W.box(bm, (0, 0.32, -0.08), (1.3, 0.55, 0.2), I_STONE, F=F)
    W.box(sbm, (0, 0.32, 0.04), (1.22, 0.5, 0.05), 0, F=F)
    if wreath:
        W.torus(bm, (0, 0.1, 1.45), 0.2, 0.06, I_WREATH, R=W.rot(x=90), F=F, seg=20, seg2=8)
        for s in (-1, 1):
            W.sphere(bm, (s * 0.06, 0.13, 1.24), (0.06, 0.03, 0.04), I_BOW, F=F, seg=10, rings=6)
    if lantern:
        W.box(bm, (0.78, 0.12, 1.65), (0.16, 0.16, 0.24), I_LAMP, F=F)
        W.cone(bm, (0.78, 0.12, 1.82), 0.14, 0.02, 0.12, I_STEEL, F=F, seg=4, smooth=False)
        W.box(bm, (0.78, 0.04, 1.65), (0.04, 0.12, 0.04), I_STEEL, F=F)
        return F @ Vector((0.78, 0.3, 1.65))
    return None


def roof(bm, sbm, w, d, zt, rh, rnd, ov=0.45, ovx=0.35, t=0.18, front=True, back=True):
    a = math.atan2(rh, d / 2)
    L0 = math.hypot(d / 2, rh)
    Lt = L0 + ov
    ridge = Vector((0, 0, zt + rh))
    eaves = []
    for sgn, on in ((-1, front), (1, back)):
        if not on:
            continue
        down = Vector((0, sgn * d / 2, -rh)).normalized()
        nrm = Vector((0, sgn * rh, d / 2)).normalized()
        R = Matrix.Rotation(-sgn * a, 3, "X")
        c = ridge + down * (Lt / 2) + nrm * (t / 2)
        W.box(bm, c, (w + 2 * ovx, Lt, t), I_ROOF, R=R)
        # Traufbrett
        eave = ridge + down * Lt
        W.box(bm, eave + nrm * (t * 0.3) - down * 0.02, (w + 2 * ovx + 0.02, 0.06, t * 1.4), I_TRIM, R=R)
        # Schnee als weiche Platte + Wechte an der Traufe
        cs = c + nrm * (t / 2 + 0.11)
        W.box(sbm, cs - down * 0.05, (w + 2 * ovx - 0.04, Lt - 0.04, 0.24), 0, R=R)
        lip = eave + nrm * (t + 0.06) - down * 0.06
        W.cyl(sbm, lip + Vector((-(w / 2 + ovx - 0.06), 0, 0)), lip + Vector(((w / 2 + ovx - 0.06), 0, 0)), 0.13, 0, seg=12)
        eaves.append((eave, sgn))
        for k in range(int(w * 2.5)):
            if rnd.random() < 0.45:
                continue
            ex = rnd.uniform(-w / 2 - ovx + 0.1, w / 2 + ovx - 0.1)
            ln = rnd.uniform(0.1, 0.5)
            W.cone(bm, (ex, eave.y + sgn * 0.02, eave.z - ln / 2 - 0.02), 0.03 * rnd.uniform(0.7, 1.3), 0.0, ln, I_ICE,
                   R=Matrix.Rotation(math.pi, 3, "X"), seg=6)
    # Giebelbretter (Ortgang)
    for sx in (-1, 1):
        for sgn in (-1, 1):
            if (sgn == -1 and not front) or (sgn == 1 and not back):
                continue
            down = Vector((0, sgn * d / 2, -rh)).normalized()
            p0 = ridge + Vector((sx * (w / 2 + ovx), 0, 0.04))
            p1 = p0 + down * Lt
            W.cyl(bm, p0, p1, 0.06, I_TRIM, seg=6)
    return eaves


def gables(bm, w, d, zt, rh, mi=I_WALL, inset=0.0):
    for s in (-1, 1):
        x = s * (w / 2 - inset)
        W.prism(bm, [(-d / 2, zt), (d / 2, zt), (0, zt + rh)], x - 0.06 * s, x, mi)


def house(M, col, name, x, y, w, d, Hw, rh, rot_deg, wall, seed):
    rnd = random.Random(seed)
    z0 = LY.ground_min(x, y, w, d, rot_deg) - 0.05
    Mw = Matrix.Translation((x, y, z0)) @ Matrix.Rotation(math.radians(rot_deg), 4, "Z")
    bm, sbm = bmesh.new(), bmesh.new()
    zf = 0.45
    zt = zf + Hw
    W.box(bm, (0, 0, (zf - 0.6) / 2), (w + 0.3, d + 0.3, zf + 0.6), I_STONE)
    W.box(bm, (0, 0, zf + Hw / 2), (w, d, Hw), I_WALL)
    gables(bm, w, d, zt, rh)
    for sx in (-1, 1):
        for sy in (-1, 1):
            W.box(bm, (sx * (w / 2 + 0.02), sy * (d / 2 + 0.02), zf + Hw / 2), (0.16, 0.16, Hw), I_TRIM)
    W.box(bm, (0, -d / 2 - 0.03, zt - 0.08), (w + 0.1, 0.06, 0.16), I_TRIM)
    roof(bm, sbm, w, d, zt, rh, rnd)
    # Schornstein auf der Rückseite
    cx, cy = w * 0.22 * rnd.choice((-1, 1)), d * 0.22
    zc_top = zt + rh + 0.75
    W.box(bm, (cx, cy, (zt + zc_top) / 2), (0.62, 0.62, zc_top - zt), I_BRICK)
    W.box(bm, (cx, cy, zc_top + 0.05), (0.78, 0.78, 0.1), I_STONE)
    W.box(sbm, (cx, cy, zc_top + 0.14), (0.74, 0.74, 0.12), 0)
    shutter_mat = rnd.choice((M["dunkelholz"], M["weiss_lack"], M["falu"] if wall != "falu" else M["weiss_lack"]))
    lights = []
    nwin = max(2, int(w / 1.45))
    door_i = nwin // 2
    lamp_pos = None
    shutters = rnd.random() < 0.6
    for i in range(nwin + 1 if nwin % 2 == 0 else nwin):
        n_slots = nwin + 1 if nwin % 2 == 0 else nwin
        wx = -w / 2 + w * (i + 0.5) / n_slots
        if i == door_i:
            lamp_pos = door(bm, sbm, Vector((wx, -d / 2, zf)), "front", rnd, lantern=rnd.random() < 0.7, wreath=True)
            continue
        window(bm, sbm, Vector((wx, -d / 2, zf + Hw * 0.55)), "front", rnd.random() < 0.8, shutters, lights=lights)
    for side, sx in (("left", -1), ("right", 1)):
        window(bm, sbm, Vector((sx * w / 2, 0, zf + Hw * 0.55)), side, rnd.random() < 0.65, shutters, lights=lights)
        window(bm, sbm, Vector((sx * w / 2, 0, zt + rh * 0.42)), side, rnd.random() < 0.4, False, w=0.55, h=0.7, lights=lights)
    for i in range(2):
        window(bm, sbm, Vector((-w / 4 + i * w / 2, d / 2, zf + Hw * 0.55)), "back", rnd.random() < 0.5, False, lights=lights)
    ob = W.mesh_obj(name, bm, house_mats(M, wall, shutter_mat), col, M=Mw, uv_tile=2.0, bevel=0.018, bevel_seg=2, smooth_angle=40)
    sn = W.mesh_obj(name + "_Schnee", sbm, [M["schnee"]], col, M=Mw, uv_tile=2.0, bevel=0.07, bevel_seg=3, smooth_angle=60)
    R3 = Mw.to_3x3()
    for k, (p, dvec) in enumerate(lights):
        W.add_light(f"{name}_Fenster_{k}", "AREA", Mw @ p, 14.0, (1.0, 0.62, 0.3), size=0.75, direction=R3 @ dvec, col=col)
    if lamp_pos is not None:
        W.add_light(f"{name}_Türlaterne", "POINT", Mw @ lamp_pos, 6.0, (1.0, 0.66, 0.33), size=0.05, col=col)
    return ob, sn


def lamp_post(M, col, name, x, y):
    gz = LY.H(x, y) - 0.1
    bm, sbm = bmesh.new(), bmesh.new()
    W.cone(bm, (x, y, gz + 0.15), 0.16, 0.1, 0.3, 0, seg=12)
    W.cyl(bm, (x, y, gz + 0.3), (x, y, gz + 2.55), 0.06, 0, seg=12, rad2=0.045)
    W.torus(bm, (x, y, gz + 0.9), 0.07, 0.02, 0, seg=16, seg2=6)
    W.cone(bm, (x, y, gz + 2.6), 0.1, 0.16, 0.1, 0, seg=12)
    for sx in (-1, 1):
        for sy in (-1, 1):
            W.cyl(bm, (x + sx * 0.14, y + sy * 0.14, gz + 2.62), (x + sx * 0.17, y + sy * 0.17, gz + 3.0), 0.012, 0, seg=6)
    W.cone(bm, (x, y, gz + 2.81), 0.13, 0.17, 0.4, 1, seg=4, smooth=False, R=W.rot(z=45))
    W.cone(bm, (x, y, gz + 3.1), 0.25, 0.03, 0.2, 0, seg=4, smooth=False, R=W.rot(z=45))
    W.sphere(bm, (x, y, gz + 3.23), 0.045, 0, seg=10, rings=6)
    W.cone(sbm, (x, y, gz + 3.13), 0.22, 0.04, 0.12, 0, seg=12)
    W.mesh_obj(name, bm, [M["stahl"], M["laterne"]], col, bevel=0.01, smooth_angle=40)
    W.mesh_obj(name + "_Schnee", sbm, [M["schnee"]], col, bevel=0.03, smooth_angle=60)
    W.add_light(name + "_Licht", "POINT", (x, y, gz + 2.81), 35.0, (1.0, 0.66, 0.33), size=0.1, col=col)


def pond_easter_egg(M, col):
    gz = 0.42
    px, py = LY.POND
    bm = bmesh.new()
    W.cone(bm, (0, 0, gz + 0.02), 2.3, 2.3, 0.04, 0, seg=48, smooth=False,
           F=Matrix.Translation((px, py, 0)) @ Matrix.Diagonal((1, 1 / 1.4, 1, 1)))
    W.mesh_obj("Teich_Eis", bm, [M["eis"]], col)
    # Papierschiffchen, leicht schräg im Eis eingefroren
    bm = bmesh.new()
    F = Matrix.Translation((px + 0.45, py + 0.1, gz + 0.03)) @ Matrix.Rotation(math.radians(25), 4, "Z") @ Matrix.Rotation(math.radians(7), 4, "Y")
    hull = [(-0.42, 0.18), (0.42, 0.18), (0.25, 0.0), (-0.25, 0.0)]
    for dy in (-0.075, 0.075):
        A = [F @ Vector((hx, dy * (0.25 if hz == 0.0 else 1.0), hz)) for hx, hz in hull]
        W.tri(bm, [A[0], A[1], A[2]], 0)
        W.tri(bm, [A[0], A[2], A[3]], 0)
    W.tri(bm, [F @ Vector(p) for p in ((-0.24, 0, 0.18), (0.24, 0, 0.18), (0.0, 0, 0.56))], 0)
    W.tri(bm, [F @ Vector(p) for p in ((-0.42, -0.075, 0.18), (-0.24, 0, 0.18), (-0.25, -0.02, 0.0))], 0)
    W.cyl(bm, F @ Vector((0.0, 0, 0.55)), F @ Vector((0.0, 0, 0.78)), 0.007, 2, seg=6)
    W.tri(bm, [F @ Vector(p) for p in ((0.0, 0, 0.78), (0.14, 0, 0.73), (0.0, 0, 0.68))], 1)
    # Boje
    B = Matrix.Translation((px - 1.1, py - 0.4, gz))
    W.cone(bm, (0, 0, 0.2), 0.17, 0.17, 0.4, 1, F=B, seg=20)
    W.cone(bm, (0, 0, 0.44), 0.17, 0.15, 0.08, 3, F=B, seg=20)
    W.cone(bm, (0, 0, 0.62), 0.12, 0.0, 0.3, 1, F=B, seg=20)
    W.cyl(bm, B @ Vector((0, 0, 0.72)), B @ Vector((0, 0, 0.96)), 0.012, 2, seg=6)
    W.sphere(bm, (0, 0, 0.99), 0.04, 4, F=B, seg=10, rings=6)
    W.torus(bm, (0, 0, 0.05), 0.2, 0.03, 2, F=B, seg=20, seg2=6)
    W.mesh_obj("EasterEgg_Papierboot_Boje", bm, [M["papier"], M["boje_rot"], M["stahl"], M["boje_weiss"], M["laterne"]], col,
               bevel=0.004, smooth_angle=40)
    # Schneerand um den Teich
    return (px, py, 2.8)


def build(M, col):
    obstacles = []
    for i, (x, y, w, d, Hw, rh, rot, wall) in enumerate(LY.HOUSES):
        house(M, col, f"Haus_{i + 1}", x, y, w, d, Hw, rh, rot, wall, seed=31 + i)
        obstacles.append((x, y, max(w, d) * 0.75 + 0.8))
    for k, (lx, ly) in enumerate(LY.LAMPS):
        lamp_post(M, col, f"Laterne_{k + 1}", lx, ly)
        obstacles.append((lx, ly, 0.8))
    sx, sy = LY.SQ_TREE
    wald.decorated_fir(M, col, "Dorfbaum", (sx, sy, LY.H(sx, sy) - 0.15), 4.8, 21, snowy=True, bulbs=110, baubles=0)
    W.add_light("Dorfbaum_Schein", "POINT", (sx, sy - 0.9, LY.H(sx, sy) + 1.6), 45.0, (1.0, 0.72, 0.4), size=1.0, col=col)
    obstacles.append((sx, sy, 1.8))
    obstacles.append(pond_easter_egg(M, col))
    return obstacles
