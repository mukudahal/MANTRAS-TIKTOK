"""Render explicit native portrait frames from a trusted self-contained scene.

Invoked only by src.native_shot_render. Does not approve artistic quality.
"""
import bpy
import json
import sys
from pathlib import Path

cfg = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text())
scene = bpy.context.scene
if bpy.data.libraries or any(
    i.source in {"FILE", "MOVIE", "SEQUENCE", "TILED"} and not i.packed_file
    for i in bpy.data.images
):
    raise RuntimeError("Production scene must pack its dependencies")
if scene.camera is None or scene.use_nodes:
    raise RuntimeError("Require an explicit camera and no unqualified compositor")
scene.render.resolution_x = 2160
scene.render.resolution_y = 3840
scene.render.resolution_percentage = 100
scene.render.fps = 30
scene.render.fps_base = 1
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.use_file_extension = True
scene.render.use_border = False
scene.render.use_stamp = False
scene.render.engine = "CYCLES"
scene.cycles.samples = cfg["samples"]
scene.cycles.use_denoising = True
scene.render.use_persistent_data = True
backend = cfg["backend"]
if backend == "CPU":
    scene.cycles.device = "CPU"
else:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = backend
    prefs.refresh_devices()
    devices = [d for d in prefs.devices if d.type == backend]
    if not devices:
        raise RuntimeError("Requested GPU backend unavailable; no CPU fallback")
    for d in prefs.devices:
        d.use = d.type == backend
    scene.cycles.device = "GPU"
folder = Path(cfg["directory"])
for n in cfg["frames"]:
    scene.frame_set(n)
    temp = folder / f"partial-{n:04d}.png"
    scene.render.filepath = str(temp)
    bpy.ops.render.render(write_still=True)
    temp.replace(folder / f"frame-{n:04d}.png")
