# -*- coding: utf-8 -*-
"""Exportiert das Diorama als browsertaugliches GLB für die Three.js-Version (docs/modelle/diorama.glb).

Aufruf:
  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b produktion/diorama.blend --python-exit-code 1 -P produktion/export_web.py
"""
import bpy, os, sys, math, json, re
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import layout as LY

ROOT = os.path.dirname(os.path.dirname(bpy.data.filepath))
WEB = os.path.join(ROOT, "docs")
TEXOUT = os.path.join(WEB, "textur")
os.makedirs(os.path.join(WEB, "modelle"), exist_ok=True)
os.makedirs(TEXOUT, exist_ok=True)
sc = bpy.context.scene
sc.frame_set(1)


def periodic_blobs(size, sigma, seed):
    rs = np.random.RandomState(seed)
    n = rs.standard_normal((size, size))
    F = np.fft.fft2(n)
    fy = np.fft.fftfreq(size)[:, None]
    fx = np.fft.fftfreq(size)[None, :]
    F *= np.exp(-(fx ** 2 + fy ** 2) * (2 * math.pi * sigma) ** 2 / 2)
    f = np.real(np.fft.ifft2(F))
    return (f - f.mean()) / (f.std() + 1e-9)


def save_rgb(name, arr, path, fmt="PNG"):
    h, w, _ = arr.shape
    im = bpy.data.images.new(name, w, h, alpha=False)
    rgba = np.concatenate([arr, np.ones((h, w, 1))], axis=2).astype(np.float32)
    im.pixels.foreach_set(rgba.ravel())
    im.filepath_raw = path
    im.file_format = fmt
    im.save()
    return im


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


# ---------------- Tarnfleck-Textur (nahtlos)
S = 1024
base = np.ones((S, S, 3)) * np.array([0.19, 0.21, 0.11])
for col, sig, thr, seed in (((0.06, 0.10, 0.05), 22, 0.45, 1), ((0.13, 0.085, 0.045), 18, 0.7, 2)):
    m = periodic_blobs(S, sig, seed) > thr
    base[m] = col
dots = (periodic_blobs(S, 4, 3) > 1.3) & (periodic_blobs(S, 30, 4) > 0.0)
base[dots] = (0.025, 0.028, 0.02)
camo_img = save_rgb("web_tarnfleck", srgb(base), os.path.join(TEXOUT, "tarnfleck.png"))

# ---------------- Himmel als JPG (für Kulisse und Rundum-Himmel im Browser)
sky = bpy.data.images.get("Himmel")
if sky:
    w, h = sky.size
    px = np.empty(w * h * 4, dtype=np.float32)
    sky.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)[:, :, :3]
    small = px[::2, ::2]
    save_rgb("web_himmel", srgb(small * 1.0), os.path.join(TEXOUT, "himmel.jpg"), fmt="JPEG")
aur = bpy.data.images.get("Polarlicht")
if aur:
    w, h = aur.size
    px = np.empty(w * h * 4, dtype=np.float32)
    aur.pixels.foreach_get(px)
    save_rgb("web_polarlicht", srgb(px.reshape(h, w, 4)[:, :, :3]), os.path.join(TEXOUT, "polarlicht.jpg"), fmt="JPEG")

# ---------------- Nadel-Textur mit Alpha (ersetzt den prozeduralen Nadelkamm des Films)
NW, NH = 128, 64
uu = (np.arange(NW) + 0.5) / NW
vv = (np.arange(NH) + 0.5) / NH
UU, VV = np.meshgrid(uu, vv)
edge = np.abs(UU - 0.5) * 2
band = np.mod(VV + edge * 1.6, 1.0) < 0.56
alpha = np.where(((band) & (edge < 0.86)) | (edge < 0.1), 1.0, 0.0)
rgb = np.ones((NH, NW, 3)) * np.array([0.05, 0.13, 0.06]) * (0.75 + 0.6 * edge[..., None])
rgb[edge < 0.1] = (0.12, 0.08, 0.05)
nadel_img = bpy.data.images.new("web_nadeln", NW, NH, alpha=True)
nadel_img.pixels.foreach_set(np.concatenate([srgb(rgb), alpha[..., None]], axis=2).astype(np.float32).ravel())
nadel_img.filepath_raw = os.path.join(TEXOUT, "nadeln.png")
nadel_img.file_format = "PNG"
nadel_img.save()

