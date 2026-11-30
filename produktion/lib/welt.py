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
    # Alles, was hinter der runden Kulisse läge, entfernen
    dead = [f for f in bm.faces if all(math.hypot(v.co.x, v.co.y - LY.CY_BD) > LY.R_BD - 0.05 and v.co.y > LY.CY_BD - 8 for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context="FACES")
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


def _font(names):
    for n in names:
        fp = os.path.join("C:/Windows/Fonts", n)
        if os.path.exists(fp):
            try:
                return bpy.data.fonts.load(fp, check_existing=True)
            except Exception:
                pass
    return None


def glass_material():
    m = bpy.data.materials.new("Vitrinenglas")
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.015
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.05
    mr.inputs["To Max"].default_value = 0.6
    nt.links.new(lw.outputs["Fresnel"], mr.inputs["Value"])
    nt.links.new(mr.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    for a, v in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND"), ("use_backface_culling", False)):
        try:
            setattr(m, a, v)
        except Exception:
            pass
    m.diffuse_color = (0.8, 0.9, 1.0, 0.12)
    return m


def build_showcase(M, col):
    """Museumsvitrine: Nussbaum-Unterschrank mit Füllungen, Messingschild, Glashaube mit Messingprofilen."""
    objs = []
    PX, PY, HH = LY.PLINTH_X, LY.PLINTH_Y, LY.H_HOOD
    bm = bmesh.new()
    W.box(bm, (0, 0, -1.6), (PX * 2, PY * 2, 3.2), 0)
    objs.append(W.mesh_obj("Sockel", bm, [M["sockel"]], col, uv_tile=3.0, bevel=0.1, bevel_seg=4, smooth_angle=35))
    # Deckplatte, Fußprofil und Füllungen
    bm = bmesh.new()
    W.box(bm, (0, 0, -0.16), (PX * 2 + 0.5, PY * 2 + 0.5, 0.26), 0)
    W.box(bm, (0, 0, -3.0), (PX * 2 + 0.5, PY * 2 + 0.5, 0.5), 0)
    W.box(bm, (0, 0, -3.33), (PX * 2 + 0.9, PY * 2 + 0.9, 0.24), 0)
    for sx in (-1, 1):
        W.box(bm, (sx * 15.9, -PY - 0.03, -1.58), (9.4, 0.1, 1.9), 0)
        for cy in (-8.0, 8.0):
            W.box(bm, (sx * (PX + 0.03), cy, -1.58), (0.1, 13.0, 1.9), 0)
    objs.append(W.mesh_obj("Sockelprofile", bm, [M["sockel"]], col, uv_tile=3.0, bevel=0.07, bevel_seg=3, smooth_angle=35))
    bm = bmesh.new()
    W.box(bm, (0, 0, 0.0), (PX * 2 + 0.16, PY * 2 + 0.16, 0.12), 0)
    objs.append(W.mesh_obj("Zierleiste", bm, [M["messing"]], col, bevel=0.04, bevel_seg=3, smooth_angle=35))
    # Messingschild: helle gebürstete Platte, schwarz ausgelegte Gravur
    yF = -PY - 0.06
    bm = bmesh.new()
    W.box(bm, (0, yF, -1.58), (19.0, 0.12, 2.5), 0)
    objs.append(W.mesh_obj("Schild", bm, [M["schild"]], col, bevel=0.04, bevel_seg=3, smooth_angle=35))
    bm = bmesh.new()
    for z in (-0.52, -2.64):
        W.box(bm, (0, yF - 0.065, z), (18.3, 0.012, 0.035), 0)
    for x in (-9.15, 9.15):
        W.box(bm, (x, yF - 0.065, -1.58), (0.035, 0.012, 2.15), 0)
    objs.append(W.mesh_obj("Schildrahmen", bm, [M["gravur"]], col))
    f_bold = _font(("GARABD.TTF", "georgiab.ttf", "timesbd.ttf"))
    f_ital = _font(("GARAIT.TTF", "georgiai.ttf", "timesi.ttf"))
    for body, size, z, font, sp in (("BESCHERUNG MIT BRUCHLANDUNG", 1.02, -1.22, f_bold, 1.12),
                                    ("Diorama  ·  Ship It Adventure  ·  Advent 2026", 0.56, -2.18, f_ital, 1.05)):
        cu = bpy.data.curves.new(type="FONT", name="Schildtext")
        cu.body = body
        if font:
            cu.font = font
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.size = size
        cu.extrude = 0.008
        cu.space_character = sp
        to = bpy.data.objects.new("Schildtext", cu)
        col.objects.link(to)
        to.location = (0, yF - 0.066, z)
        to.rotation_euler = (math.pi / 2, 0, 0)
        cu.materials.append(M["gravur"])
        objs.append(to)
    bm = bmesh.new()
    for sx in (-8.75, 8.75):
        for sz in (-0.82, -2.34):
            W.sphere(bm, (sx, yF - 0.07, sz), (0.1, 0.05, 0.1), 0, seg=12, rings=6)
    objs.append(W.mesh_obj("Schildschrauben", bm, [M["messing"]], col))
    # Glashaube: fünf Scheiben, Messingprofile an allen Kanten
    gx, gy, z0 = PX - 0.12, PY - 0.12, 0.06
    bm = bmesh.new()
    W.box(bm, (0, -gy, (z0 + HH) / 2), (gx * 2, 0.05, HH - z0), 0)
    W.box(bm, (0, gy, (z0 + HH) / 2), (gx * 2, 0.05, HH - z0), 0)
    W.box(bm, (-gx, 0, (z0 + HH) / 2), (0.05, gy * 2, HH - z0), 0)
    W.box(bm, (gx, 0, (z0 + HH) / 2), (0.05, gy * 2, HH - z0), 0)
    W.box(bm, (0, 0, HH), (gx * 2, gy * 2, 0.05), 0)
    glass = W.mesh_obj("Glashaube", bm, [glass_material()], col)
    glass.visible_shadow = False
    objs.append(glass)
    bm = bmesh.new()
    pr = 0.2
    for sx in (-1, 1):
        for sy in (-1, 1):
            W.box(bm, (sx * gx, sy * gy, (z0 + HH) / 2), (pr, pr, HH - z0), 0)
        W.box(bm, (sx * gx, 0, HH), (pr, gy * 2, pr), 0)
        W.box(bm, (sx * gx, 0, z0 + pr / 2), (pr, gy * 2, pr), 0)
    for sy in (-1, 1):
        W.box(bm, (0, sy * gy, HH), (gx * 2, pr, pr), 0)
        W.box(bm, (0, sy * gy, z0 + pr / 2), (gx * 2, pr, pr), 0)
    prof = W.mesh_obj("Haubenprofile", bm, [M["messing"]], col, bevel=0.03, bevel_seg=2, smooth_angle=35)
    objs.append(prof)
    return objs


def build_room(M, col):
    """Ausstellungsraum um die Vitrine: Parkett, Wände mit Holzvertäfelung und Bilderleiste."""
    objs = []
    zfl = -3.45
    bm = bmesh.new()
    W.box(bm, (0, 0, zfl - 0.1), (170, 150, 0.2), 0)
    objs.append(W.mesh_obj("Museum_Boden", bm, [M["parkett"]], col, uv_tile=6.0))
    bm = bmesh.new()
    wy, wx, wh = 46.0, 78.0, 46.0
    W.box(bm, (0, wy + 0.3, zfl + wh / 2), (wx * 2 + 1.2, 0.6, wh), 0)
    for s in (-1, 1):
        W.box(bm, (s * (wx + 0.3), -10, zfl + wh / 2), (0.6, 2 * wy + 20, wh), 0)
    objs.append(W.mesh_obj("Museum_Wand", bm, [M["museumswand"]], col, uv_tile=8.0))
    bm = bmesh.new()
    W.box(bm, (0, wy - 0.12, zfl + 3.6), (wx * 2, 0.24, 7.2), 0)
    W.box(bm, (0, wy - 0.3, zfl + 7.3), (wx * 2, 0.5, 0.4), 0)
    W.box(bm, (0, wy - 0.3, zfl + 0.35), (wx * 2, 0.4, 0.7), 0)
    for k in range(-9, 10):
        W.box(bm, (k * 8.2, wy - 0.3, zfl + 3.75), (0.5, 0.2, 6.2), 0)
    for s in (-1, 1):
        W.box(bm, (s * (wx - 0.12), -10, zfl + 3.6), (0.24, 2 * wy + 20, 7.2), 0)
        W.box(bm, (s * (wx - 0.3), -10, zfl + 7.3), (0.5, 2 * wy + 20, 0.4), 0)
    objs.append(W.mesh_obj("Museum_Vertäfelung", bm, [M["sockel"]], col, uv_tile=4.0, bevel=0.05, bevel_seg=2, smooth_angle=35))
    bm = bmesh.new()
    W.box(bm, (0, wy - 0.15, zfl + 30.0), (wx * 2, 0.3, 0.35), 0)
    objs.append(W.mesh_obj("Museum_Bilderleiste", bm, [M["messing"]], col))
    return objs


AURORA_WAVES = dict(
    # (a, b, c): sin(2*pi*(a*u + b*t) + c), t in Sekunden. Dieselben Zahlen stehen in docs/js/diorama.js.
    du1=(3.0, 0.11, 0.0, 0.010), dv1=(2.2, 0.07, 0.0, 0.020), m1=(5.0, -0.09, 0.0, 0.45),
    du2=(4.3, -0.13, 0.0, -0.008), dv2=(1.7, -0.05, 0.0, -0.015), m2=(3.1, 0.06, 2.0, 0.45),
    sh=(46.0, 0.55, 0.0, 0.2))


def aurora_nodes(nt, uv_socket, img):
    """Zwei gegeneinander wandernde Polarlicht-Ebenen mit wechselnder Helligkeit. Liefert einen Farb-Socket."""
    L = nt.links
    tv = nt.nodes.new("ShaderNodeValue")
    tv.name = tv.label = "AURORA_t"
    try:
        fc = nt.driver_add('nodes["AURORA_t"].outputs[0].default_value')
        fc.driver.expression = "frame/24"
    except Exception as ex:
        print("Polarlicht-Treiber:", ex)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L.new(uv_socket, sep.inputs[0])
    u, v = sep.outputs["X"], sep.outputs["Y"]

    def mth(op, a, b=None, c=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, x in enumerate((a, b, c)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L.new(x, n.inputs[i])
        return n.outputs[0]

    def wave(key, base):
        a, b, c, amp = AURORA_WAVES[key]
        ph = mth("ADD", mth("MULTIPLY", u, 2 * math.pi * a), mth("MULTIPLY_ADD", tv.outputs[0], 2 * math.pi * b, c))
        return mth("MULTIPLY_ADD", mth("SINE", ph), amp, base)

    def layer(ku, kv, km, shift):
        cb = nt.nodes.new("ShaderNodeCombineXYZ")
        L.new(mth("ADD", u, wave(ku, shift)), cb.inputs["X"])
        L.new(mth("ADD", v, wave(kv, 0.0)), cb.inputs["Y"])
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = img
        tx.extension = "EXTEND"
        L.new(cb.outputs[0], tx.inputs["Vector"])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        L.new(tx.outputs["Color"], mx.inputs["A"])
        cc = nt.nodes.new("ShaderNodeCombineColor")
        m = wave(km, 0.7)
        for i in range(3):
            L.new(m, cc.inputs[i])
        L.new(cc.outputs[0], mx.inputs["B"])
        return mx.outputs["Result"]
    add = nt.nodes.new("ShaderNodeMix")
    add.data_type = "RGBA"
    add.blend_type = "ADD"
    add.inputs["Factor"].default_value = 1.0
    L.new(layer("du1", "dv1", "m1", 0.0), add.inputs["A"])
    L.new(layer("du2", "dv2", "m2", 0.013), add.inputs["B"])
    sh = nt.nodes.new("ShaderNodeMix")
    sh.data_type = "RGBA"
    sh.blend_type = "MULTIPLY"
    sh.inputs["Factor"].default_value = 1.0
    L.new(add.outputs["Result"], sh.inputs["A"])
    cc = nt.nodes.new("ShaderNodeCombineColor")
    s = mth("MULTIPLY", wave("sh", 0.88), 0.55)
    for i in range(3):
        L.new(s, cc.inputs[i])
    L.new(cc.outputs[0], sh.inputs["B"])
    return sh.outputs["Result"]


def add_color(nt, a, b):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    n.blend_type = "ADD"
    n.inputs["Factor"].default_value = 1.0
    nt.links.new(a, n.inputs["A"])
    nt.links.new(b, n.inputs["B"])
    return n.outputs["Result"]


def build_backdrop(M, col, sky_img, aurora_img):
    n = 240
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
    nt.links.new(add_color(nt, tex.outputs["Color"], aurora_nodes(nt, tc.outputs["UV"], aurora_img)), em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    sky = W.mesh_obj("Himmelskulisse", bm, [m], col)
    # Holzrahmen außen
    bm = bmesh.new()
    ri, ro, zt = LY.R_BD + 0.02, LY.R_BD + 0.22, LY.H_BD + 0.25
    ring = []
    for i in range(n + 1):
        a = LY.PHI0 + (LY.PHI1 - LY.PHI0) * i / n
        sa, ca = math.sin(a), math.cos(a)
        ring.append([bm.verts.new((r * sa, LY.CY_BD + r * ca, z)) for r, z in
                     ((ri, -0.2), (ro, -0.2), (ro, zt), (ri - 0.2, zt), (ri - 0.2, LY.H_BD - 0.05), (ri, LY.H_BD - 0.05))])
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
    apath = os.path.join(os.path.dirname(path), "polarlicht_v1.exr")
    if os.path.exists(path) and os.path.exists(apath):
        im = bpy.data.images.load(path, check_existing=True)
        im.name = "Himmel"
        au = bpy.data.images.load(apath, check_existing=True)
        au.name = "Polarlicht"
        return im, au
    W_, Hh = 6144, 1536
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
    n = 6400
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
    aur = np.zeros_like(img)
    for hb0, amp, strength in ((0.47, 0.05, 0.12), (0.56, 0.04, 0.05)):
        hb = hb0 + amp * wav(u * 1.4, 4)
        rays = np.clip(0.55 + 0.4 * wav(u * 19, 6), 0.05, 1.6)
        mask = ss(0.1, 0.24, u) * (1 - ss(0.36, 0.57, u))
        D = V - hb[None, :]
        green = np.where(D >= 0, np.exp(-D / 0.075), np.exp(np.minimum(D, 0) / 0.01))
        upper = np.where(D >= 0, np.exp(-np.maximum(D, 0) / 0.2) * (1 - np.exp(-np.maximum(D, 0) / 0.05)), 0)
        A = green[..., None] * np.array([0.1, 1.0, 0.42]) + upper[..., None] * np.array([0.5, 0.15, 0.62]) * 0.4
        aur += A * (mask * rays)[None, :, None] * strength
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
    small = aur[::2, ::3]
    ah, aw, _ = small.shape
    au = bpy.data.images.new("Polarlicht", aw, ah, alpha=False, float_buffer=True)
    au.pixels.foreach_set(np.concatenate([small, np.ones((ah, aw, 1))], axis=2).astype(np.float32).ravel())
    au.filepath_raw = apath
    au.file_format = "OPEN_EXR"
    au.save()
    return im, au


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


def build_world(scene, sky_img, aurora_img):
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
    u = mth("MULTIPLY_ADD", "SKY_u", mth("ARCTAN2", "SKY_phi", sep.outputs["X"], sep.outputs["Y"]), 1.0 / (LY.PHI1 - LY.PHI0), 0.5)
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
    L.new(add_color(nt, img.outputs["Color"], aurora_nodes(nt, comb.outputs[0], aurora_img)), mix.inputs["B"])
    L.new(mix.outputs["Result"], bg.inputs["Color"])
    return world


def build_lights(col, showcase_objs, room_objs):
    mp = LY.moon_pos()
    ldir = (mp - Vector((0, 0, 1))).normalized()
    moon_l = W.add_light("Mondlicht", "SUN", mp, 1.1, (0.62, 0.75, 1.0), size=math.radians(1.5), direction=-ldir, col=col)
    fill = W.add_light("Himmelsfülllicht", "SUN", (0, 0, 30), 0.22, (0.45, 0.6, 1.0), size=math.radians(30), direction=(0.2, 0.3, -1), col=col)
    # Nachtlicht der Szene soll den Ausstellungsraum nicht treffen
    night = bpy.data.collections.new("LL_Nacht_ohne_Raum")
    for o in room_objs:
        night.objects.link(o)
    for l in (moon_l, fill):
        l.light_linking.receiver_collection = night
    for co in night.collection_objects:
        co.light_linking.link_state = "EXCLUDE"
    # Museumslicht trifft nur Vitrine und Raum
    ll = bpy.data.collections.new("LL_Vitrine")
    for o in showcase_objs + room_objs:
        ll.objects.link(o)
    ll_noglass = bpy.data.collections.new("LL_Vitrine_ohne_Glas")
    for o in showcase_objs + room_objs:
        if o.name != "Glashaube":
            ll_noglass.objects.link(o)
    PY = LY.PLINTH_Y
    mus = []

    def L(name, kind, loc, energy, color, size, tgt, size_y=None, spot=None, blend=0.4, noglass=False):
        ob = W.add_light(name, kind, loc, energy, color, size=size, size_y=size_y,
                         direction=(Vector(tgt) - Vector(loc)), col=col)
        if spot:
            ob.data.spot_size = math.radians(spot)
            ob.data.spot_blend = blend
        ob.light_linking.receiver_collection = ll_noglass if noglass else ll
        mus.append(ob)
        return ob
    L("Museumslicht", "AREA", (0, -38, 20), 1700.0, (1.0, 0.88, 0.74), 16.0, (0, -PY, -1.0), size_y=5.0, noglass=True)
    L("Museum_Schildlicht", "AREA", (0, -PY - 5.0, 2.4), 420.0, (1.0, 0.9, 0.78), 14.0, (0, -PY, -1.6), size_y=0.6, noglass=True)
    L("Museum_Deckenband_L", "AREA", (-16, -24, 34), 2600.0, (1.0, 0.9, 0.8), 20.0, (-10, -PY, 8), size_y=1.6)
    L("Museum_Deckenband_R", "AREA", (16, -24, 34), 2600.0, (1.0, 0.9, 0.8), 20.0, (10, -PY, 8), size_y=1.6)
    for k, x in enumerate((-48, -16, 16, 48)):
        L(f"Museum_Wandfluter_{k}", "SPOT", (x, 30, 40), 60000.0, (1.0, 0.84, 0.66), 0.5, (x, 46, 12), spot=70, blend=0.8)
    for k, x in enumerate((-40, 40)):
        L(f"Museum_Bodenlicht_{k}", "SPOT", (x, -30, 42), 90000.0, (1.0, 0.86, 0.7), 0.8, (x * 0.8, -22, -3.4), spot=75, blend=0.9)
    return moon_l, fill, mus


def build(scene, M, root, cam_loc=(0.0, -47.0, 16.5)):
    col = W.collection("Welt")
    ter = build_terrain(M, col)
    case = build_showcase(M, col)
    sky_img, aurora_img = make_sky(os.path.join(root, "konzept", "tex", "himmel_v3.exr"))
    sky, frame = build_backdrop(M, col, sky_img, aurora_img)
    moon = build_moon(M, col, cam_loc)
    build_world(scene, sky_img, aurora_img)
    room = build_room(M, col)
    moon_l, fill, mus = build_lights(col, case + [frame], room)
    glass = [o for o in case if o.name in ("Glashaube", "Haubenprofile")]
    return dict(terrain=ter, showcase=case, sky=sky, frame=frame, moon=moon, sky_img=sky_img, room=room,
                hide_inside=[sky, frame] + glass + room, museum_lights=mus)
