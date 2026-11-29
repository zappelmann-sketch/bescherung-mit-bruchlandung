# -*- coding: utf-8 -*-
"""Rendert aus einem Animatic-.blend je Schnittmarke ein Storyboard-Bild mit eingebrannter Beschriftung.

Aufruf:
  blender.exe -b konzept/animatic_v1.blend --python-exit-code 1 -P konzept/storyboard_render.py -- \
      --outdir konzept/storyboard --res 40 --samples 24
"""
import bpy, sys, os

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default):
    return type(default)(argv[argv.index(name) + 1]) if name in argv else default

ROOT = os.path.dirname(os.path.dirname(bpy.data.filepath))
OUTDIR = os.path.join(ROOT, arg("--outdir", "konzept/storyboard"))
RES = arg("--res", 40)
SAMPLES = arg("--samples", 24)
POS = arg("--pos", 0.6)   # Position innerhalb der Einstellung (0 = Schnitt, 1 = Ende)

TITEL = {
    "CAM_01_Vitrine": "Vitrine – Fahrt ins Diorama",
    "CAM_02_Daecher": "Über den Dächern – Gespann vor Polarlicht",
    "CAM_03_Muffel": "Der Muffel kurbelt die Flak herum",
    "CAM_03b_Visier": "Durchs Ringvisier",
    "CAM_04_Schuss": "Schuss – Kamera folgt dem Schneeball",
    "CAM_05_Treffer": "Treffer – Schneeflocken statt Feuer",
    "CAM_06_Absturz": "Absturz aufs Stubendach",
    "CAM_07_Kamin": "Kopfüber durch den Kaminschacht",
    "CAM_08_Stube": "Bescherung in der Stube",
    "CAM_09_Kaminnah": "Zurück in den Kamin",
    "CAM_10_Pannenhilfe": "Elfen-Pannenhilfe „LOTSE 1“",
    "CAM_11_Abflug": "Abflug am Mond vorbei",
    "CAM_11b_Karma": "Karma für den Muffel",
    "CAM_12_Rueckfahrt": "Zurück zur Vitrine",
}

sc = bpy.context.scene
r = sc.render
r.resolution_percentage = RES
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "CUDA" and "1080" in d.name
    sc.cycles.device = "GPU"
except Exception as ex:
    print("GPU-Setup fehlgeschlagen:", ex)

for p in r.bl_rna.properties:
    if p.identifier.startswith("use_stamp_"):
        setattr(r, p.identifier, False)
r.use_stamp = True
r.use_stamp_note = True
r.stamp_font_size = 26
r.stamp_background = (0, 0, 0, 0.75)

markers = sorted(sc.timeline_markers, key=lambda m: m.frame)
os.makedirs(OUTDIR, exist_ok=True)
for i, m in enumerate(markers):
    end = markers[i + 1].frame - 1 if i + 1 < len(markers) else sc.frame_end
    f = int(m.frame + (end - m.frame) * POS)
    sc.frame_set(f)
    sc.camera = m.camera
    nr = m.name.split("_")[1]
    r.stamp_note_text = f"{nr}  {TITEL.get(m.name, m.name)}   (Frame {f})"
    r.filepath = os.path.join(OUTDIR, f"sb_{i + 1:02d}_{m.name}.png")
    bpy.ops.render.render(write_still=True)
    print("Storyboard:", r.filepath)
