# -*- coding: utf-8 -*-
"""Gemeinsame Werkzeuge: Mesh-Bausteine, Box-UVs, Fasen/Glättung, PBR-Materialien."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, noise

ROOT = ""
TEX = ""
MATS = {}


def init(root):
    global ROOT, TEX
    ROOT = root
    TEX = os.path.join(root, "produktion", "texturen")


# ------------------------------------------------------------------ Kollektionen
def collection(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    par = parent or bpy.context.scene.collection
    if c.name not in [ch.name for ch in par.children]:
        par.children.link(c)
    return c


# ------------------------------------------------------------------ Mathe
def sm(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def M4(R):
    if R is None:
        return Matrix.Identity(4)
    if hasattr(R, "to_matrix"):
        R = R.to_matrix()
    return R.to_4x4() if len(R) == 3 else R


def frame(F, c=(0, 0, 0), R=None, s=(1, 1, 1)):
    F = F if F is not None else Matrix.Identity(4)
    if not isinstance(s, (tuple, list, Vector)):
        s = (s, s, s)
    return F @ Matrix.Translation(c) @ M4(R) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))


def rot(x=0.0, y=0.0, z=0.0):
    """Rotation in Grad, Reihenfolge Z @ Y @ X."""
    return (Matrix.Rotation(math.radians(z), 3, "Z") @ Matrix.Rotation(math.radians(y), 3, "Y")
            @ Matrix.Rotation(math.radians(x), 3, "X"))


def look_rot(direction, up="Y", axis="Z"):
    return Vector(direction).normalized().to_track_quat(axis, up).to_matrix()


# ------------------------------------------------------------------ bmesh-Bausteine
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


def box(bm, c, s, mi=0, R=None, F=None):
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=frame(F, c, R, s))
    return finish(r["verts"], mi)


def sphere(bm, c, s, mi=0, R=None, F=None, seg=20, rings=12, smooth=True):
    r = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0, matrix=frame(F, c, R, s), calc_uvs=True)
    return finish(r["verts"], mi, smooth)


def ico(bm, c, rad, mi=0, F=None, sub=1, smooth=True):
    r = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=rad, matrix=frame(F, c))
    return finish(r["verts"], mi, smooth)


def cone(bm, c, r1, r2, depth, mi=0, R=None, F=None, seg=16, smooth=True, caps=True):
    r = bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg, radius1=r1, radius2=r2,
                              depth=depth, matrix=frame(F, c, R))
    return finish(r["verts"], mi, smooth)


def cyl(bm, p1, p2, rad, mi=0, seg=12, F=None, rad2=None, smooth=True):
    F = F if F is not None else Matrix.Identity(4)
    p1, p2 = F @ Vector(p1), F @ Vector(p2)
    d = p2 - p1
    if d.length < 1e-6:
        return []
    q = d.normalized().to_track_quat("Z", "Y")
    return cone(bm, (p1 + p2) / 2, rad, rad if rad2 is None else rad2, d.length, mi, R=q.to_matrix(), seg=seg, smooth=smooth)


def torus(bm, c, R_major, r_minor, mi=0, R=None, F=None, seg=32, seg2=10):
    Fm = frame(F, c, R)
    rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ring = []
        for j in range(seg2):
            b = 2 * math.pi * j / seg2
            rr = R_major + r_minor * math.cos(b)
            ring.append(bm.verts.new(Fm @ Vector((rr * math.cos(a), rr * math.sin(a), r_minor * math.sin(b)))))
        rings.append(ring)
    for i in range(seg):
        A, B = rings[i], rings[(i + 1) % seg]
        for j in range(seg2):
            f = bm.faces.new((A[j], B[j], B[(j + 1) % seg2], A[(j + 1) % seg2]))
            f.material_index = mi
            f.smooth = True
    return [v for r in rings for v in r]


def tri(bm, pts, mi=0, smooth=False):
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.material_index = mi
    f.smooth = smooth
    return vs


def quad_strip(bm, left, right, mi=0, smooth=True):
    """Fläche aus zwei Punktreihen."""
    L = [bm.verts.new(p) for p in left]
    R = [bm.verts.new(p) for p in right]
    for i in range(len(L) - 1):
        f = bm.faces.new((L[i], L[i + 1], R[i + 1], R[i]))
        f.material_index = mi
        f.smooth = smooth
    return L + R


def prism(bm, profile, x0, x1, mi=0, smooth=False):
    """Extrudiert ein 2D-Profil (y, z) entlang X von x0 bis x1, geschlossen."""
    A = [bm.verts.new((x0, y, z)) for y, z in profile]
    B = [bm.verts.new((x1, y, z)) for y, z in profile]
    n = len(profile)
    fs = [bm.faces.new(list(reversed(A))), bm.faces.new(B)]
    for i in range(n):
        fs.append(bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i])))
    for f in fs:
        f.material_index = mi
        f.smooth = smooth
    return A + B


def displace(verts, amp, scale, seed=0.0, axis=None):
    for v in verts:
        n = noise.noise(v.co * scale + Vector((seed, seed * 1.7, seed * 0.3)))
        if axis is None:
            d = v.normal if v.normal.length > 0 else Vector((0, 0, 1))
            v.co += d * n * amp
        else:
            v.co += Vector(axis) * n * amp


def box_uv(bm, tile=1.0, layer="UVMap"):
    uvl = bm.loops.layers.uv.get(layer) or bm.loops.layers.uv.new(layer)
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for lp in f.loops:
            co = lp.vert.co
            if ax == 0:
                uv = (co.y * (1 if n.x > 0 else -1), co.z)
            elif ax == 1:
                uv = (co.x * (-1 if n.y > 0 else 1), co.z)
            else:
                uv = (co.x, co.y)
            lp[uvl].uv = (uv[0] / tile, uv[1] / tile)


def mesh_obj(name, bm, mats, col=None, M=None, uv_tile=None, bevel=0.0, bevel_seg=2, smooth_angle=None, sub=0):
    if uv_tile:
        bm.normal_update()
        box_uv(bm, uv_tile)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    (col or bpy.context.scene.collection).objects.link(ob)
    if M is not None:
        ob.matrix_world = M
    if smooth_angle is not None:
        for p in me.polygons:
            p.use_smooth = True
        try:
            me.set_sharp_from_angle(angle=math.radians(smooth_angle))
        except Exception:
            pass
    if bevel > 0:
        b = ob.modifiers.new("Fase", "BEVEL")
        b.width = bevel
        b.segments = bevel_seg
        b.limit_method = "ANGLE"
        b.angle_limit = math.radians(40)
        try:
            b.harden_normals = True
        except Exception:
            pass
    if sub:
        s = ob.modifiers.new("Glatt", "SUBSURF")
        s.levels = sub
        s.render_levels = sub
    return ob


def instance(name, mesh, col, loc, rz=0.0, scale=1.0, rx=0.0, ry=0.0):
    ob = bpy.data.objects.new(name, mesh)
    col.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (rx, ry, rz)
    ob.scale = (scale, scale, scale) if not isinstance(scale, (tuple, list)) else scale
    return ob


def empty(name, col, loc=(0, 0, 0), parent=None, size=0.2):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    e.empty_display_type = "PLAIN_AXES"
    col.objects.link(e)
    if parent:
        e.parent = parent
    e.location = loc
    return e


def add_light(name, kind, loc, energy, color=(1, 1, 1), size=0.1, direction=None, size_y=None, col=None):
    ld = bpy.data.lights.new(name, type=kind)
    ld.energy = energy
    ld.color = color
    if kind == "AREA":
        ld.size = size
        if size_y:
            ld.shape = "RECTANGLE"
            ld.size_y = size_y
    elif kind in ("POINT", "SPOT"):
        ld.shadow_soft_size = size
    elif kind == "SUN":
        ld.angle = size
    ob = bpy.data.objects.new(name, ld)
    (col or bpy.context.scene.collection).objects.link(ob)
    ob.location = loc
    if direction is not None:
        ob.rotation_euler = (-Vector(direction)).to_track_quat("Z", "Y").to_euler()
    return ob


# ------------------------------------------------------------------ Materialien
def _mat(name):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if p is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        p = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(p.outputs[0], out.inputs[0])
    return m, nt, p


def setin(node, names, val):
    for n in (names if isinstance(names, (list, tuple)) else [names]):
        if n in node.inputs:
            node.inputs[n].default_value = val
            return True
    return False


def simple(name, color, rough=0.5, metal=0.0, emit=None, es=0.0, sss=0.0, coat=0.0, sheen=0.0, alpha=1.0, trans=0.0):
    m, nt, p = _mat(name)
    setin(p, "Base Color", (*color, 1))
    setin(p, "Roughness", rough)
    setin(p, "Metallic", metal)
    if emit:
        setin(p, ["Emission Color", "Emission"], (*emit, 1))
        setin(p, "Emission Strength", es)
    if sss:
        setin(p, ["Subsurface Weight", "Subsurface"], sss)
        setin(p, "Subsurface Scale", 0.03)
    if coat:
        setin(p, ["Coat Weight", "Clearcoat"], coat)
    if sheen:
        setin(p, ["Sheen Weight", "Sheen"], sheen)
    if trans:
        setin(p, ["Transmission Weight", "Transmission"], trans)
    if alpha < 1.0:
        setin(p, "Alpha", alpha)
    m.diffuse_color = (*color, 1)
    MATS[name] = m
    return m


def tex_path(tex_id, kind, res):
    return os.path.join(TEX, tex_id, f"{tex_id}_{kind}_{res}.jpg")


def load_img(path, noncolor=False):
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor:
        im.colorspace_settings.name = "Non-Color"
    return im


def pbr(name, tex_id, res="1k", tint=None, tint_gain=2.2, scale=1.0, rough_mul=1.0, rough_add=0.0, nrm=1.0,
        metal=0.0, coat=0.0, sheen=0.0, sss=0.0, coords="UV", rotate=0.0, desat=0.0):
    """PBR-Material aus Poly-Haven-Maps. tint färbt die Diffuse-Map multiplikativ ein (z. B. Farbanstrich)."""
    m, nt, p = _mat(name)
    L = nt.links
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rotate))
    L.new(tc.outputs["UV" if coords == "UV" else "Object"], mp.inputs["Vector"])

    def tex(kind, noncolor):
        path = tex_path(tex_id, kind, res)
        if not os.path.exists(path):
            return None
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = load_img(path, noncolor)
        if coords != "UV":
            t.projection = "BOX"
            t.projection_blend = 0.25
        L.new(mp.outputs[0], t.inputs["Vector"])
        return t

    d = tex("diff", False)
    col_out = d.outputs["Color"] if d else None
    if d and desat:
        hs = nt.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value = 1.0 - desat
        L.new(col_out, hs.inputs["Color"])
        col_out = hs.outputs["Color"]
    if d and tint:
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        L.new(col_out, mx.inputs["A"])
        mx.inputs["B"].default_value = (tint[0] * tint_gain, tint[1] * tint_gain, tint[2] * tint_gain, 1)
        col_out = mx.outputs["Result"]
    if col_out:
        L.new(col_out, p.inputs["Base Color"])
    elif tint:
        setin(p, "Base Color", (*tint, 1))
    r = tex("rough", True)
    if r:
        mth = nt.nodes.new("ShaderNodeMath")
        mth.operation = "MULTIPLY_ADD"
        mth.use_clamp = True
        mth.inputs[1].default_value = rough_mul
        mth.inputs[2].default_value = rough_add
        L.new(r.outputs["Color"], mth.inputs[0])
        L.new(mth.outputs[0], p.inputs["Roughness"])
    n = tex("nor_gl", True)
    if n and nrm > 0:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = nrm
        L.new(n.outputs["Color"], nm.inputs["Color"])
        L.new(nm.outputs["Normal"], p.inputs["Normal"])
    setin(p, "Metallic", metal)
    if coat:
        setin(p, ["Coat Weight", "Clearcoat"], coat)
    if sheen:
        setin(p, ["Sheen Weight", "Sheen"], sheen)
    if sss:
        setin(p, ["Subsurface Weight", "Subsurface"], sss)
        setin(p, "Subsurface Scale", 0.03)
    m.diffuse_color = (*(tint or (0.6, 0.6, 0.6)), 1)
    MATS[name] = m
    return m


def node_chain_noise_bump(m, scale=4.0, strength=0.2, detail=8.0, coords="Object"):
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    nt.links.new(tc.outputs[coords], nz.inputs["Vector"])
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    nt.links.new(nz.outputs["Fac"], b.inputs["Height"])
    if p.inputs["Normal"].is_linked:
        prev = p.inputs["Normal"].links[0].from_socket
        nt.links.new(prev, b.inputs["Normal"])
    nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    return m


def text_mesh(name, body, size, col, mat, loc=(0, 0, 0), rot_euler=(0, 0, 0), align="CENTER", extrude=0.0,
              bevel=0.0, font=None, M=None):
    """Erzeugt Text als echtes Mesh (exportierbar), optional mit Weltmatrix M."""
    cu = bpy.data.curves.new(type="FONT", name=name + "_Kurve")
    cu.body = body
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = bevel
    if font:
        cu.font = font
    tmp = bpy.data.objects.new(name + "_tmp", cu)
    bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.curves.remove(cu)
    me.name = name
    me.materials.clear()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if M is not None:
        ob.matrix_world = M @ Matrix.Translation(loc) @ __import__("mathutils").Euler(rot_euler).to_matrix().to_4x4()
    else:
        ob.location = loc
        ob.rotation_euler = rot_euler
    return ob


_MB_COUNT = [0]


def mb_ball(co, r, stiff=2.0, neg=False):
    return dict(type="BALL", co=Vector(co), r=r, stiff=stiff, neg=neg)


def mb_ellipsoid(co, r, size, rot=None, stiff=2.0, neg=False):
    return dict(type="ELLIPSOID", co=Vector(co), r=r, size=size, rot=rot, stiff=stiff, neg=neg)


def mb_capsule(p1, p2, r, stiff=2.0):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    q = d.normalized().to_track_quat("X", "Z") if d.length > 1e-6 else None
    return dict(type="CAPSULE", co=(p1 + p2) / 2, r=r, size=(max(d.length / 2, 1e-4), 1, 1), rot=q, stiff=stiff, neg=False)


def metaball_mesh(name, elems, col, mats, resolution=0.035, threshold=0.6, uv_tile=0.5, origin=(0, 0, 0)):
    """Erzeugt aus Metaball-Elementen ein glattes Mesh (Ursprung = origin) mit Box-UVs."""
    _MB_COUNT[0] += 1
    mb = bpy.data.metaballs.new(f"MB{_MB_COUNT[0]}")
    mb.resolution = resolution
    mb.render_resolution = resolution
    mb.threshold = threshold
    o = Vector(origin)
    for e in elems:
        el = mb.elements.new(type=e["type"])
        el.co = e["co"] - o
        el.radius = e["r"]
        el.stiffness = e.get("stiff", 2.0)
        el.use_negative = e.get("neg", False)
        if "size" in e:
            el.size_x, el.size_y, el.size_z = e["size"]
        if e.get("rot") is not None:
            el.rotation = e["rot"]
    tmp = bpy.data.objects.new(f"MBtmp{_MB_COUNT[0]}", mb)
    bpy.context.scene.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.metaballs.remove(mb)
    me.name = name
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    if uv_tile:
        box_uv(bm, uv_tile)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def joint(name, col, parent, loc, size=0.08):
    """Gelenk-Empty; loc relativ zum Eltern-Gelenk."""
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    e.empty_display_type = "SPHERE"
    col.objects.link(e)
    if parent is not None:
        e.parent = parent
    e.location = loc
    e.rotation_mode = "XYZ"
    return e


def attach(ob, parent):
    ob.parent = parent
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = Matrix.Identity(4)
    return ob
