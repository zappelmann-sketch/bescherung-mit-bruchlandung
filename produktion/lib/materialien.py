# -*- coding: utf-8 -*-
"""Zentrale Materialbibliothek. Alle Texturen: Poly Haven (CC0), Mond: NASA SVS CGI Moon Kit (gemeinfrei)."""
import bpy, math, os
from . import werkzeug as W

M = {}


def _p(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def _node(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def _math(nt, op, a=None, b=None, c=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _vmath(nt, op, a=None, b=None, scale=None):
    n = nt.nodes.new("ShaderNodeVectorMath")
    n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (tuple, list)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    if scale is not None:
        if isinstance(scale, (int, float)):
            n.inputs["Scale"].default_value = scale
        else:
            nt.links.new(scale, n.inputs["Scale"])
    return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Vector"]


def add_snow_dust(m, amount=0.6, threshold=0.55, scale=6.0):
    """Mischt auf nach oben zeigenden Flächen Schnee in die Grundfarbe."""
    nt = m.node_tree
    p = _p(m)
    L = nt.links
    geo = _node(nt, "ShaderNodeNewGeometry")
    sep = _node(nt, "ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Normal"], sep.inputs[0])
    up = _math(nt, "MAP_RANGE" if False else "SUBTRACT", sep.outputs["Z"], threshold)
    up = _math(nt, "MULTIPLY", up, 1.0 / max(0.01, 1.0 - threshold), clamp=True)
    tc = _node(nt, "ShaderNodeTexCoord")
    nz = _node(nt, "ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mask = _math(nt, "MULTIPLY", up, nz.outputs["Fac"])
    mask = _math(nt, "MULTIPLY", mask, amount * 2.2, clamp=True)
    mx = _node(nt, "ShaderNodeMix", data_type="RGBA")
    if p.inputs["Base Color"].is_linked:
        L.new(p.inputs["Base Color"].links[0].from_socket, mx.inputs["A"])
    else:
        mx.inputs["A"].default_value = p.inputs["Base Color"].default_value
    mx.inputs["B"].default_value = (0.85, 0.88, 0.94, 1)
    L.new(mask, mx.inputs["Factor"])
    L.new(mx.outputs["Result"], p.inputs["Base Color"])
    rmx = _node(nt, "ShaderNodeMix", data_type="FLOAT")
    if p.inputs["Roughness"].is_linked:
        L.new(p.inputs["Roughness"].links[0].from_socket, rmx.inputs["A"])
    else:
        rmx.inputs["A"].default_value = p.inputs["Roughness"].default_value
    rmx.inputs["B"].default_value = 0.6
    L.new(mask, rmx.inputs["Factor"])
    L.new(rmx.outputs["Result"], p.inputs["Roughness"])
    return m


def snow(name="Schnee", sparkle=True, emit=0.0):
    m = W.pbr(name, "snow_02", "2k", tint=(0.95, 0.97, 1.0), tint_gain=1.3, scale=0.5, nrm=0.1, sss=0.35, coords="UV", desat=0.6)
    p = _p(m)
    W.setin(p, "Subsurface Radius", (0.9, 0.95, 1.2))
    W.setin(p, "Subsurface Scale", 0.08)
    nt = m.node_tree
    if sparkle:
        tc = _node(nt, "ShaderNodeTexCoord")
        vo = _node(nt, "ShaderNodeTexVoronoi")
        vo.inputs["Scale"].default_value = 180.0
        nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
        spark = _math(nt, "LESS_THAN", vo.outputs["Distance"], 0.06)
        if p.inputs["Roughness"].is_linked:
            prev = p.inputs["Roughness"].links[0].from_socket
            mn = _math(nt, "MULTIPLY", spark, -1.0)
            mn = _math(nt, "ADD", mn, 1.0)
            r = _math(nt, "MULTIPLY", prev, mn)
            r = _math(nt, "MAXIMUM", r, 0.04)
            nt.links.new(r, p.inputs["Roughness"])
    # Textur mit reinem Schneeweiß abmischen, damit keine dunklen Linien entstehen
    if p.inputs["Base Color"].is_linked:
        src = p.inputs["Base Color"].links[0].from_socket
        mx = _node(nt, "ShaderNodeMix", data_type="RGBA")
        mx.inputs["Factor"].default_value = 0.93
        nt.links.new(src, mx.inputs["A"])
        mx.inputs["B"].default_value = (0.9, 0.93, 0.98, 1)
        nt.links.new(mx.outputs["Result"], p.inputs["Base Color"])
    # weiche Verwehungen und feine Körnung statt der gestreckten Fototextur
    W.node_chain_noise_bump(m, scale=0.9, strength=0.22, detail=3.0)
    W.node_chain_noise_bump(m, scale=9.0, strength=0.1, detail=6.0)
    if emit:
        W.setin(p, ["Emission Color", "Emission"], (0.8, 0.87, 1.0, 1))
        W.setin(p, "Emission Strength", emit)
    M[name] = m
    return m


def camo(name="Tarnfleck"):
    """Prozeduraler Flecktarn: Oliv-Grund, dunkelgrüne und braune Flecken, schwarze Tupfen, Abnutzung, Schneestaub."""
    m, nt, p = W._mat(name)
    L = nt.links
    tc = _node(nt, "ShaderNodeTexCoord")
    mp = _node(nt, "ShaderNodeMapping")
    L.new(tc.outputs["Object"], mp.inputs["Vector"])

    def blobs(scale, w, lo, hi, detail=3.0, distortion=0.4):
        nz = _node(nt, "ShaderNodeTexNoise")
        nz.noise_dimensions = "4D"
        nz.inputs["Scale"].default_value = scale
        nz.inputs["W"].default_value = w
        nz.inputs["Detail"].default_value = detail
        nz.inputs["Distortion"].default_value = distortion
        L.new(mp.outputs[0], nz.inputs["Vector"])
        cr = _node(nt, "ShaderNodeValToRGB")
        cr.color_ramp.interpolation = "CONSTANT"
        cr.color_ramp.elements[0].position = 0.0
        cr.color_ramp.elements[0].color = (0, 0, 0, 1)
        cr.color_ramp.elements[1].position = lo
        cr.color_ramp.elements[1].color = (1, 1, 1, 1)
        e = cr.color_ramp.elements.new(hi)
        e.color = (0, 0, 0, 1)
        L.new(nz.outputs["Fac"], cr.inputs["Fac"])
        return cr.outputs["Color"]

    def layer(base, col, mask):
        mx = _node(nt, "ShaderNodeMix", data_type="RGBA")
        if isinstance(base, tuple):
            mx.inputs["A"].default_value = (*base, 1)
        else:
            L.new(base, mx.inputs["A"])
        mx.inputs["B"].default_value = (*col, 1)
        L.new(mask, mx.inputs["Factor"])
        return mx.outputs["Result"]

    c = layer((0.19, 0.21, 0.11), (0.06, 0.10, 0.05), blobs(1.6, 0.3, 0.52, 0.99))
    c = layer(c, (0.13, 0.085, 0.045), blobs(2.1, 3.7, 0.58, 0.99))
    vo = _node(nt, "ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = 9.0
    vo.inputs["Randomness"].default_value = 1.0
    L.new(mp.outputs[0], vo.inputs["Vector"])
    dots = _math(nt, "LESS_THAN", vo.outputs["Distance"], 0.16)
    dmask = _math(nt, "MULTIPLY", dots, blobs(3.0, 7.1, 0.45, 0.99))
    c = layer(c, (0.025, 0.028, 0.02), dmask)
    L.new(c, p.inputs["Base Color"])
    for path, sock, nc in ((W.tex_path("green_metal_rust", "rough", "1k"), "Roughness", True),):
        t = _node(nt, "ShaderNodeTexImage")
        t.image = W.load_img(path, nc)
        t.projection = "BOX"
        t.projection_blend = 0.3
        L.new(mp.outputs[0], t.inputs["Vector"])
        r = _math(nt, "MULTIPLY_ADD", t.outputs["Color"], 0.5, 0.35, clamp=True)
        L.new(r, p.inputs[sock])
    t = _node(nt, "ShaderNodeTexImage")
    t.image = W.load_img(W.tex_path("green_metal_rust", "nor_gl", "1k"), True)
    t.projection = "BOX"
    t.projection_blend = 0.3
    L.new(mp.outputs[0], t.inputs["Vector"])
    nm = _node(nt, "ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.35
    L.new(t.outputs["Color"], nm.inputs["Color"])
    L.new(nm.outputs["Normal"], p.inputs["Normal"])
    W.setin(p, "Metallic", 0.35)
    add_snow_dust(m, amount=0.45, threshold=0.6)
    m.diffuse_color = (0.19, 0.21, 0.11, 1)
    M[name] = m
    return m


def fur(name, color, scale=60.0, strength=0.5, sheen=1.0, rough=0.85, tip=None):
    m = W.simple(name, color, rough=rough, sheen=sheen)
    nt = m.node_tree
    p = _p(m)
    L = nt.links
    tc = _node(nt, "ShaderNodeTexCoord")
    nz = _node(nt, "ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 10
    nz.inputs["Distortion"].default_value = 2.5
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    b = _node(nt, "ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    L.new(nz.outputs["Fac"], b.inputs["Height"])
    L.new(b.outputs["Normal"], p.inputs["Normal"])
    cr = _node(nt, "ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = tuple(c * 0.6 for c in color) + (1,)
    cr.color_ramp.elements[1].color = (*(tip or tuple(min(1, c * 1.3) for c in color)), 1)
    L.new(nz.outputs["Fac"], cr.inputs["Fac"])
    L.new(cr.outputs["Color"], p.inputs["Base Color"])
    W.setin(p, "Sheen Tint", (1, 1, 1, 1))
    M[name] = m
    return m


def needles(name, dark, light):
    """Nadelzweig: Streifen-UV (u quer, v in Nadelreihen) wird zu einzelnen Nadeln mit Alpha ausgestanzt."""
    m = W.simple(name, dark, rough=0.6, sheen=0.3, sss=0.1)
    nt = m.node_tree
    p = _p(m)
    L = nt.links

    def mth(op, a=None, b=None, c=None):
        n = _node(nt, "ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    uv = _node(nt, "ShaderNodeUVMap")
    sep = _node(nt, "ShaderNodeSeparateXYZ")
    L.new(uv.outputs[0], sep.inputs[0])
    u, v = sep.outputs["X"], sep.outputs["Y"]
    nz = _node(nt, "ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 2.0
    L.new(uv.outputs[0], nz.inputs["Vector"])
    edge = mth("MULTIPLY", mth("ABSOLUTE", mth("SUBTRACT", u, 0.5)), 2.0)                 # 0 an der Achse, 1 am Rand
    # Nadeln stehen schräg nach vorn: Reihenphase wandert mit dem Abstand von der Achse
    phase = mth("ADD", mth("ADD", v, mth("MULTIPLY", edge, 1.6)), mth("MULTIPLY", nz.outputs["Fac"], 1.2))
    band = mth("LESS_THAN", mth("FRACT", phase), 0.56)
    reach = mth("LESS_THAN", edge, mth("ADD", 0.62, mth("MULTIPLY", nz.outputs["Fac"], 0.5)))
    core = mth("LESS_THAN", edge, 0.1)
    alpha = mth("MAXIMUM", mth("MULTIPLY", band, reach), core)
    L.new(alpha, p.inputs["Alpha"])
    cr = _node(nt, "ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (*dark, 1)
    cr.color_ramp.elements[1].color = (*light, 1)
    L.new(mth("ADD", mth("MULTIPLY", edge, 0.6), mth("MULTIPLY", nz.outputs["Fac"], 0.5)), cr.inputs["Fac"])
    mixc = _node(nt, "ShaderNodeMix")
    mixc.data_type = "RGBA"
    mixc.inputs["B"].default_value = (0.06, 0.035, 0.02, 1)
    L.new(core, mixc.inputs["Factor"])
    L.new(cr.outputs["Color"], mixc.inputs["A"])
    L.new(mixc.outputs["Result"], p.inputs["Base Color"])
    for a_, v_ in (("surface_render_method", "DITHERED"), ("blend_method", "HASHED"), ("use_backface_culling", False)):
        try:
            setattr(m, a_, v_)
        except Exception:
            pass
    M[name] = m
    return m


def branch_snow(name):
    """Schneepolster auf Ästen: weich, leicht durchscheinend, feine Körnung über Objektkoordinaten."""
    m = W.simple(name, (0.9, 0.93, 0.98), rough=0.55, sss=0.45, sheen=0.3)
    nt = m.node_tree
    p = _p(m)
    tc = _node(nt, "ShaderNodeTexCoord")
    nz = _node(nt, "ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 60.0
    nz.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    b = _node(nt, "ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.25
    nt.links.new(nz.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    W.setin(p, ["Subsurface Radius"], (0.6, 0.8, 1.0))
    M[name] = m
    return m


def moon(name, limb_from_zenith_deg, illum, north_tilt_deg=0.0):
    """Mond als Emission: Beleuchtung aus der Blickrichtung jeder Kamera berechnet, damit Phase und Lage überall stimmen."""
    m, nt, p = W._mat(name)
    L = nt.links
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    geo = _node(nt, "ShaderNodeNewGeometry")
    I = geo.outputs["Incoming"]                      # Richtung zur Kamera
    Z = (0.0, 0.0, 1.0)
    d_dot = _vmath(nt, "DOT_PRODUCT", Z, I)          # Z·I
    proj = _vmath(nt, "SCALE", I, scale=d_dot)       # I*(Z·I)
    up_s = _vmath(nt, "SUBTRACT", Z, proj)
    up_s = _vmath(nt, "NORMALIZE", up_s)
    left = _vmath(nt, "CROSS_PRODUCT", I, up_s)      # links am Himmel = (−d) × oben
    left = _vmath(nt, "NORMALIZE", left)
    th = math.radians(limb_from_zenith_deg)
    e = _vmath(nt, "ADD", _vmath(nt, "SCALE", up_s, scale=math.cos(th)), _vmath(nt, "SCALE", left, scale=math.sin(th)))
    i_ph = math.acos(2 * illum - 1)
    s = _vmath(nt, "ADD", _vmath(nt, "SCALE", I, scale=math.cos(i_ph)), _vmath(nt, "SCALE", e, scale=math.sin(i_ph)))
    s = _vmath(nt, "NORMALIZE", s)
    lam = _vmath(nt, "DOT_PRODUCT", geo.outputs["Normal"], s)
    lam = _math(nt, "MAXIMUM", lam, 0.0)
    lam = _math(nt, "POWER", lam, 0.75)
    tex = _node(nt, "ShaderNodeTexImage")
    path = os.path.join(W.TEX, "mond", "lroc_color_poles_2k.tif")
    if not os.path.exists(path):
        path = os.path.join(W.TEX, "mond", "lroc_color_poles_1k.jpg")
    tex.image = W.load_img(path)
    uvn = _node(nt, "ShaderNodeTexCoord")
    L.new(uvn.outputs["UV"], tex.inputs["Vector"])
    lit = _math(nt, "MULTIPLY_ADD", lam, 3.2, 0.03)    # + Erdschein
    em = _node(nt, "ShaderNodeEmission")
    mix = _node(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    mix.inputs["Factor"].default_value = 1.0
    L.new(tex.outputs["Color"], mix.inputs["A"])
    mix.inputs["B"].default_value = (1.0, 0.98, 0.95, 1)
    L.new(mix.outputs["Result"], em.inputs["Color"])
    L.new(lit, em.inputs["Strength"])
    # Nachtseite durchscheinend: Himmel dahinter bleibt sichtbar, nur ein Hauch Erdschein
    tr = _node(nt, "ShaderNodeBsdfTransparent")
    fac = _math(nt, "MULTIPLY_ADD", lam, 6.0, 0.1, clamp=True)
    front = _math(nt, "SUBTRACT", 1.0, geo.outputs["Backfacing"])
    fac = _math(nt, "MULTIPLY", fac, front)              # Rückseite der Kugel nie sichtbar
    ms = _node(nt, "ShaderNodeMixShader")
    L.new(fac, ms.inputs["Fac"])
    L.new(tr.outputs[0], ms.inputs[1])
    L.new(em.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], out.inputs["Surface"])
    M[name] = m
    return m


def build_all():
    """Erzeugt alle Standardmaterialien und gibt das Wörterbuch zurück."""
    if M:
        return M
    S = W.simple
    M["schnee"] = snow("Schnee")
    M["schnee_glow"] = snow("Schneewolke", sparkle=False, emit=0.25)
    M["sockel"] = W.pbr("Nussbaum furniert", "black_walnut_veneer_01", "2k", tint=(0.42, 0.27, 0.17), tint_gain=1.0, scale=0.35, coat=0.5, rough_mul=0.7, nrm=0.4)
    M["messing"] = S("Messing", (0.83, 0.62, 0.28), rough=0.22, metal=1.0)
    M["gravur"] = S("Gravur", (0.012, 0.01, 0.008), rough=0.5)
    M["schild"] = S("Schildmessing gebürstet", (0.95, 0.76, 0.42), rough=0.42, metal=1.0)
    M["parkett"] = W.pbr("Museumsparkett", "wood_floor", "2k", scale=0.16, coat=0.5, rough_mul=0.7, nrm=0.5)
    M["museumswand"] = W.pbr("Museumswand", "white_plaster_02", "1k", tint=(0.07, 0.13, 0.12), tint_gain=1.0, scale=0.2, nrm=0.5)
    M["falu"] = W.pbr("Holz Falunrot", "wood_planks_grey", "2k", tint=(0.36, 0.05, 0.035), tint_gain=2.0, scale=0.5, nrm=1.0)
    M["ocker"] = W.pbr("Holz Ocker", "wood_planks_grey", "2k", tint=(0.56, 0.38, 0.13), tint_gain=2.0, scale=0.5, nrm=1.0)
    M["dunkelholz"] = W.pbr("Holz dunkel", "wood_planks_grey", "2k", tint=(0.17, 0.1, 0.055), tint_gain=2.0, scale=0.5, nrm=1.0)
    M["blau"] = W.pbr("Holz Taubenblau", "wood_planks_grey", "2k", tint=(0.22, 0.3, 0.38), tint_gain=2.0, scale=0.5, nrm=1.0)
    M["putz"] = W.pbr("Putz", "white_plaster_02", "1k", tint=(0.85, 0.82, 0.74), tint_gain=1.2, scale=0.5, nrm=0.8)
    M["weiss_lack"] = S("Weißer Lack", (0.82, 0.81, 0.78), rough=0.45, coat=0.2)
    M["dach"] = W.pbr("Schieferdach", "roof_slates_02", "2k", scale=0.45, nrm=1.0)
    M["ziegel"] = W.pbr("Ziegel", "red_brick_03", "2k", scale=0.6, nrm=1.0)
    M["russ_ziegel"] = W.pbr("Ziegel verrußt", "red_brick_03", "2k", tint=(0.12, 0.09, 0.08), tint_gain=1.6, scale=0.6, nrm=1.0)
    M["stein"] = W.pbr("Feldstein", "rustic_stone_wall_02", "1k", scale=0.6, nrm=1.2)
    M["dielen"] = W.pbr("Dielen", "wood_floor", "2k", scale=0.5, nrm=0.8, coat=0.2)
    M["rinde"] = W.pbr("Kiefernrinde", "pine_bark", "1k", scale=1.5, nrm=1.2)
    M["samt_rot"] = W.pbr("Samt rot", "velour_velvet", "1k", tint=(0.55, 0.02, 0.025), tint_gain=2.6, scale=2.0, sheen=0.8, desat=1.0)
    M["samt_gruen"] = W.pbr("Samt grün", "velour_velvet", "1k", tint=(0.06, 0.22, 0.12), tint_gain=2.6, scale=2.0, sheen=0.8, desat=1.0)
    M["jute"] = W.pbr("Jute", "hessian_230", "1k", scale=2.0, nrm=1.0)
    M["leder"] = W.pbr("Leder", "brown_leather", "1k", scale=2.0, nrm=0.8)
    M["leder_schwarz"] = W.pbr("Leder schwarz", "brown_leather", "1k", tint=(0.03, 0.025, 0.022), tint_gain=2.0, scale=2.0, nrm=0.8)
    M["tarn"] = camo()
    M["stahl"] = S("Stahl dunkel", (0.05, 0.05, 0.055), rough=0.35, metal=1.0)
    M["gold"] = S("Gold", (1.0, 0.74, 0.3), rough=0.22, metal=1.0)
    M["lack_rot"] = S("Schlittenlack", (0.42, 0.012, 0.02), rough=0.28, coat=1.0)
    M["gelb"] = S("Signalgelb", (0.92, 0.6, 0.015), rough=0.3, coat=0.8)
    M["fenster_warm"] = S("Fensterlicht", (1.0, 0.72, 0.42), rough=0.5, emit=(1.0, 0.6, 0.28), es=4.5)
    M["glas_dunkel"] = S("Fenster dunkel", (0.02, 0.025, 0.03), rough=0.04)
    M["vorhang"] = S("Vorhangstoff", (0.7, 0.55, 0.38), rough=0.9, sheen=0.4, sss=0.4)
    M["glut"] = S("Glut", (0.1, 0.02, 0.0), rough=1.0, emit=(1.0, 0.12, 0.01), es=2.2)
    M["russ"] = S("Ruß", (0.012, 0.011, 0.01), rough=0.95)
    M["birke"] = W.pbr("Brennholz", "pine_bark", "1k", tint=(0.6, 0.55, 0.5), tint_gain=1.5, scale=3.0)
    M["nadeln"] = needles("Tannennadeln", (0.012, 0.045, 0.022), (0.03, 0.085, 0.035))
    M["nadeln_hell"] = needles("Tannennadeln hell", (0.018, 0.058, 0.028), (0.045, 0.11, 0.045))
    M["schnee_ast"] = branch_snow("Schnee auf Ästen")
    M["lichterkette"] = S("Lichterkette", (1.0, 0.8, 0.5), rough=0.3, emit=(1.0, 0.7, 0.36), es=30.0)
    M["kugel_rot"] = S("Christbaumkugel rot", (0.55, 0.015, 0.02), rough=0.12, metal=0.8, coat=1.0)
    M["kugel_gold"] = S("Christbaumkugel gold", (0.95, 0.72, 0.3), rough=0.15, metal=1.0)
    M["kugel_silber"] = S("Christbaumkugel silber", (0.85, 0.86, 0.9), rough=0.1, metal=1.0)
    M["stern"] = S("Stern", (1.0, 0.8, 0.4), rough=0.2, metal=1.0, emit=(1.0, 0.78, 0.4), es=6.0)
    M["papier_rot"] = S("Geschenkpapier rot", (0.5, 0.02, 0.03), rough=0.35, coat=0.3)
    M["papier_gruen"] = S("Geschenkpapier grün", (0.03, 0.25, 0.08), rough=0.35, coat=0.3)
    M["papier_blau"] = S("Geschenkpapier blau", (0.04, 0.1, 0.38), rough=0.35, coat=0.3)
    M["papier_gold"] = S("Geschenkpapier gold", (0.8, 0.58, 0.2), rough=0.25, metal=0.6)
    M["band_gold"] = S("Geschenkband gold", (0.95, 0.7, 0.25), rough=0.2, metal=0.8)
    M["band_weiss"] = S("Geschenkband weiß", (0.9, 0.9, 0.88), rough=0.3, sheen=0.5)
    M["teppich"] = W.pbr("Teppich", "velour_velvet", "1k", tint=(0.42, 0.04, 0.035), tint_gain=2.4, scale=3.0, sheen=0.7, desat=1.0)
    M["tapete"] = S("Tapete", (0.62, 0.5, 0.33), rough=0.8)
    M["papier"] = S("Papier", (0.86, 0.85, 0.8), rough=0.9)
    M["tinte"] = S("Druckfarbe", (0.03, 0.03, 0.035), rough=0.6)
    M["tinte_rot"] = S("Rotstift", (0.7, 0.02, 0.02), rough=0.5)
    M["eis"] = S("Eis", (0.55, 0.7, 0.82), rough=0.04, coat=1.0)
    M["boje_rot"] = S("Boje rot", (0.62, 0.03, 0.03), rough=0.4)
    M["boje_weiss"] = S("Boje weiß", (0.86, 0.86, 0.86), rough=0.4)
    M["laterne"] = S("Laternenglas", (1.0, 0.78, 0.5), rough=0.3, emit=(1.0, 0.66, 0.33), es=12.0)
    M["rundum"] = S("Rundumleuchte", (1.0, 0.5, 0.0), rough=0.2, emit=(1.0, 0.42, 0.0), es=25.0)
    M["reflex"] = S("Reflexstreifen", (0.85, 0.85, 0.8), rough=0.15, metal=0.6)
    M["haut"] = S("Haut", (0.78, 0.52, 0.42), rough=0.45, sss=0.4)
    W.setin(_p(M["haut"]), "Subsurface Radius", (1.0, 0.35, 0.2))
    M["wange"] = S("Wange", (0.8, 0.38, 0.33), rough=0.45, sss=0.3)
    M["fell_weiss"] = fur("Fell weiß", (0.86, 0.86, 0.84), scale=70, strength=0.6)
    M["bart"] = fur("Bart", (0.88, 0.88, 0.87), scale=25, strength=0.8)
    M["fell_gruen"] = fur("Fell grün", (0.16, 0.42, 0.06), scale=50, strength=0.7, tip=(0.32, 0.6, 0.12))
    M["fell_reh"] = fur("Rentierfell", (0.36, 0.21, 0.11), scale=90, strength=0.35, tip=(0.55, 0.38, 0.22), sheen=0.3)
    M["fell_hell"] = fur("Rentierfell hell", (0.6, 0.52, 0.42), scale=55, strength=0.45, sheen=0.4)
    M["geweih"] = S("Geweih", (0.6, 0.52, 0.4), rough=0.6)
    W.node_chain_noise_bump(M["geweih"], scale=20, strength=0.3)
    M["huf"] = S("Huf", (0.05, 0.04, 0.035), rough=0.4)
    M["nase"] = S("Nase", (0.06, 0.05, 0.05), rough=0.25)
    M["auge"] = S("Auge", (0.02, 0.015, 0.01), rough=0.05, coat=1.0)
    M["auge_gelb"] = S("Augen gelb", (0.85, 0.7, 0.08), rough=0.1, coat=1.0, emit=(0.9, 0.7, 0.1), es=1.2)
    M["muetze_dunkel"] = W.pbr("Strick dunkel", "velour_velvet", "1k", tint=(0.08, 0.08, 0.1), tint_gain=2.5, scale=4.0, desat=1.0, sheen=0.6)
    M["elf_gruen"] = W.pbr("Elfenstoff grün", "velour_velvet", "1k", tint=(0.05, 0.25, 0.1), tint_gain=2.5, scale=3.0, desat=1.0, sheen=0.6)
    M["warnweste"] = S("Warnweste", (0.85, 0.75, 0.02), rough=0.6, emit=(0.6, 0.55, 0.0), es=0.15)
    M["glocke"] = S("Glöckchen", (1.0, 0.78, 0.35), rough=0.18, metal=1.0)
    M["kennzeichen"] = S("Kennzeichen", (0.88, 0.88, 0.86), rough=0.4)
    M["holz_hell"] = W.pbr("Holz hell", "fine_grained_wood", "2k", scale=0.8, nrm=0.6, coat=0.05)
    M["kerze"] = S("Kerze", (0.85, 0.78, 0.6), rough=0.4, sss=0.6)
    M["flamme"] = S("Flamme", (0.0, 0.0, 0.0), rough=1.0, emit=(1.0, 0.17, 0.004), es=1.8)
    M["flamme_kern"] = S("Flamme Kern", (1.0, 0.5, 0.08), rough=0.5, emit=(1.0, 0.42, 0.04), es=7.0)
    return M
