"""Verify a genuine rendered motion sequence independently of Blender."""
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np

root = Path("output/held-blender-rig")
r = json.loads((root/"motion-report.json").read_text())
assert r["status"] == "HELD_ENGINEERING_ONLY" and not r["visual_style_approved"]
assert r["camera_fixed"] and r["deformed_vertices"] >= 100 and r["max_deformation_m"] >= .02
frames = sorted(root.glob("frame-*.png"))
assert len(frames) == 60
first, mid = [cv2.imread(str(frames[i])) for i in (0,29)]
assert first.shape == mid.shape == (960,540,3)
difference = float(np.abs(first.astype(np.float32)-mid.astype(np.float32)).mean())
assert difference > .2, "Rendered image motion too small"
key = cv2.imread(str(root/"keyframe.png"))
assert key.shape == (1920,1080,3)
subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate","30",
                "-i",str(root/"frame-%04d.png"),"-c:v","libx264","-pix_fmt","yuv420p",
                "-movflags","+faststart",str(root/"held-rig-motion.mp4")],check=True,timeout=120)
r["frame_mean_absolute_difference"] = difference
r["mp4"] = "held-rig-motion.mp4"
(root/"motion-report.json").write_text(json.dumps(r,indent=2)+"\n")
print(json.dumps(r))