# ---------------- Fell: Haar-Partikel lassen sich nicht exportieren, deshalb wird jede Strähne zu einem schmalen Blatt
import bmesh, random
dg = bpy.context.evaluated_depsgraph_get()
FELL = []
for o in list(bpy.data.objects):
    hair = [m for m in o.modifiers if m.type == "PARTICLE_SYSTEM" and m.particle_system.settings.type == "HAIR"]
    if not hair or o.type != "MESH":
        continue
    oe = o.evaluated_get(dg)
    rnd = random.Random(hash(o.name) & 0xFFFF)
    bm = bmesh.new()
    n_hair = 0
    for md in hair:
        pse = oe.particle_systems[md.particle_system.name]
        mde = oe.modifiers[md.name]
        stg = md.particle_system.settings
        # Am Kopf kürzer und feiner, sonst verschwindet das Gesicht unter den breiten Blättern
        kopf = o.name.endswith(("_Kopf", "_Bart"))
        w0 = 0.011 if kopf else 0.017
        kurz = 0.42 if o.name.endswith("_Kopf") else (0.7 if kopf else 1.0)
        for part in pse.particles:
            keys = [hk.co_object(oe, mde, part) for hk in part.hair_keys]
            if len(keys) < 2 or (keys[-1] - keys[0]).length < 1e-4:
                continue
            for dup in range(2 if kopf else 3):
                d = (keys[-1] - keys[0]).normalized()
                side = d.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))))
                if side.length < 1e-3:
                    continue
                side.normalize()
                jit = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * (stg.hair_length * 0.3 * kurz if dup else 0.0)
                spread = side * (w0 * rnd.uniform(-1.5, 1.5)) if dup else Vector((0, 0, 0))
                lng = rnd.uniform(0.8, 1.25) * kurz
                prev = None
                for k, kc in enumerate(keys):
                    f = k / (len(keys) - 1)
                    c = keys[0] + (kc - keys[0]) * lng + (jit * f) + spread * f
                    w = w0 * (1.0 - 0.85 * f) * 0.5
                    cur = (bm.verts.new(c - side * w), bm.verts.new(c + side * w))
                    if prev:
                        bm.faces.new((prev[0], prev[1], cur[1], cur[0]))
                    prev = cur
                n_hair += 1
    if n_hair == 0:
        bm.free()
        continue
    me = bpy.data.meshes.new(o.name + "_Haare")
    bm.to_mesh(me)
    bm.free()
    ho = bpy.data.objects.new(o.name + "_Haare", me)
    o.users_collection[0].objects.link(ho)
    ho.parent = o
    src = o.material_slots[0].material.name if o.material_slots else ""
    FELL.append((ho, "gruen" if "grün" in src else "weiss"))
    print("Fell:", o.name, n_hair, "Strähnen")

# ---------------- Aufräumen: Partikel, Kameras, Lichter, Hilfsobjekte. Animierte Requisiten bleiben.
for o in bpy.data.objects:
    for mdf in list(o.modifiers):
        if mdf.type == "PARTICLE_SYSTEM":
            o.modifiers.remove(mdf)
KEEP_FX = ("Schneeball_", "Karma_Schnee", "Stellungslaterne")
for cname in ("Effekte", "Partikelformen", "Kameras"):
    c = bpy.data.collections.get(cname)
    if c:
        for o in list(c.all_objects):
            if cname == "Effekte" and o.type == "MESH" and o.name.startswith(KEEP_FX):
                continue
            bpy.data.objects.remove(o, do_unlink=True)
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA") or o.name.startswith("Testkamera"):
        bpy.data.objects.remove(o, do_unlink=True)

# ---------------- Geschichte: alle bewegten Objekte Bild für Bild abtasten (docs/modelle/story.bin + story.json)
F0, F1, STEP = 121, 1368, 2
NO_VIS = re.compile(r"^(Himmelskulisse|Kulissenrahmen|Glashaube|Haubenprofile|Museum_)")


def web_name(n):
    return re.sub(r"[\[\]\.:/]", "", n.replace(" ", "_"))


objs = [o for o in bpy.data.objects if o.users_collection]
frames = list(range(F0, F1 + 1, STEP))
if frames[-1] != F1:
    frames.append(F1)
