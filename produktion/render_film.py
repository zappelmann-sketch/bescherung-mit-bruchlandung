# -*- coding: utf-8 -*-
"""Rendert den Film aus produktion/diorama.blend als PNG-Sequenz.

Aufruf:
  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b produktion/diorama.blend --python-exit-code 1 \
      -P produktion/render_film.py -- --out produktion/frames_vorschau --res 40 --samples 8 [--start 1 --end 1488] [--engine EEVEE]
"""
import bpy, sys, os, time

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    return type(default)(argv[argv.index(name) + 1]) if name in argv else default


ROOT = os.path.dirname(os.path.dirname(bpy.data.filepath))
OUT = os.path.join(ROOT, arg("--out", "produktion/frames"))
RES = arg("--res", 100)
SAMPLES = arg("--samples", 40)
START = arg("--start", 1)
END = arg("--end", 1488)
ENGINE = arg("--engine", "EEVEE")
STEP = arg("--step", 1)

sc = bpy.context.scene
engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
if ENGINE.upper().startswith("EEVEE"):
    sc.render.engine = next(e for e in engines if "EEVEE" in e)
    ee = sc.eevee
    for a, v in (("taa_render_samples", SAMPLES), ("use_raytracing", True), ("use_shadows", True),
                 ("shadow_ray_count", 2), ("shadow_step_count", 8), ("shadow_pool_size", "1024")):
        try:
            setattr(ee, a, v)
        except Exception as ex:
            print("EEVEE-Einstellung", a, ex)
    # Kleine Fülllichter brauchen keine Schatten (spart Schattenspeicher)
    for ob in bpy.data.objects:
        if ob.type == "LIGHT" and any(k in ob.name for k in ("Fenster", "Türlaterne", "Laterne_", "Scheinwerfer", "Rundum")):
            ob.data.use_shadow = False
else:
    sc.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "CUDA"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "CUDA" and "1080" in d.name
    sc.cycles.device = "GPU"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
# Tempo: Museumslampen nur in den Vitrinen-Einstellungen, dort wirft nur die Hauptlampe Schatten
for ob in bpy.data.objects:
    if ob.type == "LIGHT" and ob.name.startswith("Museum"):
        ob.data.use_shadow = ob.name == "Museumslicht"
        for f, hidden in ((1, False), (121, True), (1369, False)):
            ob.hide_render = hidden
            ob.keyframe_insert("hide_render", frame=f)
# Nadelzweige: sichtbare Nadeln bleiben ausgestanzt, ihre Schatten werden ohne Transparenz gerechnet
for m in bpy.data.materials:
    if m.name.startswith("Tannennadeln"):
        for a_ in ("use_transparent_shadow",):
            try:
                setattr(m, a_, False)
            except Exception as ex:
                print("Material-Einstellung", a_, ex)
for ps in bpy.data.particles:
    if ps.type == "HAIR":
        ps.rendered_child_count = min(ps.rendered_child_count, 5)
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.resolution_percentage = RES
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.use_stamp = False
sc.frame_start, sc.frame_end, sc.frame_step = START, END, STEP
os.makedirs(OUT, exist_ok=True)
sc.render.filepath = os.path.join(OUT, "f_####")
sc.render.use_overwrite = False
sc.render.use_placeholder = False
t = time.time()
bpy.ops.render.render(animation=True)
print(f"Film gerendert: {END - START + 1} Frames in {time.time() - t:.0f}s -> {OUT}")
