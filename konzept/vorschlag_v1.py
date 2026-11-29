# -*- coding: utf-8 -*-
"""Konzept-Render „Bescherung mit Bruchlandung“ – Blockout-Vorschlag für Woche 1.

Kein finales Asset: zeigt Komposition, Licht, Mond und Erzählung als Grundlage zur Abstimmung.

Aufruf (headless):
  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup --python-exit-code 1 \
      -P konzept/vorschlag_v1.py -- --root E:/Projekt-Ship-it-Adventure --out konzept/vorschlag-v1.png \
      --samples 256 --res 100
"""
import bpy, bmesh, math, random, sys, os
import numpy as np
from mathutils import Vector, Matrix, noise

# ---------------------------------------------------------------- Argumente
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    if name in argv:
        return type(default)(argv[argv.index(name) + 1])
    return default

ROOT = arg("--root", "E:/Projekt-Ship-it-Adventure")
OUT = os.path.join(ROOT, arg("--out", "konzept/vorschlag-v1.png"))
SAMPLES = arg("--samples", 64)
RES = arg("--res", 50)
EXPOSURE = arg("--exposure", 0.0)
SAVE_BLEND = arg("--blend", 1)
CAMMODE = arg("--cam", "totale")

random.seed(7)
np.random.seed(7)

# ---------------------------------------------------------------- Mond (berechnet mit PyEphem)
# Abgabenacht: Mond geht am 03.12.2026 gegen 02:00 MEZ auf. Gewählter Zeitpunkt 04:00 MEZ,
# Standort geografische Mitte Deutschlands (51.16 N, 10.45 E).
MOON_ILLUM = 0.307            # beleuchteter Anteil der Scheibe
MOON_LIMB_FROM_ZENITH = 144.3  # Lage des hellen Rands, Grad gegen den Uhrzeigersinn ab „oben“
MOON_AZ = 121.4                # Azimut (OSO)

VIEW_AZ = 75.0                 # Blickrichtung der Kamera (+Y) entspricht Azimut 75° (ONO)

scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

# ---------------------------------------------------------------- Hilfsfunktionen
def sm(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

def M4(R):
    if R is None:
        return Matrix.Identity(4)
    return R.to_4x4() if len(R) == 3 else R

def frame(F, c, R=None, s=(1, 1, 1)):
    F = F if F is not None else Matrix.Identity(4)
    return F @ Matrix.Translation(c) @ M4(R) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))

def faces_of(verts):
    out = set()
    for v in verts:
        out.update(v.link_faces)
    return out

def finish(verts, mi, smooth=False):
    for f in faces_of(verts):
        f.material_index = mi
        f.smooth = smooth
    return verts

def bm_box(bm, c, s, mi, R=None, F=None):
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=frame(F, c, R, s))
    return finish(r["verts"], mi)

def bm_sphere(bm, c, s, mi, R=None, F=None, seg=18, rings=10):
    if not isinstance(s, (tuple, list)):
        s = (s, s, s)
    r = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0, matrix=frame(F, c, R, s))
    return finish(r["verts"], mi, True)

def bm_ico(bm, c, rad, mi, F=None):
    r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad, matrix=frame(F, c))
    return finish(r["verts"], mi, True)

def bm_cone(bm, c, r1, r2, depth, mi, R=None, F=None, seg=12, smooth=True):
    r = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2,
                              depth=depth, matrix=frame(F, c, R))
    return finish(r["verts"], mi, smooth)

def bm_cyl_between(bm, p1, p2, rad, mi, seg=8, F=None):
    F = F if F is not None else Matrix.Identity(4)
    p1, p2 = F @ Vector(p1), F @ Vector(p2)
    d = p2 - p1
    q = d.normalized().to_track_quat("Z", "Y")
    return bm_cone(bm, (p1 + p2) / 2, rad, rad, d.length, mi, R=q.to_matrix(), seg=seg)

def bm_ring(bm, c, radius, minor, mi, R=None, F=None, seg=28):
    pts = []
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg
        pts.append(Vector((radius * math.cos(a), radius * math.sin(a), 0)))
    Fm = frame(F, c, R)
    for i in range(seg):
        bm_cyl_between(bm, Fm @ pts[i], Fm @ pts[i + 1], minor, mi, seg=6)

def bm_tri(bm, pts, mi):
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.material_index = mi