samples = {o.name: [] for o in objs}
hidden = {o.name: [] for o in objs}
for f in frames:
    sc.frame_set(f)
    for o in objs:
        m = o.matrix_local if o.parent else o.matrix_world
        loc, q, scl = m.decompose()
        samples[o.name].append((loc.x, loc.z, -loc.y, q.x, q.z, -q.y, q.w, scl.x, scl.z, scl.y))
        hidden[o.name].append(bool(o.hide_render))
tracks, chunks, vis = [], [], []
off = 0
for o in objs:
    a = np.array(samples[o.name], dtype=np.float32)
    # Quaternionen vorzeichenstetig machen
    for i in range(1, len(a)):
        if np.dot(a[i, 3:7], a[i - 1, 3:7]) < 0:
            a[i, 3:7] *= -1
    if np.abs(a - a[0]).max() > 1e-4:
        tracks.append(dict(name=web_name(o.name), off=off))
        chunks.append(a)
        off += a.size
    h = hidden[o.name]
    if any(h) and not NO_VIS.match(o.name):
        ranges, start = [], None
        for i, v in enumerate(h):
            if v and start is None:
                start = frames[i]
            if not v and start is not None:
                ranges.append([start, frames[i]])
                start = None
        if start is not None:
            ranges.append([start, F1 + 1])
        vis.append(dict(name=web_name(o.name), hidden=ranges))
np.concatenate([c.ravel() for c in chunks]).astype("<f4").tofile(os.path.join(WEB, "modelle", "story.bin"))


def rotq(ypr):
    yaw, pitch, roll = ypr
    return (Matrix.Rotation(math.radians(yaw), 3, "Z") @ Matrix.Rotation(math.radians(pitch), 3, "X")
            @ Matrix.Rotation(math.radians(roll), 3, "Y")).to_quaternion()


LN = 360
loop = []
for i in range(LN):
    pos, ypr = LY.loop_pose(LY.loop_length() * i / LN)
    q = rotq(ypr)
    loop += [round(v, 4) for v in (pos.x, pos.z, -pos.y, q.x, q.z, -q.y, q.w)]
story = dict(fps=24, f0=F0, f1=F1, step=STEP, n=len(frames), tracks=tracks, vis=vis,
             loop=dict(n=LN, length=round(LY.loop_length(), 3), data=loop, sA=0.0, sH=round(LY.loop_nearest((-4.0, -1.0, 13.0)), 3), sE=27.0),
             team=[web_name(n) for n in ("Gespann_Root", "Weihnachtsmann", "Geschenkesack", "Sack_Pakete")],
             marks=dict(shot=430, hit=470, crash=600, chimney=630, hearth=700, gifts=850, tow=1040, out=1150, takeoff=1225, karma=1337))
