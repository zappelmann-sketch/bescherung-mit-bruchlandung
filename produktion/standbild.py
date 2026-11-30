# -*- coding: utf-8 -*-
"""Standbilder aus produktion/diorama.blend, mit Filmkamera oder freier Kamera (EEVEE).

Aufruf:  blender -b produktion/diorama.blend -P produktion/standbild.py -- --out produktion/test --res 50 --samples 32 \
             name:frame  name:frame:x,y,z,tx,ty,tz,lens[:innen]  ...
Ohne Kameraangabe gilt die Filmkamera des Frames. "innen" blendet Vitrine und Raum aus und schaltet den Rundum-Himmel an.
"""
import bpy, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]


def arg(name, default):
    if name in argv:
        i = argv.index(name)
        v = type(default)(argv[i + 1])
        del argv[i:i + 2]
        return v
    return default


OUT = arg("--out", "produktion/test")
RES = arg("--res", 50)
SAMPLES = arg("--samples", 32)
ROOT = os.path.dirname(os.path.dirname(bpy.data.filepath))
sc = bpy.context.scene
sc.render.engine = next(e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items if "EEVEE" in e.identifier)
ee = sc.eevee
for a, v in (("taa_render_samples", SAMPLES), ("use_raytracing", True), ("use_shadows", True), ("shadow_ray_count", 2),
             ("shadow_step_count", 8), ("shadow_pool_size", "1024")):
    try:
        setattr(ee, a, v)
    except Exception:
        pass
for ob in bpy.data.objects:
    if ob.type == "LIGHT" and any(k in ob.name for k in ("Fenster", "Türlaterne", "Laterne_", "Scheinwerfer", "Rundum")):
        ob.data.use_shadow = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, RES
sc.render.image_settings.file_format = "PNG"
markers = [(m.frame, m.camera) for m in sc.timeline_markers]
for spec in argv:
    parts = spec.split(":")
    name, frame = parts[0], int(parts[1])
    sc.frame_set(frame)
    if len(parts) > 2:
        v = [float(x) for x in parts[2].split(",")]
        cd = bpy.data.cameras.new("Test")
        cd.lens = v[6] if len(v) > 6 else 35
        cd.clip_start, cd.clip_end = 0.02, 600
        cam = bpy.data.objects.new("Test_" + name, cd)
        sc.collection.objects.link(cam)
        cam.location = v[0:3]
        cam.rotation_euler = (Vector(v[3:6]) - Vector(v[0:3])).to_track_quat("-Z", "Y").to_euler()
        for m in list(sc.timeline_markers):
            sc.timeline_markers.remove(m)
        sc.camera = cam
    else:
        cams = [c for f, c in sorted(markers, key=lambda x: x[0]) if f <= frame]
        sc.camera = cams[-1]
    sc.render.filepath = os.path.join(ROOT, OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("Standbild:", sc.render.filepath)