def mesh_obj(name, bm, mats, M=None, bevel=0.0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    if M is not None:
        ob.matrix_world = M
    if bevel > 0:
        b = ob.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
        b.limit_method = "ANGLE"
    return ob

def add_light(name, kind, loc, energy, color=(1, 1, 1), size=0.1, direction=None, size_y=None):
    ld = bpy.data.lights.new(name, type=kind)
    ld.energy = energy
    ld.color = color
    if kind == "AREA":
        ld.size = size
        if size_y:
            ld.shape = "RECTANGLE"
            ld.size_y = size_y
    elif kind == "POINT":
        ld.shadow_soft_size = size
    elif kind == "SUN":
        ld.angle = size
    ob = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(ob)
    ob.location = loc
    if direction is not None:
        # Licht strahlt entlang lokal -Z: -Z soll in 'direction' zeigen
        ob.rotation_euler = (-Vector(direction)).to_track_quat("Z", "Y").to_euler()
    return ob

# ---------------------------------------------------------------- Materialien
def principled(m):
    nt = m.node_tree
    p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if p is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        p = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(p.outputs[0], out.inputs[0])
    return p

def setin(node, names, val):
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = val
            return True
    return False

def new_mat(name, color, rough=0.5, metal=0.0, emit=None, es=0.0, sss=0.0, coat=0.0, sheen=0.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    p = principled(m)
    setin(p, ["Base Color"], (*color, 1))
    setin(p, ["Roughness"], rough)
    setin(p, ["Metallic"], metal)
    if emit:
        setin(p, ["Emission Color", "Emission"], (*emit, 1))
        setin(p, ["Emission Strength"], es)
    if sss:
        setin(p, ["Subsurface Weight", "Subsurface"], sss)
        setin(p, ["Subsurface Scale"], 0.05)
    if coat:
        setin(p, ["Coat Weight", "Clearcoat"], coat)
    if sheen:
        setin(p, ["Sheen Weight", "Sheen"], sheen)
    m.diffuse_color = (*color, 1)
    return m

def coord(nt, mode="hz"):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if mode == "obj":
        return tc.outputs["Object"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    nt.links.new(sep.outputs["X"], add.inputs[0])
    nt.links.new(sep.outputs["Y"], add.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add.outputs[0], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    return comb.outputs[0]

def ramp(nt, stops):
    cr = nt.nodes.new("ShaderNodeValToRGB")
    els = cr.color_ramp.elements
    els[0].position, els[0].color = stops[0][0], (*stops[0][1], 1)
    els[1].position, els[1].color = stops[-1][0], (*stops[-1][1], 1)
    for pos, col in stops[1:-1]:
        e = els.new(pos)
        e.color = (*col, 1)
    return cr

def mat_planks(name, c1, c2, scale=3.0, rough=0.75, mode="hz", coat=0.0, direction="X"):
    m = new_mat(name, c1, rough=rough, coat=coat)
    nt, p = m.node_tree, principled(m)
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "BANDS"
    wv.bands_direction = direction
    try:
        wv.wave_profile = "SAW"
    except Exception:
        pass
    wv.inputs["Scale"].default_value = scale
    wv.inputs["Distortion"].default_value = 0.6
    nt.links.new(coord(nt, mode), wv.inputs["Vector"])
    dark = tuple(c * 0.8 for c in c1)
    cr = ramp(nt, [(0.0, c1), (0.88, dark), (0.96, c2)])
    nt.links.new(wv.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], p.inputs["Base Color"])
    return m

def mat_brick(name):
    m = new_mat(name, (0.3, 0.1, 0.07), rough=0.85)
    nt, p = m.node_tree, principled(m)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (0.34, 0.12, 0.08, 1)
    br.inputs["Color2"].default_value = (0.22, 0.07, 0.05, 1)
    br.inputs["Mortar"].default_value = (0.45, 0.43, 0.4, 1)
    br.inputs["Scale"].default_value = 3.0
    nt.links.new(coord(nt, "hz"), br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], p.inputs["Base Color"])
    return m

def mat_snow(name="Schnee", emit=0.0):
    m = new_mat(name, (0.86, 0.9, 0.96), rough=0.55, sss=0.25,
                emit=(0.8, 0.86, 1.0) if emit else None, es=emit)
    nt, p = m.node_tree, principled(m)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 8.0
    nt.links.new(coord(nt, "obj"), nz.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.2
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m

def mat_moon():
    m = new_mat("Mond", (0.55, 0.55, 0.53), rough=1.0)
    nt, p = m.node_tree, principled(m)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.2
    nz.inputs["Detail"].default_value = 6.0
    nt.links.new(coord(nt, "obj"), nz.inputs["Vector"])
    cr = ramp(nt, [(0.42, (0.62, 0.61, 0.58)), (0.55, (0.36, 0.36, 0.35))])
    nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], p.inputs["Base Color"])
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = 14.0
    nt.links.new(coord(nt, "obj"), vo.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    nt.links.new(vo.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m

MAT = {
    "snow": mat_snow(),
    "snow_glow": mat_snow("Schneewolke", emit=0.35),
    "walnut": mat_planks("Nussbaum", (0.11, 0.06, 0.03), (0.05, 0.025, 0.015), scale=1.2, rough=0.35, mode="obj", coat=0.6),
    "brass": new_mat("Messing", (0.85, 0.64, 0.3), rough=0.28, metal=1.0),
    "engrave": new_mat("Gravur", (0.02, 0.015, 0.01), rough=0.6),
    "falu": mat_planks("Falunrot", (0.32, 0.045, 0.03), (0.12, 0.02, 0.015), scale=4.0),
    "ochre": mat_planks("Ocker", (0.5, 0.34, 0.12), (0.2, 0.13, 0.05), scale=4.0),
    "plaster": new_mat("Putz", (0.72, 0.7, 0.65), rough=0.9),
    "darkwood": mat_planks("Dunkelholz", (0.13, 0.075, 0.04), (0.05, 0.03, 0.015), scale=4.0),
    "roof": new_mat("Dachschiefer", (0.06, 0.06, 0.07), rough=0.7),
    "brick": mat_brick("Ziegel"),
    "glow": new_mat("Fenster warm", (1.0, 0.7, 0.4), rough=0.4, emit=(1.0, 0.6, 0.27), es=7.0),
    "glass_dark": new_mat("Fenster dunkel", (0.02, 0.025, 0.03), rough=0.05),
    "frame": new_mat("Fensterrahmen", (0.78, 0.77, 0.74), rough=0.6),
    "door": new_mat("Tür", (0.14, 0.07, 0.035), rough=0.6),
    "stone": new_mat("Sockelstein", (0.24, 0.23, 0.22), rough=0.9),
    "needles": new_mat("Nadeln", (0.025, 0.07, 0.035), rough=0.8, sheen=0.3),
    "bark": new_mat("Rinde", (0.08, 0.05, 0.03), rough=0.95),
    "floor": mat_planks("Dielen", (0.36, 0.2, 0.09), (0.12, 0.06, 0.03), scale=2.5, mode="obj", rough=0.5),
    "wallpaper": mat_planks("Tapete", (0.6, 0.47, 0.3), (0.48, 0.35, 0.2), scale=10.0, rough=0.8),
    "ember": new_mat("Glut", (0.1, 0.02, 0.0), rough=1.0, emit=(1.0, 0.3, 0.05), es=18.0),
    "dark": new_mat("Ruß", (0.01, 0.01, 0.01), rough=1.0),
    "rug": new_mat("Teppich", (0.38, 0.035, 0.035), rough=1.0, sheen=0.6),
    "armchair": new_mat("Sessel", (0.07, 0.2, 0.11), rough=0.9, sheen=0.8),
    "mantel": new_mat("Kaminsims", (0.2, 0.1, 0.05), rough=0.5),
    "present_r": new_mat("Geschenk rot", (0.55, 0.02, 0.03), rough=0.4),
    "present_g": new_mat("Geschenk grün", (0.03, 0.28, 0.08), rough=0.4),
    "present_y": new_mat("Geschenk gold", (0.8, 0.58, 0.2), rough=0.3, metal=0.6),
    "present_b": new_mat("Geschenk blau", (0.05, 0.12, 0.42), rough=0.4),
    "bauble_r": new_mat("Kugel rot", (0.6, 0.02, 0.02), rough=0.15, metal=0.7),
    "bauble_y": new_mat("Kugel gold", (0.9, 0.7, 0.3), rough=0.15, metal=1.0),
    "bulb": new_mat("Lichterkette", (1.0, 0.8, 0.5), rough=0.3, emit=(1.0, 0.72, 0.38), es=35.0),
    "star": new_mat("Stern", (1.0, 0.8, 0.4), rough=0.2, metal=1.0, emit=(1.0, 0.78, 0.4), es=12.0),
    "flak": new_mat("Flak oliv", (0.1, 0.12, 0.07), rough=0.55, metal=0.55),
    "steel": new_mat("Stahl dunkel", (0.05, 0.05, 0.05), rough=0.4, metal=0.9),
    "burlap": new_mat("Sandsack", (0.33, 0.26, 0.16), rough=0.95),
    "fur_green": new_mat("Fell grün", (0.1, 0.3, 0.04), rough=0.8, sheen=1.0),
    "eye_yellow": new_mat("Augen gelb", (0.8, 0.7, 0.1), rough=0.2, emit=(0.9, 0.8, 0.2), es=1.5),
    "beanie": new_mat("Mütze dunkel", (0.06, 0.06, 0.08), rough=0.9, sheen=0.5),
    "lacquer": new_mat("Schlittenlack", (0.42, 0.01, 0.015), rough=0.3, coat=1.0),
    "gold": new_mat("Gold", (1.0, 0.76, 0.33), rough=0.25, metal=1.0),
    "velvet": new_mat("Samt rot", (0.5, 0.02, 0.02), rough=0.75, sheen=0.8),
    "fur_white": new_mat("Fell weiß", (0.88, 0.88, 0.86), rough=0.9, sheen=1.0),
    "skin": new_mat("Haut", (0.8, 0.55, 0.45), rough=0.5, sss=0.3),
    "sack": new_mat("Geschenkesack", (0.38, 0.24, 0.12), rough=0.95),
    "fur_deer": new_mat("Rentierfell", (0.24, 0.14, 0.07), rough=0.85, sheen=0.6),
    "antler": new_mat("Geweih", (0.72, 0.65, 0.52), rough=0.7),
    "yellow": new_mat("Pannenhilfe gelb", (0.9, 0.62, 0.02), rough=0.35, coat=0.8),
    "beacon": new_mat("Rundumleuchte", (1.0, 0.5, 0.0), rough=0.2, emit=(1.0, 0.45, 0.0), es=30.0),
    "ice": new_mat("Eis", (0.55, 0.68, 0.78), rough=0.05),
    "paper": new_mat("Papier", (0.85, 0.84, 0.8), rough=0.9),
    "buoy_red": new_mat("Boje rot", (0.6, 0.03, 0.03), rough=0.5),
    "buoy_white": new_mat("Boje weiß", (0.85, 0.85, 0.85), rough=0.5),
    "lamp": new_mat("Laterne", (1.0, 0.75, 0.45), rough=0.3, emit=(1.0, 0.68, 0.35), es=20.0),
}

# ---------------------------------------------------------------- Gelände
VC = (1.0, 0.5)     # Dorfmitte
FLAK = (-9.5, -8.3)
POND = (-3.5, -9.5)

def H(x, y):
    n = (0.32 * noise.noise(Vector((x * 0.11 + 3.1, y * 0.11 + 1.3, 0.37)))
         + 0.14 * noise.noise(Vector((x * 0.33 + 7.7, y * 0.33 + 2.2, 1.71)))
         + 0.05 * noise.noise(Vector((x * 1.05, y * 1.05, 4.2))))
    h = 0.6 + n
    h += max(0.0, y - 2.5) ** 1.35 * 0.115
    h += max(0.0, abs(x) - 12.5) ** 1.25 * 0.16
    h += 2.1 * math.exp(-((x - FLAK[0]) ** 2 + (y - FLAK[1]) ** 2) / 8.0)
    dv = math.hypot(x - VC[0], (y - VC[1]) * 1.1)
    w = sm(6.0, 12.0, dv)
    h = 0.62 * (1 - w) + h * w
    dp = math.hypot(x - POND[0], (y - POND[1]) * 1.4)
    h = h * sm(1.6, 2.6, dp) + 0.42 * (1 - sm(1.6, 2.6, dp))
    return h

def build_terrain():
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=200, y_segments=140, size=1.0)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    mnx, mxx, mny, mxy = min(xs), max(xs), min(ys), max(ys)
    for v in bm.verts:
        x = ((v.co.x - mnx) / (mxx - mnx) * 2 - 1) * 20.0
        y = ((v.co.y - mny) / (mxy - mny) * 2 - 1) * 14.0
        v.co = (x, y, H(x, y))
    for f in bm.faces:
        f.smooth = True
    ob = mesh_obj("Gelände", bm, [MAT["snow"]])
    so = ob.modifiers.new("Dicke", "SOLIDIFY")
    so.thickness = 0.7
    so.offset = -1
    return ob

# ---------------------------------------------------------------- Vitrine
def build_showcase():
    bm = bmesh.new()
    bm_box(bm, (0, 0, -1.6), (42.0, 30.0, 3.2), 0)
    bm_box(bm, (0, 0, -3.15), (42.6, 30.6, 0.3), 0)
    base = mesh_obj("Sockel", bm, [MAT["walnut"]], bevel=0.06)
    # Messingschild
    bm = bmesh.new()
    bm_box(bm, (0, -15.03, -1.6), (11.0, 0.06, 1.9), 0)
    plate = mesh_obj("Schild", bm, [MAT["brass"]], bevel=0.04)
    texts = []
    for body, size, z in (("BESCHERUNG MIT BRUCHLANDUNG", 0.62, -1.3), ("Ship It Adventure · Advent 2026", 0.36, -2.05)):
        cu = bpy.data.curves.new(type="FONT", name="Text")
        cu.body = body
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.size = size
        cu.extrude = 0.01
        to = bpy.data.objects.new("Schildtext", cu)
        scene.collection.objects.link(to)
        to.location = (0, -15.07, z)
        to.rotation_euler = (math.pi / 2, 0, 0)
        cu.materials.append(MAT["engrave"])
        texts.append(to)
    return [base, plate] + texts

R_BD, CY_BD, H_BD = 21.0, -6.0, 21.0
PHI0, PHI1 = math.radians(-70), math.radians(70)

def build_backdrop(sky_img):
    n = 140
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    bot, top = [], []
    for i in range(n + 1):
        a = PHI0 + (PHI1 - PHI0) * i / n
        x, y = R_BD * math.sin(a), CY_BD + R_BD * math.cos(a)
        bot.append(bm.verts.new((x, y, -0.2)))
        top.append(bm.verts.new((x, y, H_BD)))
    for i in range(n):
        f = bm.faces.new((bot[i], top[i], top[i + 1], bot[i + 1]))
        uvs = ((i / n, 0.0), (i / n, 1.0), ((i + 1) / n, 1.0), ((i + 1) / n, 0.0))
        for loop, uv in zip(f.loops, uvs):
            loop[uvl].uv = uv
    m = bpy.data.materials.new("Himmel")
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
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    ob = mesh_obj("Himmelskulisse", bm, [m])
    # Holzschale außen mit Deckleiste und Stirnseiten
    bm = bmesh.new()
    ri, ro, zt = R_BD + 0.02, R_BD + 0.4, H_BD + 0.35
    ring = []
    for i in range(n + 1):
        a = PHI0 + (PHI1 - PHI0) * i / n
        sa, ca = math.sin(a), math.cos(a)
        ring.append([bm.verts.new((r * sa, CY_BD + r * ca, z)) for r, z in ((ri, -0.2), (ro, -0.2), (ro, zt), (ri - 0.25, zt), (ri - 0.25, H_BD - 0.05), (ri, H_BD - 0.05))])
    for i in range(n):
        A, B = ring[i], ring[i + 1]
        for k in range(6):
            k2 = (k + 1) % 6
            bm.faces.new((A[k], B[k], B[k2], A[k2]))
    bm.faces.new(list(reversed(ring[0])))
    bm.faces.new(ring[-1])
    shell = mesh_obj("Kulissenrahmen", bm, [MAT["walnut"]])
    return [ob, shell]

def backdrop_uv(phi_deg, z):
    return (math.radians(phi_deg) - PHI0) / (PHI1 - PHI0), z / H_BD

# ---------------------------------------------------------------- Himmel als Bild (numpy)
MOON_PHI, MOON_Z, MOON_R = 35.0, 11.5, 1.0

def make_sky(path):
    W, Hh = 4096, 1536
    u = (np.arange(W) + 0.5) / W
    v = (np.arange(Hh) + 0.5) / Hh
    U, V = np.meshgrid(u, v)

    def ss(a, b, x):
        t = np.clip((x - a) / (b - a), 0, 1)
        return t * t * (3 - 2 * t)

    hor = np.array([0.026, 0.042, 0.08])
    mid = np.array([0.006, 0.012, 0.032])
    zen = np.array([0.001, 0.002, 0.007])
    t1 = ss(0.05, 0.5, V)[..., None]
    t2 = ss(0.5, 1.0, V)[..., None]
    img = hor * (1 - t1) + mid * t1
    img = img * (1 - t2) + zen * t2

    # Sterne
    n = 4200
    sx = np.random.rand(n) * W
    sy = (0.1 + np.random.rand(n) * 0.9) * Hh
    b = np.clip(np.random.pareto(1.7, n) + 0.15, 0, 40) * 0.09
    b *= ss(0.12, 0.5, sy / Hh)
    temp = np.random.rand(n)
    cols = np.stack([0.85 + 0.15 * temp, 0.88 + 0.06 * temp, 1.0 - 0.28 * temp], 1)
    sig = np.where(b > 0.25, 1.5, 1.0)
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            wgt = np.exp(-(dx * dx + dy * dy) / (2 * sig * sig))
            px = np.clip((sx + dx).astype(int), 0, W - 1)
            py = np.clip((sy + dy).astype(int), 0, Hh - 1)
            for c in range(3):
                np.add.at(img[..., c], (py, px), b * wgt * cols[:, c])

    # Polarlicht (Norden = linke Kulissenhälfte)
    rng = np.random.RandomState(3)
    def wav(x, k, base=1.5):
        s = np.zeros_like(x)
        for i in range(k):
            f = base * (1.9 ** i)
            s += np.sin(x * f * 2 * np.pi + rng.rand() * 6.283) / (1.6 ** i)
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

    # Mondschein in der Luft
    um, vm = backdrop_uv(MOON_PHI, MOON_Z)
    r = np.sqrt(((U - um) * W) ** 2 + ((V - vm) * Hh) ** 2) / Hh
    glow = 0.09 * np.exp(-r / 0.03) + 0.03 * np.exp(-r / 0.1) + 0.01 * np.exp(-r / 0.35)
    img += glow[..., None] * np.array([0.75, 0.85, 1.0])

    rgba = np.concatenate([img, np.ones((Hh, W, 1))], axis=2).astype(np.float32)
    im = bpy.data.images.new("Himmel", W, Hh, alpha=False, float_buffer=True)
    im.pixels.foreach_set(rgba.ravel())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.filepath_raw = path
    im.file_format = "OPEN_EXR"
    try:
        im.save()
    except Exception as e:
        print("Himmel speichern fehlgeschlagen:", e)
    return im

# ---------------------------------------------------------------- Bäume
def tree_proto(name, seed, snowy=True, tiers=5):
    rnd = random.Random(seed)
    bm = bmesh.new()
    height, radius = 1.0, 0.42
    bm_cone(bm, (0, 0, 0.1), radius * 0.1, radius * 0.07, 0.2, 1, seg=8)
    tiers_info = []
    for i in range(tiers):
        t = i / tiers
        zb = height * (0.12 + 0.7 * t)
        rr = radius * (1.0 - 0.78 * t) * rnd.uniform(0.92, 1.08)
        hh = height * (0.38 - 0.12 * t) if i < tiers - 1 else height - zb
        rot = Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z")
        vs = bm_cone(bm, (0, 0, zb + hh / 2), rr, 0.0, hh, 0, R=rot, seg=14)
        for v in vs:
            if v.co.z < zb + hh * 0.05:
                f = rnd.uniform(0.85, 1.18)
                v.co.x *= f
                v.co.y *= f
                v.co.z -= rnd.uniform(0.0, 0.05)
        tiers_info.append((zb, rr, hh))
        if snowy:
            d = 0.028 * hh / 0.3
            sv = bm_cone(bm, (0, 0, zb + hh / 2 + d), rr * 0.93, 0.0, hh * 0.99, 2, R=rot, seg=14)
            for v in sv:
                if v.co.z < zb + hh * 0.6:
                    f = rnd.uniform(0.86, 1.06)
                    v.co.x *= f
                    v.co.y *= f
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in (MAT["needles"], MAT["bark"], MAT["snow"]):
        me.materials.append(m)
    return me, tiers_info

TREE_PROTOS = [tree_proto(f"Tanne_Proto_{i}", 11 + i, tiers=4 + i % 3) for i in range(4)]

def place_tree(name, x, y, scale, rot=None):
    me, _ = TREE_PROTOS[random.randrange(len(TREE_PROTOS))]
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ob.location = (x, y, H(x, y) - 0.15)
    ob.rotation_euler = (0, 0, rot if rot is not None else random.uniform(0, 6.28))
    ob.scale = (scale, scale, scale)
    return ob

def decorate_tree(bm, base, scale, tiers, n_bulbs, n_baubles, seed, mi_bulb, mi_r, mi_y, mi_star, out=1.06):
    rnd = random.Random(seed)
    bx, by, bz = base
    for k in range(n_bulbs + n_baubles):
        zb, rr, hh = tiers[rnd.randrange(len(tiers))]
        s = rnd.uniform(0.05, 0.75)
        r = rr * (1 - s) * out
        a = rnd.uniform(0, 6.283)
        p = (bx + r * math.cos(a) * scale, by + r * math.sin(a) * scale, bz + (zb + s * hh) * scale)
        if k < n_bulbs:
            bm_ico(bm, p, 0.012 * scale, mi_bulb)
        else:
            bm_sphere(bm, p, 0.022 * scale, rnd.choice((mi_r, mi_y)), seg=10, rings=6)
    top = bz + 1.0 * scale
    for ang in range(5):
        a = math.radians(ang * 72 + 90)
        bm_cyl_between(bm, (bx, by, top + 0.03 * scale),
                       (bx + 0.07 * scale * math.cos(a), by, top + 0.03 * scale + 0.07 * scale * math.sin(a)),
                       0.012 * scale, mi_star, seg=5)

# ---------------------------------------------------------------- Häuser
OBSTACLES = []

def ground_min(x, y, w, d, rot):
    R = Matrix.Rotation(math.radians(rot), 2)
    pts = [Vector((x, y)) + R @ Vector((sx * w / 2, sy * d / 2)) for sx in (-1, 0, 1) for sy in (-1, 0, 1)]
    return min(H(p.x, p.y) for p in pts)

def roof(bm, w, d, Hw, rh, front=True, back=True, ov=0.45, t=0.22, mi_roof=1, mi_snow=2):
    a = math.atan2(rh, d / 2)
    L0 = math.hypot(d / 2, rh)
    Lt = L0 + ov
    ridge = Vector((0, 0, Hw + rh))
    for sgn, on in ((-1, front), (1, back)):
        if not on:
            continue
        down = Vector((0, sgn * d / 2, -rh)).normalized()
        nrm = Vector((0, sgn * rh, d / 2)).normalized()
        R = Matrix.Rotation(-sgn * a, 3, "X")
        c = ridge + down * (Lt / 2) + nrm * (t / 2)
        bm_box(bm, c, (w + 0.7, Lt, t), mi_roof, R=R)
        cs = c + nrm * (t / 2 + 0.13) - down * 0.04
        bm_box(bm, cs, (w + 0.62, Lt - 0.1, 0.26), mi_snow, R=R)
        # Eiszapfen an der Traufe
        eave = ridge + down * Lt
        for k in range(9):
            ex = random.uniform(-w / 2, w / 2)
            ln = random.uniform(0.15, 0.45)
            bm_cone(bm, (ex, eave.y, eave.z - ln / 2 + 0.02), 0.035, 0.0, ln, 2, R=Matrix.Rotation(math.pi, 3, "X"), seg=6)

def window(bm, x, y, z, facing, lit, sx=0.75, sz=0.95):
    # facing: 'front' (-Y), 'left' (-X), 'right' (+X)
    mi = 4 if lit else 5
    if facing == "front":
        bm_box(bm, (x, y - 0.03, z), (sx + 0.16, 0.05, sz + 0.16), 6)
        bm_box(bm, (x, y - 0.06, z), (sx, 0.05, sz), mi)
        bm_box(bm, (x, y - 0.09, z), (0.05, 0.02, sz), 6)
        bm_box(bm, (x, y - 0.09, z), (sx, 0.02, 0.05), 6)
    else:
        sgn = -1 if facing == "left" else 1
        bm_box(bm, (x + sgn * 0.03, y, z), (0.05, sx + 0.16, sz + 0.16), 6)
        bm_box(bm, (x + sgn * 0.06, y, z), (0.05, sx, sz), mi)
        bm_box(bm, (x + sgn * 0.09, y, z), (0.02, 0.05, sz), 6)
        bm_box(bm, (x + sgn * 0.09, y, z), (0.02, sx, 0.05), 6)

def house(name, x, y, w, d, Hw, rh, rot, wall):
    z0 = ground_min(x, y, w, d, rot) - 0.05
    M = Matrix.Translation((x, y, z0)) @ Matrix.Rotation(math.radians(rot), 4, "Z")
    OBSTACLES.append((x, y, max(w, d) * 0.75 + 0.8))
    bm = bmesh.new()
    zf = 0.4
    bm_box(bm, (0, 0, (zf - 0.6) / 2), (w + 0.15, d + 0.15, zf + 0.6), 7)
    bm_box(bm, (0, 0, zf + Hw / 2), (w, d, Hw), 0)
    for s in (-1, 1):
        bm_tri(bm, [(s * w / 2, -d / 2, zf + Hw), (s * w / 2, d / 2, zf + Hw), (s * w / 2, 0, zf + Hw + rh)], 0)
    roof(bm, w, d, zf + Hw, rh)
    cx, cy = w * 0.22, d * 0.2
    bm_box(bm, (cx, cy, zf + Hw + rh * 0.55), (0.6, 0.6, rh * 1.3), 3)
    bm_box(bm, (cx, cy, zf + Hw + rh * 1.2 + 0.08), (0.7, 0.7, 0.16), 2)
    lights = []
    nwin = max(2, int(w / 1.5))
    for i in range(nwin):
        wx = -w / 2 + w * (i + 0.5) / nwin
        if i == nwin // 2:
            bm_box(bm, (wx, -d / 2 - 0.04, zf + 0.85), (0.9, 0.08, 1.7), 8)
            continue
        lit = random.random() < 0.75
        window(bm, wx, -d / 2, zf + Hw * 0.55, "front", lit)
        if lit:
            lights.append(((wx, -d / 2 - 0.35, zf + Hw * 0.55), (0, -1, 0)))
    for s, side in ((-1, "left"), (1, "right")):
        lit = random.random() < 0.6
        window(bm, s * w / 2, 0, zf + Hw * 0.55, side, lit)
        if lit:
            lights.append(((s * (w / 2 + 0.35), 0, zf + Hw * 0.55), (s, 0, 0)))
    mats = [wall, MAT["roof"], MAT["snow"], MAT["brick"], MAT["glow"], MAT["glass_dark"], MAT["frame"], MAT["stone"], MAT["door"]]
    ob = mesh_obj(name, bm, mats, M=M, bevel=0.025)
    R3 = M.to_3x3()
    for k, (p, dvec) in enumerate(lights):
        add_light(f"{name}_Fensterlicht_{k}", "AREA", M @ Vector(p), 18.0, (1.0, 0.62, 0.3), size=0.8,
                  direction=R3 @ Vector(dvec))
    return ob

def cutaway_house(x, y, w, d, Hw, rh, rot):
    z0 = ground_min(x, y, w, d, rot) - 0.05
    M = Matrix.Translation((x, y, z0)) @ Matrix.Rotation(math.radians(rot), 4, "Z")
    OBSTACLES.append((x, y, max(w, d) * 0.75 + 1.0))
    bm = bmesh.new()
    zf, t = 0.45, 0.25
    # 0-8 wie normale Häuser, 9 Dielen,10 Tapete,11 Glut,12 Ruß,13 Teppich,14 Sessel,15 Sims
    bm_box(bm, (0, 0, (zf - 0.65) / 2), (w + 0.15, d + 0.15, zf + 0.6), 7)
    bm_box(bm, (0, 0, zf - 0.06), (w - 0.02, d - 0.02, 0.12), 9)
    bm_box(bm, (0, d / 2 - t / 2, zf + Hw / 2), (w, t, Hw), 0)
    for s in (-1, 1):
        bm_box(bm, (s * (w / 2 - t / 2), 0, zf + Hw / 2), (t, d, Hw), 0)
        bm_tri(bm, [(s * w / 2, -d / 2, zf + Hw), (s * w / 2, d / 2, zf + Hw), (s * w / 2, 0, zf + Hw + rh)], 0)
        xi = s * (w / 2 - t - 0.03)
        bm_tri(bm, [(xi, -d / 2, zf + Hw), (xi, d / 2 - t, zf + Hw), (xi, 0, zf + Hw + rh)], 10)
        bm_box(bm, (s * (w / 2 - t - 0.02), -t / 2, zf + Hw / 2), (0.04, d - t, Hw), 10)
    bm_box(bm, (0, d / 2 - t - 0.02, zf + Hw / 2), (w - 2 * t, 0.04, Hw), 10)
    roof(bm, w, d, zf + Hw, rh, front=False, back=True, mi_roof=1, mi_snow=2)
    bm_box(bm, (0, 0, zf + Hw + rh - 0.12), (w + 0.6, 0.24, 0.24), 15)   # Firstbalken im Schnitt
    # Kamin
    cx = w * 0.12
    by = d / 2 - t - 0.45
    bm_box(bm, (cx, by, zf + (Hw + 0.9) / 2), (1.6, 0.9, Hw + 0.9), 3)
    bm_box(bm, (cx, d / 2 - 0.55, zf + Hw + rh * 0.5 + 0.6), (1.0, 0.8, rh + 1.4), 3)
    bm_box(bm, (cx, d / 2 - 0.55, zf + Hw + rh + 1.35), (1.15, 0.95, 0.16), 2)
    bm_box(bm, (cx, by - 0.46, zf + 0.45), (0.95, 0.04, 0.8), 12)
    bm_box(bm, (cx, by - 0.5, zf + 0.12), (0.6, 0.05, 0.1), 11)
    bm_box(bm, (cx, by - 0.5, zf + 1.05), (1.9, 0.38, 0.1), 15)
    for sx in (-0.45, 0.45):
        bm_box(bm, (cx + sx, by - 0.68, zf + 0.82), (0.16, 0.05, 0.36), 13)
    # Stube
    bm_box(bm, (0.3, -0.4, zf + 0.012), (2.6, 1.8, 0.025), 13)
    ax, ay = w / 2 - 1.15, -0.5
    bm_box(bm, (ax, ay, zf + 0.25), (0.9, 0.85, 0.45), 14)
    bm_box(bm, (ax + 0.35, ay, zf + 0.75), (0.2, 0.85, 0.75), 14)
    for s in (-1, 1):
        bm_box(bm, (ax, ay + s * 0.42, zf + 0.5), (0.9, 0.14, 0.35), 14)
    # Fenster in den Giebelwänden
    for s, side in ((-1, "left"), (1, "right")):
        window(bm, s * w / 2, 0.6, zf + Hw * 0.55, side, True)
    mats = [MAT["falu"], MAT["roof"], MAT["snow"], MAT["brick"], MAT["glow"], MAT["glass_dark"], MAT["frame"], MAT["stone"],
            MAT["door"], MAT["floor"], MAT["wallpaper"], MAT["ember"], MAT["dark"], MAT["rug"], MAT["armchair"], MAT["mantel"]]
    ob = mesh_obj("Stubenhaus_Schnitt", bm, mats, M=M, bevel=0.02)

    # Weihnachtsbaum + Geschenke
    tx, ty = -w / 2 + 1.25, d / 2 - 1.25
    me, tiers = TREE_PROTOS[2]
    bm = bmesh.new()
    me2 = bpy.data.meshes.new("tmp")
    tree_bm = bmesh.new()
    tree_bm.from_mesh(me)
    tree_bm.to_mesh(me2)
    tree_bm.free()
    tree = bpy.data.objects.new("Stubenbaum", me2)
    me2.materials.clear()
    for m in (MAT["needles"], MAT["bark"], MAT["needles"]):
        me2.materials.append(m)
    scene.collection.objects.link(tree)
    tree.matrix_world = M @ Matrix.Translation((tx, ty, zf)) @ Matrix.Diagonal((2.6, 2.6, 2.6, 1))
    decorate_tree(bm, (tx, ty, zf), 2.6, tiers, 45, 26, 5, 0, 1, 2, 3)
    pal = [4, 5, 6, 7]
    rnd = random.Random(9)
    for k in range(7):
        a = rnd.uniform(0, 6.28)
        r = rnd.uniform(0.55, 1.0)
        sz = rnd.uniform(0.22, 0.42)
        bm_box(bm, (tx + r * math.cos(a), ty + r * math.sin(a) * 0.7, zf + sz / 2),
               (sz, sz * rnd.uniform(0.8, 1.3), sz), rnd.choice(pal), R=Matrix.Rotation(rnd.uniform(0, 1), 3, "Z"))
    mesh_obj("Baumschmuck_Geschenke", bm,
             [MAT["bulb"], MAT["bauble_r"], MAT["bauble_y"], MAT["star"],
              MAT["present_r"], MAT["present_g"], MAT["present_y"], MAT["present_b"]], M=M)
    add_light("Stube_Licht", "POINT", M @ Vector((0.2, -0.3, zf + Hw - 0.5)), 140.0, (1.0, 0.66, 0.38), size=0.3)
    add_light("Kaminglut", "POINT", M @ Vector((cx, by - 0.9, zf + 0.35)), 25.0, (1.0, 0.4, 0.1), size=0.2)
    add_light("Baumlicht", "POINT", M @ Vector((tx, ty, zf + 1.3)), 20.0, (1.0, 0.75, 0.45), size=0.5)
    R3 = M.to_3x3()
    for s in (-1, 1):
        add_light(f"Stube_Fenster_{s}", "AREA", M @ Vector((s * (w / 2 + 0.35), 0.6, zf + Hw * 0.55)), 18.0,
                  (1.0, 0.62, 0.3), size=0.8, direction=R3 @ Vector((s, 0, 0)))
    return ob

# ---------------------------------------------------------------- Kamera
CAM_LOC = Vector((0.0, -47.0, 16.5))
CAM_TGT = Vector((0.0, 0.5, 4.8))
cam_data = bpy.data.cameras.new("Kamera")
cam_data.lens = 32
cam_data.clip_end = 500
cam = bpy.data.objects.new("Kamera", cam_data)
scene.collection.objects.link(cam)
cam.location = CAM_LOC
cam.rotation_euler = (CAM_TGT - CAM_LOC).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

# ---------------------------------------------------------------- Aufbau
showcase = build_showcase()
terrain = build_terrain()
sky = make_sky(os.path.join(ROOT, "konzept", "tex", "himmel_v1.exr"))
backdrop = build_backdrop(sky)

cutaway = cutaway_house(6.5, -4.5, 7.0, 5.0, 3.0, 2.6, 0)
HOUSES = [
    (-3.0, 3.5, 5.0, 4.0, 3.0, 2.4, 8, "falu"),
    (3.5, 5.8, 4.5, 4.0, 2.8, 2.2, -12, "ochre"),
    (-8.5, 1.5, 4.2, 3.6, 2.6, 2.1, 22, "plaster"),
    (11.0, 3.0, 5.0, 4.0, 3.0, 2.4, -25, "darkwood"),
    (-5.5, 8.5, 4.0, 3.5, 2.6, 2.0, 5, "falu"),
    (14.2, -3.2, 4.0, 3.4, 2.6, 2.0, -55, "ochre"),
    (8.5, 9.5, 4.5, 3.8, 2.8, 2.2, -10, "plaster"),
    (-13.0, 6.5, 4.0, 3.4, 2.6, 2.0, 35, "darkwood"),
]
for i, (x, y, w, d, Hw, rh, rot, wall) in enumerate(HOUSES):
    house(f"Haus_{i + 1}", x, y, w, d, Hw, rh, rot, MAT[wall])

# Dorfbaum
SQ = (-1.5, -1.8)
sq_tree = place_tree("Dorfbaum", SQ[0], SQ[1], 4.6, rot=0.3)
OBSTACLES.append((SQ[0], SQ[1], 1.8))
bm = bmesh.new()
_, tiers = TREE_PROTOS[[p[0] for p in TREE_PROTOS].index(sq_tree.data)]
decorate_tree(bm, (SQ[0], SQ[1], H(*SQ) - 0.15), 4.6, tiers, 90, 0, 21, 0, 1, 2, 3, out=1.1)
mesh_obj("Dorfbaum_Lichter", bm, [MAT["bulb"], MAT["bauble_r"], MAT["bauble_y"], MAT["star"]])
add_light("Dorfbaum_Schein", "POINT", (SQ[0], SQ[1] - 0.8, H(*SQ) + 1.5), 60.0, (1.0, 0.72, 0.4), size=1.0)

# Laternen
for k, (lx, ly) in enumerate(((1.8, -2.6), (-5.2, -0.6), (2.4, 1.6), (-0.5, 5.6))):
    gz = H(lx, ly)
    bm = bmesh.new()
    bm_cone(bm, (lx, ly, gz + 1.3), 0.06, 0.05, 2.6, 0, seg=8)
    bm_box(bm, (lx, ly, gz + 2.75), (0.26, 0.26, 0.36), 1)
    bm_cone(bm, (lx, ly, gz + 3.03), 0.24, 0.0, 0.22, 0, seg=4, smooth=False)
    mesh_obj(f"Laterne_{k}", bm, [MAT["steel"], MAT["lamp"]])
    add_light(f"Laterne_{k}_Licht", "POINT", (lx, ly, gz + 2.75), 40.0, (1.0, 0.68, 0.35), size=0.12)
    OBSTACLES.append((lx, ly, 0.8))

# ---------------------------------------------------------------- Schlitten-Gespann
SLEIGH_LOC = Vector((-4.0, -1.0, 13.0))
M_SLEIGH = (Matrix.Translation(SLEIGH_LOC) @ Matrix.Rotation(math.radians(-90), 4, "Z")
            @ Matrix.Rotation(math.radians(-13), 4, "X") @ Matrix.Rotation(math.radians(11), 4, "Y"))

def build_team():
    bm = bmesh.new()
    # 0 Lack,1 Gold,2 Samt,3 Fell weiß,4 Haut,5 Sack,6 Rentierfell,7 Geweih,8 Geschenke rot,9 Geschenke grün,10 Ruß
    bm_box(bm, (0, 0, 0), (1.3, 2.2, 0.7), 0)
    bm_box(bm, (0, -1.0, 0.55), (1.3, 0.3, 0.9), 0)
    bm_box(bm, (0, 1.0, 0.25), (1.3, 0.3, 0.45), 0)
    for s in (-1, 1):
        bm_box(bm, (s * 0.66, 0, 0.36), (0.05, 2.2, 0.06), 1)
        pts = [(s * 0.55, -1.35, -0.62), (s * 0.55, 1.2, -0.62), (s * 0.55, 1.62, -0.45), (s * 0.55, 1.72, -0.15), (s * 0.55, 1.55, 0.05)]
        for a, b in zip(pts, pts[1:]):
            bm_cyl_between(bm, a, b, 0.045, 1)
        for yy in (-0.8, 0.0, 0.8):
            bm_cyl_between(bm, (s * 0.55, yy, -0.62), (s * 0.55, yy, -0.33), 0.03, 1)
    # Weihnachtsmann
    bm_sphere(bm, (0, -0.35, 0.7), (0.42, 0.38, 0.5), 2)
    bm_box(bm, (0, -0.35, 0.55), (0.86, 0.78, 0.08), 10)
    bm_sphere(bm, (0, -0.3, 1.32), 0.2, 4)
    bm_sphere(bm, (0, -0.13, 1.2), (0.2, 0.12, 0.24), 3)
    bm_cone(bm, (0, -0.36, 1.62), 0.21, 0.0, 0.45, 2, R=Matrix.Rotation(math.radians(-25), 3, "X"))
    bm_sphere(bm, (0, -0.5, 1.82), 0.07, 3)
    bm_cone(bm, (0, -0.33, 1.45), 0.23, 0.23, 0.08, 3)
    for s in (-1, 1):
        bm_cyl_between(bm, (s * 0.38, -0.3, 0.95), (s * 0.3, 0.35, 0.75), 0.09, 2)
        bm_sphere(bm, (s * 0.3, 0.4, 0.75), 0.07, 3)
    bm_sphere(bm, (0, -1.25, 1.05), (0.45, 0.38, 0.5), 5)
    bm_box(bm, (0.3, 0.6, 0.45), (0.3, 0.3, 0.3), 8)
    bm_box(bm, (-0.25, 0.55, 0.42), (0.28, 0.25, 0.25), 9)
    # Rentiere (2 Paare)
    for k, (ry, rz) in enumerate(((3.1, 0.35), (5.4, 0.6))):
        for s in (-1, 1):
            rx = s * 0.55
            F = Matrix.Translation((rx, ry, rz))
            bm_sphere(bm, (0, 0, 0), (0.3, 0.72, 0.34), 6, F=F)
            bm_cyl_between(bm, (0, 0.5, 0.15), (0, 0.82, 0.62), 0.14, 6, F=F)
            bm_sphere(bm, (0, 1.0, 0.7), (0.13, 0.26, 0.14), 6, R=Matrix.Rotation(math.radians(-25), 3, "X"), F=F)
            for e in (-1, 1):
                base = Vector((e * 0.08, 0.92, 0.82))
                tip = base + Vector((e * 0.25, -0.1, 0.4))
                bm_cyl_between(bm, base, tip, 0.022, 7, F=F)
                bm_cyl_between(bm, base + (tip - base) * 0.45, base + (tip - base) * 0.45 + Vector((e * 0.02, 0.18, 0.15)), 0.016, 7, F=F)
                bm_cyl_between(bm, tip, tip + Vector((e * 0.05, -0.15, 0.12)), 0.014, 7, F=F)
            for lx, ly, ang in ((-0.15, 0.45, 55), (0.15, 0.45, 40), (-0.15, -0.45, -50), (0.15, -0.45, -62)):
                a = math.radians(ang)
                p1 = Vector((lx, ly, -0.15))
                p2 = p1 + Vector((0, math.sin(a) * 0.75, -math.cos(a) * 0.75))
                bm_cyl_between(bm, p1, p2, 0.045, 6, F=F)
            bm_sphere(bm, (0, -0.72, 0.12), 0.08, 3, F=F)
            bm_cyl_between(bm, (0, 0.6, 0.1), (-rx, 1.15 - ry, 0.5 - rz), 0.012, 1, F=F)
    return mesh_obj("Schlittengespann", bm,
                    [MAT["lacquer"], MAT["gold"], MAT["velvet"], MAT["fur_white"], MAT["skin"], MAT["sack"],
                     MAT["fur_deer"], MAT["antler"], MAT["present_r"], MAT["present_g"], MAT["dark"]], M=M_SLEIGH, bevel=0.015)

team = build_team()
IMPACT = M_SLEIGH @ Vector((0, -1.3, 0.35))

# Schneeflocken-Explosion hinter dem Schlitten
bm = bmesh.new()
bdir = (M_SLEIGH.to_3x3() @ Vector((0, -1, 0.15))).normalized()
side = bdir.cross(Vector((0, 0, 1))).normalized()
upv = side.cross(bdir).normalized()
for k in range(900):
    dist = abs(random.gauss(0, 1)) * 2.8 + 0.15
    spread = 0.15 + 0.38 * dist
    p = IMPACT + bdir * dist + side * random.gauss(0, spread) + upv * random.gauss(0, spread) - Vector((0, 0, 0.06 * dist * dist))
    bm_ico(bm, p, random.uniform(0.025, 0.075), 0)
for k in range(18):
    p = IMPACT + bdir * random.uniform(0.1, 0.9) + side * random.gauss(0, 0.3) + upv * random.gauss(0, 0.3)
    bm_sphere(bm, p, random.uniform(0.18, 0.5), 0, seg=12, rings=8)
mesh_obj("Schneeflocken_Treffer", bm, [MAT["snow_glow"]])
add_light("Treffer_Schein", "POINT", IMPACT + bdir * 0.8, 8.0, (0.8, 0.88, 1.0), size=0.8)

# ---------------------------------------------------------------- Flak mit Muffel
def build_flak():
    gx, gy = FLAK
    gz = H(gx, gy)
    OBSTACLES.append((gx, gy, 3.8))
    piv = Vector((gx, gy, gz + 1.45))
    dv = IMPACT - piv
    yaw = math.atan2(-dv.x, dv.y)
    pitch = math.atan2(dv.z, math.hypot(dv.x, dv.y))
    Fy = Matrix.Translation((gx, gy, gz)) @ Matrix.Rotation(yaw, 4, "Z")
    Fb = Matrix.Translation(piv) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(pitch, 4, "X")
    bm = bmesh.new()
    # 0 oliv, 1 stahl, 2 sandsack, 3 fell grün, 4 augen, 5 mütze
    bm_cone(bm, (0, 0, 0.12), 0.95, 0.95, 0.25, 0, F=Fy, seg=20)
    for a in (0, 90):
        bm_box(bm, (0, 0, 0.1), (4.0, 0.28, 0.18), 0, R=Matrix.Rotation(math.radians(a + 45), 3, "Z"), F=Fy)
    for a in (45, 135, 225, 315):
        r = math.radians(a)
        bm_cone(bm, (1.9 * math.cos(r), 1.9 * math.sin(r), 0.05), 0.25, 0.25, 0.1, 1, F=Fy, seg=10)
    bm_cone(bm, (0, 0, 0.65), 0.45, 0.33, 0.9, 0, F=Fy, seg=16)
    bm_cone(bm, (0, 0, 1.12), 0.78, 0.78, 0.14, 0, F=Fy, seg=24)
    for s in (-1, 1):
        bm_box(bm, (s * 0.55, 0, 1.33), (0.12, 0.55, 0.45), 0, F=Fy)
    bm_box(bm, (-0.85, -0.6, 1.0), (0.48, 0.48, 0.08), 1, F=Fy)
    bm_cyl_between(bm, (-0.85, -0.6, 0.95), (-0.5, -0.3, 0.6), 0.04, 1, F=Fy)
    # Rohre
    bm_box(bm, (0, 0.2, 0), (0.78, 1.5, 0.42), 0, F=Fb)
    for s in (-1, 1):
        bm_cyl_between(bm, (s * 0.22, 0.3, 0.02), (s * 0.22, 1.7, 0.02), 0.1, 0, F=Fb)
        bm_cyl_between(bm, (s * 0.22, 1.7, 0.02), (s * 0.22, 3.7, 0.02), 0.065, 1, F=Fb)
        bm_cyl_between(bm, (s * 0.22, 3.7, 0.02), (s * 0.22, 4.0, 0.02), 0.11, 1, F=Fb)
        bm_box(bm, (s * 0.22, 0.15, 0.38), (0.17, 0.5, 0.34), 0, F=Fb)
    # Ringvisier mit Fadenkreuz
    sight = Vector((-0.52, 1.25, 0.42))
    bm_cyl_between(bm, (-0.3, 1.25, 0.1), sight - Vector((0, 0, 0.3)), 0.02, 1, F=Fb)
    Rr = Matrix.Rotation(math.pi / 2, 3, "X")
    bm_ring(bm, sight, 0.3, 0.014, 1, R=Rr, F=Fb)
    bm_ring(bm, sight, 0.15, 0.01, 1, R=Rr, F=Fb)
    bm_cyl_between(bm, sight - Vector((0.3, 0, 0)), sight + Vector((0.3, 0, 0)), 0.008, 1, F=Fb)
    bm_cyl_between(bm, sight - Vector((0, 0, 0.3)), sight + Vector((0, 0, 0.3)), 0.008, 1, F=Fb)
    bm_cyl_between(bm, (-0.52, 0.2, 0.42), (-0.52, 0.32, 0.42), 0.035, 1, F=Fb)
    # Sandsäcke
    for layer in range(2):
        for k in range(16):
            a = 2 * math.pi * (k + 0.5 * layer) / 16
            px, py = gx + 2.35 * math.cos(a), gy + 2.35 * math.sin(a)
            if math.sin(a - yaw - math.pi / 2) > 0.85:
                continue
            bm_sphere(bm, (px, py, H(px, py) + 0.12 + layer * 0.22), (0.42, 0.22, 0.14), 2,
                      R=Matrix.Rotation(a + math.pi / 2, 3, "Z"), seg=12, rings=8)
    # Der grüne Muffel (Platzhalter-Figur)
    bm_sphere(bm, (-0.85, -0.55, 1.5), (0.33, 0.3, 0.46), 3, F=Fy)
    bm_sphere(bm, (-0.78, -0.42, 2.08), (0.24, 0.24, 0.27), 3, F=Fy)
    for e in (-1, 1):
        bm_sphere(bm, (-0.78 + e * 0.09, -0.2, 2.12), 0.045, 4, F=Fy)
    bm_sphere(bm, (-0.78, -0.45, 2.26), (0.25, 0.25, 0.14), 5, F=Fy)
    for s in (-1, 1):
        sh = Fy @ Vector((-0.85 + s * 0.3, -0.45, 1.75))
        hd = Fb @ Vector((-0.45 + s * 0.12, 0.25, -0.05))
        bm_cyl_between(bm, sh, hd, 0.08, 3)
    mesh_obj("Flak_mit_Muffel", bm, [MAT["flak"], MAT["steel"], MAT["burlap"], MAT["fur_green"], MAT["eye_yellow"], MAT["beanie"]],
             bevel=0.01)
    return Fb @ Vector((-0.22, 4.0, 0.02))

MUZZLE = build_flak()

# Schneeball-Flugbahn
bm = bmesh.new()
up = Vector((0, 0, 1))
def path(t):
    return MUZZLE.lerp(IMPACT, t) + up * (1.2 * 4 * t * (1 - t))
for k in range(260):
    t = random.uniform(0.04, 0.97)
    j = 0.04 + 0.1 * t
    bm_ico(bm, path(t) + Vector((random.gauss(0, j), random.gauss(0, j), random.gauss(0, j))), random.uniform(0.015, 0.035), 0)
bm_sphere(bm, path(0.55), 0.17, 0)
for k in range(7):
    bm_sphere(bm, MUZZLE + Vector((random.gauss(0, 0.15), random.gauss(0, 0.15), random.gauss(0, 0.15))), random.uniform(0.08, 0.2), 0, seg=10, rings=6)
mesh_obj("Schneeball_Bahn", bm, [MAT["snow_glow"]])

# ---------------------------------------------------------------- Elfen-Pannenhilfe (wartet schon)
TOW = (12.3, -9.6)
def build_tow():
    gz = H(*TOW)
    F = Matrix.Translation((TOW[0], TOW[1], gz)) @ Matrix.Rotation(math.radians(-20), 4, "Z")
    OBSTACLES.append((TOW[0], TOW[1], 2.5))
    bm = bmesh.new()
    for s in (-1, 1):
        bm_box(bm, (s * 0.6, 0, 0.12), (0.08, 3.0, 0.08), 1, F=F)
        bm_cyl_between(bm, (s * 0.6, 1.5, 0.12), (s * 0.6, 1.75, 0.45), 0.04, 1, F=F)
        for yy in (-1.0, 0.0, 1.0):
            bm_cyl_between(bm, (s * 0.6, yy, 0.12), (s * 0.6, yy, 0.45), 0.03, 1, F=F)
    bm_box(bm, (0, 0, 0.55), (1.35, 2.9, 0.22), 0, F=F)
    bm_box(bm, (0, 0.85, 1.12), (1.25, 1.05, 0.95), 0, F=F)
    bm_box(bm, (0, 1.38, 1.25), (1.0, 0.04, 0.45), 2, F=F)
    bm_cyl_between(bm, (0, -0.2, 0.7), (0, -1.6, 1.7), 0.06, 1, F=F)
    bm_cyl_between(bm, (0, -1.6, 1.7), (0, -1.8, 1.0), 0.02, 1, F=F)
    bm_sphere(bm, (0, 0.85, 1.7), 0.13, 3, F=F)
    mesh_obj("Elfen_Pannenhilfe", bm, [MAT["yellow"], MAT["steel"], MAT["glass_dark"], MAT["beacon"]], bevel=0.03)
    add_light("Rundumleuchte", "POINT", F @ Vector((0, 0.85, 1.85)), 15.0, (1.0, 0.45, 0.0), size=0.1)
build_tow()

# ---------------------------------------------------------------- Easter Egg: Papierschiffchen im Eis + Boje
def build_easter_egg():
    gz = 0.42
    bm = bmesh.new()
    bm_cone(bm, (0, 0, gz + 0.02), 2.3, 2.3, 0.04, 0, seg=40, smooth=False,
            F=Matrix.Translation((POND[0], POND[1], 0)) @ Matrix.Diagonal((1, 1 / 1.4, 1, 1)))
    mesh_obj("Teich_Eis", bm, [MAT["ice"]])
    bm = bmesh.new()
    F = Matrix.Translation((POND[0] + 0.4, POND[1] + 0.1, gz + 0.04)) @ Matrix.Rotation(math.radians(25), 4, "Z") @ Matrix.Rotation(math.radians(8), 4, "Y")
    hull = [(-0.42, 0, 0.18), (0.42, 0, 0.18), (0.25, 0, 0.0), (-0.25, 0, 0.0)]
    for dy in (-0.07, 0.07):
        bm_tri(bm, [F @ Vector((x, dy, z)) for x, _, z in hull[:3]], 0)
        bm_tri(bm, [F @ Vector((x, dy, z)) for x, _, z in (hull[0], hull[2], hull[3])], 0)
    bm_tri(bm, [F @ Vector(p) for p in ((-0.22, 0, 0.18), (0.22, 0, 0.18), (0.0, 0, 0.55))], 0)
    bm_cone(bm, F @ Vector((0.0, 0, 0.65)), 0.008, 0.008, 0.2, 2)
    bm_tri(bm, [F @ Vector(p) for p in ((0.0, 0, 0.75), (0.13, 0, 0.71), (0.0, 0, 0.66))], 1)
    B = Matrix.Translation((POND[0] - 1.1, POND[1] - 0.4, gz))
    bm_cone(bm, (0, 0, 0.2), 0.16, 0.16, 0.4, 1, F=B, seg=16)
    bm_cone(bm, (0, 0, 0.42), 0.16, 0.16, 0.08, 3, F=B, seg=16)
    bm_cone(bm, (0, 0, 0.6), 0.1, 0.0, 0.3, 1, F=B, seg=16)
    bm_cyl_between(bm, (0, 0, 0.7), (0, 0, 0.95), 0.012, 2, F=B)
    bm_sphere(bm, (0, 0, 0.98), 0.04, 4, F=B)
    mesh_obj("EasterEgg_Papierboot_Boje", bm, [MAT["paper"], MAT["buoy_red"], MAT["steel"], MAT["buoy_white"], MAT["lamp"]])
    OBSTACLES.append((POND[0], POND[1], 2.8))
build_easter_egg()

# ---------------------------------------------------------------- Wald
placed = []
for i in range(9000):
    x = random.uniform(-19.5, 19.5)
    y = random.uniform(-13.6, 13.6)
    if math.hypot(x, y - CY_BD) > R_BD - 0.8 and y > CY_BD:
        continue
    if math.hypot(x - VC[0], (y - VC[1]) * 1.1) < 10.5:
        continue
    if any(math.hypot(x - ox, y - oy) < r for ox, oy, r in OBSTACLES):
        continue
    if y < -10.5 and abs(x) < 12:
        continue
    if y < FLAK[1] + 3.5 and abs(x - FLAK[0]) < 5.0:
        continue
    pref = 0.25 + 0.75 * sm(-4, 10, y) + 0.4 * sm(13, 18, abs(x))
    if random.random() > pref:
        continue
    s = random.uniform(2.4, 4.6) * (1.0 + 0.35 * sm(0, 14, y))
    if any(math.hypot(x - px, y - py) < 0.2 * (s + ps) for px, py, ps in placed):
        continue
    placed.append((x, y, s))
    place_tree(f"Tanne_{len(placed):03d}", x, y, s)
print("Bäume:", len(placed))

# ---------------------------------------------------------------- Mond mit eigener Sonne (Light Linking)
moon_pos = Vector((19.3 * math.sin(math.radians(MOON_PHI)), CY_BD + 19.3 * math.cos(math.radians(MOON_PHI)), MOON_Z))
bm = bmesh.new()
bm_sphere(bm, (0, 0, 0), MOON_R, 0, seg=48, rings=24)
moon = mesh_obj("Mond", bm, [mat_moon()], M=Matrix.Translation(moon_pos))
ll_moon = bpy.data.collections.new("LL_Mond")
ll_moon.objects.link(moon)

d = (moon_pos - CAM_LOC).normalized()
zen = Vector((0, 0, 1))
up_s = (zen - d * zen.dot(d)).normalized()
left = -d.cross(up_s)
th = math.radians(MOON_LIMB_FROM_ZENITH)
e = (math.cos(th) * up_s + math.sin(th) * left).normalized()
i_phase = math.acos(2 * MOON_ILLUM - 1)
s_dir = (math.cos(i_phase) * (-d) + math.sin(i_phase) * e).normalized()
moon_sun = add_light("Mond_Sonne", "SUN", moon_pos, 22.0, (1.0, 0.97, 0.92), size=math.radians(0.5), direction=-s_dir)
moon_sun.light_linking.receiver_collection = ll_moon
moon_sun.light_linking.blocker_collection = ll_moon   # nur der Mond selbst wirft Schatten für diese Lampe

# Mondlicht auf der Szene
ldir = (moon_pos - Vector((0, 0, 1))).normalized()
add_light("Mondlicht", "SUN", moon_pos, 1.1, (0.62, 0.75, 1.0), size=math.radians(1.5), direction=-ldir)

# Museumslicht nur auf Sockel und Schild
ll_case = bpy.data.collections.new("LL_Vitrine")
for o in showcase + [backdrop[1]]:
    ll_case.objects.link(o)
mus = add_light("Museumslicht", "AREA", (0, -34, 12), 2500.0, (1.0, 0.86, 0.7), size=14.0, size_y=4.0,
                direction=(Vector((0, -15, -1.5)) - Vector((0, -34, 12))))
mus.light_linking.receiver_collection = ll_case

# Dorf- und Szenenlichter sollen den Mond nicht anstrahlen
ll_no_moon = bpy.data.collections.new("LL_ohne_Mond")
ll_no_moon.objects.link(moon)
try:
    ll_no_moon.collection_objects[0].light_linking.link_state = "EXCLUDE"
except Exception as ex:
    print("Light-Linking EXCLUDE fehlgeschlagen:", ex)
for o in scene.objects:
    if o.type == "LIGHT" and o.name not in ("Mond_Sonne", "Museumslicht"):
        o.light_linking.receiver_collection = ll_no_moon

# ---------------------------------------------------------------- Welt und Render
world = bpy.data.worlds.new("Raum")
scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
if bg is None:
    world.node_tree.nodes.clear()
    bg = world.node_tree.nodes.new("ShaderNodeBackground")
    wo = world.node_tree.nodes.new("ShaderNodeOutputWorld")
    world.node_tree.links.new(bg.outputs[0], wo.inputs[0])
bg.inputs["Color"].default_value = (0.004, 0.004, 0.005, 1)
bg.inputs["Strength"].default_value = 1.0

scene.render.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    use = False
    for dev in prefs.devices:
        dev.use = dev.type == "CUDA" and "1080" in dev.name
        use = use or dev.use
    if use:
        scene.cycles.device = "GPU"
    print("Geräte:", [(dv.name, dv.type, dv.use) for dv in prefs.devices])
except Exception as ex:
    print("GPU-Setup fehlgeschlagen, CPU:", ex)
scene.cycles.samples = SAMPLES
scene.cycles.use_adaptive_sampling = True
scene.cycles.use_denoising = True
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = RES
scene.view_settings.exposure = EXPOSURE
try:
    scene.view_settings.view_transform = "AgX"
except TypeError:
    pass
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = OUT

if CAMMODE == "stube":
    cam.data.lens = 38
    cam.location = (3.2, -15.5, 5.2)
    cam.rotation_euler = (Vector((6.8, -3.4, 2.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
if CAMMODE == "mond":
    cam.data.lens = 600
    cam.rotation_euler = (moon_pos - CAM_LOC).to_track_quat("-Z", "Y").to_euler()
    print("Mond-Debug: d=", tuple(round(c, 3) for c in d), "e=", tuple(round(c, 3) for c in e),
          "s=", tuple(round(c, 3) for c in s_dir), "Phasenwinkel", round(math.degrees(i_phase), 1))

if SAVE_BLEND:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "konzept", "vorschlag_v1.blend"))
bpy.ops.render.render(write_still=True)
print("Gerendert:", OUT)
