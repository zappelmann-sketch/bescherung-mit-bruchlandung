# -*- coding: utf-8 -*-
"""Gelände, Vitrine, Himmelskulisse, Mond, Welt und Grundlicht."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix
from . import werkzeug as W
from . import layout as LY


def build_terrain(M, col):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=240, y_segments=168, size=1.0)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    mnx, mxx, mny, mxy = min(xs), max(xs), min(ys), max(ys)
    for v in bm.verts:
        x = ((v.co.x - mnx) / (mxx - mnx) * 2 - 1) * LY.TER_X
        y = ((v.co.y - mny) / (mxy - mny) * 2 - 1) * LY.TER_Y
        v.co = (x, y, LY.H(x, y))
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    uvl = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.x / 2.0, lp.vert.co.y / 2.0)
    # Erdkante: Randkanten bis auf die Sockeloberkante herunterziehen
    boundary = [e for e in bm.edges if e.is_boundary]
    ret = bmesh.ops.extrude_edge_only(bm, edges=boundary)
    for el in ret["geom"]:
        if isinstance(el, bmesh.types.BMVert):
            el.co.z = 0.0
        elif isinstance(el, bmesh.types.BMFace):
            el.material_index = 1
            el.smooth = False
    ob = W.mesh_obj("Gelände", bm, [M["schnee"], M["stein"]], col)
    return ob


def build_showcase(M, col):
    objs = []
    # Sockel mit gerundeter Oberkante und abgesetztem Fuß
    bm = bmesh.new()
    W.box(bm, (0, 0, -1.55), (LY.PLINTH_X * 2, LY.PLINTH_Y * 2, 3.1), 0)
    objs.append(W.mesh_obj("Sockel", bm, [M["sockel"]], col, uv_tile=3.0, bevel=0.12, bevel_seg=4, smooth_angle=35))
    bm = bmesh.new()
    W.box(bm, (0, 0, -3.25), (LY.PLINTH_X * 2 + 0.7, LY.PLINTH_Y * 2 + 0.7, 0.35), 0)
    objs.append(W.mesh_obj("Sockelfuß", bm, [M["sockel"]], col, uv_tile=3.0, bevel=0.1, bevel_seg=3, smooth_angle=35))
    # Zierleiste unter der Geländeplatte
    bm = bmesh.new()
    W.box(bm, (0, 0, -0.08), (LY.PLINTH_X * 2 + 0.12, LY.PLINTH_Y * 2 + 0.12, 0.16), 0)
    objs.append(W.mesh_obj("Zierleiste", bm, [M["messing"]], col, bevel=0.05, bevel_seg=3, smooth_angle=35))
    # Messingschild mit gravierter Schrift
    bm = bmesh.new()
    W.box(bm, (0, -LY.PLINTH_Y - 0.04, -1.55), (11.5, 0.08, 2.0), 0)
    objs.append(W.mesh_obj("Schild", bm, [M["messing"]], col, bevel=0.035, bevel_seg=3, smooth_angle=35))
    for body, size, z in (("BESCHERUNG MIT BRUCHLANDUNG", 0.6, -1.25), ("Ship It Adventure  ·  Advent 2026", 0.34, -2.0)):
        cu = bpy.data.curves.new(type="FONT", name="Schildtext")
        cu.body = body
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.size = size
        cu.extrude = 0.012
        cu.bevel_depth = 0.004
        cu.space_character = 1.08
        to = bpy.data.objects.new("Schildtext", cu)
        col.objects.link(to)
        to.location = (0, -LY.PLINTH_Y - 0.09, z)
        to.rotation_euler = (math.pi / 2, 0, 0)
        cu.materials.append(M["gravur"])
        objs.append(to)
    # Schrauben
    bm = bmesh.new()
    for sx in (-5.4, 5.4):
        for sz in (-0.72, -2.38):
            W.sphere(bm, (sx, -LY.PLINTH_Y - 0.08, sz), (0.09, 0.05, 0.09), 0, seg=12, rings=6)
    objs.append(W.mesh_obj("Schildschrauben", bm, [M["messing"]], col))
    return objs


def build_backdrop(M, col, sky_img):
    n = 160
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    bot, top = [], []
    for i in range(n + 1):
        a = LY.PHI0 + (LY.PHI1 - LY.PHI0) * i / n
        x, y = LY.R_BD * math.sin(a), LY.CY_BD + LY.R_BD * math.cos(a)
        bot.append(bm.verts.new((x, y, -0.2)))
        top.append(bm.verts.new((x, y, LY.H_BD)))
    for i in range(n):
        f = bm.faces.new((bot[i], top[i], top[i + 1], bot[i + 1]))
        for lp, uv in zip(f.loops, ((i / n, 0.0), (i / n, 1.0), ((i + 1) / n, 1.0), ((i + 1) / n, 0.0))):
            lp[uvl].uv = uv
    m = bpy.data.materials.new("Himmelskulisse")
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = sky_img
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    sky = W.mesh_obj("Himmelskulisse", bm, [m], col)
    # Holzrahmen außen
    bm = bmesh.new()
    ri, ro, zt = LY.R_BD + 0.02, LY.R_BD + 0.45, LY.H_BD + 0.4
    ring = []
    for i in range(n + 1):
        a = LY.PHI0 + (LY.PHI1 - LY.PHI0) * i / n
        sa, ca = math.sin(a), math.cos(a)
        ring.append([bm.verts.new((r * sa, LY.CY_BD + r * ca, z)) for r, z in
                     ((ri, -0.2), (ro, -0.2), (ro, zt), (ri - 0.3, zt), (ri - 0.3, LY.H_BD - 0.05), (ri, LY.H_BD - 0.05))])
    for i in range(n):
        A, B = ring[i], ring[i + 1]
        for k in range(6):
            k2 = (k + 1) % 6
            bm.faces.new((A[k], B[k], B[k2], A[k2]))
    bm.faces.new(list(reversed(ring[0])))
    bm.faces.new(ring[-1])
    frame = W.mesh_obj("Kulissenrahmen", bm, [M["sockel"]], col, uv_tile=3.0, bevel=0.06, bevel_seg=3, smooth_angle=35)
    return sky, frame


def make_sky(path):
    if os.path.exists(path):
        im = bpy.data.images.load(path, check_existing=True)
        im.name = "Himmel"
        return im
    W_, Hh = 4096, 1536
    rs = np.random.RandomState(7)
    u = (np.arange(W_) + 0.5) / W_
    v = (np.arange(Hh) + 0.5) / Hh
    U, V = np.meshgrid(u, v)

    def ss(a, b, x):
        t = np.clip((x - a) / (b - a), 0, 1)
        return t * t * (3 - 2 * t)

    hor, mid, zen = np.array([0.026, 0.042, 0.08]), np.array([0.006, 0.012, 0.032]), np.array([0.001, 0.002, 0.007])
    t1, t2 = ss(0.05, 0.5, V)[..., None], ss(0.5, 1.0, V)[..., None]
    img = hor * (1 - t1) + mid * t1
    img = img * (1 - t2) + zen * t2
    n = 4200
    sx = rs.rand(n) * W_
    sy = (0.1 + rs.rand(n) * 0.9) * Hh
    b = np.clip(rs.pareto(1.7, n) + 0.15, 0, 40) * 0.09 * ss(0.12, 0.5, sy / Hh)
    temp = rs.rand(n)
    cols = np.stack([0.85 + 0.15 * temp, 0.88 + 0.06 * temp, 1.0 - 0.28 * temp], 1)
    sig = np.where(b > 0.25, 1.5, 1.0)
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            wgt = np.exp(-(dx * dx + dy * dy) / (2 * sig * sig))
            px = np.clip((sx + dx).astype(int), 0, W_ - 1)
            py = np.clip((sy + dy).astype(int), 0, Hh - 1)
            for c in range(3):
                np.add.at(img[..., c], (py, px), b * wgt * cols[:, c])
    # Oberste Zeilen sternfrei: der Rundum-Himmel dehnt die letzte Zeile bis zum Zenit
    top = V > 0.93
    img[top] = (hor * 0 + zen)[None, :].repeat(top.sum(), axis=0) * 1.0
    rng = np.random.RandomState(3)

    def wav(x, k, base=1.5):
        s = np.zeros_like(x)
        for i in range(k):
            s += np.sin(x * base * (1.9 ** i) * 2 * np.pi + rng.rand() * 6.283) / (1.6 ** i)
        return s
    for hb0, amp, strength in ((0.47, 0.05, 0.12), (0.56, 0.04, 0.05)):
        hb = hb0 + amp * wav(u * 0.9, 4)
        rays = np.clip(0.55 + 0.4 * wav(u * 12, 6), 0.05, 1.6)
        mask = ss(0.0, 0.1, u) * (1 - ss(0.28, 0.6, u))
        D = V - hb[None, :]
        green = np.where(D >= 0, np.exp(-D / 0.075), np.exp(np.minimum(D, 0) / 0.01))
        upper = np.where(D >= 0, np.exp(-np.maximum(D, 0) / 0.2) * (1 - np.exp(-np.maximum(D, 0) / 0.05)), 0)
        A = green[..., None] * np.array([0.1, 1.0, 0.42]) + upper[..., None] * np.array([0.5, 0.15, 0.62]) * 0.4
        img += A * (mask * rays)[None, :, None] * strength
    um = (math.radians(LY.MOON_PHI) - LY.PHI0) / (LY.PHI1 - LY.PHI0)
    vm = LY.MOON_Z / LY.H_BD
    r = np.sqrt(((U - um) * W_) ** 2 + ((V - vm) * Hh) ** 2) / Hh
    img += (0.09 * np.exp(-r / 0.03) + 0.03 * np.exp(-r / 0.1) + 0.01 * np.exp(-r / 0.35))[..., None] * np.array([0.75, 0.85, 1.0])
    rgba = np.concatenate([img, np.ones((Hh, W_, 1))], axis=2).astype(np.float32)
    im = bpy.data.images.new("Himmel", W_, Hh, alpha=False, float_buffer=True)
    im.pixels.foreach_set(rgba.ravel())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.filepath_raw = path
    im.file_format = "OPEN_EXR"
    im.save()
    return im


def build_moon(M, col, cam_loc):
    from . import materialien as MAT
    pos = LY.moon_pos()
    mm = MAT.moon("Mond", LY.MOON_LIMB_FROM_ZENITH, LY.MOON_ILLUM)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=LY.MOON_R, calc_uvs=True)
    for f in bm.faces:
        f.smooth = True
    ob = W.mesh_obj("Mond", bm, [mm], col)
    # Vorderseite (Länge 0) zur Hauptkamera drehen, Nordpol um den parallaktischen Winkel neigen
    d = (Vector(cam_loc) - pos).normalized()          # vom Mond zur Kamera
    base = d.to_track_quat("-Y", "Z").to_matrix()      # -Y zeigt zur Kamera, Z grob nach oben
    tilt = Matrix.Rotation(math.radians(LY.MOON_NORTH_TILT), 3, d)
    ob.matrix_world = Matrix.Translation(pos) @ (tilt @ base).to_4x4()
    ob.visible_shadow = False
    return ob


def build_world(scene, sky_img):
    world = bpy.data.worlds.new("Museum")
    scene.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    nt = world.node_tree
    L = nt.links
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg is None:
        nt.nodes.clear()
        bg = nt.nodes.new("ShaderNodeBackground")
        L.new(bg.outputs[0], nt.nodes.new("ShaderNodeOutputWorld").inputs[0])
    bg.inputs["Strength"].default_value = 1.0

    def node(t, name, **kw):
        n = nt.nodes.new(t)
        n.name = n.label = name
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def mth(op, name, a=None, b=None, c=None):
        n = node("ShaderNodeMath", name, operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    tc = node("ShaderNodeTexCoord", "SKY_coord")
    sep = node("ShaderNodeSeparateXYZ", "SKY_sep")
    L.new(tc.outputs["Generated"], sep.inputs[0])
    u = mth("MULTIPLY_ADD", "SKY_u", mth("ARCTAN2", "SKY_phi", sep.outputs["X"], sep.outputs["Y"]), 0.409255, 0.5)
    u = mth("PINGPONG", "SKY_u_pp", u, 1.0)
    om = mth("MAXIMUM", "SKY_om", mth("SUBTRACT", "SKY_1mz2", 1.0, mth("MULTIPLY", "SKY_z2", sep.outputs["Z"], sep.outputs["Z"])), 1e-4)
    v = mth("DIVIDE", "SKY_v", sep.outputs["Z"], mth("SQRT", "SKY_sq", om))
    comb = node("ShaderNodeCombineXYZ", "SKY_uv")
    L.new(u, comb.inputs["X"])
    L.new(v, comb.inputs["Y"])
    img = node("ShaderNodeTexImage", "SKY_img")
    img.image = sky_img
    img.extension = "EXTEND"
    L.new(comb.outputs[0], img.inputs["Vector"])
    lp = node("ShaderNodeLightPath", "SKY_lp")
    on = node("ShaderNodeValue", "SKY_on")
    on.outputs[0].default_value = 0.0
    fac = mth("MULTIPLY", "SKY_fac", lp.outputs["Is Camera Ray"], on.outputs[0])
    mix = node("ShaderNodeMix", "SKY_mix", data_type="RGBA")
    mix.inputs["A"].default_value = (0.0035, 0.0035, 0.0045, 1)
    L.new(fac, mix.inputs["Factor"])
    L.new(img.outputs["Color"], mix.inputs["B"])
    L.new(mix.outputs["Result"], bg.inputs["Color"])
    return world


def build_lights(col, showcase_objs):
    mp = LY.moon_pos()
    ldir = (mp - Vector((0, 0, 1))).normalized()
    moon_l = W.add_light("Mondlicht", "SUN", mp, 1.1, (0.62, 0.75, 1.0), size=math.radians(1.5), direction=-ldir, col=col)
    fill = W.add_light("Himmelsfülllicht", "SUN", (0, 0, 30), 0.22, (0.45, 0.6, 1.0), size=math.radians(30), direction=(0.2, 0.3, -1), col=col)
    mus = W.add_light("Museumslicht", "AREA", (0, -34, 12), 650.0, (1.0, 0.86, 0.7), size=14.0, size_y=4.0,
                      direction=(Vector((0, -15, -1.5)) - Vector((0, -34, 12))), col=col)
    ll = bpy.data.collections.new("LL_Vitrine")
    for o in showcase_objs:
        ll.objects.link(o)
    mus.light_linking.receiver_collection = ll
    return moon_l, fill, mus


def build(scene, M, root, cam_loc=(0.0, -47.0, 16.5)):
    col = W.collection("Welt")
    ter = build_terrain(M, col)
    case = build_showcase(M, col)
    sky_img = make_sky(os.path.join(root, "konzept", "tex", "himmel_v1.exr"))
    sky, frame = build_backdrop(M, col, sky_img)
    moon = build_moon(M, col, cam_loc)
    build_world(scene, sky_img)
    build_lights(col, case + [frame])
    return dict(terrain=ter, showcase=case, sky=sky, frame=frame, moon=moon, sky_img=sky_img)