json.dump(story, open(os.path.join(WEB, "modelle", "story.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("Geschichte:", len(tracks), "Spuren,", len(vis), "Sichtbarkeiten,", round(off * 4 / 1e6, 2), "MB")

# Ausgangszustand = Beginn der Geschichte, danach Animation entfernen (der Browser setzt die Spuren selbst)
sc.frame_set(F0)
for ob in bpy.data.objects:
    if ob.animation_data:
        mb = ob.matrix_basis.copy()
        ob.animation_data_clear()
        ob.matrix_basis = mb
for nt in [m.node_tree for m in bpy.data.materials if m.node_tree] + [w.node_tree for w in bpy.data.worlds if w.node_tree]:
    if nt.animation_data:
        nt.animation_data_clear()
for ob in bpy.data.objects:
    ob.hide_render = False
    ob.hide_viewport = False

# Wald-Instanzen unter ein Empty hängen (EXT_mesh_gpu_instancing)
wald_root = bpy.data.objects.new("Wald_Instanzen", None)
sc.collection.objects.link(wald_root)
for o in list(bpy.data.objects):
    if o.name.startswith("Tanne_") and o.type == "MESH" and o.parent is None and not o.name.startswith("Tanne_Proto"):
        mw = o.matrix_world.copy()
        o.parent = wald_root
        o.matrix_world = mw

# ---------------- Materialien in einfache PBR-Materialien umbauen
def find(nt, t):
    return [n for n in nt.nodes if n.type == t]


def upstream_image(sock, depth=0):
    if not sock.is_linked or depth > 6:
        return None, None
    n = sock.links[0].from_node
    if n.type == "TEX_IMAGE":
        return n.image, None
    if n.type == "MIX" and getattr(n, "blend_type", "") == "MULTIPLY":
        img, _ = upstream_image(n.inputs["A"], depth + 1)
        fac = tuple(n.inputs["B"].default_value)[:3]
        return img, fac
    if n.type in ("NORMAL_MAP", "MATH", "BUMP"):
        for i in n.inputs:
            if i.is_linked:
                r = upstream_image(i, depth + 1)
                if r[0]:
                    return r
    return None, None


def mapping_scale(nt):
    m = find(nt, "MAPPING")
    return m[0].inputs["Scale"].default_value[0] if m else 1.0


def shrink(img, maxs=1024):
    if img is None:
        return None
    w, h = img.size
    if max(w, h) <= maxs:
        return img
    key = "web_" + img.name
    if key in bpy.data.images:
        return bpy.data.images[key]
    cp = img.copy()
    cp.name = key
    cp.scale(maxs, int(maxs * h / w))
    ext = "jpg"
    cp.filepath_raw = os.path.join(TEXOUT, "_tmp", key.replace(" ", "_") + "." + ext)
    os.makedirs(os.path.dirname(cp.filepath_raw), exist_ok=True)
    cp.file_format = "JPEG"
    cp.save()
    return cp


CONST_ONLY = ("Samt", "Teppich", "Strick", "Elfenstoff", "Fell", "Bart", "Rentierfell", "Schnee", "Schneewolke", "Geweih",
              "Tannennadeln", "Keks")
for m in list(bpy.data.materials):
    if not m.node_tree or m.users == 0:
        continue
    nt = m.node_tree
    ps = find(nt, "BSDF_PRINCIPLED")
    info = dict(base=tuple(m.diffuse_color)[:3], rough=0.6, metal=0.0, emit=(0, 0, 0), es=0.0, alpha=1.0,
                img=None, fac=None, rimg=None, nimg=None, nstr=1.0, scale=mapping_scale(nt))
    if ps:
        p = ps[0]
        if not p.inputs["Base Color"].is_linked:
            info["base"] = tuple(p.inputs["Base Color"].default_value)[:3]
        info["img"], info["fac"] = upstream_image(p.inputs["Base Color"])
        if p.inputs["Roughness"].is_linked:
            info["rimg"], _ = upstream_image(p.inputs["Roughness"])
        else:
            info["rough"] = p.inputs["Roughness"].default_value
        info["metal"] = p.inputs["Metallic"].default_value
        nm = find(nt, "NORMAL_MAP")
        if nm and nm[0].inputs["Color"].is_linked:
            info["nimg"] = nm[0].inputs["Color"].links[0].from_node.image
            info["nstr"] = nm[0].inputs["Strength"].default_value
        ec = p.inputs.get("Emission Color")
        if ec is not None and not ec.is_linked:
            info["emit"] = tuple(ec.default_value)[:3]
        info["es"] = p.inputs["Emission Strength"].default_value
        info["alpha"] = p.inputs["Alpha"].default_value
    special = None
    if m.name == "Tarnfleck":
        special = "camo"
    elif m.name in ("Himmelskulisse",):
        special = "sky"
    elif m.name == "Mond":
        special = "moon"
    elif m.name.startswith("Tannennadeln"):
        special = "needles"
    elif m.name == "Vitrinenglas":
        special = "glass"
    if any(m.name.startswith(k) for k in CONST_ONLY):
        info["img"] = None
        if m.name.startswith("Schnee"):
            info["base"] = (0.86, 0.89, 0.95)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(p.outputs[0], out.inputs[0])
    tc = nt.nodes.new("ShaderNodeTexCoord")

    def tex(img, noncolor=False, scale=1.0):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        if noncolor:
            img.colorspace_settings.name = "Non-Color"
        if abs(scale - 1.0) > 1e-3:
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (scale, scale, 1)
            nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
            nt.links.new(mp.outputs[0], t.inputs["Vector"])
        else:
            nt.links.new(tc.outputs["UV"], t.inputs["Vector"])
        return t
    if special == "camo":
        t = tex(camo_img, scale=1.0)
        nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
        p.inputs["Roughness"].default_value = 0.6
        p.inputs["Metallic"].default_value = 0.3
        continue
    if special == "needles":
        t = tex(nadel_img)
        nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
        rd = nt.nodes.new("ShaderNodeMath")
        rd.operation = "ROUND"
        nt.links.new(t.outputs["Alpha"], rd.inputs[0])
        nt.links.new(rd.outputs[0], p.inputs["Alpha"])
        p.inputs["Roughness"].default_value = 0.7
        for a_, v_ in (("blend_method", "CLIP"), ("use_backface_culling", False)):
            try:
                setattr(m, a_, v_)
            except Exception:
                pass
        continue
    if special == "glass":
        p.inputs["Base Color"].default_value = (0.85, 0.93, 1.0, 1)
        p.inputs["Roughness"].default_value = 0.05
        p.inputs["Alpha"].default_value = 0.08
        try:
            m.blend_method = "BLEND"
        except Exception:
            pass
        continue
    if special == "sky":
        img = bpy.data.images.get("web_himmel")
        t = tex(img)
        p.inputs["Base Color"].default_value = (0, 0, 0, 1)
        nt.links.new(t.outputs["Color"], p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = 1.0
        continue
    if special == "moon":
        mondpfad = os.path.join(ROOT, "produktion", "texturen", "mond", "lroc_color_poles_1k.jpg")
        img = bpy.data.images.load(mondpfad, check_existing=True)
        t = tex(img)
        nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
        nt.links.new(t.outputs["Color"], p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = 1.0
        continue
    if info["img"] is not None:
        img = shrink(info["img"])
        t = tex(img, scale=info["scale"])
        if info["fac"]:
            mx = nt.nodes.new("ShaderNodeMix")
            mx.data_type = "RGBA"
            mx.blend_type = "MULTIPLY"
            mx.inputs["Factor"].default_value = 1.0
            nt.links.new(t.outputs["Color"], mx.inputs["A"])
            mx.inputs["B"].default_value = (*[min(1.0, c) for c in info["fac"]], 1)
            nt.links.new(mx.outputs["Result"], p.inputs["Base Color"])
        else:
            nt.links.new(t.outputs["Color"], p.inputs["Base Color"])
    else:
        p.inputs["Base Color"].default_value = (*[min(1.0, c) for c in info["base"]], 1)
    if info["rimg"] is not None and info["img"] is not None:
        t = tex(shrink(info["rimg"]), True, info["scale"])
        nt.links.new(t.outputs["Color"], p.inputs["Roughness"])
    else:
        p.inputs["Roughness"].default_value = info["rough"]
    if info["nimg"] is not None and info["img"] is not None:
        t = tex(shrink(info["nimg"]), True, info["scale"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = info["nstr"]
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Metallic"].default_value = info["metal"]
    if info["es"] > 0 and max(info["emit"]) > 0:
        p.inputs["Emission Color"].default_value = (*info["emit"], 1)
        p.inputs["Emission Strength"].default_value = min(info["es"], 8.0)
    if info["alpha"] < 1:
        p.inputs["Alpha"].default_value = info["alpha"]

# ---------------- Fell-Materialien (beidseitig, etwas heller als der Körper wie die Haarspitzen im Film)
for key, colr in (("gruen", (0.2, 0.47, 0.08)), ("weiss", (0.9, 0.9, 0.88))):
    fm = bpy.data.materials.new("Fellhaare " + key)
    fm.use_nodes = True
    fp = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    fp.inputs["Base Color"].default_value = (*colr, 1)
    fp.inputs["Roughness"].default_value = 0.85
    fm.use_backface_culling = False
    for ho, k in FELL:
        if k == key:
            ho.data.materials.append(fm)

# ---------------- Schwere Metaball-Meshes ausdünnen
for o in bpy.data.objects:
    if o.type == "MESH" and len(o.data.polygons) > 6000 and not o.name.startswith(("Gelände", "Tanne", "Wald")) and not o.name.endswith("_Haare"):
        d = o.modifiers.new("Web_Dezimieren", "DECIMATE")
        d.ratio = max(0.15, 6000 / len(o.data.polygons))
for o in bpy.data.objects:
    for mdf in o.modifiers:
        if mdf.type == "BEVEL":
            mdf.segments = 1

out = os.path.join(WEB, "modelle", "diorama.glb")
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_apply=True, export_animations=False,
                          export_lights=False, export_cameras=False, export_draco_mesh_compression_enable=True,
                          export_draco_mesh_compression_level=6, export_gpu_instances=True, export_image_format="AUTO",
                          export_jpeg_quality=82, export_yup=True, use_visible=False)
print("GLB:", out, round(os.path.getsize(out) / 1e6, 1), "MB")
