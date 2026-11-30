# -*- coding: utf-8 -*-
"""Baut die komplette Diorama-Szene aus den Modulen in produktion/lib und speichert produktion/diorama.blend.

Aufruf (headless):
  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup --python-exit-code 1 \
      -P produktion/build.py -- --root E:/Projekt-Ship-it-Adventure [--render produktion/test/x.png] \
      [--engine CYCLES|EEVEE] [--samples 64] [--res 50] [--cam CAM_01_Vitrine] [--frame 1] [--nosave]
"""
import bpy, sys, os, math, importlib, time
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default):
    if name in argv:
        i = argv.index(name)
        if isinstance(default, bool):
            return True
        return type(default)(argv[i + 1])
    return default


ROOT = arg("--root", "E:/Projekt-Ship-it-Adventure")
RENDER = arg("--render", "")
ENGINE = arg("--engine", "CYCLES")
SAMPLES = arg("--samples", 64)
RES = arg("--res", 50)
CAM = arg("--cam", "")
FRAME = arg("--frame", 1)
NOSAVE = arg("--nosave", False)
EXPOSURE = arg("--exposure", 0.6)

sys.path.insert(0, os.path.join(ROOT, "produktion"))
import lib
from lib import werkzeug as W, materialien as MAT, layout as LY, welt, dorf, wald
for mod in (W, MAT, LY, welt, wald, dorf):
    importlib.reload(mod)
OPTIONAL = {}
for name in ("stube", "flak", "pannenhilfe", "gespann", "figuren", "effekte", "animation"):
    try:
        OPTIONAL[name] = importlib.reload(importlib.import_module("lib." + name))
    except ModuleNotFoundError:
        pass

t0 = time.time()
W.init(ROOT)
scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)

M = MAT.build_all()
WELT = welt.build(scene, M, ROOT)
obstacles = dorf.build(M, W.collection("Dorf"))
obstacles += [(LY.STUBE[0], LY.STUBE[1], 5.2), (LY.FLAK[0], LY.FLAK[1], 3.8), (LY.TOW_PARK[0], LY.TOW_PARK[1], 2.6),
              (6.5, -9.0, 3.4), (9.5, -10.5, 2.8), (4.0, -10.5, 2.5)]   # Sichtachsen der Kameras vor der Stube
CTX = dict(M=M, WELT=WELT, ROOT=ROOT, scene=scene)
if "stube" in OPTIONAL:
    CTX["stube"] = OPTIONAL["stube"].build(M, W.collection("Stubenhaus"))
if "flak" in OPTIONAL:
    CTX["flak"] = OPTIONAL["flak"].build(M, W.collection("Flak"))
    OPTIONAL["flak"].aim(CTX["flak"], (-5.19, -1.07, 13.63))
if "pannenhilfe" in OPTIONAL:
    CTX["pannenhilfe"] = OPTIONAL["pannenhilfe"].build(M, W.collection("Pannenhilfe"))
if "gespann" in OPTIONAL:
    CTX["gespann"] = OPTIONAL["gespann"].build(M, W.collection("Gespann"))
if "figuren" in OPTIONAL:
    CTX["figuren"] = OPTIONAL["figuren"].build(M, W.collection("Figuren"), CTX)
if "gespann" in CTX and "animation" not in OPTIONAL:
    # Standbild-Pose: Gespann im Moment des Treffers
    g = CTX["gespann"]
    R = (Matrix.Rotation(math.radians(-90), 3, "Z") @ Matrix.Rotation(math.radians(-13), 3, "X")
         @ Matrix.Rotation(math.radians(11), 3, "Y"))
    g["root"].location = (-4.0, -1.0, 13.0)
    g["root"].rotation_euler = R.to_euler("XYZ")
    for i, (r, j) in enumerate(g["deer"]):
        OPTIONAL["gespann"].gallop_pose(j, 0.15 + 0.23 * i)
# Sichtachsen der Kameras auf Pannenhilfe, Treffer und Muffel freihalten
obstacles += [(12.0, -12.0, 3.6), (15.0, -13.0, 3.2), (14.5, -10.0, 2.6), (17.2, -11.6, 2.6), (10.5, -13.5, 3.0),
              (-6.5, -11.0, 3.0), (-12.5, -10.5, 2.4)]
wald.place_forest(M, W.collection("Wald"), obstacles)
if "effekte" in OPTIONAL:
    CTX["effekte"] = OPTIONAL["effekte"].build(M, W.collection("Effekte"), CTX)
if "animation" in OPTIONAL:
    CTX["animation"] = OPTIONAL["animation"].build(CTX)

# Hauptkamera (falls keine Animatic-Kameras gebaut wurden)
if not scene.camera:
    cd = bpy.data.cameras.new("Kamera")
    cd.lens = 32
    cd.clip_end = 500
    cam = bpy.data.objects.new("Kamera", cd)
    scene.collection.objects.link(cam)
    from mathutils import Vector
    cam.location = (0.0, -47.0, 16.5)
    cam.rotation_euler = (Vector((0.0, 0.5, 4.8)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

# Rendereinstellungen
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = RES
scene.view_settings.exposure = EXPOSURE
try:
    scene.view_settings.view_transform = "AgX"
except TypeError:
    pass
engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
if ENGINE.upper().startswith("EEVEE"):
    eng = next((e for e in engines if "EEVEE" in e), "BLENDER_EEVEE")
    scene.render.engine = eng
    ee = scene.eevee
    for attr, val in (("taa_render_samples", SAMPLES), ("use_raytracing", True), ("use_shadows", True),
                      ("shadow_ray_count", 2), ("shadow_step_count", 8), ("use_fast_gi", True)):
        try:
            setattr(ee, attr, val)
        except Exception:
            pass
else:
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == "CUDA" and "1080" in d.name
        scene.cycles.device = "GPU"
    except Exception as ex:
        print("GPU-Setup fehlgeschlagen:", ex)
    scene.cycles.samples = SAMPLES
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
scene.render.fps = 24
if hasattr(scene, "blendermcp_use_polyhaven"):
    scene.blendermcp_use_polyhaven = True
print(f"Aufbau fertig in {time.time() - t0:.1f}s, Objekte: {len(bpy.data.objects)}")

if not NOSAVE:
    os.makedirs(os.path.join(ROOT, "produktion"), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "produktion", "diorama.blend"))

if RENDER:
    if CAM and CAM in bpy.data.objects:
        scene.camera = bpy.data.objects[CAM]
    VIEW = arg("--view", "")
    if VIEW:
        from mathutils import Vector
        v = [float(t) for t in VIEW.split(",")]
        cd = bpy.data.cameras.new("Testkamera")
        cd.lens = v[6] if len(v) > 6 else 35
        cd.clip_start = 0.02
        cd.clip_end = 500
        tc = bpy.data.objects.new("Testkamera", cd)
        scene.collection.objects.link(tc)
        tc.location = v[0:3]
        tc.rotation_euler = (Vector(v[3:6]) - Vector(v[0:3])).to_track_quat("-Z", "Y").to_euler()
        scene.camera = tc
    scene.frame_set(FRAME)
    scene.render.filepath = os.path.join(ROOT, RENDER)
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"Gerendert in {time.time() - t1:.1f}s: {scene.render.filepath}")
