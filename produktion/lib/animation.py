# -*- coding: utf-8 -*-
"""Komplette Animation nach konzept/drehbuch.md: Gespann, Flak, Schneebälle, Weihnachtsmann, Sack, Pannenhilfe,
Elfen, Karma-Schnee, Kameras mit Schnittmarken, Rundum-Himmel und Partikeleffekte."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler, Quaternion
from . import werkzeug as W
from . import layout as LY
from . import gespann as G
from . import flak as FL
from . import wald

FPS = 24
F_END = 1488
F_FLY = 121
F_SHOT = 430
F_HIT = 470
F_CRASH = 600
F_IN_CHIMNEY = 626
F_SHAFT0, F_SHAFT1 = 655, 700
F_OUT = 712
F_TAKEOFF = 1225
F_FREEZE = 1369

CUTS = [(1, "CAM_01_Vitrine"), (121, "CAM_02_Daecher"), (265, "CAM_03_Muffel"), (361, "CAM_03b_Visier"),
        (421, "CAM_04_Schuss"), (453, "CAM_05_Treffer"), (553, "CAM_06_Absturz"), (649, "CAM_07_Kamin"),
        (745, "CAM_08_Stube"), (937, "CAM_09_Kaminnah"), (1033, "CAM_10_Pannenhilfe"), (1225, "CAM_11_Abflug"),
        (1321, "CAM_11b_Karma"), (1369, "CAM_12_Rueckfahrt")]


# ------------------------------------------------------------------ Hilfen
def key(ob, f, loc=None, rot=None, scale=None):
    if loc is not None:
        ob.location = loc
        ob.keyframe_insert("location", frame=f)
    if rot is not None:
        ob.rotation_euler = rot
        ob.keyframe_insert("rotation_euler", frame=f)
    if scale is not None:
        ob.scale = scale if isinstance(scale, (tuple, list, Vector)) else (scale, scale, scale)
        ob.keyframe_insert("scale", frame=f)


def key_matrix(ob, f, Mw, prev=None):
    loc, q, sc = Mw.decompose()
    e = q.to_euler("XYZ", prev) if prev is not None else q.to_euler("XYZ")
    ob.location = loc
    ob.rotation_euler = e
    ob.scale = sc
    ob.keyframe_insert("location", frame=f)
    ob.keyframe_insert("rotation_euler", frame=f)
    ob.keyframe_insert("scale", frame=f)
    return e


def deg(x, y=0, z=0):
    return (math.radians(x), math.radians(y), math.radians(z))


def hide_keys(ob, keys):
    for f, hidden in keys:
        ob.hide_render = hidden
        ob.hide_viewport = hidden
        ob.keyframe_insert("hide_render", frame=f)
        ob.keyframe_insert("hide_viewport", frame=f)


def smooth01(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def team_matrix_fn(keys):
    """Interpoliert die Gespann-Keys selbst (Catmull-Rom auf Position, Slerp auf Rotation)."""
    fr = [k[0] for k in keys]

    def M(f):
        if f <= fr[0]:
            i = 0
            t = 0.0
        elif f >= fr[-1]:
            i = len(fr) - 2
            t = 1.0
        else:
            i = max(j for j in range(len(fr)) if fr[j] <= f)
            i = min(i, len(fr) - 2)
            t = (f - fr[i]) / (fr[i + 1] - fr[i])
        p0 = Vector(keys[max(i - 1, 0)][1])
        p1, p2 = Vector(keys[i][1]), Vector(keys[i + 1][1])
        p3 = Vector(keys[min(i + 2, len(keys) - 1)][1])
        if p1 == p2:
            pos = p1.copy()
        else:
            t2, t3 = t * t, t * t * t
            pos = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
        q1 = rotq(keys[i][2])
        q2 = rotq(keys[i + 1][2])
        q = q1.slerp(q2, smooth01(t))
        return Matrix.Translation(pos) @ q.to_matrix().to_4x4()
    return M


def rotq(ypr):
    yaw, pitch, roll = ypr
    return (Matrix.Rotation(math.radians(yaw), 3, "Z") @ Matrix.Rotation(math.radians(pitch), 3, "X")
            @ Matrix.Rotation(math.radians(roll), 3, "Y")).to_quaternion()


def bezier(p0, p1, p2, t):
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2


# ------------------------------------------------------------------ Posen
def pose(fig, f, spec):
    """spec: {'hips': (x,y,z), 'neck': ..., 'arm_L1': ..., 'leg_R2': ..., 'hips_z': h}"""
    for k, v in spec.items():
        if k == "hips_z":
            fig["hips"].location = (0, 0, v)
            fig["hips"].keyframe_insert("location", frame=f)
            continue
        if k in ("hips", "neck"):
            ob = fig[k]
        else:
            part, idx = k[:-1], int(k[-1]) - 1
            kind, side = part.split("_")
            ob = fig["arms" if kind == "arm" else "legs"][side][idx]
        ob.rotation_euler = deg(*v)
        ob.keyframe_insert("rotation_euler", frame=f)


def P(**kw):
    return kw


SANTA = {
    "sit": P(hips=(0, 0, 0), neck=(0, 0, 0), leg_L1=(-85, 0, -4), leg_L2=(85, 0, 0), leg_R1=(-85, 0, 4), leg_R2=(85, 0, 0),
             arm_L1=(-40, 0, 10), arm_L2=(-50, 0, 0), arm_R1=(-40, 0, -10), arm_R2=(-50, 0, 0), hips_z=0.85),
    "shock": P(hips=(10, 0, 0), neck=(15, 0, 0), leg_L1=(-60, 0, -15), leg_L2=(60, 0, 0), leg_R1=(-70, 0, 15), leg_R2=(40, 0, 0),
               arm_L1=(-160, 0, 40), arm_L2=(-20, 0, 0), arm_R1=(-160, 0, -40), arm_R2=(-20, 0, 0), hips_z=0.85),
    "dive": P(hips=(0, 0, 0), neck=(-25, 0, 0), leg_L1=(5, 0, -3), leg_L2=(10, 0, 0), leg_R1=(0, 0, 3), leg_R2=(20, 0, 0),
              arm_L1=(-175, 0, 8), arm_L2=(0, 0, 0), arm_R1=(-175, 0, -8), arm_R2=(0, 0, 0), hips_z=0.85),
    "lie": P(hips=(0, 0, 0), neck=(-10, 0, 20), leg_L1=(-20, 0, -12), leg_L2=(25, 0, 0), leg_R1=(-35, 0, 12), leg_R2=(45, 0, 0),
             arm_L1=(0, 0, 70), arm_L2=(-20, 0, 0), arm_R1=(0, 0, -75), arm_R2=(-30, 0, 0), hips_z=0.85),
    "stand": P(hips=(0, 0, 0), neck=(0, 0, 0), leg_L1=(0, 0, -2), leg_L2=(0, 0, 0), leg_R1=(0, 0, 2), leg_R2=(0, 0, 0),
               arm_L1=(5, 0, 8), arm_L2=(-12, 0, 0), arm_R1=(5, 0, -8), arm_R2=(-12, 0, 0), hips_z=0.85),
    "dust": P(hips=(5, 0, 0), neck=(10, 0, 0), leg_L1=(0, 0, -4), leg_L2=(0, 0, 0), leg_R1=(0, 0, 4), leg_R2=(0, 0, 0),
              arm_L1=(-70, 0, -20), arm_L2=(-90, 0, 0), arm_R1=(-30, 0, -10), arm_R2=(-60, 0, 0), hips_z=0.85),
    "walkA": P(leg_L1=(-28, 0, -2), leg_L2=(12, 0, 0), leg_R1=(22, 0, 2), leg_R2=(30, 0, 0),
               arm_L1=(22, 0, 8), arm_L2=(-15, 0, 0), arm_R1=(-25, 0, -8), arm_R2=(-25, 0, 0), hips_z=0.84),
    "walkB": P(leg_L1=(22, 0, -2), leg_L2=(30, 0, 0), leg_R1=(-28, 0, 2), leg_R2=(12, 0, 0),
               arm_L1=(-25, 0, 8), arm_L2=(-25, 0, 0), arm_R1=(22, 0, -8), arm_R2=(-15, 0, 0), hips_z=0.84),
    "kneel": P(hips=(15, 0, 0), neck=(15, 0, 0), leg_L1=(-95, 0, -6), leg_L2=(95, 0, 0), leg_R1=(-15, 0, 6), leg_R2=(105, 0, 0),
               arm_L1=(-70, 0, 10), arm_L2=(-30, 0, 0), arm_R1=(-75, 0, -10), arm_R2=(-25, 0, 0), hips_z=0.5),
    "give": P(hips=(25, 0, 0), neck=(20, 0, 0), arm_L1=(-95, 0, 8), arm_L2=(-10, 0, 0), arm_R1=(-95, 0, -8), arm_R2=(-10, 0, 0),
              hips_z=0.5),
    "climb": P(hips=(0, 0, 0), neck=(-20, 0, 0), arm_L1=(-178, 0, 10), arm_L2=(-10, 0, 0), arm_R1=(-178, 0, -10), arm_R2=(-10, 0, 0),
               leg_L1=(-40, 0, -4), leg_L2=(60, 0, 0), leg_R1=(0, 0, 4), leg_R2=(10, 0, 0), hips_z=0.85),
    "climbB": P(leg_L1=(0, 0, -4), leg_L2=(10, 0, 0), leg_R1=(-45, 0, 4), leg_R2=(65, 0, 0), arm_L1=(-170, 0, 10), arm_R1=(-178, 0, -10)),
    "wave": P(hips=(0, 0, 0), neck=(-5, 0, 0), arm_L1=(5, 0, 10), arm_L2=(-12, 0, 0), arm_R1=(-150, 0, -35), arm_R2=(-35, 0, 0),
              leg_L1=(0, 0, -2), leg_L2=(0, 0, 0), leg_R1=(0, 0, 2), leg_R2=(0, 0, 0), hips_z=0.85),
}


# ------------------------------------------------------------------ Partikel
def shape_objects(M, col):
    out = {}
    bm = bmesh.new()
    r = 1.0
    c = bm.verts.new((0, 0, 0))
    ring = [bm.verts.new((r * math.cos(k * math.pi / 3), r * math.sin(k * math.pi / 3), 0)) for k in range(6)]
    for k in range(6):
        bm.faces.new((c, ring[k], ring[(k + 1) % 6]))
    out["flocke"] = W.mesh_obj("Form_Flocke", bm, [M["schnee_glow"]], col)
    bm = bmesh.new()
    W.ico(bm, (0, 0, 0), 1.0, 0, sub=2)
    out["klumpen"] = W.mesh_obj("Form_Klumpen", bm, [M["schnee"]], col)
    if "russwolke" not in M:
        M["russwolke"] = W.simple("Rußwolke", (0.05, 0.045, 0.04), rough=1.0, alpha=0.55)
    bm = bmesh.new()
    W.ico(bm, (0, 0, 0), 1.0, 0, sub=2)
    out["russ"] = W.mesh_obj("Form_Ruß", bm, [M["russwolke"]], col)
    bm = bmesh.new()
    W.ico(bm, (0, 0, 0), 1.0, 0, sub=1)
    out["fall"] = W.mesh_obj("Form_Schneefall", bm, [M["schnee_glow"]], col)
    for o in out.values():
        o.location = (0, 0, -200)
    return out


def emitter(name, col, loc=(0, 0, 0), size=0.2, parent=None, shape="ico", dims=None):
    bm = bmesh.new()
    if shape == "box":
        W.box(bm, (0, 0, 0), dims, 0)
    else:
        W.ico(bm, (0, 0, 0), size, 0, sub=1)
    ob = W.mesh_obj(name, bm, [], col)
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    ob.show_instancer_for_render = False
    ob.show_instancer_for_viewport = False
    return ob


def particles(ob, name, inst, count, f0, f1, life, size, size_rand=0.5, normal=0.0, rand=0.0, objvel=0.0,
              gravity=1.0, drag=0.0, brownian=0.0, emit_from="VOLUME", life_rand=0.3, damping=0.0, seed=0):
    ob.modifiers.new(name, "PARTICLE_SYSTEM")
    ps = ob.particle_systems[-1]
    ps.seed = seed
    st = ps.settings
    st.name = name
    st.count = count
    st.frame_start = f0
    st.frame_end = f1
    st.lifetime = life
    st.lifetime_random = life_rand
    st.emit_from = emit_from
    st.normal_factor = normal
    st.factor_random = rand
    st.object_factor = objvel
    st.physics_type = "NEWTON"
    st.effector_weights.gravity = gravity
    st.drag_factor = drag
    st.brownian_factor = brownian
    st.damping = damping
    st.render_type = "OBJECT"
    st.instance_object = inst
    st.particle_size = size
    st.size_random = size_rand
    st.use_rotations = True
    st.rotation_mode = "NONE"
    st.use_dynamic_rotation = True
    st.angular_velocity_mode = "RAND"
    st.angular_velocity_factor = 4.0
    st.phase_factor_random = 2.0
    st.display_percentage = 30
    return ps


# ------------------------------------------------------------------ Hauptaufbau
def build(ctx):
    sc = ctx["scene"]
    M = ctx["M"]
    col = W.collection("Animation")
    fx = W.collection("Effekte")
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, F_END
    g, figs, fk, st, tow = ctx["gespann"], ctx["figuren"], ctx["flak"], ctx["stube"], ctx["pannenhilfe"]
    santa, muffel = figs["santa"], figs["muffel"]
    Mst = st["M"]

    # ---------------- Gespann-Bahn (Ort, Gier/Nick/Roll)
    ridge = Mst @ Vector((-2.2, 0.0, st["zr"] + 0.62))
    # Flug A -> H auf der gemeinsamen Schleife (layout.FLIGHT_LOOP), danach Absturz, Dach, Abflug zurück auf die Schleife
    S_A, S_H, S_E = 0.0, LY.loop_nearest((-4.0, -1.0, 13.0)), 27.0

    def loop_M(s):
        pos, ypr = LY.loop_pose(s)
        return Matrix.Translation(pos) @ rotq(ypr).to_matrix().to_4x4()
    pH, qH = loop_M(S_H).translation, loop_M(S_H).to_quaternion()
    pE, qE = loop_M(S_E).translation, loop_M(S_E).to_quaternion()
    # (Frame, Ort, Quaternion, weich?)
    T = [
        (F_HIT, pH, qH, True),
        (F_HIT + 8, pH + Vector((0.45, -0.1, -0.05)), qH @ rotq((0, -13, 11)), True),
        (552, Vector((0.5, -3.0, 11.0)), rotq((-75, -22, 35)), True),
        (585, Vector((3.8, -4.2, 8.6)), rotq((-85, -20, -18)), True),
        (F_CRASH, ridge.copy(), rotq((-90, 3, 4)), True),
        (F_TAKEOFF - 5, ridge.copy(), rotq((-90, 3, 4)), True),
        (1264, ridge + Vector((3.0, 0.6, 2.4)), rotq((-74, 16, -5)), False),
        (1316, Vector((8.0, -2.6, 12.0)), rotq((-48, 11, -8)), False),
        (F_FREEZE - 1, pE, qE, False),
    ]
    fr = [k[0] for k in T]

    def TM(f):
        if f <= F_FLY:
            return loop_M(S_A)
        if f <= F_HIT:
            return loop_M(S_A + (S_H - S_A) * (f - F_FLY) / (F_HIT - F_FLY))
        if f >= fr[-1]:
            return Matrix.Translation(pE) @ qE.to_matrix().to_4x4()
        i = max(j for j in range(len(fr)) if fr[j] <= f)
        t = (f - fr[i]) / (fr[i + 1] - fr[i])
        p0, p1, p2, p3 = T[max(i - 1, 0)][1], T[i][1], T[i + 1][1], T[min(i + 2, len(T) - 1)][1]
        if (p1 - p2).length < 1e-6:
            pos = p1.copy()
        else:
            if (p0 - p1).length < 1e-6:
                p0 = p1 - (p2 - p1) * 0.2
            if (p3 - p2).length < 1e-6:
                p3 = p2 + (p2 - p1) * 0.2
            t2, t3 = t * t, t * t * t
            pos = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
        q = T[i][2].slerp(T[i + 1][2], smooth01(t) if T[i + 1][3] else t)
        return Matrix.Translation(pos) @ q.to_matrix().to_4x4()
    ctx["flug"] = dict(S_A=S_A, S_H=S_H, S_E=S_E)
    root = g["root"]
    prev = None
    for f in range(1, F_END + 1, 2):
        prev = key_matrix(root, f, TM(f), prev)
    # Rentiere: Galopp im Flug, Stand auf dem Dach
    for i, (r, joints) in enumerate(g["deer"]):
        base = G.REINDEER_POS[i]
        for f in range(1, F_END + 1, 2):
            flying = (F_FLY <= f < F_CRASH) or (F_TAKEOFF <= f < F_FREEZE)
            if f < F_FLY:
                ph, amp = 0.2 + 0.23 * i, 1.0
            elif f >= F_FREEZE:
                ph, amp = 0.35 + 0.23 * i, 1.0
            elif flying:
                ph, amp = (f / 14.0 + 0.23 * i) % 1.0, 1.0
            else:
                ph, amp = (f / 40.0 + 0.23 * i) % 1.0, 0.22          # schweben trabend über dem Dach
            G.gallop_pose(joints, ph, amp)
            for hip, knee in joints.values():
                hip.keyframe_insert("rotation_euler", frame=f)
                knee.keyframe_insert("rotation_euler", frame=f)
            bob = 0.06 * math.sin(2 * math.pi * ph) if flying else 0.12 + 0.04 * math.sin(2 * math.pi * ph)
            r.location = base + Vector((0, 0, bob))
            r.keyframe_insert("location", frame=f)

    # ---------------- Flak: Nachführen mit Vorhalt, Rückstoß
    tur, cra = fk["turret"], fk["cradle"]
    impact = TM(F_HIT) @ Vector((0, -1.3, 0.35))
    for f in range(1, F_END + 1, 3):
        if f < 265:
            tgt = TM(265 + 10) @ Vector((0, 0, 0))
        elif f <= F_HIT:
            tgt = TM(min(f + 14, F_HIT)) @ Vector((0, -1.0, 0.3))
        elif f < 1290:
            tgt = impact
        else:
            tgt = TM(min(f + 10, F_END)) @ Vector((0, 0, 0))
        yaw, pitch = FL.aim(fk, tgt)
        tur.keyframe_insert("rotation_euler", frame=f)
        cra.keyframe_insert("rotation_euler", frame=f)
    for f, y in ((F_SHOT - 1, 0.0), (F_SHOT + 1, -0.28), (F_SHOT + 9, 0.0)):
        key(cra, f, loc=(0, y, FL.PIVOT_CRADLE))

    # ---------------- Schneebälle
    sb = []
    sc.frame_set(F_SHOT)
    muzzles = [cra.matrix_world @ m for m in FL.MUZZLES]
    for k, m0 in enumerate(muzzles):
        bm = bmesh.new()
        W.sphere(bm, (0, 0, 0), 0.17, 0, seg=16, rings=10)
        ball = W.mesh_obj(f"Schneeball_{k + 1}", bm, [M["schnee"]], fx)
        target = impact if k == 0 else impact + Vector((-2.5, 1.5, 1.8))
        mid = (m0 + target) / 2 + Vector((0, 0, 1.6))
        hide_keys(ball, [(1, True), (F_SHOT, False), (F_HIT + 1 + 30 * k, True)])
        for f in range(F_SHOT, F_HIT + 1 + 30 * k):
            t = min(1.0, (f - F_SHOT) / (F_HIT - F_SHOT))
            p = bezier(m0, mid, target, t) if k == 0 else bezier(m0, mid, target + (target - mid) * max(0, (f - F_HIT) / 40), t)
            key(ball, f, loc=p)
        sb.append(ball)

    # ---------------- Weihnachtsmann: Sitz, Schleudersitz, Schacht, Stube, zurück
    sroot = santa["root"]
    sroot.parent = None
    seat = Matrix.Translation(G.SEAT_SANTA - Vector((0, 0, 0.85))) @ Matrix.Rotation(math.pi, 4, "Z")
    ctop = st["chimney_top"]
    sx, sy = st["shaft_x"], 1.63
    zf, zt = st["zf"], st["zt"]
    zs = zt + 1.15
    head_len = 1.72

    def room(x, y, z, yaw_deg=0.0, pitch_deg=0.0):
        return Mst @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z") @ Matrix.Rotation(math.radians(pitch_deg), 4, "X")
    upside = Matrix.Rotation(math.pi, 4, "X")
    q_seat_end = (TM(F_CRASH) @ seat).to_quaternion()
    face_to_chim = (ctop - (TM(F_CRASH) @ seat).translation)
    yaw_c = math.atan2(-face_to_chim.x, face_to_chim.y) - math.pi
    q_dive = (Matrix.Rotation(yaw_c, 4, "Z") @ Matrix.Rotation(math.pi * 0.95, 4, "X")).to_quaternion()

    def santa_world(f):
        if f <= F_CRASH or f >= 1200:
            return TM(f) @ seat
        if f <= F_IN_CHIMNEY:
            t = (f - F_CRASH) / (F_IN_CHIMNEY - F_CRASH)
            p0 = (TM(F_CRASH) @ seat).translation
            p2 = ctop + Vector((0, 0, head_len + 0.05))
            p1 = (p0 + p2) / 2 + Vector((0, 0, 2.2))
            q = q_seat_end.slerp(q_dive, smooth01(t * 1.3))
            return Matrix.Translation(bezier(p0, p1, p2, t)) @ q.to_matrix().to_4x4()
        if f <= 640:
            t = (f - F_IN_CHIMNEY) / (640 - F_IN_CHIMNEY)
            p = ctop + Vector((0, 0, head_len + 0.05 - 2.2 * smooth01(t)))
            return Matrix.Translation(p) @ q_dive.to_matrix().to_4x4()
        if f < F_SHAFT0:
            return room(sx, sy, zs + head_len + 0.3) @ upside
        if f <= F_SHAFT1:
            t = (f - F_SHAFT0) / (F_SHAFT1 - F_SHAFT0)
            z = (zs + head_len - 0.1) + ((zf + 0.55 + head_len) - (zs + head_len - 0.1)) * (t ** 1.4)
            wob = 0.03 * math.sin(f * 1.3)
            return room(sx + wob, sy, z) @ upside
        if f <= F_OUT:
            t = smooth01((f - F_SHAFT1) / (F_OUT - F_SHAFT1))
            pos = Vector((sx, sy, zf + 0.55 + head_len)).lerp(Vector((sx, 1.05, zf + 0.14)), t)
            pos.z += 0.3 * math.sin(math.pi * t)
            q0 = Quaternion((1, 0, 0), math.pi)
            q1 = Quaternion((1, 0, 0), math.pi / 2)        # bäuchlings, Kopf zur Kamera, Füße zum Kamin
            q = q0.slerp(q1, t)
            return Mst @ Matrix.Translation(pos) @ q.to_matrix().to_4x4()
        if f <= 775:
            t = smooth01((f - 745) / 30) if f > 745 else 0.0
            pos = Vector((sx, 1.05 - 0.1 * t, zf + 0.14 * (1 - t)))
            q = Quaternion((1, 0, 0), math.pi / 2 * (1 - t))
            return Mst @ Matrix.Translation(pos) @ q.to_matrix().to_4x4()
        if f <= 815:
            t = smooth01((f - 775) / 40)
            p = Vector((sx, 0.95, zf)).lerp(Vector((-1.35, 0.35, zf)), t)
            return room(p.x, p.y, p.z, -135 * smooth01(min(1, t * 3)))
        if f <= 895:
            return room(-1.35, 0.35, zf, -135)
        if f <= 936:
            t = smooth01((f - 895) / 41)
            p = Vector((-1.35, 0.35, zf)).lerp(Vector((sx, 0.95, zf)), t)
            return room(p.x, p.y, p.z, -135 + (-45) * smooth01(min(1, t * 2)))
        if f <= 960:
            t = smooth01((f - 936) / 24)
            p = Vector((sx, 0.95, zf)).lerp(Vector((sx, 1.5, zf)), t)
            return room(p.x, p.y, p.z, -180)
        if f <= 1032:
            t = (f - 960) / 72
            return room(sx, 1.55, zf + (zs - zf + 0.6) * t ** 1.2, -180)
        if f < 1150:
            return Matrix.Translation(ctop - Vector((0, 0, 2.5))) @ Matrix.Rotation(math.pi, 4, "Z")
        if f <= 1170:
            t = smooth01((f - 1150) / 20)
            return Matrix.Translation(ctop - Vector((0, 0, 2.5 - 2.55 * t))) @ Matrix.Rotation(math.pi * 0.8, 4, "Z")
        t = smooth01((f - 1170) / 30)
        p0 = ctop + Vector((0, 0, 0.05))
        p2 = (TM(1200) @ seat).translation
        p1 = (p0 + p2) / 2 + Vector((0, 0, 1.2))
        q = Quaternion((0, 0, 1), math.pi * 0.8).slerp((TM(1200) @ seat).to_quaternion(), t)
        return Matrix.Translation(bezier(p0, p1, p2, t)) @ q.to_matrix().to_4x4()

    SQUEEZE = Matrix.Diagonal((0.8, 0.8, 1.06, 1.0))

    def squeeze(f):
        """1 im Schacht, 0 außerhalb, mit weichen Übergängen."""
        if F_IN_CHIMNEY - 3 <= f <= F_OUT:
            return min(1.0, (f - (F_IN_CHIMNEY - 3)) / 4, (F_OUT - f) / 6)
        if 950 <= f <= 1172:
            return min(1.0, (f - 950) / 8, (1172 - f) / 8)
        return 0.0

    def santa_final(f):
        k = max(0.0, squeeze(f))
        Mw = santa_world(f)
        if k > 0:
            Mw = Mw @ Matrix.Diagonal((1 - 0.28 * k, 1 - 0.3 * k, 1 + 0.14 * k, 1.0))
        return Mw
    prev = None
    for f in range(1, F_END + 1):
        prev = key_matrix(sroot, f, santa_final(f), prev)
    S = SANTA
    for f, name in ((1, "sit"), (F_HIT, "sit"), (F_HIT + 6, "shock"), (F_CRASH - 2, "shock"), (F_CRASH + 6, "dive"),
                    (F_SHAFT1, "dive"), (F_OUT, "lie"), (745, "lie"), (760, "dust"), (775, "stand")):
        pose(santa, f, S[name])
    for k, f in enumerate(range(781, 815, 6)):
        pose(santa, f, S["walkA" if k % 2 == 0 else "walkB"])
    pose(santa, 815, S["stand"])
    pose(santa, 828, S["kneel"])
    pose(santa, 845, S["give"])
    pose(santa, 860, S["kneel"])
    pose(santa, 872, S["give"])
    pose(santa, 885, S["kneel"])
    pose(santa, 895, S["stand"])
    for k, f in enumerate(range(901, 936, 6)):
        pose(santa, f, S["walkA" if k % 2 == 0 else "walkB"])
    pose(santa, 937, S["stand"])
    pose(santa, 955, S["climb"])
    for k, f in enumerate(range(963, 1032, 8)):
        pose(santa, f, S["climbB" if k % 2 == 0 else "climb"])
    pose(santa, 1150, S["climb"])
    pose(santa, 1165, S["wave"])
    pose(santa, 1185, S["wave"])
    pose(santa, 1200, S["sit"])

    # ---------------- Geschenkesack folgt dem Weihnachtsmann, Pakete erscheinen unterm Baum
    sack_objs = [o for o in g["sleigh"].children if o.name.startswith(("Geschenkesack", "Sack_Pakete"))]
    sack_back = Matrix.Translation((0, 0.42, 1.15)) @ Matrix.Translation(-G.SACK_POS)
    tree_spot = st["tree"] + Vector((0.55, -0.55, 0.45))
    for o in sack_objs:
        o.parent = None
    pv = {o.name: None for o in sack_objs}
    for f in range(1, F_END + 1):
        if f <= F_CRASH or f >= 1200:
            Mw = TM(f)
            if f >= 1200:
                Mw = Mw @ Matrix.Translation(G.SACK_POS) @ Matrix.Diagonal((0.65, 0.65, 0.65, 1)) @ Matrix.Translation(-G.SACK_POS)
        elif 832 <= f <= 884:
            Mw = Matrix.Translation(tree_spot) @ Matrix.Translation(-G.SACK_POS)
        else:
            if F_IN_CHIMNEY - 3 <= f <= F_OUT + 2:
                Mw = santa_world(f) @ Matrix.Translation((0, 0.0, -0.45)) @ Matrix.Diagonal((0.55, 0.55, 0.55, 1)) @ Matrix.Translation(-G.SACK_POS)
            elif 950 <= f < 1200:
                Mw = santa_world(f) @ Matrix.Translation((0, 0.22, 0.95)) @ Matrix.Diagonal((0.42, 0.42, 0.42, 1)) @ Matrix.Translation(-G.SACK_POS)
            else:
                Mw = santa_world(f) @ sack_back
            if f > 884 and not 950 <= f < 1200:
                Mw = Mw @ Matrix.Translation(G.SACK_POS) @ Matrix.Diagonal((0.65, 0.65, 0.65, 1)) @ Matrix.Translation(-G.SACK_POS)
        if True:
            for o in sack_objs:
                pv[o.name] = key_matrix(o, f, Mw, pv[o.name])
    gifts = bpy.data.objects.get("Geschenke_Stube")
    if gifts:
        hide_keys(gifts, [(1, True), (850, False)])
    pk = bpy.data.objects.get("Sack_Pakete")
    if pk:
        hide_keys(pk, [(1, False), (850, True), (1200, False)])

    # ---------------- Muffel: Kurbeln, Rückstoß, Lachen, Karma
    m = muffel
    MP = dict(sit=P(leg_L1=(-80, 0, -6), leg_L2=(80, 0, 0), leg_R1=(-80, 0, 6), leg_R2=(80, 0, 0), hips=(0, 0, 0), neck=(0, 0, 0),
                    arm_L1=(-60, 0, 10), arm_L2=(-30, 0, 0), arm_R1=(-60, 0, -10), arm_R2=(-30, 0, 0)))
    pose(m, 1, MP["sit"])
    for k, f in enumerate(range(265, 361, 6)):
        a = 18 * math.sin(k * 1.4)
        pose(m, f, P(arm_L1=(-60 + a, 0, 10), arm_L2=(-30 - a, 0, 0), arm_R1=(-60 - a, 0, -10), arm_R2=(-30 + a, 0, 0),
                     neck=(0, 0, 8 * math.sin(k * 0.7))))
    pose(m, 361, P(neck=(-12, 0, 0), hips=(-8, 0, 0)))
    pose(m, F_SHOT, P(neck=(-12, 0, 0), hips=(-8, 0, 0)))
    pose(m, F_SHOT + 2, P(neck=(20, 0, 0), hips=(18, 0, 0)))
    pose(m, F_SHOT + 12, P(neck=(-5, 0, 0), hips=(0, 0, 0)))
    for k, f in enumerate(range(F_HIT, 560, 5)):
        pose(m, f, P(neck=(10 if k % 2 else -8, 0, 0), arm_L1=(-120 if k % 2 else -90, 0, 30), arm_R1=(-120 if k % 2 else -90, 0, -30)))
    pose(m, 1320, P(neck=(-5, 0, 0), hips=(0, 0, 0), arm_L1=(-60, 0, 10), arm_R1=(-60, 0, -10), arm_L2=(-30, 0, 0), arm_R2=(-30, 0, 0)))
    pose(m, 1329, P(neck=(38, 0, 0), arm_L1=(-150, 0, 35), arm_R1=(-150, 0, -35), arm_L2=(-40, 0, 0), arm_R2=(-40, 0, 0)))   # schaut hoch, Arme schützend
    pose(m, 1336, P(neck=(30, 0, 0), hips=(-5, 0, 0), arm_L1=(-165, 0, 30), arm_R1=(-165, 0, -30)))
    pose(m, 1341, P(neck=(-30, 0, 0), hips=(55, 0, 0), arm_L1=(-100, 0, 75), arm_R1=(-95, 0, -80), arm_L2=(-15, 0, 0), arm_R2=(-20, 0, 0),
                    leg_L1=(-100, 0, -25), leg_R1=(-95, 0, 28), leg_L2=(40, 0, 0), leg_R2=(55, 0, 0)))                      # zusammengestaucht
    pose(m, 1352, P(neck=(-22, 0, 8), hips=(62, 0, 0)))
    mroot = m["root"]
    r0 = mroot.location.copy()
    for f, dz, dy in ((1, 0, 0), (1336, 0, 0), (1341, -0.3, 0.12), (1346, -0.27, 0.12), (F_END, -0.27, 0.12)):
        mroot.location = r0 + Vector((0, dy, dz))
        mroot.keyframe_insert("location", frame=f)
    me, _ = wald.protos(M)[1]
    sc.frame_set(1330)
    head = m["neck"].matrix_world.translation + Vector((0, 0, 0.35))
    fwd_k = (tur.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
    rgt_k = fwd_k.cross(Vector((0, 0, 1))).normalized()
    tree_pos = head + rgt_k * 2.0 - fwd_k * 3.1          # schräg hinter dem Muffel, ein Ast ragt über ihn
    W.instance("Karma_Tanne", me, ctx["WELT"]["terrain"].users_collection[0], (tree_pos.x, tree_pos.y, LY.H(tree_pos.x, tree_pos.y) - 0.1),
               rz=0.4, scale=(6.0, 6.0, 7.4))
    rk = random.Random(5)
    start = head + Vector((0, 0, 2.6))
    lumps = []
    for k in range(9):
        bm = bmesh.new()
        W.ico(bm, (0, 0, 0), 1.0, 0, sub=2)
        for v in bm.verts:
            v.co *= rk.uniform(0.82, 1.15)
        lump = W.mesh_obj(f"Karma_Schnee_{k}", bm, [M["schnee_ast"]], fx)
        off = Vector((rk.uniform(-0.45, 0.45), rk.uniform(-0.4, 0.4), rk.uniform(-0.15, 0.35)))
        sz = Vector((rk.uniform(0.22, 0.4), rk.uniform(0.2, 0.36), rk.uniform(0.13, 0.22)))
        f0 = 1327 + rk.randrange(0, 3)
        f1 = 1337 + rk.randrange(0, 2)
        key(lump, 1, loc=start + off, rot=(0, 0, 0), scale=tuple(sz))
        key(lump, f0, loc=start + off, rot=(0, 0, 0), scale=tuple(sz))
        key(lump, f1, loc=head + off * 0.7 + Vector((0, 0, 0.1)), rot=deg(rk.uniform(-60, 60), rk.uniform(-60, 60), 0), scale=tuple(sz))
        # nach dem Aufprall rutscht der Klumpen zur Seite ab und sackt in den Haufen
        key(lump, f1 + 7, loc=head + Vector((off.x * 2.3, off.y * 2.3, -0.75 - 0.1 * k / 9)), rot=deg(rk.uniform(-90, 90), rk.uniform(-90, 90), 0),
            scale=tuple(sz * 0.8))
        for fc in lump.animation_data.action.fcurves if hasattr(lump.animation_data.action, "fcurves") else []:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
        lumps.append(lump)
    # Schneehaufen, der nach dem Aufprall um den Muffel anwächst
    bm = bmesh.new()
    W.ico(bm, (0, 0, 0), 1.0, 0, sub=3)
    for v in bm.verts:
        if v.co.z < 0:
            v.co.z *= 0.15
        n = math.sin(v.co.x * 5.1) * math.cos(v.co.y * 4.3) * 0.09 + rk.uniform(-0.04, 0.04)
        v.co *= 1.0 + n
    heap = W.mesh_obj("Karma_Schneehaufen", bm, [M["schnee_ast"]], fx)
    hp = head + Vector((0, 0, -0.95))
    start_dummy = None
    key(heap, 1, loc=hp, scale=(0.01, 0.01, 0.01))
    key(heap, 1337, loc=hp, scale=(0.01, 0.01, 0.01))
    key(heap, 1344, loc=hp, scale=(0.85, 0.8, 0.5))
    key(heap, 1356, loc=hp, scale=(0.95, 0.9, 0.46))
    hide_keys(heap, [(1, True), (1337, False)])

    # ---------------- Pannenhilfe fährt vor, Elfen hüpfen aufs Dach
    troot = tow["root"]
    park = Vector((17.2, -11.6, LY.H(17.2, -11.6) - 0.05))
    stop = Vector((10.6, -8.6, LY.H(10.6, -8.6) - 0.05))
    key(troot, 1, loc=park, rot=deg(0, 0, 25))
    key(troot, 1040, loc=park, rot=deg(0, 0, 25))
    key(troot, 1092, loc=stop, rot=deg(0, 0, 40))
    rmat = M["rundum"]
    p_r = next(n for n in rmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    sock = p_r.inputs["Emission Strength"]
    for f in range(1, F_END + 1, 4):
        on = 1033 <= f < F_FREEZE
        sock.default_value = (40.0 if (f // 4) % 2 == 0 else 6.0) if on else 8.0
        sock.keyframe_insert("default_value", frame=f)
        tow["beacon"].data.energy = (25.0 if (f // 4) % 2 == 0 else 4.0) if on else 0.0
        tow["beacon"].data.keyframe_insert("energy", frame=f)
    elves = [figs["elf1"], figs["elf2"]]
    plat = [Vector((-0.35, -0.9, 0.67)), Vector((0.35, -1.05, 0.67))]
    roofspots = [ridge + Vector((-0.75, -0.8, -1.36)), ridge + Vector((2.1, -0.8, -1.36))]      # auf der vorderen Dachfläche, frei sichtbar
    for i, e in enumerate(elves):
        er = e["root"]
        er.parent = None
        prev = None

        def tow_M(f):
            if f <= 1040:
                return Matrix.Translation(park) @ Matrix.Rotation(math.radians(25), 4, "Z")
            if f >= 1092:
                return Matrix.Translation(stop) @ Matrix.Rotation(math.radians(40), 4, "Z")
            t = smooth01((f - 1040) / 52)
            return Matrix.Translation(park.lerp(stop, t)) @ Matrix.Rotation(math.radians(25 + 15 * t), 4, "Z")

        for f in range(1, F_END + 1, 2):
            on_tow = tow_M(f) @ Matrix.Translation(plat[i]) @ Matrix.Rotation(math.radians(180 + 30 * (i * 2 - 1)), 4, "Z")
            roof_M = Matrix.Translation(roofspots[i]) @ Matrix.Rotation(math.radians(200 if i == 0 else 160), 4, "Z")
            h0, h1 = 1096 + 6 * i, 1120 + 6 * i
            b0, b1 = 1196 + 4 * i, 1218 + 4 * i
            if f < h0 or f > b1:
                Mw = on_tow
            elif f <= h1:
                t = (f - h0) / (h1 - h0)
                pa, pb = on_tow.translation, roof_M.translation
                pos = bezier(pa, (pa + pb) / 2 + Vector((0, 0, 2.5)), pb, t)
                Mw = Matrix.Translation(pos) @ on_tow.to_quaternion().slerp(roof_M.to_quaternion(), t).to_matrix().to_4x4()
            elif f < b0:
                Mw = roof_M
            else:
                t = (f - b0) / (b1 - b0)
                pa, pb = roof_M.translation, on_tow.translation
                pos = bezier(pa, (pa + pb) / 2 + Vector((0, 0, 2.0)), pb, t)
                Mw = Matrix.Translation(pos) @ roof_M.to_quaternion().slerp(on_tow.to_quaternion(), t).to_matrix().to_4x4()
            prev = key_matrix(er, f, Mw, prev)
        for k, f in enumerate(range(1126 + 3 * i, 1190, 5)):
            up = k % 2 == 0
            pose(e, f, P(arm_R1=(-150 if up else -70, 0, -10), arm_R2=(-40 if up else -5, 0, 0), neck=(15, 0, 0), hips=(10, 0, 0)))
        pose(e, 1192, P(arm_R1=(0, 0, -10), arm_R2=(-10, 0, 0), neck=(0, 0, 0), hips=(0, 0, 0)))
        pose(e, 1096 + 6 * i, P(leg_L1=(-50, 0, 0), leg_L2=(70, 0, 0), leg_R1=(-50, 0, 0), leg_R2=(70, 0, 0)))
        pose(e, 1108 + 6 * i, P(leg_L1=(0, 0, 0), leg_L2=(0, 0, 0), leg_R1=(0, 0, 0), leg_R2=(0, 0, 0)))

    # ---------------- Kulisse und Rundum-Himmel
    welt = ctx["WELT"]
    for ob in welt.get("hide_inside", (welt["sky"], welt["frame"])):
        hide_keys(ob, [(1, False), (F_FLY, True), (F_FREEZE, False)])
    on = sc.world.node_tree.nodes["SKY_on"].outputs[0]
    for f, v in ((1, 0.0), (F_FLY - 1, 0.0), (F_FLY, 1.0), (F_FREEZE - 1, 1.0), (F_FREEZE, 0.0)):
        on.default_value = v
        on.keyframe_insert("default_value", frame=f)

    # ---------------- Kameras
    camcol = W.collection("Kameras")
    cams = {}

    def cam(name, lens, keys=None, track=None, parent=None, dof=None, fstop=4.0):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_start = 0.05
        cd.clip_end = 600
        ob = bpy.data.objects.new(name, cd)
        camcol.objects.link(ob)
        if parent is not None:
            ob.parent = parent
        for f, loc, tgt in (keys or []):
            ob.location = loc
            if tgt is not None:
                ob.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
            if len(keys) > 1:
                ob.keyframe_insert("location", frame=f)
                if tgt is not None:
                    ob.keyframe_insert("rotation_euler", frame=f)
        if track is not None:
            c = ob.constraints.new("TRACK_TO")
            c.target = track
            c.track_axis = "TRACK_NEGATIVE_Z"
            c.up_axis = "UP_Y"
        if dof is not None:
            cd.dof.use_dof = True
            cd.dof.focus_object = dof
            cd.dof.aperture_fstop = fstop
        cams[name] = ob
        return ob

    sleigh_target = W.empty("Ziel_Gespann", camcol, (0, 0, 0))
    sleigh_target.parent = root
    sleigh_target.location = (0, 1.5, 0.5)
    santa_target = W.empty("Ziel_Weihnachtsmann", camcol, (0, 0, 0))
    santa_target.parent = santa["hips"]
    santa_target.location = (0, 0, 0.3)
    cam("CAM_01_Vitrine", 30, [(1, (0, -64, 11.0), (0, 0, 8.6)), (40, (0, -62, 11.0), (0, 0, 8.6)), (120, (0, -21, 7.8), (0, 3, 5.5))])
    cam("CAM_02_Daecher", 22, [(121, (0.5, -6.5, 2.9), None), (264, (0.0, -6.0, 3.1), None)], track=sleigh_target)
    sc.frame_set(300)
    mh = m["neck"].matrix_world.translation
    fwd = (tur.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
    rgt = fwd.cross(Vector((0, 0, 1))).normalized()
    cam("CAM_03_Muffel", 34, [(265, tuple(mh + fwd * 4.8 - rgt * 2.2 + Vector((0, 0, 0.5))), tuple(mh + Vector((0, 0, 0.05)))),
                              (360, tuple(mh + fwd * 3.3 - rgt * 1.4 + Vector((0, 0, 0.3))), tuple(mh + Vector((0, 0, 0.1))))],
        dof=m["neck"], fstop=2.8)
    lp = mh + fwd * 1.9 + rgt * 1.7 + Vector((0, 0, 0.9))
    bm = bmesh.new()
    W.cyl(bm, lp - Vector((0, 0, 3.2)), lp + Vector((0, 0, 0.1)), 0.04, 0, seg=8)
    W.box(bm, lp + Vector((0, 0, 0.25)), (0.22, 0.22, 0.3), 1)
    W.cone(bm, lp + Vector((0, 0, 0.45)), 0.2, 0.02, 0.12, 0, seg=4, smooth=False)
    W.mesh_obj("Stellungslaterne", bm, [M["stahl"], M["laterne"]], fx, smooth_angle=40)
    W.add_light("Stellungslaterne_Licht", "POINT", lp + Vector((0, 0, 0.25)), 160.0, (1.0, 0.72, 0.42), size=0.12, col=fx)
    vis = cam("CAM_03b_Visier", 24, parent=cra)
    vis.location = FL.SIGHT_EYE + Vector((0, 0.25, 0))
    vis.rotation_euler = (math.radians(90), 0, 0)
    chase = W.empty("Ziel_Schneeball", camcol, (0, 0, 0))
    chase.parent = sb[0]
    c4 = cam("CAM_04_Schuss", 28, track=sb[0])
    for f in range(421, F_HIT + 2, 2):
        sc.frame_set(f)
        bpos = sb[0].matrix_world.translation if f >= F_SHOT else muzzles[0]
        c4.location = bpos + Vector((-2.2, -2.6, 0.6))
        c4.keyframe_insert("location", frame=f)
    hit_target = W.empty("Ziel_Treffer", camcol, (0, 0, 0))
    hit_target.parent = root
    hit_target.location = (0, 2.3, 0.5)
    hp0 = TM(F_HIT).translation
    c5 = cam("CAM_05_Treffer", 34, [(453, tuple(hp0 + Vector((3.5, -13.5, -4.2))), None),
                                    (552, tuple(hp0 + Vector((5.5, -12.0, -3.6))), None)], track=hit_target)
    cam("CAM_06_Absturz", 30, [(553, (15.0, -17.0, 7.5), None), (648, (13.5, -15.5, 7.2), None)], track=sleigh_target)
    chim_x, chim_y = (Mst @ Vector((sx, sy, 0))).x, (Mst @ Vector((sx, sy, 0))).y
    cam("CAM_07_Kamin", 35, [(649, (chim_x - 0.3, chim_y - 7.0, 3.9), None), (744, (chim_x - 0.5, chim_y - 6.2, 2.6), None)],
        track=santa_target, dof=santa_target, fstop=4.0)
    cam("CAM_08_Stube", 36, [(745, (3.2, -15.5, 5.0), (6.6, -3.6, 1.9)), (936, (4.4, -12.6, 3.9), (6.4, -3.4, 1.7))])
    cam("CAM_09_Kaminnah", 30, [(937, (chim_x - 0.2, chim_y - 4.3, 1.6), None), (1032, (chim_x - 0.2, chim_y - 4.6, 2.0), None)],
        track=santa_target, dof=santa_target, fstop=2.8)
    rt = W.empty("Ziel_Dach", camcol, tuple(ridge + Vector((0.5, -1.5, -1.0))))
    rt.location = (9.2, -6.8, 3.4)
    cam("CAM_10_Pannenhilfe", 24, [(1033, (13.2, -17.6, 3.0), None), (1224, (12.2, -16.8, 3.6), None)], track=rt)
    cam("CAM_11_Abflug", 26, [(1225, (-2.0, -16.0, 4.0), None), (1320, (-2.0, -16.0, 4.6), None)], track=sleigh_target)
    sc.frame_set(1330)
    mh = m["neck"].matrix_world.translation
    fwd = (tur.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
    rgt = fwd.cross(Vector((0, 0, 1))).normalized()
    kt = W.empty("Ziel_Muffel", camcol, tuple(mh + Vector((0, 0, 0.5))))
    kt.location = tuple(mh + Vector((0, 0, 0.25)))
    cam("CAM_11b_Karma", 26, [(1321, tuple(mh + fwd * 4.2 - rgt * 1.8 + Vector((0, 0, 0.5))), None), (1368, tuple(mh + fwd * 3.8 - rgt * 1.6 + Vector((0, 0, 0.4))), None)], track=kt)
    cam("CAM_12_Rueckfahrt", 30, [(1369, (0, -21, 7.8), (0, 3, 5.5)), (1460, (0, -63, 11.0), (0, 0, 8.6)), (F_END, (0, -64, 11.0), (0, 0, 8.6))])
    sc.timeline_markers.clear()
    for f, name in CUTS:
        mk = sc.timeline_markers.new(name, frame=f)
        mk.camera = cams[name]
    sc.camera = cams["CAM_01_Vitrine"]

    # ---------------- Partikel
    shp = shape_objects(M, W.collection("Partikelformen"))
    fall = emitter("Schneefall_Quelle", fx, (0, 0, 19.5), shape="box", dims=(40, 28, 0.2))
    particles(fall, "Schneefall", shp["fall"], 9000, -400, F_END, 520, 0.028, 0.6, gravity=0.025, drag=0.2, brownian=0.35,
              emit_from="FACE", seed=3)
    tr = particles(sb[0], "Schneeballspur", shp["klumpen"], 260, F_SHOT, F_HIT, 26, 0.022, 0.6, rand=0.25, gravity=0.15,
                   drag=0.4, emit_from="FACE", seed=4)
    for k, mz in enumerate(FL.MUZZLES):
        em = emitter(f"Mündung_{k + 1}", fx, mz, 0.08, parent=cra)
        particles(em, f"Mündungspuff_{k + 1}", shp["klumpen"], 70, F_SHOT, F_SHOT + 3, 30, 0.05, 0.6, normal=1.5, rand=1.2,
                  gravity=0.3, drag=0.6, seed=10 + k)
    burst = emitter("Treffer_Quelle", fx, (0, -1.35, 0.35), 0.7, parent=root)
    particles(burst, "Flockenexplosion", shp["flocke"], 7000, F_HIT, F_HIT + 6, 150, 0.05, 0.7, normal=4.5, rand=4.6,
              objvel=0.2, gravity=0.1, drag=0.6, brownian=0.35, seed=21)
    particles(burst, "Schneewolke", shp["klumpen"], 1800, F_HIT, F_HIT + 4, 80, 0.04, 0.8, normal=2.6, rand=2.8,
              objvel=0.2, gravity=0.05, drag=0.9, brownian=0.2, seed=30)
    particles(burst, "Schneeklumpen", shp["klumpen"], 220, F_HIT, F_HIT + 4, 100, 0.085, 0.6, normal=3.0, rand=2.4,
              objvel=0.3, gravity=0.45, drag=0.4, seed=22)
    trail = emitter("Absturz_Spur", fx, (0, -1.3, 0.3), 0.25, parent=root)
    particles(trail, "Absturzspur", shp["flocke"], 900, F_HIT + 4, F_CRASH, 90, 0.035, 0.6, rand=0.5, objvel=-0.15,
              gravity=0.1, drag=0.6, brownian=0.3, seed=23)
    aval = emitter("Dachlawine", fx, tuple(ridge + Vector((0, 0, -0.2))), shape="box", dims=(5.5, 2.2, 0.4))
    particles(aval, "Dachlawine", shp["klumpen"], 180, F_CRASH, F_CRASH + 10, 70, 0.13, 0.7, normal=0.0, rand=1.5,
              gravity=1.0, drag=0.1, seed=24)
    chim_em = emitter("Kamin_Ruß_oben", fx, tuple(ctop + Vector((0, 0, 0.2))), 0.25)
    particles(chim_em, "Rußpuff_oben", shp["russ"], 70, F_IN_CHIMNEY + 4, F_IN_CHIMNEY + 10, 45, 0.18, 0.6, rand=0.8,
              gravity=-0.05, drag=0.6, brownian=0.4, seed=25)
    fire_em = emitter("Kamin_Ruß_unten", fx, tuple(Mst @ Vector((sx, 1.2, zf + 0.4))), 0.25)
    particles(fire_em, "Rußwolke_Stube", shp["russ"], 140, F_SHAFT1 - 2, F_SHAFT1 + 6, 60, 0.2, 0.6, rand=1.0,
              gravity=-0.03, drag=0.7, brownian=0.4, seed=26)
    particles(chim_em, "Rußpuff_Ausstieg", shp["russ"], 60, 1150, 1158, 40, 0.16, 0.6, rand=0.8, gravity=-0.05,
              drag=0.6, brownian=0.4, seed=27)
    kp = emitter("Karma_Puff", fx, tuple(head + Vector((0, 0, -0.1))), 0.45)
    particles(kp, "Karma_Puff", shp["klumpen"], 420, 1337, 1341, 34, 0.04, 0.8, normal=2.2, rand=2.0, gravity=0.9, drag=0.25, seed=28)
    particles(kp, "Karma_Staub", shp["flocke"], 1600, 1337, 1342, 60, 0.03, 0.7, normal=1.6, rand=1.8, gravity=0.12, drag=0.8, brownian=0.3, seed=31)
    kr = emitter("Karma_Rieseln", fx, tuple(head + Vector((0, 0, 2.5))), 0.5)
    particles(kr, "Karma_Rieseln", shp["flocke"], 500, 1322, 1345, 40, 0.022, 0.6, rand=0.3, gravity=0.5, drag=0.5, seed=32)
    work = emitter("Reparatur_Funken", fx, tuple(ridge + Vector((0, 0, 0.2))), 0.5)
    particles(work, "Reparatur_Schnee", shp["flocke"], 120, 1126, 1190, 30, 0.025, 0.6, rand=1.5, gravity=0.4, drag=0.3, seed=29)
    # Aufheller, der mit dem Gespann fliegt, damit es vor dem Nachthimmel nicht zur Silhouette wird
    aufh = W.add_light("Gespann_Aufheller", "POINT", (7.0, 2.0, -2.5), 1400.0, (0.82, 0.88, 1.0), size=2.5, col=fx)
    aufh.parent = root
    aufh.data.use_shadow = False
    for f, e in ((1, 0.0), (F_FLY - 1, 0.0), (F_FLY, 1400.0), (F_CRASH - 30, 1400.0), (F_CRASH, 0.0), (F_TAKEOFF, 0.0),
                 (F_TAKEOFF + 25, 1400.0), (F_FREEZE - 1, 1400.0), (F_FREEZE, 0.0)):
        aufh.data.energy = e
        aufh.data.keyframe_insert("energy", frame=f)
    # Treffer-Schein
    flash = W.add_light("Treffer_Blitz", "POINT", (0, -1.4, 0.4), 0.0, (0.85, 0.9, 1.0), size=0.8, col=fx)
    flash.parent = root
    for f, e in ((1, 0.0), (F_HIT - 1, 0.0), (F_HIT + 1, 900.0), (F_HIT + 16, 0.0)):
        flash.data.energy = e
        flash.data.keyframe_insert("energy", frame=f)
    sc.frame_set(1)
    return dict(cams=cams, TM=TM, snowballs=sb)
