"""Blender subprocess; render only explicitly requested full-resolution frames."""
import bpy
import json
import sys
import time
from pathlib import Path

config=json.loads(Path(sys.argv[sys.argv.index("--")+1]).read_text())
scene=bpy.context.scene
scene.render.resolution_x,scene.render.resolution_y=1080,1920
scene.render.resolution_percentage=100
scene.render.fps=30
scene.render.image_settings.file_format="PNG"
scene.render.threads_mode="FIXED"
scene.render.threads=4
profile=config["profile"]
if profile in ("cycles_baseline","cycles_persistent"):
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=8
    scene.cycles.use_denoising=True
    scene.render.use_persistent_data=profile=="cycles_persistent"
elif profile=="eevee":
    scene.render.engine="BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples=32
else:
    raise ValueError("Unknown render profile")
out=Path(config["directory"])
timings=[]
for frame in config["frames"]:
    scene.frame_set(frame)
    temp=out/f"partial-{frame:04d}.png"
    scene.render.filepath=str(temp)
    start=time.monotonic()
    bpy.ops.render.render(write_still=True)
    temp.replace(out/f"frame-{frame:04d}.png")
    timings.append({"frame":frame,"seconds":time.monotonic()-start})
    print("BENCHMARK_FRAME "+json.dumps(timings[-1]),flush=True)
